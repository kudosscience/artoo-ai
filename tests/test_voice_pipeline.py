from __future__ import annotations

import sys
from pathlib import Path
import unittest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from artoo.models import AssistantReply
from artoo.voice.pipeline import VoicePipeline


class _StubWakeWordDetector:
    def __init__(self) -> None:
        self.wait_calls = 0

    def wait_for_wake_word(self) -> None:
        self.wait_calls += 1


class _StubRecorder:
    def record_until_silence(self) -> tuple[bytes, str]:
        return b"wav-data", "audio/wav"


class _StubSpeechToText:
    def transcribe(self, audio_bytes: bytes, mime_type: str = "audio/wav") -> str:
        if audio_bytes == b"wav-data" and mime_type == "audio/wav":
            return "How does advantage work in SW5e?"

        return ""


class _StubAssistantService:
    def answer_question(self, question: str) -> AssistantReply:
        return AssistantReply(
            text="Advantage means roll two d20s and use the higher result.",
            citations=("https://sw5e.com/rules/phb#chunk-14",),
        )


class _StubTextToSpeech:
    def __init__(self) -> None:
        self.last_text: str | None = None

    def synthesize(self, text: str) -> bytes:
        self.last_text = text
        return f"pcm::{text}".encode("utf-8")


class VoicePipelineTests(unittest.TestCase):
    def test_voice_pipeline_preserves_text_to_speech_parity(self) -> None:
        wake_detector = _StubWakeWordDetector()
        text_to_speech = _StubTextToSpeech()

        pipeline = VoicePipeline(
            wake_word_detector=wake_detector,
            recorder=_StubRecorder(),
            speech_to_text=_StubSpeechToText(),
            assistant_service=_StubAssistantService(),
            text_to_speech=text_to_speech,
        )

        result = pipeline.run_once()

        self.assertEqual(wake_detector.wait_calls, 1)
        self.assertEqual(result.transcript, "How does advantage work in SW5e?")
        self.assertEqual(result.reply_text, "Advantage means roll two d20s and use the higher result.")
        self.assertEqual(text_to_speech.last_text, result.reply_text)
        self.assertEqual(result.reply_audio, b"pcm::Advantage means roll two d20s and use the higher result.")


if __name__ == "__main__":
    unittest.main()
