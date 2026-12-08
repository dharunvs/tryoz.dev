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
from typing import Any

from app.config import get_settings
from app.db.repository import ChunkRepository
from app.db.session import SessionLocal
from app.ingestion.embedder import OpenAIEmbedder
from app.retrieval.service import RetrievalService
from app.schemas.search import SearchResult

ROOT = Path(__file__).resolve().parent
DEFAULT_DATASET = ROOT / "dataset.json"
DEFAULT_BASELINE = ROOT / "baseline_fastapi_v0.115.0.json"
DEFAULT_REPORT = ROOT / "reports" / "fastapi-current.json"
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
    recall = {
        f"recall_at_{k}": sum(
            outcome["matched_rank"] is not None and outcome["matched_rank"] <= k
            for outcome in outcomes
        )
        / total
        for k in ordered_ks
    }
    return {"question_count": total, **recall, "outcomes": outcomes}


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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--source-id", default="fastapi")
    parser.add_argument("--write-baseline", action="store_true")
    args = parser.parse_args()

    dataset = load_dataset(args.dataset)
    with SessionLocal() as session:
        service = RetrievalService(OpenAIEmbedder(get_settings()), ChunkRepository(session))
        evaluation = evaluate_questions(
            dataset["questions"], lambda query, limit: service.search(query, limit).results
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
