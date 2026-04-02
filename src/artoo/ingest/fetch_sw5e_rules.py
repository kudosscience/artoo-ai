from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any
from urllib.parse import quote
from urllib.request import Request, urlopen

DEFAULT_API_BASE_URL = "https://sw5eapi.azurewebsites.net"
DEFAULT_TIMEOUT_SECONDS = 30

USER_AGENT = "ArtooIndexer/0.3 (+https://sw5e.com/rules)"

SLUG_NON_ALNUM_PATTERN = re.compile(r"[^a-z0-9]+")

CHAPTER_INTRODUCTION = "Introduction"
CHAPTER_CHANGLOG = "Changelog"
CHAPTER_EQUIPMENT = "Equipment"
CHAPTER_COMBAT = "Combat"
CHAPTER_CUSTOMIZATION_OPTIONS = "Customization Options"
CHAPTER_USING_ABILITY_SCORES = "Using Ability Scores"


@dataclass(frozen=True)
class DatasetConfig:
    label: str
    endpoint: str
    route_prefix: str
    chapter_route_overrides: dict[str, str]
    use_chapter_name_route: bool = False


DATASET_CONFIGS = (
    DatasetConfig(
        label="Player's Handbook",
        endpoint="PlayerHandbookRule",
        route_prefix="/rules/phb",
        chapter_route_overrides={
            "Introduction": "",
            "What's Different?": "whatsDifferent",
            "Step-By-Step Characters": "stepByStep",
            "Species": "species",
            "Classes": "classes",
            "Backgrounds": "backgrounds",
            CHAPTER_EQUIPMENT: "equipment",
            CHAPTER_CUSTOMIZATION_OPTIONS: "customization",
            CHAPTER_USING_ABILITY_SCORES: "abilityScores",
            "Adventuring": "adventuring",
            CHAPTER_COMBAT: "combat",
            "Casting": "casting",
            "Force Powers": "casting/forcePowers",
            "Tech Powers": "casting/techPowers",
            "Maneuvers": "maneuvers",
            "Appendix A: Conditions": "conditions",
            "Appendix B: Recommended Variant Rules": "variantRules",
            CHAPTER_CHANGLOG: "changelog",
        },
    ),
    DatasetConfig(
        label="Starships of the Galaxy",
        endpoint="StarshipRule",
        route_prefix="/rules/sotg",
        chapter_route_overrides={
            CHAPTER_INTRODUCTION: "",
            "Step-By-Step Starships": "stepByStep",
            "Deployments": "deployments",
            "Starships": "starshipSizes",
            "Modifications": "modifications",
            CHAPTER_EQUIPMENT: "equipment",
            CHAPTER_CUSTOMIZATION_OPTIONS: "customization",
            CHAPTER_USING_ABILITY_SCORES: "abilityScores",
            "Adventuring": "adventuring",
            CHAPTER_COMBAT: "combat",
            "Generating Encounters": "generatingEncounters",
            "Appendix A: Conditions": "conditions",
            CHAPTER_CHANGLOG: "changelog",
        },
    ),
    DatasetConfig(
        label="Wretched Hives",
        endpoint="WretchedHivesRule",
        route_prefix="/rules/wh",
        chapter_route_overrides={
            CHAPTER_INTRODUCTION: "",
            "Step-By-Step Factions": "stepByStepFactions",
            "Entertainment and Downtime": "downtime",
            "Factions and Membership": "factionsAndMembership",
            CHAPTER_USING_ABILITY_SCORES: "abilityScores",
            CHAPTER_EQUIPMENT: "equipment",
            CHAPTER_CUSTOMIZATION_OPTIONS: "customizationOptions",
            "Enhanced Items": "enhancedItems",
            "Tool Proficiencies": "toolProficiencies",
            CHAPTER_CHANGLOG: "changelog",
        },
    ),
    DatasetConfig(
        label="Variant Rules",
        endpoint="VariantRule",
        route_prefix="/rules/variantRules",
        chapter_route_overrides={},
        use_chapter_name_route=True,
    ),
    DatasetConfig(
        label="Expanded Content",
        endpoint="ExpandedContent",
        route_prefix="/rules/expandedContent",
        chapter_route_overrides={},
        use_chapter_name_route=True,
    ),
)


@dataclass(frozen=True)
class ExportedChapter:
    dataset_endpoint: str
    chapter_name: str
    source_url: str
    source_file: str


