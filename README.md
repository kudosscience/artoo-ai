# Artoo AI

Artoo is a desktop SW5e rules assistant designed for live gameplay. It is voice-oriented, SW5e-only, and built to be model agnostic.

## Current Status

Task 1-3 is in review. This repository currently includes:

- Core Artoo service with SW5e-topic guardrails.
- Local low-latency retrieval from a prebuilt index.
- Model-agnostic answer layer with a LiteLLM adapter.
- Text-mode CLI entrypoint for rapid iteration.
- Live voice runtime loop for wake word, microphone recording, STT, and TTS playback.

## Quick Start

1. Create a Python environment and install package dependencies.
2. Copy .env.example to .env and set optional API keys.
3. Build or provide a local rules index file at data/sw5e_index.json.
4. Run Artoo in text mode.

Example commands (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
copy .env.example .env
python -m artoo.main --mode text
```

## Voice Mode

Install optional voice dependencies:

```powershell
pip install -e .[voice]
```

Required environment variables for live voice mode:

- `ARTOO_DEEPGRAM_API_KEY`
- `ARTOO_ELEVENLABS_API_KEY`
- `ARTOO_ELEVENLABS_VOICE_ID`
- `ARTOO_PORCUPINE_ACCESS_KEY`
- `ARTOO_PORCUPINE_KEYWORD_PATH` (custom `.ppn` keyword file for "Hey Artoo")

Run voice mode with Porcupine wake-word detection:

```powershell
python -m artoo.main --mode voice --wake-mode porcupine
```

Run a local console wake-word fallback (for environments without Porcupine):

```powershell
python -m artoo.main --mode voice --wake-mode console --voice-turns 1
```

## Build a Local Index

To fetch SW5e rules pages and build an index with real source URL citations:

```powershell
python -m artoo.ingest.fetch_sw5e_rules --output-dir .\data\sources\sw5e
python -m artoo.ingest.build_local_index --input-dir .\data\sources\sw5e --output-path .\data\sw5e_index.json
```

## Design Constraints

- Artoo only answers Star Wars 5e rules questions.
- Rules claims should include citations.
- Spoken output must use exactly the same text as displayed output.
- LLM provider should be swappable without core business logic changes.
