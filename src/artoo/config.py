from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os

DEFAULT_RULE_INDEX_PATH = Path("data/sw5e_index.json")
DEFAULT_RETRIEVAL_TOP_K = 6
DEFAULT_LLM_MODEL = "openai/gpt-4o-mini"
DEFAULT_MAX_RESPONSE_CHARACTERS = 1800
DEFAULT_VOICE_SILENCE_THRESHOLD = 450
DEFAULT_VOICE_SILENCE_SECONDS = 1.0
DEFAULT_VOICE_MIN_RECORD_SECONDS = 0.7
DEFAULT_VOICE_MAX_RECORD_SECONDS = 14.0


def _read_int_env(name: str, default_value: int, minimum_value: int = 1) -> int:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default_value

    try:
        parsed_value = int(raw_value)
    except ValueError:
        return default_value

    return max(parsed_value, minimum_value)


def _read_optional_int_env(name: str) -> int | None:
    raw_value = os.getenv(name)
    if raw_value is None or raw_value.strip() == "":
        return None

    try:
        return int(raw_value)
    except ValueError:
        return None


def _read_float_env(name: str, default_value: float, minimum_value: float = 0.0) -> float:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default_value

    try:
        parsed_value = float(raw_value)
    except ValueError:
        return default_value

    return max(parsed_value, minimum_value)


@dataclass(frozen=True)
class RuntimeConfig:
    llm_model: str
    llm_api_key: str | None
    llm_api_base: str | None
    deepgram_api_key: str | None
    elevenlabs_api_key: str | None
    elevenlabs_voice_id: str | None
    porcupine_access_key: str | None
    porcupine_keyword_path: Path | None
    audio_input_device_index: int | None
    audio_output_device_index: int | None
    voice_silence_threshold: int
    voice_silence_seconds: float
    voice_min_record_seconds: float
    voice_max_record_seconds: float
    rules_index_path: Path
    retrieval_top_k: int
    max_response_characters: int

    @staticmethod
    def from_env() -> "RuntimeConfig":
        porcupine_keyword_path_value = os.getenv("ARTOO_PORCUPINE_KEYWORD_PATH")
        porcupine_keyword_path = (
            Path(porcupine_keyword_path_value)
            if porcupine_keyword_path_value and porcupine_keyword_path_value.strip()
            else None
        )

        return RuntimeConfig(
            llm_model=os.getenv("ARTOO_LLM_MODEL", DEFAULT_LLM_MODEL),
            llm_api_key=os.getenv("ARTOO_LLM_API_KEY"),
            llm_api_base=os.getenv("ARTOO_LLM_API_BASE"),
            deepgram_api_key=os.getenv("ARTOO_DEEPGRAM_API_KEY"),
            elevenlabs_api_key=os.getenv("ARTOO_ELEVENLABS_API_KEY"),
            elevenlabs_voice_id=os.getenv("ARTOO_ELEVENLABS_VOICE_ID"),
            porcupine_access_key=os.getenv("ARTOO_PORCUPINE_ACCESS_KEY"),
            porcupine_keyword_path=porcupine_keyword_path,
            audio_input_device_index=_read_optional_int_env("ARTOO_AUDIO_INPUT_DEVICE_INDEX"),
            audio_output_device_index=_read_optional_int_env("ARTOO_AUDIO_OUTPUT_DEVICE_INDEX"),
            voice_silence_threshold=_read_int_env(
                "ARTOO_VOICE_SILENCE_THRESHOLD", DEFAULT_VOICE_SILENCE_THRESHOLD
            ),
            voice_silence_seconds=_read_float_env(
                "ARTOO_VOICE_SILENCE_SECONDS", DEFAULT_VOICE_SILENCE_SECONDS
            ),
            voice_min_record_seconds=_read_float_env(
                "ARTOO_VOICE_MIN_RECORD_SECONDS", DEFAULT_VOICE_MIN_RECORD_SECONDS
            ),
            voice_max_record_seconds=_read_float_env(
                "ARTOO_VOICE_MAX_RECORD_SECONDS", DEFAULT_VOICE_MAX_RECORD_SECONDS
            ),
            rules_index_path=Path(os.getenv("ARTOO_RULE_INDEX_PATH", str(DEFAULT_RULE_INDEX_PATH))),
            retrieval_top_k=_read_int_env("ARTOO_RETRIEVAL_TOP_K", DEFAULT_RETRIEVAL_TOP_K),
            max_response_characters=_read_int_env(
                "ARTOO_MAX_RESPONSE_CHARACTERS", DEFAULT_MAX_RESPONSE_CHARACTERS
            ),
        )
