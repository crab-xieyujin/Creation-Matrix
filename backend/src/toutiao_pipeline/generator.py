from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from pathlib import Path

import requests

from .config import Settings
from .formatter import markdown_to_html
from .models import Article, Draft, Topic


def render_prompt(template_path: Path, topic: Topic, article: Article | None = None) -> str:
    template = template_path.read_text(encoding="utf-8")
    replacements = {
        "{{today}}": date.today().isoformat(),
        "{{topic_title}}": topic.title,
        "{{topic_hot}}": topic.hot,
        "{{topic_url}}": topic.url,
        "{{topic_cover}}": topic.cover,
        # 哥，为了防止 AI 抄袭标题和摘要导致非原创，我们在这里强行置空，逼它自己写
        "{{source_title}}": "", 
        "{{source_summary}}": "",
        "{{source_text}}": article.body_text if article else "",
    }
    for key, value in replacements.items():
        template = template.replace(key, value)
    return template


def _extract_text(response_json: dict) -> str:
    if isinstance(response_json.get("output_text"), str) and response_json["output_text"].strip():
        return response_json["output_text"].strip()

    output = response_json.get("output", [])
    for item in output:
        if item.get("type") != "message":
            continue
        for content in item.get("content", []):
            if content.get("type") == "output_text":
                text = content.get("text", "").strip()
                if text:
                    return text
    raise ValueError("Model response did not include usable text.")


def generate_markdown(settings: Settings, prompt: str) -> str:
    if settings.openai_api_key:
        headers = {
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json",
        }
        responses_url = f"{settings.openai_base_url}/responses"
        payload = {
            "model": settings.openai_model,
            "input": prompt,
        }
        response = requests.post(
            responses_url,
            headers=headers,
            json=payload,
            timeout=settings.openai_timeout_seconds,
        )
        if response.ok:
            return _extract_text(response.json())

        chat_url = f"{settings.openai_base_url}/chat/completions"
        chat_payload = {
            "model": settings.openai_model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
        }
        chat_response = requests.post(
            chat_url,
            headers=headers,
            json=chat_payload,
            timeout=settings.openai_timeout_seconds,
        )
        chat_response.raise_for_status()
        return _extract_chat_text(chat_response.json())
    return _build_fallback_markdown(prompt)


def _build_fallback_markdown(prompt: str) -> str:
    topic_title = _extract_prompt_field(prompt, "话题标题")
    topic_hot = _extract_prompt_field(prompt, "热度")
    topic_url = _extract_prompt_field(prompt, "详情链接")
    source_title = _extract_prompt_field(prompt, "来源标题")
    source_summary = _extract_prompt_field(prompt, "来源摘要")
    source_text = _extract_prompt_field(prompt, "来源正文")

    lines = [
        f"# {topic_title or '热点观察：事件背后的关键信号'}",
        "",
        "## 先看这件事为什么值得关注",
        "",
        f"{topic_title or '这条热点'}进入热榜，本身就说明公众关注度已经被迅速拉高。"
        f"{' 当前热度约为' + topic_hot + '。' if topic_hot else ''}"
        "从内容传播节奏来看，这类话题通常不只是单点新闻，而是会持续带出更多讨论。",
        "",
        "## 已知事实可以支撑哪些判断",
        "",
    ]
    if source_summary:
        lines.append(source_summary)
        lines.append("")
    if source_text:
        excerpt = source_text[:300].strip()
        if excerpt:
            lines.append(excerpt)
            lines.append("")
    if source_title or topic_url:
        lines.append(
            f"目前可直接参考的公开材料包括《{source_title or topic_title or '相关报道'}》"
            f"{'，原始链接为：' + topic_url if topic_url else '。'}"
        )
        lines.append("")
    lines.extend(
        [
            "## 对内容创作和平台发布意味着什么",
            "",
            "在头条号场景里，这类选题更适合拆成“事件进展、核心信息、延伸判断”三段来写，"
            "既能保证信息密度，也方便读者快速抓住重点。",
            "",
            "## 写在最后",
            "",
            "如果后续还有新增公开信息，最值得补充的就是时间线变化、关键人物回应和数据更新。"
            "在现有信息范围内，先把事实讲清楚，再做适度判断，会比空泛改写更稳。",
        ]
    )
    return "\n".join(lines).strip() + "\n"


