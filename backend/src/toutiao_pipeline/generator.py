from __future__ import annotations

import hashlib
import json
import mimetypes
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlparse

import requests
from PIL import Image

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
        # 为了防止 AI 抄袭标题和摘要导致非原创，我们在这里强行置空，逼它自己写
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
    
    # 这里用正则精准定位四大块
    title_match = re.search(r"TITLE:\s*(.*?)(?:\n|$|SUMMARY:)", markdown, re.S | re.I)
    summary_match = re.search(r"SUMMARY:\s*(.*?)(?:\n|$|TAGS:)", markdown, re.S | re.I)
    tags_match = re.search(r"TAGS:\s*(.*?)(?:\n|$|CONTENT:)", markdown, re.S | re.I)
    content_match = re.search(r"CONTENT:\s*(.*)", markdown, re.S | re.I)
    
    title = title_match.group(1).strip() if title_match else ""
    if not title and markdown.strip():
        first_line = markdown.strip().split('\n')[0]
        title = first_line.strip('#').strip()
        
    summary = summary_match.group(1).strip() if summary_match else ""
    tags_str = tags_match.group(1).strip() if tags_match else ""
    content = content_match.group(1).strip() if content_match else markdown
    
    # 暴力去噪：把那些 AI 味儿十足的“欢迎评论”之类的废话直接物理抹除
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
    # 暴力去噪，把 AI 可能带的“标题：”之类的前缀全干掉
    title = re.sub(r"^(标题|TITLE|Title)[:：\s]*", "", title, flags=re.I)
    title = title.strip("《》").strip()
    
    # 头条宪法第一条：标题不能超过 30 个字
    if len(title) > 30:
        print(f"警告：原标题太长 ({len(title)}字)，正在强制缩减至30字以内...")
        title = title[:30]
        
    tags = [t.strip() for t in tags_str.replace("，", ",").split(",") if t.strip()]
    # 头条宪法第二条：标签最多 5 个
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


def clean_image_url(url: str) -> str:
    """对常见平台的图片链接做“原图还原”，去除各种低清/裁剪后缀。"""
    import re
    # 1. 微博图片还原原图 (/orj360/, /mw690/ 替换为 /large/)
    if "weibo.com" in url or "sinaimg.cn" in url:
        url = re.sub(r"/(orj360|mw690|orj480|bmiddle|thumbnail)/", "/large/", url)
    # 2. 小红书图片还原原图 (去除 ?imageView2/ 之后的裁剪后缀)
    elif "xiaohongshu.com" in url or "xhscdn.com" in url:
        if "?" in url:
            url = url.split("?")[0]
    # 3. 字节系/头条系图片 (去除后缀 params)
    elif "pstatp.com" in url or "byteimg.com" in url:
        if "~" in url:
            url = re.sub(r"~tplv-.*$", "", url)
    return url


def get_referer_by_url(url: str) -> str:
    if "weibo" in url or "sinaimg" in url:
        return "https://weibo.com/"
    if "xiaohongshu" in url or "xhscdn" in url:
        return "https://www.xiaohongshu.com/"
    if "pstatp" in url or "byteimg" in url:
        return "https://www.toutiao.com/"
    return "https://www.toutiao.com/"


def _generate_ai_image(settings: Settings, topic_id: str, prompt: str, index: int) -> tuple[str, Path] | tuple[None, None]:
    if not settings.openai_api_key:
        print("警告：未配置 OPENAI_API_KEY，无法生成 AI 图片。")
        return None, None
        
    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json"
    }
    url = f"{settings.openai_base_url}/images/generations"
    payload = {
        "model": settings.image_generate_model,
        "prompt": prompt,
        "n": 1,
        "size": "1024x1024"
    }
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        res_data = response.json()
        image_url = res_data.get("data", [{}])[0].get("url")
        if not image_url:
            print(f"AI 图片生成返回错误: {res_data}")
            return None, None
            
        images_dir = settings.output_dir / "drafts" / "images" / topic_id
        images_dir.mkdir(parents=True, exist_ok=True)
        img_res = requests.get(image_url, timeout=30)
        img_res.raise_for_status()
        
        path = images_dir / f"draft_ai_img_{index + 1:02d}.png"
        path.write_bytes(img_res.content)
        return image_url, path.resolve()
    except Exception as e:
        print(f"AI 图片生成异常: {e}")
        return None, None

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
    title, body_raw, summary_ai, tags_ai = _split_title_and_body(markdown, topic.title)
    
    # 直接使用原文自带的图片作为素材
    source_image_urls = (
        list(article.image_urls)
        if article and article.image_urls
        else ([topic.cover] if topic.cover else [])
    )
    source_image_paths = list(article.image_paths) if article else []
    image_pairs = _prepare_draft_image_pairs(settings, topic_id, source_image_urls, source_image_paths)
    
    all_image_urls = [url for url, _ in image_pairs]
    all_image_paths = [path for _, path in image_pairs]
    
    # 画质初筛兜底机制：若没有任何图片成功下载或生成，触发 AI 绘制一张封面图
    if not all_image_paths:
        print("警告：没有在草稿中找到任何可用图片，正在触发 AI 兜底绘制封面图...")
        fallback_prompt = f"A beautiful conceptual illustration representing the news topic: {topic.title}"
        url, path = _generate_ai_image(settings, topic_id, f"{fallback_prompt}, {settings.image_style_modifier}", 0)
        if url and path:
            all_image_urls.append(url)
            all_image_paths.append(path)
            
    # 智能均匀插图
    body = _distribute_images_in_body(body_raw, all_image_urls)
    
    _ensure_text_is_not_corrupted("title", title)
    _ensure_text_is_not_corrupted("body", body)
    
    # 优先用 AI 生成的摘要和标签，没生成再用逻辑兜底
    summary = summary_ai if summary_ai else _build_summary(body, article.summary if article else "")
    tags = tags_ai if tags_ai else _build_tags(topic, article, settings)
    
    body_html = markdown_to_html(body)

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
                "image_urls": all_image_urls,
                "image_paths": [str(path) for path in all_image_paths],
                "category": settings.toutiao_category,
                "account": account_name or "default",
                "created_at": datetime.now().isoformat(),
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
        image_urls=all_image_urls,
        image_paths=all_image_paths,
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


