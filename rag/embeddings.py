from __future__ import annotations

import hashlib
import math
import re
from typing import Iterable, List


class HashEmbeddingFunction:
    """Small deterministic embedding fallback for local demos without API keys."""

    def __init__(self, dimensions: int = 384) -> None:
        self.dimensions = dimensions

    @staticmethod
    def name() -> str:
        return "hash-embedding"

    def __call__(self, input: Iterable[str]) -> List[List[float]]:  # Chroma protocol
        return [self.embed(text) for text in input]

    def embed(self, text: str) -> List[float]:
        vector = [0.0] * self.dimensions
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]


def get_embedding_function():
    return HashEmbeddingFunction()
