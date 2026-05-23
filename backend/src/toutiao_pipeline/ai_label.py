from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any


AI_VISIBLE_LABEL = "本文含人工智能生成或辅助创作内容"
AI_LABEL_VERSION = "GB45438-2025-compatible-v1"
AI_SERVICE_PROVIDER = "toutiao-matrix"


def ensure_ai_visible_label_markdown(content: str) -> str:
    cleaned = content.rstrip()
    if AI_VISIBLE_LABEL in cleaned:
        return cleaned + "\n"
    return f"{cleaned}\n\n---\n{AI_VISIBLE_LABEL}\n"


def strip_ai_visible_label_markdown(content: str) -> str:
    lines = content.rstrip().splitlines()
    while lines and not lines[-1].strip():
        lines.pop()
    if lines and lines[-1].strip() == AI_VISIBLE_LABEL:
        lines.pop()
        while lines and not lines[-1].strip():
            lines.pop()
        if lines and lines[-1].strip() in {"---", "***", "___"}:
            lines.pop()
    return "\n".join(lines).rstrip() + ("\n" if lines else "")


def build_ai_label_metadata(
    *,
    content: str,
    model: str,
    provider: str = "OpenAI",
    content_id: str = "",
    generation_type: str = "assisted",
) -> dict[str, Any]:
    return {
        "ai_generated": True,
        "ai_label_version": AI_LABEL_VERSION,
        "ai_generation_type": generation_type,
        "visible_label": AI_VISIBLE_LABEL,
        "provider": provider,
        "model": model,
        "service_provider": AI_SERVICE_PROVIDER,
        "content_id": content_id,
        "content_hash": f"sha256:{_sha256(content)}",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "review_status": "pending_human_review",
    }


def apply_ai_label_to_metadata(
    metadata: dict[str, Any],
    *,
    model: str,
    provider: str = "OpenAI",
    content_id: str = "",
) -> bool:
    body_markdown = str(metadata.get("body_markdown", ""))
    labeled_markdown = ensure_ai_visible_label_markdown(body_markdown)
    changed = labeled_markdown != body_markdown

    metadata["body_markdown"] = labeled_markdown
    metadata["ai_label"] = build_ai_label_metadata(
        content=labeled_markdown,
        model=model,
        provider=provider,
        content_id=content_id,
    )
    return changed


def _sha256(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()
