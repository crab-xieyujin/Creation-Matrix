from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class Topic:
    title: str
    hot: str = ""
    url: str = ""
    cover: str = ""
    source: str = ""
    raw: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class Draft:
    title: str
    body_markdown: str
    body_html: str
    summary: str
    tags: list[str]
    topic: Topic
    image_urls: list[str]
    image_paths: list[Path]
    markdown_path: Path
    metadata_path: Path


@dataclass(slots=True)
class Article:
    url: str
    title: str
    summary: str
    body_markdown: str
    body_text: str
    image_urls: list[str]
    image_paths: list[Path]
    markdown_path: Path
    metadata_path: Path