def _extract_prompt_field(prompt: str, label: str) -> str:
    marker = f"- {label}:"
    for line in prompt.splitlines():
        if line.startswith(marker):
            return line.split(":", 1)[1].strip()
    return ""


def _extract_chat_text(response_json: dict) -> str:
    choices = response_json.get("choices", [])
    for choice in choices:
        message = choice.get("message", {})
        content = message.get("content", "")
        if isinstance(content, str) and content.strip():
            return content.strip()
        if isinstance(content, list):
            for item in content:
                if item.get("type") == "text":
                    text = str(item.get("text", "")).strip()
                    if text:
                        return text
    raise ValueError("Chat completion response did not include usable text.")


def _split_title_and_body(markdown: str, fallback_title: str) -> tuple[str, str, str, list[str]]:
    import re
    
    # 哥，这里用正则精准定位四大块
    title_match = re.search(r"TITLE:\s*(.*?)(?:\n|$|SUMMARY:)", markdown, re.S | re.I)
    summary_match = re.search(r"SUMMARY:\s*(.*?)(?:\n|$|TAGS:)", markdown, re.S | re.I)
    tags_match = re.search(r"TAGS:\s*(.*?)(?:\n|$|CONTENT:)", markdown, re.S | re.I)
    content_match = re.search(r"CONTENT:\s*(.*)", markdown, re.S | re.I)
    
    title = title_match.group(1).strip() if title_match else ""
    summary = summary_match.group(1).strip() if summary_match else ""
    tags_str = tags_match.group(1).strip() if tags_match else ""
    content = content_match.group(1).strip() if content_match else markdown
    
    # 哥，暴力去噪：把那些 AI 味儿十足的“欢迎评论”之类的废话直接物理抹除
    noise_patterns = [
        r"欢迎在评论区聊聊你的看法.*",
        r"对此你怎么看？.*",
        r"欢迎在评论区留言.*",
        r"以上就是今天的分享.*",
        r"记得点赞关注哦.*",
        r"大家对此有什么看法？.*",
        r"欢迎大家在评论区讨论.*",
    ]
    for pattern in noise_patterns:
        content = re.sub(pattern, "", content, flags=re.S | re.M).strip()
    
    # 清理掉可能残留在 title 里的特殊字符
    title = title.lstrip("# ").strip("- ").strip("《》").strip()
    # 哥，暴力去噪，把 AI 可能带的“标题：”之类的前缀全干掉
    title = re.sub(r"^(标题|TITLE|Title)[:：\s]*", "", title, flags=re.I)
    title = title.strip("《》").strip()
    
    # 哥，头条宪法第一条：标题不能超过 30 个字
    if len(title) > 30:
        print(f"警告：原标题太长 ({len(title)}字)，正在强制缩减至30字以内...")
        title = title[:30]
        
    tags = [t.strip() for t in tags_str.replace("，", ",").split(",") if t.strip()]
    # 哥，头条宪法第二条：标签最多 5 个
    if len(tags) > 5:
        tags = tags[:5]
    
    return title, content, summary, tags


def get_topic_id(topic: Topic) -> str:
    # 优先使用 URL 的哈希作为唯一 ID
    source = topic.url if topic.url else topic.title
    return hashlib.md5(source.encode("utf-8")).hexdigest()[:12]


def find_existing_draft(settings: Settings, topic: Topic) -> Path | None:
    drafts_dir = settings.output_dir / "drafts"
    if not drafts_dir.exists():
        return None
    topic_id = get_topic_id(topic)
    # 寻找文件名包含该 ID 的 JSON 元数据文件
    pattern = f"draft-{topic_id}.json"
    matches = list(drafts_dir.glob(pattern))
    return matches[0] if matches else None


