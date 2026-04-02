from __future__ import annotations

import hashlib
import math
import re
from typing import Iterable

DEFAULT_VECTOR_DIMENSIONS = 256
TOKEN_PATTERN = re.compile(r"[a-z0-9']+")


def tokenize_for_embedding(text: str) -> list[str]:
    return TOKEN_PATTERN.findall(text.casefold())


def hash_embedding(text: str, dimensions: int = DEFAULT_VECTOR_DIMENSIONS) -> tuple[float, ...]:
    if dimensions < 1:
        raise ValueError("dimensions must be >= 1")

    tokens = tokenize_for_embedding(text)
    vector = [0.0 for _ in range(dimensions)]

    if not tokens:
        return tuple(vector)

    for token in tokens:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        bucket_index = int.from_bytes(digest[:4], byteorder="big") % dimensions
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vector[bucket_index] += sign

    magnitude = math.sqrt(sum(component * component for component in vector))
    if magnitude == 0.0:
        return tuple(vector)

    return tuple(component / magnitude for component in vector)


def cosine_similarity(left: Iterable[float], right: Iterable[float]) -> float:
    left_values = tuple(left)
    right_values = tuple(right)

    if len(left_values) != len(right_values) or not left_values:
        return 0.0

    dot_product = sum(a * b for a, b in zip(left_values, right_values))
    return max(min(dot_product, 1.0), -1.0)
