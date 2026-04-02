from __future__ import annotations

import json
from typing import Protocol
from urllib import error, request

DEFAULT_ELEVENLABS_MODEL_ID = "eleven_flash_v2_5"
DEFAULT_ELEVENLABS_API_URL = "https://api.elevenlabs.io/v1/text-to-speech"


class TextToSpeech(Protocol):
    def synthesize(self, text: str) -> bytes:
        ...


class ElevenLabsTextToSpeech:
    def __init__(
        self,
        api_key: str,
        voice_id: str,
        model_id: str = DEFAULT_ELEVENLABS_MODEL_ID,
        api_url: str = DEFAULT_ELEVENLABS_API_URL,
        timeout_seconds: int = 20,
    ):
        self._api_key = api_key
        self._voice_id = voice_id
        self._model_id = model_id
        self._api_url = api_url
        self._timeout_seconds = timeout_seconds

    def synthesize(self, text: str) -> bytes:
        if not text:
            return b""

        payload = {
            "text": text,
            "model_id": self._model_id,
            "voice_settings": {
                "stability": 0.4,
                "similarity_boost": 0.7,
            },
        }

        http_request = request.Request(
            url=f"{self._api_url}/{self._voice_id}",
            data=json.dumps(payload).encode("utf-8"),
            method="POST",
            headers={
                "xi-api-key": self._api_key,
                "Content-Type": "application/json",
                "Accept": "audio/mpeg",
            },
        )

        try:
            with request.urlopen(http_request, timeout=self._timeout_seconds) as response:
                return response.read()
        except error.HTTPError as exc:
            details = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"ElevenLabs API request failed: {exc.code} {details}") from exc
