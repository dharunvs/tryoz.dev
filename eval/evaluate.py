"""Measure retrieval Recall@k against a versioned documentation question set.

Run after ingesting the fixed FastAPI corpus described in ``eval/dataset.json``.
The evaluator uses the same retrieval service and embedding configuration as the
application, so its result covers both dense and full-text retrieval.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from statistics import median
from time import perf_counter
from typing import Any

from app.config import get_settings
from app.db.repository import ChunkRepository
from app.db.session import SessionLocal
from app.ingestion.embedder import build_embedder
from app.retrieval.catalog import list_indexed_versions
from app.retrieval.reranker import CrossEncoderReranker
from app.retrieval.service import RetrievalService
from app.schemas.search import SearchResult

ROOT = Path(__file__).resolve().parent
DEFAULT_DATASET = ROOT / "dataset.json"
DEFAULT_BASELINE = ROOT / "baseline_fastapi_v0.115.0.json"
DEFAULT_REPORT = ROOT / "reports" / "fastapi-current.json"
DEFAULT_COMPARISON = ROOT / "reports" / "comparison.json"
RESULTS_MARKDOWN = ROOT / "RESULTS.md"
DEFAULT_KS = (1, 5)


def load_dataset(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data.get("questions"), list) or not data["questions"]:
        raise ValueError("Dataset must contain at least one question.")
    for item in data["questions"]:
        if not isinstance(item.get("query"), str) or not item.get("expected_path"):
            raise ValueError("Every question needs query and expected_path.")
    return data


def result_matches_expected(result: SearchResult, question: dict[str, Any]) -> bool:
    if result.document_path != question["expected_path"]:
        return False
    expected_heading = question.get("expected_heading")
    return not expected_heading or expected_heading in result.heading_path


def evaluate_questions(
    questions: Sequence[dict[str, Any]],
    search: Callable[[str, int], Sequence[SearchResult]],
    ks: Sequence[int] = DEFAULT_KS,
) -> dict[str, Any]:
    """Run each query once at max(k), returning aggregate and per-query results."""
    if not ks or any(k < 1 for k in ks):
        raise ValueError("At least one positive k is required.")
    ordered_ks = tuple(sorted(set(ks)))
    largest_k = ordered_ks[-1]
    outcomes: list[dict[str, Any]] = []

    for question in questions:
        results = list(search(question["query"], largest_k))
        matched_rank = next(
            (
                index
                for index, result in enumerate(results, start=1)
                if result_matches_expected(result, question)
            ),
            None,
        )
        outcomes.append(
            {
                "id": question.get("id"),
                "query": question["query"],
                "expected_path": question["expected_path"],
                "expected_heading": question.get("expected_heading"),
                "matched_rank": matched_rank,
                "returned_paths": [result.document_path for result in results],
            }
        )

    total = len(outcomes)
    mrr = sum(
        1.0 / outcome["matched_rank"] for outcome in outcomes if outcome["matched_rank"]
    ) / total
    recall = {
        f"recall_at_{k}": sum(
            outcome["matched_rank"] is not None and outcome["matched_rank"] <= k
            for outcome in outcomes
        )
        / total
        for k in ordered_ks
    }
    return {"question_count": total, **recall, "mrr": mrr, "outcomes": outcomes}


def build_report(
    dataset: dict[str, Any], source_id: str, evaluation: dict[str, Any]
) -> dict[str, Any]:
    return {
        "repository": dataset["repository"],
        "source_id": source_id,
        "evaluated_at": datetime.now(UTC).isoformat(),
        **evaluation,
    }


def _write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


CONFIGURATIONS: tuple[tuple[str, str, bool], ...] = (
    ("Dense (vector only)", "dense", False),
    ("Lexical (Postgres full-text only)", "lexical", False),
    ("Hybrid (dense + full-text, RRF)", "hybrid", False),
    ("Hybrid + cross-encoder rerank", "hybrid", True),
)


def _timed(search: Callable[[str, int], Sequence[SearchResult]], latencies: list[float]):  # type: ignore[no-untyped-def]
    def wrapped(query: str, limit: int) -> Sequence[SearchResult]:
        started = perf_counter()
        results = search(query, limit)
        latencies.append((perf_counter() - started) * 1000)
        return results

    return wrapped


def compare_configurations(
    questions: Sequence[dict[str, Any]], service: RetrievalService, source_id: str | None
) -> list[dict[str, Any]]:
    """Evaluate each retrieval configuration on the same scoped question set."""
    rows: list[dict[str, Any]] = []
    for label, mode, rerank in CONFIGURATIONS:
        if rerank and not service.reranks:
            continue
        latencies: list[float] = []
        search = _timed(
            lambda query, limit, m=mode, r=rerank: service.search(
                query, limit, source_id, mode=m, rerank=r  # type: ignore[arg-type]
            ).results,
            latencies,
        )
        evaluation = evaluate_questions(questions, search)
        rows.append(
            {
                "configuration": label,
                "mode": mode,
                "rerank": rerank,
                "recall_at_1": evaluation["recall_at_1"],
                "recall_at_5": evaluation["recall_at_5"],
                "mrr": evaluation["mrr"],
                "latency_ms_p50": median(latencies),
                "outcomes": evaluation["outcomes"],
            }
        )
    return rows


def measure_version_leakage(
    questions: Sequence[dict[str, Any]], service: RetrievalService, target_source_id: str, k: int = 5
) -> dict[str, float]:
    """Share of top-k passages that come from a different library version.

    With several versions of one library indexed, an unscoped search mixes them;
    the version-scoped search the API and MCP tools use should leak nothing.
    """

    def leak_rate(source_id: str | None) -> float:
        returned = foreign = 0
        for question in questions:
            for result in service.search(question["query"], k, source_id).results:
                returned += 1
                foreign += result.source_id != target_source_id
        return foreign / returned if returned else 0.0

    return {"unscoped": leak_rate(None), "scoped": leak_rate(target_source_id)}


def render_markdown(
    dataset: dict[str, Any], source_id: str, rows: list[dict[str, Any]], leakage: dict[str, float] | None, settings_summary: str
) -> str:
    repo = dataset["repository"]
    lines = [
        "# Retrieval evaluation",
        "",
        f"Corpus: `{repo['name']}` docs at `{repo['ref']}` (commit `{repo['commit'][:12]}`), "
        f"indexed as source `{source_id}`. {len(dataset['questions'])} questions, each with one "
        "expected document (and heading where given).",
        "",
        f"Models: {settings_summary}.",
        "",
        "| Configuration | Recall@1 | Recall@5 | MRR | p50 latency |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['configuration']} | {row['recall_at_1']:.0%} | {row['recall_at_5']:.0%} | "
            f"{row['mrr']:.3f} | {row['latency_ms_p50']:.0f} ms |"
        )
    if leakage is not None:
        lines += [
            "",
            "## Version scoping",
            "",
            "Share of top-5 passages that came from a *different* FastAPI version than the one asked about:",
            "",
            "| Search | Wrong-version passages |",
            "|---|---:|",
            f"| Unscoped (all versions mixed) | {leakage['unscoped']:.0%} |",
            f"| Scoped to the requested version | {leakage['scoped']:.0%} |",
        ]
    lines += ["", f"_Generated {datetime.now(UTC):%Y-%m-%d} by `python -m eval.evaluate --compare`._", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--source-id", default="fastapi@0.115.0")
    parser.add_argument("--write-baseline", action="store_true")
    parser.add_argument(
        "--compare",
        action="store_true",
        help="Compare dense, lexical, hybrid and reranked retrieval and write eval/RESULTS.md",
    )
    args = parser.parse_args()

    dataset = load_dataset(args.dataset)
    settings = get_settings()
    reranker = CrossEncoderReranker(settings.reranker_model) if settings.reranker_enabled else None
    with SessionLocal() as session:
        service = RetrievalService(build_embedder(settings), ChunkRepository(session), reranker)
        if args.compare:
            rows = compare_configurations(dataset["questions"], service, args.source_id)
            versions = {item.source_id for item in list_indexed_versions(session)}
            leakage = (
                measure_version_leakage(dataset["questions"], service, args.source_id)
                if len(versions) > 1
                else None
            )
            summary = f"embeddings `{settings.embedding_model}` ({settings.embedding_provider})" + (
                f", reranker `{settings.reranker_model}`" if reranker else ""
            )
            _write_json(DEFAULT_COMPARISON, {"source_id": args.source_id, "configurations": rows, "version_leakage": leakage})
            RESULTS_MARKDOWN.write_text(
                render_markdown(dataset, args.source_id, rows, leakage, summary), encoding="utf-8"
            )
            for row in rows:
                print(
                    f"{row['configuration']:<40} R@1={row['recall_at_1']:.2f} "
                    f"R@5={row['recall_at_5']:.2f} MRR={row['mrr']:.3f} p50={row['latency_ms_p50']:.0f}ms"
                )
            if leakage:
                print(f"Version leakage: unscoped={leakage['unscoped']:.0%} scoped={leakage['scoped']:.0%}")
            print(f"Wrote {RESULTS_MARKDOWN}")
            return 0
        evaluation = evaluate_questions(
            dataset["questions"],
            lambda query, limit: service.search(query, limit, args.source_id).results,
        )
    report = build_report(dataset, args.source_id, evaluation)
    _write_json(args.report, report)

    if args.write_baseline:
        report["pass_thresholds"] = {"recall_at_5": 0.80}
        _write_json(args.baseline, report)
        print(f"Wrote baseline: {args.baseline}")
        return 0

    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
    threshold = baseline["pass_thresholds"]["recall_at_5"]
    current = report["recall_at_5"]
    if current < threshold:
        print(
            f"FAIL Recall@5={current:.3f}; required >= {threshold:.3f}. "
            f"See {args.report}",
            file=sys.stderr,
        )
        return 1
    print(f"PASS Recall@5={current:.3f}; required >= {threshold:.3f}. Report: {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
