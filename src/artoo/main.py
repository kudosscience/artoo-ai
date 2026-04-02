from __future__ import annotations

import argparse
from typing import Any

from artoo.config import RuntimeConfig
from artoo.llm import LiteLLMRuleAnswerer, TemplateRuleAnswerer
from artoo.retrieval import LocalRuleIndexRetriever
from artoo.service import ArtooService
from artoo.voice import (
    ConsoleWakeWordDetector,
    DeepgramSpeechToText,
    ElevenLabsTextToSpeech,
    PorcupineWakeWordDetector,
    PyAudioMicrophoneRecorder,
    PyAudioPcmPlayer,
    VoicePipeline,
)

EXIT_COMMANDS = frozenset({"exit", "quit"})
DEFAULT_VOICE_TURNS = 0


def build_service(config: RuntimeConfig) -> ArtooService:
    retriever = LocalRuleIndexRetriever(config.rules_index_path)

    if config.llm_api_key:
        answerer = LiteLLMRuleAnswerer(
            model=config.llm_model,
            api_key=config.llm_api_key,
            api_base=config.llm_api_base,
        )
    else:
        answerer = TemplateRuleAnswerer()

    return ArtooService(
        retriever=retriever,
        answerer=answerer,
        retrieval_top_k=config.retrieval_top_k,
        max_response_characters=config.max_response_characters,
    )


def run_text_mode(service: ArtooService) -> int:
    print("Artoo text mode is active. Ask SW5e rules questions. Type 'exit' to stop.")

    while True:
        question = input("You> ").strip()
        if question.casefold() in EXIT_COMMANDS:
            print("Artoo> Goodbye.")
            return 0

        reply = service.answer_question(question)
        print(f"Artoo> {reply.text}")


def run_voice_mode(
    service: ArtooService,
    config: RuntimeConfig,
    wake_mode: str,
    voice_turns: int,
) -> int:
    if not config.deepgram_api_key:
        raise RuntimeError("ARTOO_DEEPGRAM_API_KEY is required for voice mode.")

    if not config.elevenlabs_api_key or not config.elevenlabs_voice_id:
        raise RuntimeError(
            "ARTOO_ELEVENLABS_API_KEY and ARTOO_ELEVENLABS_VOICE_ID are required for voice mode."
        )

    wake_word_detector = _build_wake_word_detector(config, wake_mode=wake_mode)
    recorder = PyAudioMicrophoneRecorder(
        silence_threshold=config.voice_silence_threshold,
        silence_seconds=config.voice_silence_seconds,
        min_record_seconds=config.voice_min_record_seconds,
        max_record_seconds=config.voice_max_record_seconds,
        input_device_index=config.audio_input_device_index,
    )
    speech_to_text = DeepgramSpeechToText(config.deepgram_api_key)
    text_to_speech = ElevenLabsTextToSpeech(
        api_key=config.elevenlabs_api_key,
        voice_id=config.elevenlabs_voice_id,
    )
    audio_player = PyAudioPcmPlayer(output_device_index=config.audio_output_device_index)

    voice_pipeline = VoicePipeline(
        wake_word_detector=wake_word_detector,
        recorder=recorder,
        speech_to_text=speech_to_text,
        assistant_service=service,
        text_to_speech=text_to_speech,
    )

    print("Artoo voice mode is active. Say the wake phrase to start a turn.")
    if wake_mode == "console":
        print("Console wake mode is enabled. Type 'hey artoo' when prompted.")

    completed_turns = 0

    try:
        while voice_turns <= 0 or completed_turns < voice_turns:
            voice_turn = voice_pipeline.run_once()

            transcript = voice_turn.transcript.strip()
            if not transcript:
                print("You> [silence]")
                print("Artoo> I did not catch that. Please try again.")
                continue

            print(f"You> {transcript}")
            print(f"Artoo> {voice_turn.reply_text}")
            audio_player.play(voice_turn.reply_audio)
            completed_turns += 1

        print("Artoo> Voice session complete.")
        return 0
    except KeyboardInterrupt:
        print("\nArtoo> Voice mode stopped.")
        return 130
    finally:
        _close_if_supported(wake_word_detector)
        _close_if_supported(recorder)
        _close_if_supported(audio_player)


def _build_wake_word_detector(config: RuntimeConfig, wake_mode: str):
    if wake_mode == "console":
        return ConsoleWakeWordDetector()

    if not config.porcupine_access_key:
        raise RuntimeError("ARTOO_PORCUPINE_ACCESS_KEY is required for wake-mode porcupine.")

    if config.porcupine_keyword_path is None:
        raise RuntimeError(
            "ARTOO_PORCUPINE_KEYWORD_PATH is required for wake-mode porcupine. "
            "Set it to your custom 'Hey Artoo' .ppn keyword file path."
        )

    return PorcupineWakeWordDetector(
        access_key=config.porcupine_access_key,
        keyword_path=config.porcupine_keyword_path,
        input_device_index=config.audio_input_device_index,
    )


def _close_if_supported(value: Any) -> None:
    close_method = getattr(value, "close", None)
    if callable(close_method):
        close_method()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Artoo SW5e assistant")
    parser.add_argument("--mode", choices=["text", "voice"], default="text", help="Runtime mode")
    parser.add_argument("--question", type=str, help="Single-question mode for scripts")
    parser.add_argument(
        "--wake-mode",
        choices=["porcupine", "console"],
        default="porcupine",
        help="Wake-word detection mode used by voice runtime",
    )
    parser.add_argument(
        "--voice-turns",
        type=int,
        default=DEFAULT_VOICE_TURNS,
        help="Number of voice turns before exit. Use 0 for infinite loop.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = RuntimeConfig.from_env()
    service = build_service(config)

    if args.question:
        reply = service.answer_question(args.question)
        print(reply.text)
        return 0

    if args.mode == "text":
        return run_text_mode(service)

    if args.mode == "voice":
        return run_voice_mode(
            service,
            config,
            wake_mode=args.wake_mode,
            voice_turns=max(args.voice_turns, 0),
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
