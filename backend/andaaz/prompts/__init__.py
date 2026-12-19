"""Prompt templates. Prompts live here as Markdown, never inline in pipeline code."""

from __future__ import annotations

from functools import cache
from pathlib import Path

_DIR = Path(__file__).parent


@cache
def _template(name: str) -> str:
    return (_DIR / f"{name}.md").read_text(encoding="utf-8")


def render(name: str, **values: str) -> str:
    """Fill `{{key}}` placeholders. Plain replace, so JSON braces in prompts stay as they are."""
    text = _template(name)
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text
