"""Cross-encoder reranking of fused retrieval candidates."""

from collections.abc import Sequence
from typing import Protocol

from app.schemas.search import SearchResult


class Reranker(Protocol):
    def rerank(self, query: str, results: Sequence[SearchResult], limit: int) -> list[SearchResult]: ...


class RerankerError(RuntimeError):
    """The reranking model could not be loaded or run."""


def _passage(result: SearchResult) -> str:
    heading = " > ".join(result.heading_path)
    return f"{heading}\n{result.content}" if heading else result.content


class CrossEncoderReranker:
    """Score (query, passage) pairs with a local ONNX cross-encoder.

    Bi-encoder and full-text retrieval are cheap but coarse; a cross-encoder
    reads the query and passage together, so it is run only on the short list
    produced by reciprocal-rank fusion.
    """

    _models: dict[str, object] = {}

    def __init__(self, model_name: str) -> None:
        self._model_name = model_name

    def _model(self):  # type: ignore[no-untyped-def]
        model = self._models.get(self._model_name)
        if model is None:
            try:
                from fastembed.rerank.cross_encoder import TextCrossEncoder

                model = TextCrossEncoder(model_name=self._model_name)
            except Exception as error:
                raise RerankerError(
                    f"Could not load reranker model '{self._model_name}'."
                ) from error
            self._models[self._model_name] = model
        return model

    def rerank(self, query: str, results: Sequence[SearchResult], limit: int) -> list[SearchResult]:
        if not results or limit < 1:
            return []
        scores = [float(score) for score in self._model().rerank(query, [_passage(r) for r in results])]
        if len(scores) != len(results):
            raise RerankerError("Reranker returned an unexpected number of scores.")
        ranked = sorted(zip(results, scores), key=lambda pair: (-pair[1], pair[0].id))
        return [result.model_copy(update={"score": score}) for result, score in ranked[:limit]]
