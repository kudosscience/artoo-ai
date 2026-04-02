from __future__ import annotations

import re

OFF_TOPIC_RESPONSE = "I can only answer questions about Star Wars 5e rules."
NO_CONTEXT_RESPONSE = (
    "I could not find enough SW5e rules context to answer that. Please check the official SW5e rules."
)

MIN_KEYWORD_MATCH_COUNT = 1
TOKEN_PATTERN = re.compile(r"[a-z0-9']+")

RULES_PHRASES = (
    "star wars 5e",
    "sw5e",
    "d20",
    "proficiency bonus",
    "hit points",
    "armor class",
    "ability check",
    "saving throw",
    "force power",
    "tech power",
    "lightsaber",
    "starship",
)

RULES_KEYWORDS = frozenset(
    {
        "sw5e",
        "rules",
        "rule",
        "character",
        "class",
        "subclass",
        "species",
        "background",
        "feat",
        "force",
        "tech",
        "power",
        "action",
        "actions",
        "bonus",
        "round",
        "rounds",
        "reaction",
        "reactions",
        "attack",
        "attacks",
        "damage",
        "critical",
        "initiative",
        "armor",
        "ac",
        "hp",
        "condition",
        "starship",
        "maneuver",
        "weapon",
        "proficiency",
        "modifier",
        "skill",
        "saving",
        "throw",
        "level",
    }
)


def normalize_question(text: str) -> str:
    return text.strip()


def is_sw5e_rules_question(question: str) -> bool:
    lowered_question = question.casefold()

    if any(phrase in lowered_question for phrase in RULES_PHRASES):
        return True

    tokens = TOKEN_PATTERN.findall(lowered_question)
    matched_keyword_count = sum(1 for token in tokens if token in RULES_KEYWORDS)
    return matched_keyword_count >= MIN_KEYWORD_MATCH_COUNT