def _prepare_draft_image_pairs(
    settings: Settings,
    topic_id: str,
    image_urls: list[str],
    image_paths: list[Path],
) -> list[tuple[str, Path]]:
    pairs: list[tuple[str, Path]] = []
    seen_hashes: set[str] = set()
    seen_urls: set[str] = set()

    for index, url in enumerate(image_urls):
        if not url or not url.startswith(("http://", "https://")):
            continue
        path = image_paths[index] if index < len(image_paths) else None
        if not path or not path.exists():
            path = _download_draft_image(settings, topic_id, url, index)
        if not path or not path.exists() or not _is_draft_image_suitable(path):
            continue
        content_hash = _file_sha256(path)
        if content_hash and content_hash in seen_hashes:
            print(f"DEBUG: 草稿图片内容重复，已跳过 {path.name}", flush=True)
            continue
        if url in seen_urls:
            continue
        seen_urls.add(url)
        if content_hash:
            seen_hashes.add(content_hash)
        pairs.append((url, path.resolve()))

    return pairs


def _download_draft_image(settings: Settings, topic_id: str, url: str, index: int) -> Path | None:
    images_dir = settings.output_dir / "drafts" / "images" / topic_id
    images_dir.mkdir(parents=True, exist_ok=True)
    try:
        # 对原 URL 进行多平台原图还原清洗
        cleaned_url = clean_image_url(url)
        response = requests.get(
            cleaned_url,
            timeout=settings.article_timeout_seconds,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Referer": get_referer_by_url(cleaned_url),
            },
        )
        response.raise_for_status()
        suffix = _guess_image_suffix(cleaned_url, response.headers.get("Content-Type", ""))
        path = images_dir / f"draft_img_{index + 1:02d}{suffix}"
        path.write_bytes(response.content)
        return path.resolve()
    except Exception as exc:
        print(f"DEBUG: 草稿图片下载失败 {url[:60]}: {exc}", flush=True)
        return None


def _is_draft_image_suitable(path: Path) -> bool:
    try:
        with Image.open(path) as img:
            width, height = img.size
        # 优化限制：如果是极端细长的表情包或者极其小的缩略图则抛弃
        if width < 452 or height < 316:
            print(f"DEBUG: 草稿图片尺寸太小，已剔除 {path.name} ({width}x{height})", flush=True)
            path.unlink(missing_ok=True)
            return False
        return True
    except Exception as exc:
        print(f"DEBUG: 草稿图片无法识别，已剔除 {path.name}: {exc}", flush=True)
        path.unlink(missing_ok=True)
        return False


def _guess_image_suffix(url: str, content_type: str) -> str:
    suffix = Path(urlparse(url).path).suffix.lower()
    if suffix in {".jpg", ".jpeg", ".png", ".webp"}:
        return suffix
    guessed = mimetypes.guess_extension(content_type.split(";")[0].strip())
    if guessed in {".jpe"}:
        return ".jpg"
    return guessed if guessed in {".jpg", ".jpeg", ".png", ".webp"} else ".jpg"


def _file_sha256(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except Exception:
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


def _distribute_images_in_body(body: str, image_urls: list[str]) -> str:
    """将图片均匀地插入到 Markdown 段落中"""
    if not image_urls:
        return body
    
    # 如果正文里已经有图片语法了，说明 AI 已经保留了图，我们就不暴力插了
    if "![" in body or "<img" in body:
        return body
        
    paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
    if not paragraphs:
        return body
        
    # 计算插入间隔 (比如每隔 2-3 个段落插一张)
    num_imgs = len(image_urls)
    num_paras = len(paragraphs)
    interval = max(1, num_paras // (num_imgs + 1))
    
    new_paragraphs = []
    img_idx = 0
    
    for i, para in enumerate(paragraphs):
        new_paragraphs.append(para)
        # 在指定间隔处插入一张图
        if (i + 1) % interval == 0 and img_idx < num_imgs:
            new_paragraphs.append(f"![image]({image_urls[img_idx]})")
            img_idx += 1
            
    # 如果还有剩下的图，全怼在末尾（作为兜底）
    while img_idx < num_imgs:
        new_paragraphs.append(f"![image]({image_urls[img_idx]})")
        img_idx += 1
        
    return "\n\n".join(new_paragraphs)


def _slugify(value: str) -> str:
    ascii_only = "".join(ch if ch.isascii() and ch.isalnum() else "-" for ch in value.strip().lower())
    compacted = "-".join(part for part in ascii_only.split("-") if part)
    if compacted:
        return compacted[:48]
    digest = hashlib.md5(value.encode("utf-8")).hexdigest()[:10]
    return f"draft-{digest}"
