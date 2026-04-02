from __future__ import annotations

import importlib
import io
import math
import struct
from typing import Any
import wave

DEFAULT_SAMPLE_RATE = 16_000
DEFAULT_CHANNEL_COUNT = 1
DEFAULT_SAMPLE_WIDTH = 2
DEFAULT_FRAMES_PER_BUFFER = 512


class PyAudioMicrophoneRecorder:
    def __init__(
        self,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        frames_per_buffer: int = DEFAULT_FRAMES_PER_BUFFER,
        silence_threshold: int = 450,
        silence_seconds: float = 1.0,
        min_record_seconds: float = 0.7,
        max_record_seconds: float = 14.0,
        input_device_index: int | None = None,
    ):
        self._sample_rate = max(sample_rate, 1)
        self._frames_per_buffer = max(frames_per_buffer, 128)
        self._silence_threshold = max(silence_threshold, 1)
        self._silence_seconds = max(silence_seconds, 0.2)
        self._min_record_seconds = max(min_record_seconds, 0.2)
        self._max_record_seconds = max(max_record_seconds, self._min_record_seconds)
        self._input_device_index = input_device_index

        pyaudio_module = importlib.import_module("pyaudio")
        self._pyaudio_module = pyaudio_module
        self._audio: Any = pyaudio_module.PyAudio()

    def record_until_silence(self) -> tuple[bytes, str]:
        if self._audio is None:
            raise RuntimeError("Recorder is closed.")

        stream = self._audio.open(
            format=self._pyaudio_module.paInt16,
            channels=DEFAULT_CHANNEL_COUNT,
            rate=self._sample_rate,
            input=True,
            frames_per_buffer=self._frames_per_buffer,
            input_device_index=self._input_device_index,
        )

        min_chunks = self._duration_to_chunk_count(self._min_record_seconds)
        max_chunks = self._duration_to_chunk_count(self._max_record_seconds)
        required_silence_chunks = self._duration_to_chunk_count(self._silence_seconds)

        frames: list[bytes] = []
        silence_chunks = 0

        try:
            for chunk_index in range(max_chunks):
                chunk_bytes = stream.read(self._frames_per_buffer, exception_on_overflow=False)
                frames.append(chunk_bytes)

                rms_value = _rms_int16(chunk_bytes)
                if rms_value < self._silence_threshold:
                    silence_chunks += 1
                else:
                    silence_chunks = 0

                if chunk_index >= min_chunks and silence_chunks >= required_silence_chunks:
                    break
        finally:
            stream.stop_stream()
            stream.close()

        wav_bytes = self._frames_to_wav_bytes(frames)
        return wav_bytes, "audio/wav"

    def close(self) -> None:
        if self._audio is not None:
            self._audio.terminate()
            self._audio = None

    def _duration_to_chunk_count(self, seconds: float) -> int:
        frames_per_second = self._sample_rate / self._frames_per_buffer
        return max(int(math.ceil(seconds * frames_per_second)), 1)

    def _frames_to_wav_bytes(self, frames: list[bytes]) -> bytes:
        with io.BytesIO() as output_buffer:
            with wave.open(output_buffer, "wb") as wav_writer:
                wav_writer.setnchannels(DEFAULT_CHANNEL_COUNT)
                wav_writer.setsampwidth(DEFAULT_SAMPLE_WIDTH)
                wav_writer.setframerate(self._sample_rate)
                wav_writer.writeframes(b"".join(frames))

            return output_buffer.getvalue()


def _rms_int16(pcm_bytes: bytes) -> int:
    sample_count = len(pcm_bytes) // DEFAULT_SAMPLE_WIDTH
    if sample_count == 0:
        return 0

    unpacked_samples = struct.unpack(f"<{sample_count}h", pcm_bytes[: sample_count * DEFAULT_SAMPLE_WIDTH])
    square_sum = sum(sample * sample for sample in unpacked_samples)
    mean_square = square_sum / sample_count
    return int(math.sqrt(mean_square))


class PyAudioPcmPlayer:
    def __init__(
        self,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        channels: int = DEFAULT_CHANNEL_COUNT,
        sample_width: int = DEFAULT_SAMPLE_WIDTH,
        frames_per_buffer: int = DEFAULT_FRAMES_PER_BUFFER,
        output_device_index: int | None = None,
    ):
        self._sample_rate = sample_rate
        self._channels = channels
        self._sample_width = sample_width
        self._frames_per_buffer = frames_per_buffer
        self._output_device_index = output_device_index

        pyaudio_module = importlib.import_module("pyaudio")
        self._pyaudio_module = pyaudio_module
        self._audio: Any = pyaudio_module.PyAudio()

    def play(self, pcm_bytes: bytes) -> None:
        if not pcm_bytes:
            return

        if self._audio is None:
            raise RuntimeError("Audio player is closed.")

        stream = self._audio.open(
            format=self._audio.get_format_from_width(self._sample_width),
            channels=self._channels,
            rate=self._sample_rate,
            output=True,
            frames_per_buffer=self._frames_per_buffer,
            output_device_index=self._output_device_index,
        )

        try:
            stream.write(pcm_bytes)
        finally:
            stream.stop_stream()
            stream.close()

    def close(self) -> None:
        if self._audio is not None:
            self._audio.terminate()
            self._audio = None
