from __future__ import annotations

import sys
from pathlib import Path
from typing import Sequence
import unittest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from artoo.guardrails import OFF_TOPIC_RESPONSE
from artoo.models import RuleChunk, ScoredChunk
from artoo.service import ArtooService


class _StubRetriever:
    def __init__(self, scored_chunks: list[ScoredChunk]):
        self._scored_chunks = scored_chunks

    def search(self, query: str, limit: int) -> list[ScoredChunk]:
        return self._scored_chunks[:limit]


class _StubAnswerer:
    def __init__(self, response_text: str):
        self._response_text = response_text

    def answer(self, question: str, context_chunks: Sequence[RuleChunk]) -> str:
        return self._response_text


def _chunk(citation: str, text: str) -> RuleChunk:
    return RuleChunk(
        chunk_id=f"chunk-{citation}",
        text=text,
        citation=citation,
        source_url="https://sw5e.com/rules",
        embedding=(0.1, 0.0, 0.0),
    )


class ServiceTests(unittest.TestCase):
    def test_off_topic_question_returns_refusal(self) -> None:
        retriever = _StubRetriever([])
        answerer = _StubAnswerer("unused")
        service = ArtooService(retriever, answerer, retrieval_top_k=3, max_response_characters=400)

        reply = service.answer_question("Who won the world cup in 2018?")

        self.assertEqual(reply.text, OFF_TOPIC_RESPONSE)
        self.assertEqual(reply.citations, ())

    def test_missing_citations_are_appended_from_context(self) -> None:
        scored_chunks = [
            ScoredChunk(chunk=_chunk("combat.md#chunk-2", "Use your reaction once per round."), score=0.9)
        ]
        retriever = _StubRetriever(scored_chunks)
        answerer = _StubAnswerer("A creature can use one reaction per round.")
        service = ArtooService(retriever, answerer, retrieval_top_k=3, max_response_characters=400)

        reply = service.answer_question("How many reactions can I use?")

        self.assertIn("Sources:", reply.text)
        self.assertIn("[combat.md#chunk-2]", reply.text)
        self.assertEqual(reply.citations, ("combat.md#chunk-2",))


if __name__ == "__main__":
    unittest.main()
