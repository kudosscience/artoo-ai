"""Voice pipeline adapters for Artoo."""

from artoo.voice.audio_io import PyAudioMicrophoneRecorder, PyAudioPcmPlayer
from artoo.voice.pipeline import VoicePipeline
from artoo.voice.stt import DeepgramSpeechToText
from artoo.voice.tts import ElevenLabsTextToSpeech
from artoo.voice.wake_word import ConsoleWakeWordDetector, PorcupineWakeWordDetector

__all__ = [
	"ConsoleWakeWordDetector",
	"DeepgramSpeechToText",
	"ElevenLabsTextToSpeech",
	"PorcupineWakeWordDetector",
	"PyAudioMicrophoneRecorder",
	"PyAudioPcmPlayer",
	"VoicePipeline",
]
