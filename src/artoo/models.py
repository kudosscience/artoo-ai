from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RuleChunk:
    chunk_id: str
    text: str
    citation: str
    source_url: str
    embedding: tuple[float, ...]


@dataclass(frozen=True)
class ScoredChunk:
    chunk: RuleChunk
    score: float


@dataclass(frozen=True)
class AssistantReply:
    text: str
    citations: tuple[str, ...]
