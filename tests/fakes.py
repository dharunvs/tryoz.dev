"""Deterministic providers shared by integration tests."""

from collections.abc import Sequence
import hashlib
import re


class DeterministicEmbedder:
    """A stable, network-free embedding provider with a fixed vector width."""

    def __init__(self, dimensions: int = 3) -> None:
        self.dimensions = dimensions

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for token in re.findall(r"[a-z0-9-]+", text.lower()):
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            vector[digest[0] % self.dimensions] += 1.0 if digest[1] & 1 else -1.0
        # pgvector accepts an all-zero vector, but cosine distance does not;
        # this fixed component keeps even punctuation-only inputs searchable.
        vector[0] += 0.01
        return vector
