from app.schemas.search import SearchResult
from eval.evaluate import DEFAULT_DATASET, evaluate_questions, load_dataset, result_matches_expected


def _result(path: str, heading: list[str] | None = None) -> SearchResult:
    return SearchResult(
        id=path,
        content="content",
        source_id="fastapi",
        document_path=path,
        source_url=None,
        heading_path=heading or [],
        score=1.0,
    )


def test_evaluator_calculates_recall_at_k_and_records_ranks() -> None:
    questions = [
        {"id": "one", "query": "first", "expected_path": "one.md"},
        {"id": "two", "query": "second", "expected_path": "two.md"},
    ]

    def search(query: str, limit: int) -> list[SearchResult]:
        assert limit == 5
        if query == "first":
            return [_result("other.md"), _result("one.md")]
        return [_result("other.md")]

    report = evaluate_questions(questions, search, ks=(1, 5))

    assert report["recall_at_1"] == 0.0
    assert report["recall_at_5"] == 0.5
    assert report["outcomes"][0]["matched_rank"] == 2


def test_evaluator_honors_an_optional_expected_heading() -> None:
    question = {"expected_path": "dependencies.md", "expected_heading": "Dependencies"}

    assert result_matches_expected(_result("dependencies.md", ["Dependencies"]), question)
    assert not result_matches_expected(_result("dependencies.md", ["Security"]), question)


def test_fastapi_benchmark_has_a_pinned_revision_and_representative_size() -> None:
    dataset = load_dataset(DEFAULT_DATASET)

    assert dataset["repository"]["name"] == "fastapi/fastapi"
    assert len(dataset["repository"]["commit"]) == 40
    assert 20 <= len(dataset["questions"]) <= 50