def main() -> int:
    args = _parse_args()

    exported = fetch_sw5e_rules_to_markdown(
        output_dir=args.output_dir,
        timeout_seconds=args.timeout_seconds,
    )

    print(f"Exported chapter files: {len(exported)}")
    print(f"Output directory: {args.output_dir}")
    return 0


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch SW5e rules markdown from the official SW5e API")
    parser.add_argument(
        "--output-dir",
        type=Path,
        required=True,
        help="Directory to write markdown chapter files",
    )
    parser.add_argument(
        "--timeout-seconds",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
        help="HTTP request timeout in seconds",
    )
    return parser.parse_args()


def fetch_sw5e_rules_to_markdown(
    output_dir: Path,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> list[ExportedChapter]:
    output_dir.mkdir(parents=True, exist_ok=True)

    exported_chapters: list[ExportedChapter] = []
    for dataset in DATASET_CONFIGS:
        chapter_items = _fetch_dataset_json(
            endpoint=dataset.endpoint,
            timeout_seconds=timeout_seconds,
        )

        dataset_dir = output_dir / dataset.endpoint
        dataset_dir.mkdir(parents=True, exist_ok=True)

        for chapter_index, chapter_item in enumerate(_sort_chapters(chapter_items), start=1):
            chapter_name = str(chapter_item.get("chapterName", "")).strip()
            content_markdown = str(chapter_item.get("contentMarkdown", "")).strip()

            if not chapter_name or not content_markdown:
                continue

            source_url = _build_source_url(dataset, chapter_name)
            file_name = f"{chapter_index:03d}-{_slugify(chapter_name)}.txt"
            relative_path = Path(dataset.endpoint) / file_name
            absolute_path = output_dir / relative_path

            chapter_lines = [
                f"Source URL: {source_url}",
                f"Source Title: {dataset.label}",
                f"Source Chapter: {chapter_name}",
                f"Source Endpoint: {dataset.endpoint}",
                "",
                content_markdown,
                "",
            ]

            absolute_path.write_text("\n".join(chapter_lines), encoding="utf-8")

            exported_chapters.append(
                ExportedChapter(
                    dataset_endpoint=dataset.endpoint,
                    chapter_name=chapter_name,
                    source_url=source_url,
                    source_file=relative_path.as_posix(),
                )
            )

    _write_manifest(output_dir, exported_chapters, DEFAULT_API_BASE_URL)
    return exported_chapters


def _fetch_dataset_json(endpoint: str, timeout_seconds: int) -> list[dict[str, Any]]:
    url = f"{DEFAULT_API_BASE_URL}/api/{endpoint}"

    request = Request(url=url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=timeout_seconds) as response:
        payload = json.loads(response.read().decode("utf-8", errors="ignore"))

    if not isinstance(payload, list):
        raise RuntimeError(f"Expected list payload for endpoint {endpoint}")

    return [item for item in payload if isinstance(item, dict)]


def _sort_chapters(chapters: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def chapter_sort_key(item: dict[str, Any]) -> tuple[int, str]:
        chapter_number = item.get("chapterNumber")
        if isinstance(chapter_number, int):
            sort_number = chapter_number
        else:
            sort_number = 10_000

        chapter_name = str(item.get("chapterName", "")).casefold()
        return sort_number, chapter_name

    return sorted(chapters, key=chapter_sort_key)


def _build_source_url(dataset: DatasetConfig, chapter_name: str) -> str:
    route_suffix = dataset.chapter_route_overrides.get(chapter_name)

    if route_suffix is None:
        if dataset.use_chapter_name_route:
            encoded_chapter = quote(chapter_name, safe="")
            route_suffix = encoded_chapter
        else:
            route_suffix = ""

    route_prefix = dataset.route_prefix.rstrip("/")
    if not route_suffix:
        return f"https://sw5e.com{route_prefix}"

    return f"https://sw5e.com{route_prefix}/{route_suffix}"


def _slugify(value: str) -> str:
    normalized = SLUG_NON_ALNUM_PATTERN.sub("-", value.casefold()).strip("-")
    if not normalized:
        return "chapter"

    return normalized


def _write_manifest(output_dir: Path, chapters: list[ExportedChapter], api_base_url: str) -> None:
    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generator": "artoo.ingest.fetch_sw5e_rules",
        "api_base_url": api_base_url,
        "chapter_count": len(chapters),
        "datasets": {
            dataset.endpoint: {
                "label": dataset.label,
                "chapter_count": sum(1 for chapter in chapters if chapter.dataset_endpoint == dataset.endpoint),
            }
            for dataset in DATASET_CONFIGS
        },
        "chapters": [
            {
                "dataset_endpoint": chapter.dataset_endpoint,
                "chapter_name": chapter.chapter_name,
                "source_url": chapter.source_url,
                "source_file": chapter.source_file,
            }
            for chapter in chapters
        ],
    }

    (output_dir / "_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
