from __future__ import annotations

import argparse

from artoo.config import RuntimeConfig
from artoo.llm import LiteLLMRuleAnswerer, TemplateRuleAnswerer
from artoo.retrieval import LocalRuleIndexRetriever
from artoo.service import ArtooService

EXIT_COMMANDS = frozenset({"exit", "quit"})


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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Artoo SW5e assistant")
    parser.add_argument("--mode", choices=["text"], default="text", help="Runtime mode")
    parser.add_argument("--question", type=str, help="Single-question mode for scripts")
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

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
