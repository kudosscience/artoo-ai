# Task 1-3 PyAudio Guide

Date: 2026-04-02

## Purpose

This guide caches the PyAudio API details needed for live microphone recording and speaker playback in Task 1-3.

## Sources

- [PyAudio API Documentation](https://people.csail.mit.edu/hubert/pyaudio/docs/)
- [PyAudio on PyPI](https://pypi.org/project/PyAudio/)

## Installation

```powershell
pip install pyaudio
```

## Key API Notes

- Initialize audio backend with `pyaudio.PyAudio()`.
- Open input/output streams with `PyAudio.open(...)`.
- Blocking mode I/O:
  - Read microphone bytes with `stream.read(frame_count, exception_on_overflow=False)`.
  - Write speaker bytes with `stream.write(audio_bytes)`.
- Stream format helpers:
  - Use `pyaudio.paInt16` for 16-bit PCM.
  - Use `get_format_from_width(2)` for 16-bit output stream format.
- Proper cleanup:
  - `stream.stop_stream()` then `stream.close()`.
  - `pyaudio.PyAudio.terminate()`.

## Platform Notes

- Windows wheel support is available for current releases (PyAudio 0.2.14).
- Input/output device indices can be passed to `open(...)` if multiple audio devices exist.

## Task 1-3 Integration Decision

- Use blocking mode for deterministic frame processing.
- Record mono 16-bit PCM at 16 kHz for STT payload generation.
- Play ElevenLabs PCM output via output stream to keep text/speech parity in one runtime loop.
