from __future__ import annotations

from typing import Sequence

from artoo.guardrails import NO_CONTEXT_RESPONSE
from artoo.models import RuleChunk

MAX_PREVIEW_CHARACTERS = 280


class TemplateRuleAnswerer:
    def answer(self, question: str, context_chunks: Sequence[RuleChunk]) -> str:
        if not context_chunks:
            return NO_CONTEXT_RESPONSE

        best_chunk = context_chunks[0]
        condensed_text = " ".join(best_chunk.text.split())

        if len(condensed_text) > MAX_PREVIEW_CHARACTERS:
            condensed_text = f"{condensed_text[:MAX_PREVIEW_CHARACTERS].rstrip()}..."

        return (
            f"I found a relevant SW5e rule excerpt: {condensed_text}\n\n"
            f"Source: [{best_chunk.citation}]"
        )
