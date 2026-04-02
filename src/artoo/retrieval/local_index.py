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

LEXICAL_WEIGHT = 0.85
VECTOR_WEIGHT = 0.15
PHRASE_MATCH_BOOST = 0.25
TERM_PAIR_BOOST = 0.1

STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "does",
        "for",
        "from",
        "how",
        "in",
        "is",
        "it",
        "mean",
        "means",
        "of",
        "on",
        "or",
        "sw5e",
        "that",
        "the",
        "to",
        "was",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "with",
    }
)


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

        query_text = query.casefold()
        query_tokens = {token for token in tokenize_for_embedding(query_text) if token not in STOPWORDS}
        if not query_tokens:
            return []

        query_embedding = hash_embedding(query, dimensions=self._vector_dimensions)
        scored_chunks: list[ScoredChunk] = []

        for chunk in self._chunks:
            chunk_text = chunk.text.casefold()
            lexical_score = self._score_lexical(
                query_tokens,
                self._token_cache.get(chunk.chunk_id, set()),
                query_text,
                chunk_text,
            )
            if lexical_score <= 0.0:
                continue

            vector_score = self._score_vector(query_embedding, chunk.embedding)
            combined_score = (
                (LEXICAL_WEIGHT * lexical_score)
                + (VECTOR_WEIGHT * vector_score)
                + self._source_prior(chunk.source_url)
            )

            if combined_score > 0.0:
                scored_chunks.append(ScoredChunk(chunk=chunk, score=combined_score))

        scored_chunks.sort(key=lambda item: item.score, reverse=True)
        return scored_chunks[:limit]

    @staticmethod
    def _score_lexical(
        query_tokens: set[str],
        chunk_tokens: set[str],
        query_text: str,
        chunk_text: str,
    ) -> float:
        if not query_tokens or not chunk_tokens:
            return 0.0

        intersection_count = len(query_tokens & chunk_tokens)
        if intersection_count == 0:
            return 0.0

        query_coverage = intersection_count / len(query_tokens)
        chunk_precision = intersection_count / len(chunk_tokens)
        lexical_score = (0.85 * query_coverage) + (0.15 * chunk_precision)

        if query_text and query_text in chunk_text:
            lexical_score += PHRASE_MATCH_BOOST
        elif "advantage" in query_tokens and "disadvantage" in query_tokens:
            if "advantage" in chunk_text and "disadvantage" in chunk_text:
                lexical_score += TERM_PAIR_BOOST

        return min(lexical_score, 1.0)

    @staticmethod
    def _score_vector(query_embedding: tuple[float, ...], chunk_embedding: tuple[float, ...]) -> float:
        if not query_embedding or not chunk_embedding:
            return 0.0

        similarity = cosine_similarity(query_embedding, chunk_embedding)
        return max(similarity, 0.0)

    @staticmethod
    def _source_prior(source_url: str) -> float:
        lowered_source_url = source_url.casefold()

        if "/rules/phb" in lowered_source_url:
            return 0.08
        if "/rules/sotg" in lowered_source_url:
            return 0.06
        if "/rules/wh" in lowered_source_url:
            return 0.03
        if "/rules/variantrules" in lowered_source_url:
            return 0.02
        if "/rules/expandedcontent" in lowered_source_url:
            return -0.03

        return 0.0

    @staticmethod
    def _load_index(index_path: Path) -> _LoadedIndex:
        if not index_path.exists():
            return _LoadedIndex(vector_dimensions=DEFAULT_VECTOR_DIMENSIONS, chunks=())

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
