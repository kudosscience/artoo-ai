from __future__ import annotations

import importlib
from typing import Any, Sequence

from artoo.guardrails import NO_CONTEXT_RESPONSE, OFF_TOPIC_RESPONSE
from artoo.models import RuleChunk

SYSTEM_PROMPT = """You are Artoo, a Star Wars 5e rules assistant.
You must follow these rules exactly:
1. Answer only using the context snippets provided in this prompt.
2. If the question is outside SW5e rules, respond with this exact sentence: I can only answer questions about Star Wars 5e rules.
3. If context is insufficient, respond with this exact sentence: I could not find enough SW5e rules context to answer that. Please check the official SW5e rules.
4. For each rules claim, include citation markers in square brackets using the provided citations.
5. Do not invent sources.
"""


class LiteLLMRuleAnswerer:
    def __init__(
        self,
        model: str,
        api_key: str | None = None,
        api_base: str | None = None,
        temperature: float = 0.0,
        timeout_seconds: int = 15,
    ):
        self._model = model
        self._api_key = api_key
        self._api_base = api_base
        self._temperature = temperature
        self._timeout_seconds = timeout_seconds

    def answer(self, question: str, context_chunks: Sequence[RuleChunk]) -> str:
        if not context_chunks:
            return NO_CONTEXT_RESPONSE

        try:
            litellm_module = importlib.import_module("litellm")
            completion = getattr(litellm_module, "completion")
        except ModuleNotFoundError as exc:
            raise RuntimeError(
                "LiteLLM is not installed. Run: pip install -e ."
            ) from exc

        context_lines = []
        for index, chunk in enumerate(context_chunks, start=1):
            context_lines.append(
                f"[{index}] citation={chunk.citation}\nsource={chunk.source_url}\ntext={chunk.text}"
            )

        context_block = "\n\n".join(context_lines)
        user_prompt = (
            f"User question:\n{question}\n\n"
            f"Context snippets:\n{context_block}\n\n"
            "If the question cannot be answered from this context, return the exact insufficient-context sentence."
        )

        completion_kwargs: dict[str, Any] = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self._temperature,
            "timeout": self._timeout_seconds,
        }

        if self._api_key:
            completion_kwargs["api_key"] = self._api_key

        if self._api_base:
            completion_kwargs["api_base"] = self._api_base

        response = completion(**completion_kwargs)
        content = _extract_response_content(response)

        if not content:
            return NO_CONTEXT_RESPONSE

        if OFF_TOPIC_RESPONSE.casefold() in content.casefold():
            return OFF_TOPIC_RESPONSE

        return content.strip()


def _extract_response_content(response: Any) -> str:
    choices = getattr(response, "choices", None)
    if choices is None and isinstance(response, dict):
        choices = response.get("choices")

    if not choices:
        return ""

    first_choice = choices[0]
    message = getattr(first_choice, "message", None)
    if message is None and isinstance(first_choice, dict):
        message = first_choice.get("message")

    if message is None:
        return ""

    content = getattr(message, "content", None)
    if content is None and isinstance(message, dict):
        content = message.get("content")

    if isinstance(content, str):
        return content

    return ""
