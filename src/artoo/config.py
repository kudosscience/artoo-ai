from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os

DEFAULT_RULE_INDEX_PATH = Path("data/sw5e_index.json")
DEFAULT_RETRIEVAL_TOP_K = 6
DEFAULT_LLM_MODEL = "openai/gpt-4o-mini"
DEFAULT_MAX_RESPONSE_CHARACTERS = 1800


def _read_int_env(name: str, default_value: int, minimum_value: int = 1) -> int:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default_value

    try:
        parsed_value = int(raw_value)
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
    rules_index_path: Path
    retrieval_top_k: int
    max_response_characters: int

    @staticmethod
    def from_env() -> "RuntimeConfig":
        return RuntimeConfig(
            llm_model=os.getenv("ARTOO_LLM_MODEL", DEFAULT_LLM_MODEL),
            llm_api_key=os.getenv("ARTOO_LLM_API_KEY"),
            llm_api_base=os.getenv("ARTOO_LLM_API_BASE"),
            deepgram_api_key=os.getenv("ARTOO_DEEPGRAM_API_KEY"),
            elevenlabs_api_key=os.getenv("ARTOO_ELEVENLABS_API_KEY"),
            elevenlabs_voice_id=os.getenv("ARTOO_ELEVENLABS_VOICE_ID"),
            rules_index_path=Path(os.getenv("ARTOO_RULE_INDEX_PATH", str(DEFAULT_RULE_INDEX_PATH))),
            retrieval_top_k=_read_int_env("ARTOO_RETRIEVAL_TOP_K", DEFAULT_RETRIEVAL_TOP_K),
            max_response_characters=_read_int_env(
                "ARTOO_MAX_RESPONSE_CHARACTERS", DEFAULT_MAX_RESPONSE_CHARACTERS
            ),
        )
