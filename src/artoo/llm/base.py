from __future__ import annotations

from typing import Protocol, Sequence

from artoo.models import RuleChunk


class RuleAnswerer(Protocol):
    def answer(self, question: str, context_chunks: Sequence[RuleChunk]) -> str:
        ...
