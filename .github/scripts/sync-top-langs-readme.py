#!/usr/bin/env python3
"""Sync the README's accessible top-languages block with the generated SVGs."""

from __future__ import annotations

import html
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIGHT_SVG = ROOT / "profile" / "top-langs-light.svg"
DARK_SVG = ROOT / "profile" / "top-langs-dark.svg"
README = ROOT / "README.md"

START_MARKER = "<!-- top-langs:start -->"
END_MARKER = "<!-- top-langs:end -->"
PCT_RE = re.compile(r"^\d+(?:\.\d+)?%$")


def parse_languages(svg_path: Path) -> list[tuple[str, str]]:
    if not svg_path.is_file():
        raise SystemExit(f"Missing SVG: {svg_path}")

    root = ET.fromstring(svg_path.read_text(encoding="utf-8"))
    languages: list[tuple[str, str]] = []

    for elem in root.iter():
        if elem.attrib.get("data-testid") != "lang-name":
            continue
        text = " ".join((elem.text or "").split())
        if " " not in text:
            raise SystemExit(f"Unexpected language label in {svg_path}: {text!r}")
        name, pct = text.rsplit(" ", 1)
        if not name or not PCT_RE.fullmatch(pct):
            raise SystemExit(f"Malformed language label in {svg_path}: {text!r}")
        languages.append((name, pct))

    if not languages:
        raise SystemExit(f"No language labels found in {svg_path}")
    return languages


def render_block(languages: list[tuple[str, str]]) -> str:
    alt_items = ", ".join(f"{name} {pct}" for name, pct in languages)
    alt = html.escape(f"Most used languages: {alt_items}", quote=True)
    bullets = "\n".join(f"- {name}: {pct}" for name, pct in languages)

    return "\n".join(
        [
            START_MARKER,
            "<p>",
            "  <picture>",
            '    <source media="(prefers-color-scheme: dark)" srcset="./profile/top-langs-dark.svg" />',
            '    <source media="(prefers-color-scheme: light)" srcset="./profile/top-langs-light.svg" />',
            f'    <img alt="{alt}" src="./profile/top-langs-light.svg" />',
            "  </picture>",
            "</p>",
            "",
            "<details>",
            "<summary>Most used languages as text</summary>",
            "",
            bullets,
            "",
            "</details>",
            END_MARKER,
        ]
    )


def main() -> None:
    light_langs = parse_languages(LIGHT_SVG)
    dark_langs = parse_languages(DARK_SVG)
    if light_langs != dark_langs:
        raise SystemExit(
            f"Light and dark SVG data mismatch: {light_langs!r} != {dark_langs!r}"
        )

    readme_text = README.read_text(encoding="utf-8")
    if readme_text.count(START_MARKER) != 1 or readme_text.count(END_MARKER) != 1:
        raise SystemExit(
            f"README.md must contain exactly one {START_MARKER} and {END_MARKER}"
        )

    start = readme_text.index(START_MARKER)
    end = readme_text.index(END_MARKER) + len(END_MARKER)
    if start >= end:
        raise SystemExit("README.md top-langs markers are out of order")

    updated = readme_text[:start] + render_block(light_langs) + readme_text[end:]
    if updated != readme_text:
        README.write_text(updated, encoding="utf-8")
        print(f"Updated {README.name} with {len(light_langs)} languages")
    else:
        print(f"{README.name} is already up to date")


if __name__ == "__main__":
    try:
        main()
    except ET.ParseError as exc:
        sys.exit(f"Invalid SVG XML: {exc}")
