from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

from artoo.models import RuleChunk, ScoredChunk
from artoo.retrieval.hash_embedding import (
    DEFAULT_VECTOR_DIMENSIONS,
    cosine_similarity,
    hash_embedding,
    tokenize_for_embedding,
)

LEXICAL_WEIGHT = 0.4
VECTOR_WEIGHT = 0.6


@dataclass(frozen=True)
class _LoadedIndex:
    vector_dimensions: int
    chunks: tuple[RuleChunk, ...]


class LocalRuleIndexRetriever:
    def __init__(self, index_path: Path):
        loaded_index = self._load_index(index_path)
        self._vector_dimensions = loaded_index.vector_dimensions
        self._chunks = loaded_index.chunks
        self._token_cache = {
            chunk.chunk_id: set(tokenize_for_embedding(f"{chunk.text} {chunk.citation}"))
            for chunk in self._chunks
        }

    def search(self, query: str, limit: int) -> list[ScoredChunk]:
        if limit < 1:
            return []

        query_tokens = set(tokenize_for_embedding(query))
        if not query_tokens:
            return []

        query_embedding = hash_embedding(query, dimensions=self._vector_dimensions)
        scored_chunks: list[ScoredChunk] = []

        for chunk in self._chunks:
            lexical_score = self._score_lexical(query_tokens, self._token_cache.get(chunk.chunk_id, set()))
            vector_score = self._score_vector(query_embedding, chunk.embedding)
            combined_score = (LEXICAL_WEIGHT * lexical_score) + (VECTOR_WEIGHT * vector_score)

            if combined_score > 0.0:
                scored_chunks.append(ScoredChunk(chunk=chunk, score=combined_score))

        scored_chunks.sort(key=lambda item: item.score, reverse=True)
        return scored_chunks[:limit]

    @staticmethod
    def _score_lexical(query_tokens: set[str], chunk_tokens: set[str]) -> float:
        if not query_tokens or not chunk_tokens:
            return 0.0

        intersection_count = len(query_tokens & chunk_tokens)
        union_count = len(query_tokens | chunk_tokens)
        if union_count == 0:
            return 0.0

        return intersection_count / union_count

    @staticmethod
    def _score_vector(query_embedding: tuple[float, ...], chunk_embedding: tuple[float, ...]) -> float:
        if not query_embedding or not chunk_embedding:
            return 0.0

        similarity = cosine_similarity(query_embedding, chunk_embedding)
        return max(similarity, 0.0)

    @staticmethod
    def _load_index(index_path: Path) -> _LoadedIndex:
        if not index_path.exists():
            return _LoadedIndex(vector_dimensions=DEFAULT_VECTOR_DIMENSIONS, chunks=tuple())

        payload = json.loads(index_path.read_text(encoding="utf-8"))
        metadata = payload.get("metadata", {})

        vector_dimensions = LocalRuleIndexRetriever._safe_int(
            metadata.get("vector_dimensions"), DEFAULT_VECTOR_DIMENSIONS
        )

        raw_chunks = payload.get("chunks", [])
        parsed_chunks = tuple(LocalRuleIndexRetriever._parse_chunk(item, vector_dimensions) for item in raw_chunks)
        return _LoadedIndex(vector_dimensions=vector_dimensions, chunks=parsed_chunks)

    @staticmethod
    def _parse_chunk(raw_item: dict[str, Any], vector_dimensions: int) -> RuleChunk:
        raw_embedding = raw_item.get("embedding") or []
        sanitized_embedding = tuple(
            float(value) for value in raw_embedding[:vector_dimensions] if isinstance(value, (int, float))
        )

        if len(sanitized_embedding) < vector_dimensions:
            padding_size = vector_dimensions - len(sanitized_embedding)
            sanitized_embedding = sanitized_embedding + tuple(0.0 for _ in range(padding_size))

        return RuleChunk(
            chunk_id=str(raw_item.get("chunk_id", "")),
            text=str(raw_item.get("text", "")),
            citation=str(raw_item.get("citation", "")),
            source_url=str(raw_item.get("source_url", "")),
            embedding=sanitized_embedding,
        )

    @staticmethod
    def _safe_int(value: Any, default_value: int) -> int:
        try:
            parsed_value = int(value)
        except (TypeError, ValueError):
            return default_value

        return max(parsed_value, 1)
