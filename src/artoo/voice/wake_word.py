from __future__ import annotations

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
    def __init__(self, access_key: str):
        self._access_key = access_key

    def wait_for_wake_word(self) -> None:
        raise NotImplementedError(
            "Microphone-driven wake-word detection is scheduled for Task 1-3."
        )
