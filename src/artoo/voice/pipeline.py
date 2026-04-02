from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from artoo.models import AssistantReply
from artoo.voice.stt import SpeechToText
from artoo.voice.tts import TextToSpeech
from artoo.voice.wake_word import WakeWordDetector


class AudioRecorder(Protocol):
    def record_until_silence(self) -> tuple[bytes, str]:
        ...


class AssistantResponder(Protocol):
    def answer_question(self, question: str) -> AssistantReply:
        ...


@dataclass(frozen=True)
class VoiceTurn:
    transcript: str
    reply_text: str
    reply_audio: bytes


class VoicePipeline:
    def __init__(
        self,
        wake_word_detector: WakeWordDetector,
        recorder: AudioRecorder,
        speech_to_text: SpeechToText,
        assistant_service: AssistantResponder,
        text_to_speech: TextToSpeech | None = None,
    ):
        self._wake_word_detector = wake_word_detector
        self._recorder = recorder
        self._speech_to_text = speech_to_text
        self._assistant_service = assistant_service
        self._text_to_speech = text_to_speech

    def run_once(self) -> VoiceTurn:
        self._wake_word_detector.wait_for_wake_word()

        captured_audio, mime_type = self._recorder.record_until_silence()
        transcript = self._speech_to_text.transcribe(captured_audio, mime_type=mime_type)

        reply = self._assistant_service.answer_question(transcript)

        spoken_audio = b""
        if self._text_to_speech is not None:
            spoken_audio = self._text_to_speech.synthesize(reply.text)

        return VoiceTurn(transcript=transcript, reply_text=reply.text, reply_audio=spoken_audio)
