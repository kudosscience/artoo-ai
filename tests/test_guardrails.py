from __future__ import annotations

import sys
from pathlib import Path
import unittest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from artoo.guardrails import is_sw5e_rules_question


class GuardrailTests(unittest.TestCase):
    def test_recognizes_sw5e_question(self) -> None:
        self.assertTrue(is_sw5e_rules_question("How does force casting work in SW5e?"))

    def test_rejects_non_sw5e_question(self) -> None:
        self.assertFalse(is_sw5e_rules_question("What is the weather in London today?"))


if __name__ == "__main__":
    unittest.main()
