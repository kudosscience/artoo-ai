from __future__ import annotations

import importlib
from pathlib import Path
import struct
from typing import Protocol

WAKE_PHRASE = "hey artoo"


class WakeWordDetector(Protocol):
    def wait_for_wake_word(self) -> None:
        ...


class ConsoleWakeWordDetector:
    def wait_for_wake_word(self) -> None:
        while True:
            typed_text = input("Type wake phrase to simulate detection: ").strip().casefold()
            if typed_text == WAKE_PHRASE:
                return


class PorcupineWakeWordDetector:
    def __init__(
        self,
        access_key: str,
        keyword_path: Path,
        input_device_index: int | None = None,
    ):
        self._access_key = access_key
        self._keyword_path = keyword_path
        self._input_device_index = input_device_index

        self._porcupine = None
        self._stream = None
        self._audio = None

    def wait_for_wake_word(self) -> None:
        self._ensure_initialized()

        if self._porcupine is None or self._stream is None:
            raise RuntimeError("Wake-word detector is not initialized.")

        frame_length = self._porcupine.frame_length
        unpack_format = "h" * frame_length

        while True:
            frame_bytes = self._stream.read(frame_length, exception_on_overflow=False)
            pcm_frame = struct.unpack_from(unpack_format, frame_bytes)
            keyword_index = self._porcupine.process(pcm_frame)

            if keyword_index >= 0:
                return

    def close(self) -> None:
        if self._stream is not None:
            self._stream.stop_stream()
            self._stream.close()
            self._stream = None

        if self._porcupine is not None:
            self._porcupine.delete()
            self._porcupine = None

        if self._audio is not None:
            self._audio.terminate()
            self._audio = None

    def _ensure_initialized(self) -> None:
        if self._porcupine is not None:
            return

        if not self._keyword_path.exists():
            raise RuntimeError(
                f"Porcupine keyword file not found: {self._keyword_path}. "
                "Set ARTOO_PORCUPINE_KEYWORD_PATH to a valid .ppn file for 'Hey Artoo'."
            )

        pvporcupine = importlib.import_module("pvporcupine")
        pyaudio_module = importlib.import_module("pyaudio")

        self._porcupine = pvporcupine.create(
            access_key=self._access_key,
            keyword_paths=[str(self._keyword_path)],
        )

        self._audio = pyaudio_module.PyAudio()
        self._stream = self._audio.open(
            rate=self._porcupine.sample_rate,
            channels=1,
            format=pyaudio_module.paInt16,
            input=True,
            frames_per_buffer=self._porcupine.frame_length,
            input_device_index=self._input_device_index,
        )
