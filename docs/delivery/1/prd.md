# PBI-1: Build Artoo SW5e Voice Assistant

[View in Backlog](../backlog.md#user-content-pbi-1)

## Overview
Artoo is a desktop voice assistant for live Star Wars 5e (SW5e) sessions. It activates on "Hey Artoo", answers rules questions in near real time, and returns identical text and spoken output.

## Problem Statement
Players and GMs lose game flow when they pause to manually search rules. A dedicated assistant should provide fast, cited answers while remaining restricted to SW5e rules only.

## User Stories
- As a player, I want to ask Artoo a rules question by voice so I can keep playing without opening rulebooks.
- As a GM, I want cited responses so I can verify rulings quickly.
- As a maintainer, I want to swap LLM providers without rewriting core business logic.

## Technical Approach
- Python desktop application with a modular architecture.
- Local wake-word detection on CPU for "Hey Artoo".
- Local prebuilt SW5e retrieval index for low-latency context lookup.
- Model-agnostic LLM routing via LiteLLM.
- Cloud STT/TTS providers (user-supplied API keys) to avoid local GPU requirements.
- Guardrail layer that rejects non-SW5e topics.

## UX/UI Considerations
- Always-listening indicator and clear "listening / thinking / speaking" states.
- Conversation panel that shows user query, assistant text answer, and citations.
- Settings panel for API keys and provider/model selection.
- One-click test button for microphone, STT, and TTS health checks.

## Acceptance Criteria
1. Wake phrase "Hey Artoo" is detected and triggers question capture.
2. Assistant only answers SW5e rules questions and refuses other topics.
3. Every rules claim includes source citation metadata.
4. Spoken output text is identical to displayed response text.
5. LLM provider/model can be changed via configuration without core code changes.

## Dependencies
- LiteLLM for model abstraction.
- Wake-word engine (Porcupine planned).
- STT provider (Deepgram planned).
- TTS provider (ElevenLabs planned).
- SW5e rules corpus and index generation pipeline.

## Open Questions
- Preferred default LLM provider/model at first release.
- Citation granularity (section-level vs paragraph-level).
- Desired maximum response latency target for production.

## Related Tasks
- [Tasks for PBI 1](./tasks.md)
- [Task 1-1: Scaffold Core Artoo Runtime](./1-1.md)
