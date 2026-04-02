from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Iterable

from artoo.retrieval.hash_embedding import DEFAULT_VECTOR_DIMENSIONS, hash_embedding

DEFAULT_CHUNK_CHAR_LIMIT = 1200
DEFAULT_MIN_PARAGRAPH_CHARACTERS = 40
SOURCE_URL_PREFIX = "Source URL:"
SOURCE_FILE_PATTERNS = ("*.md", "*.txt")


def main() -> int:
    args = _parse_args()

    chunks = _build_chunks_from_directory(
        input_dir=args.input_dir,
        chunk_char_limit=args.chunk_char_limit,
        vector_dimensions=args.vector_dimensions,
    )

    output_payload = {
        "metadata": {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "generator": "artoo.ingest.build_local_index",
            "vector_dimensions": args.vector_dimensions,
            "chunk_char_limit": args.chunk_char_limit,
        },
        "chunks": chunks,
    }

    args.output_path.parent.mkdir(parents=True, exist_ok=True)
    args.output_path.write_text(json.dumps(output_payload, indent=2), encoding="utf-8")

    print(f"Wrote index: {args.output_path}")
    print(f"Chunks: {len(chunks)}")
    return 0


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build local SW5e index from markdown files")
    parser.add_argument("--input-dir", required=True, type=Path, help="Directory containing markdown files")
    parser.add_argument("--output-path", required=True, type=Path, help="Output JSON index path")
    parser.add_argument(
        "--chunk-char-limit",
        type=int,
        default=DEFAULT_CHUNK_CHAR_LIMIT,
        help="Maximum characters per chunk",
    )
    parser.add_argument(
        "--vector-dimensions",
        type=int,
        default=DEFAULT_VECTOR_DIMENSIONS,
        help="Hashed embedding dimensions",
    )
    return parser.parse_args()


def _build_chunks_from_directory(
    input_dir: Path, chunk_char_limit: int, vector_dimensions: int
) -> list[dict[str, object]]:
    source_paths: list[Path] = []
    for source_glob in SOURCE_FILE_PATTERNS:
        source_paths.extend(input_dir.rglob(source_glob))

    markdown_paths = sorted(source_paths)

    chunks: list[dict[str, object]] = []
    for markdown_path in markdown_paths:
        relative_path = markdown_path.relative_to(input_dir).as_posix()
        document_text = markdown_path.read_text(encoding="utf-8", errors="ignore")
        content_text, source_url = _extract_content_and_source_url(document_text, relative_path)
        paragraphs = _extract_paragraphs(content_text)

        for chunk_index, chunk_text in enumerate(
            _chunk_paragraphs(paragraphs, chunk_char_limit), start=1
        ):
            citation = f"{source_url}#chunk-{chunk_index}"
            chunks.append(
                {
                    "chunk_id": f"{relative_path}:{chunk_index}",
                    "text": chunk_text,
                    "citation": citation,
                    "source_url": source_url,
                    "embedding": list(hash_embedding(chunk_text, dimensions=vector_dimensions)),
                }
            )

    return chunks


def _extract_content_and_source_url(document_text: str, relative_path: str) -> tuple[str, str]:
    lines = document_text.splitlines()
    fallback_source_url = f"file://{relative_path}"

    if not lines:
        return document_text, fallback_source_url

    first_line = lines[0].strip()
    if not first_line.startswith(SOURCE_URL_PREFIX):
        return document_text, fallback_source_url

    parsed_source_url = first_line[len(SOURCE_URL_PREFIX) :].strip() or fallback_source_url

    body_start_index = 1
    while body_start_index < len(lines):
        stripped_line = lines[body_start_index].strip()
        if not stripped_line or stripped_line.startswith("Source "):
            body_start_index += 1
            continue

        break

    content_text = "\n".join(lines[body_start_index:])
    return content_text, parsed_source_url


def _extract_paragraphs(document_text: str) -> list[str]:
    raw_parts = document_text.split("\n\n")
    cleaned_parts = [" ".join(part.split()) for part in raw_parts]
    return [part for part in cleaned_parts if len(part) >= DEFAULT_MIN_PARAGRAPH_CHARACTERS]


def _chunk_paragraphs(paragraphs: Iterable[str], chunk_char_limit: int) -> list[str]:
    chunks: list[str] = []
    current_lines: list[str] = []
    current_length = 0

    for paragraph in paragraphs:
        paragraph_length = len(paragraph)
        next_length = current_length + paragraph_length + 1

        if current_lines and next_length > chunk_char_limit:
            chunks.append("\n".join(current_lines))
            current_lines = [paragraph]
            current_length = paragraph_length
            continue

        current_lines.append(paragraph)
        current_length = next_length

    if current_lines:
        chunks.append("\n".join(current_lines))

    return chunks


if __name__ == "__main__":
    raise SystemExit(main())