def save_draft(
    settings: Settings,
    topic: Topic,
    markdown: str,
    article: Article | None = None,
    account_name: str | None = None,
) -> Draft:
    drafts_dir = settings.output_dir / "drafts"
    drafts_dir.mkdir(parents=True, exist_ok=True)
    topic_id = get_topic_id(topic)
    markdown_path = drafts_dir / f"draft-{topic_id}.md"
    metadata_path = drafts_dir / f"draft-{topic_id}.json"
    title, body, summary_ai, tags_ai = _split_title_and_body(markdown, topic.title)
    _ensure_text_is_not_corrupted("title", title)
    _ensure_text_is_not_corrupted("body", body)
    
    # 优先用 AI 生成的摘要和标签，没生成再用逻辑兜底
    summary = summary_ai if summary_ai else _build_summary(body, article.summary if article else "")
    tags = tags_ai if tags_ai else _build_tags(topic, article, settings)
    
    body_html = markdown_to_html(body)
    image_urls = (
        list(article.image_urls)
        if article and article.image_urls
        else ([topic.cover] if topic.cover else [])
    )
    image_paths = list(article.image_paths) if article else []

    markdown_path.write_text(markdown.strip() + "\n", encoding="utf-8")
    metadata_path.write_text(
        json.dumps(
            {
                "title": title,
                "body_markdown": body,
                "body_html": body_html,
                "summary": summary,
                "tags": tags,
                "topic": topic.to_dict(),
                "image_urls": image_urls,
                "image_paths": [str(path) for path in image_paths],
                "category": settings.toutiao_category,
                "account": account_name or "default",
                "source_article": {
                    "title": article.title,
                    "url": article.url,
                    "summary": article.summary,
                }
                if article
                else None,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return Draft(
        title=title,
        body_markdown=body,
        body_html=body_html,
        summary=summary,
        tags=tags,
        topic=topic,
        image_urls=image_urls,
        image_paths=image_paths,
        markdown_path=markdown_path,
        metadata_path=metadata_path,
    )


def _build_summary(body_markdown: str, fallback: str) -> str:
    if fallback:
        return fallback[:180]
    for line in body_markdown.splitlines():
        cleaned = line.strip().lstrip("#").strip()
        if cleaned:
            return cleaned[:180]
    return ""


def _build_tags(topic: Topic, article: Article | None, settings: Settings) -> list[str]:
    tags: list[str] = []
    for candidate in settings.toutiao_default_tags:
        if candidate not in tags:
            tags.append(candidate)
    for candidate in (topic.title, article.title if article else ""):
        if not candidate:
            continue
        normalized = (
            candidate.replace("，", " ")
            .replace("。", " ")
            .replace("：", " ")
            .replace(":", " ")
        )
        for token in normalized.split():
            token = token.strip()[:12]
            if len(token) < 2:
                continue
            if token not in tags:
                tags.append(token)
            if len(tags) >= 5:
                return tags
    return tags[:5]


def _ensure_text_is_not_corrupted(field_name: str, value: str) -> None:
    if not _looks_corrupted_text(value):
        return
    raise ValueError(
        f"Draft {field_name} looks corrupted before publish. "
        "Check the prompt template, topic source, or upstream text encoding."
    )


def _looks_corrupted_text(value: str) -> bool:
    compact = "".join(ch for ch in value if not ch.isspace())
    if len(compact) < 20:
        return False
    question_marks = compact.count("?")
    cjk_chars = sum(1 for ch in compact if "\u4e00" <= ch <= "\u9fff")
    return question_marks / len(compact) > 0.2 and cjk_chars < max(8, len(compact) // 20)


def _slugify(value: str) -> str:
    ascii_only = "".join(ch if ch.isascii() and ch.isalnum() else "-" for ch in value.strip().lower())
    compacted = "-".join(part for part in ascii_only.split("-") if part)
    if compacted:
        return compacted[:48]
    digest = hashlib.md5(value.encode("utf-8")).hexdigest()[:10]
    return f"draft-{digest}"
