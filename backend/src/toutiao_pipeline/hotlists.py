from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

import requests

from .config import Settings
from .models import Topic


def _hot_to_int(value: str) -> int:
    cleaned = (value or "").strip().replace(",", "")
    if not cleaned:
        return 0
    match = re.match(r"(?P<number>\d+(?:\.\d+)?)(?P<unit>[万亿]?)", cleaned)
    if not match:
        digits = re.sub(r"\D", "", cleaned)
        return int(digits) if digits else 0
    number = float(match.group("number"))
    unit = match.group("unit")
    multiplier = {"": 1, "万": 10_000, "亿": 100_000_000}[unit]
    return int(number * multiplier)


def fetch_topics(settings: Settings) -> list[Topic]:
    headers = {"User-Agent": "Mozilla/5.0 ToutiaoPipeline/0.1"}
    if settings.hotlist_api_key:
        headers["Authorization"] = f"Bearer {settings.hotlist_api_key}"
    response = requests.get(
        settings.hotlist_api_url,
        headers=headers,
        timeout=30,
    )
    response.raise_for_status()
    payload = response.json()
    items = payload.get("data", payload)
    if isinstance(items, str):
        raise ValueError(f"热点接口返回错误: {items}")
    if not isinstance(items, list):
        raise ValueError("热点接口返回格式不正确，data 不是数组。")

    topics: list[Topic] = []
    for item in items[: settings.hotlist_limit]:
        if not isinstance(item, dict):
            continue
        topics.append(
            Topic(
                title=str(item.get("Title", item.get("title", ""))).strip(),
                hot=str(item.get("HotValue", item.get("hot", ""))).strip(),
                url=str(item.get("Url", item.get("url", ""))).strip(),
                cover=_pick_cover(item),
                source=settings.hotlist_provider,
                raw=item,
            )
        )
    return filter_topics(topics, settings)


def filter_topics(topics: list[Topic], settings: Settings) -> list[Topic]:
    filtered: list[Topic] = []
    keywords = [item.lower() for item in settings.topic_keywords]
    blocklist = [item.lower() for item in settings.topic_blocklist]
    for topic in topics:
        title = topic.title.lower()
        if not topic.title:
            continue
        if blocklist and any(word in title for word in blocklist):
            continue
        if keywords and not any(word in title for word in keywords):
            continue
        if _hot_to_int(topic.hot) < settings.min_hot_value:
            continue
        filtered.append(topic)
    return filtered


def save_topics(topics: list[Topic], output_dir: Path) -> Path:
    topics_dir = output_dir / "topics"
    topics_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = topics_dir / f"topics-{timestamp}.json"
    path.write_text(
        json.dumps([topic.to_dict() for topic in topics], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return path


def _pick_cover(item: dict) -> str:
    image = item.get("Image") or {}
    if isinstance(image, dict):
        for key in ("url", "Url"):
            value = str(image.get(key, "")).strip()
            if value:
                return value
    label_uri = item.get("LabelUri") or {}
    if isinstance(label_uri, dict):
        value = str(label_uri.get("url", "")).strip()
        if value:
            return value
    return str(item.get("cover", item.get("LabelUrl", ""))).strip()
