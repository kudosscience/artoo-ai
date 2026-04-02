from __future__ import annotations

import json
from typing import Protocol
from urllib import error, request

DEFAULT_DEEPGRAM_ENDPOINT = (
    "https://api.deepgram.com/v1/listen?model=nova-2&smart_format=true"
)


class SpeechToText(Protocol):
    def transcribe(self, audio_bytes: bytes, mime_type: str = "audio/wav") -> str:
        ...


class DeepgramSpeechToText:
    def __init__(self, api_key: str, endpoint: str = DEFAULT_DEEPGRAM_ENDPOINT, timeout_seconds: int = 20):
        self._api_key = api_key
        self._endpoint = endpoint
        self._timeout_seconds = timeout_seconds

    def transcribe(self, audio_bytes: bytes, mime_type: str = "audio/wav") -> str:
        if not audio_bytes:
            return ""

        http_request = request.Request(
            url=self._endpoint,
            data=audio_bytes,
            method="POST",
            headers={
                "Authorization": f"Token {self._api_key}",
                "Content-Type": mime_type,
            },
        )

        try:
            with request.urlopen(http_request, timeout=self._timeout_seconds) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except error.HTTPError as exc:
            details = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"Deepgram API request failed: {exc.code} {details}") from exc

        try:
            return (
                payload["results"]["channels"][0]["alternatives"][0]["transcript"]
                .strip()
            )
        except (KeyError, IndexError, TypeError):
            return ""
