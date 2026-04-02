# Task 1-3 pvporcupine Guide

Date: 2026-04-02

## Purpose

This guide caches the Porcupine API details needed for live wake-word detection in Task 1-3.

## Sources

- [Porcupine Python Quick Start](https://picovoice.ai/docs/quick-start/porcupine-python/)
- [Porcupine GitHub README](https://github.com/Picovoice/porcupine)
- [pvporcupine on PyPI](https://pypi.org/project/pvporcupine/)

## Installation

```powershell
pip install pvporcupine
```

## Key API Notes

- Create engine with `pvporcupine.create(...)`.
- Requires Picovoice `AccessKey`.
- Use built-in keywords via `keywords=[...]` or custom wake word via `keyword_paths=["...ppn"]`.
- Feed 16-bit mono PCM frames to `process(frame)`.
- Required frame size is `handle.frame_length`.
- Required sample rate is `handle.sample_rate`.
- Detection event when `process(...)` returns `>= 0`.
- Release resources with `handle.delete()`.

## Task 1-3 Integration Decision

- Use a custom `.ppn` keyword file for the phrase "Hey Artoo".
- Read `ARTOO_PORCUPINE_ACCESS_KEY` and `ARTOO_PORCUPINE_KEYWORD_PATH` from environment.
- Keep wake-word engine local and CPU-only.
