from __future__ import annotations

import re
from typing import Protocol

from artoo.guardrails import NO_CONTEXT_RESPONSE, OFF_TOPIC_RESPONSE, is_sw5e_rules_question, normalize_question
from artoo.llm.base import RuleAnswerer
from artoo.models import AssistantReply, ScoredChunk

CITATION_PATTERN = re.compile(r"\[([^\[\]]+)\]")


class RuleRetriever(Protocol):
    def search(self, query: str, limit: int) -> list[ScoredChunk]:
        ...


class ArtooService:
    def __init__(
        self,
        retriever: RuleRetriever,
        answerer: RuleAnswerer,
        retrieval_top_k: int,
        max_response_characters: int,
    ):
        self._retriever = retriever
        self._answerer = answerer
        self._retrieval_top_k = max(retrieval_top_k, 1)
        self._max_response_characters = max(max_response_characters, 120)

    def answer_question(self, raw_question: str) -> AssistantReply:
        question = normalize_question(raw_question)
        if not question:
            return AssistantReply(text="Please ask a Star Wars 5e rules question.", citations=tuple())

        if not is_sw5e_rules_question(question):
            return AssistantReply(text=OFF_TOPIC_RESPONSE, citations=tuple())

        retrieved_chunks = self._retriever.search(question, self._retrieval_top_k)
        if not retrieved_chunks:
            return AssistantReply(text=NO_CONTEXT_RESPONSE, citations=tuple())

        context_chunks = tuple(scored.chunk for scored in retrieved_chunks)
        raw_answer = self._answerer.answer(question, context_chunks).strip()

        if not raw_answer:
            raw_answer = NO_CONTEXT_RESPONSE

        citations = _extract_citations(raw_answer)
        if not citations:
            citations = tuple(dict.fromkeys(chunk.citation for chunk in context_chunks if chunk.citation))
            if citations:
                citation_suffix = " ".join(f"[{citation}]" for citation in citations)
                raw_answer = f"{raw_answer}\n\nSources: {citation_suffix}"

        final_answer = _trim_response(raw_answer, self._max_response_characters)
        return AssistantReply(text=final_answer, citations=citations)


def _extract_citations(text: str) -> tuple[str, ...]:
    extracted = [match.strip() for match in CITATION_PATTERN.findall(text) if match.strip()]
    return tuple(dict.fromkeys(extracted))


def _trim_response(text: str, max_characters: int) -> str:
    if len(text) <= max_characters:
        return text

    return f"{text[: max_characters - 3].rstrip()}..."
