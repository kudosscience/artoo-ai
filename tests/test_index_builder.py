from __future__ import annotations

import sys
from pathlib import Path
import tempfile
import unittest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from artoo.ingest.build_local_index import _build_chunks_from_directory, _extract_content_and_source_url


class IndexBuilderTests(unittest.TestCase):
    def test_extracts_source_url_metadata(self) -> None:
        markdown_text = (
            "Source URL: https://sw5e.com/rules/phb\n"
            "Source Title: Player's Handbook\n\n"
            "# INTRODUCTION\n\n"
            "This is a paragraph with enough words to be indexed for retrieval quality.\n"
        )

        content, source_url = _extract_content_and_source_url(markdown_text, "rules/phb.md")

        self.assertEqual(source_url, "https://sw5e.com/rules/phb")
        self.assertIn("# INTRODUCTION", content)
        self.assertNotIn("Source URL:", content)

    def test_falls_back_to_file_source_url(self) -> None:
        markdown_text = "# Rules\n\nThis is the body." 

        content, source_url = _extract_content_and_source_url(markdown_text, "rules/phb.md")

        self.assertEqual(source_url, "file://rules/phb.md")
        self.assertEqual(content, markdown_text)

    def test_build_chunks_uses_source_url_for_citation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_dir = Path(temporary_directory)
            source_path = input_dir / "rules" / "phb.md"
            source_path.parent.mkdir(parents=True, exist_ok=True)
            source_path.write_text(
                "Source URL: https://sw5e.com/rules/phb\n"
                "Source Title: Player's Handbook\n\n"
                "This paragraph has enough content to exceed the minimum paragraph size for indexing.\n",
                encoding="utf-8",
            )

            chunks = _build_chunks_from_directory(
                input_dir=input_dir,
                chunk_char_limit=1200,
                vector_dimensions=16,
            )

            self.assertGreater(len(chunks), 0)
            first_citation = str(chunks[0]["citation"])
            first_source_url = str(chunks[0]["source_url"])
            self.assertTrue(first_citation.startswith("https://sw5e.com/rules/phb#chunk-"))
            self.assertEqual(first_source_url, "https://sw5e.com/rules/phb")


if __name__ == "__main__":
    unittest.main()
