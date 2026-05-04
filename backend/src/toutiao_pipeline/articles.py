from __future__ import annotations

import json
import mimetypes
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from .config import Settings
from .models import Article, Topic


def fetch_article_from_url(settings: Settings, url: str) -> Article:
    _assert_allowed_source(settings, url)
    response = requests.get(
        url,
        timeout=settings.article_timeout_seconds,
        headers={"User-Agent": "Mozilla/5.0 ToutiaoPipeline/0.1"},
    )
    response.raise_for_status()
    article = parse_article_html(
        settings=settings,
        url=url,
        html=response.text,
        output_dir=settings.output_dir,
    )
    if _should_use_dynamic_page(article, url):
        dynamic_article = _fetch_article_from_dynamic_page(settings, url)
        if dynamic_article.body_text.strip():
            return dynamic_article
    return article


def fetch_article_from_topic(settings: Settings, topic: Topic) -> Article:
    if not topic.url:
        raise ValueError("这个热点没有详情链接，无法抓取文章。")
    return fetch_article_from_url(settings, topic.url)


def parse_article_html(
    settings: Settings,
    url: str,
    html: str,
    output_dir: Path,
) -> Article:
    soup = BeautifulSoup(html, "html.parser")
    title = _pick_title(soup)
    summary = _pick_summary(soup)
    content_root = _pick_content_root(soup)
    body_markdown, body_text = _extract_body(content_root)
    image_urls = _extract_image_urls(content_root, url)
    article_dir = _article_dir(output_dir, title or "article")
    image_paths = _download_images(image_urls, article_dir / "images", settings)

    markdown_path = article_dir / "article.md"
    metadata_path = article_dir / "article.json"
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(body_markdown.strip() + "\n", encoding="utf-8")
    metadata_path.write_text(
        json.dumps(
            {
                "url": url,
                "title": title,
                "summary": summary,
                "body_markdown": body_markdown,
                "body_text": body_text,
                "image_urls": image_urls,
                "image_paths": [str(path) for path in image_paths],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return Article(
        url=url,
        title=title,
        summary=summary,
        body_markdown=body_markdown,
        body_text=body_text,
        image_urls=image_urls,
        image_paths=image_paths,
        markdown_path=markdown_path,
        metadata_path=metadata_path,
    )


def load_article(path: Path) -> Article:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return Article(
        url=payload["url"],
        title=payload["title"],
        summary=payload["summary"],
        body_markdown=payload["body_markdown"],
        body_text=payload["body_text"],
        image_urls=list(payload.get("image_urls", [])),
        image_paths=[Path(item) for item in payload.get("image_paths", [])],
        markdown_path=path.with_suffix(".md"),
        metadata_path=path,
    )


def _assert_allowed_source(settings: Settings, url: str) -> None:
    domain = (urlparse(url).hostname or "").lower()
    allowlist = settings.article_source_allowlist or ["toutiao.com"]
    if not any(domain == allowed or domain.endswith(f".{allowed}") for allowed in allowlist):
        allowed = ", ".join(allowlist)
        raise RuntimeError(f"来源域名 {domain} 不在允许列表中，可用域名: {allowed}")


def _pick_title(soup: BeautifulSoup) -> str:
    for selector in (
        "meta[property='og:title']",
        "meta[name='twitter:title']",
        "h1",
        "title",
    ):
        node = soup.select_one(selector)
        if node is None:
            continue
        if node.name == "meta":
            value = node.get("content", "").strip()
        else:
            value = node.get_text(" ", strip=True)
        if value:
            return value
    return "未命名文章"


def _pick_summary(soup: BeautifulSoup) -> str:
    for selector in (
        "meta[name='description']",
        "meta[property='og:description']",
    ):
        node = soup.select_one(selector)
        if node is not None:
            value = node.get("content", "").strip()
            if value:
                return value[:180]
    return ""


def _pick_content_root(soup: BeautifulSoup) -> BeautifulSoup:
    for selector in ("article", "main", "[role='main']", ".article", ".post", ".content", "#content"):
        node = soup.select_one(selector)
        if node is not None:
            return node
    return soup.body or soup


def _extract_body(root: BeautifulSoup) -> tuple[str, str]:
    lines_markdown: list[str] = []
    lines_text: list[str] = []
    for node in root.find_all(["h1", "h2", "h3", "p", "li", "blockquote"]):
        text = node.get_text(" ", strip=True)
        if not text:
            continue
        if node.name == "h1":
            line = f"# {text}"
        elif node.name == "h2":
            line = f"## {text}"
        elif node.name == "h3":
            line = f"### {text}"
        elif node.name == "li":
            line = f"- {text}"
        elif node.name == "blockquote":
            line = f"> {text}"
        else:
            line = text
        lines_markdown.append(line)
        lines_text.append(text)
    markdown_text = "\n\n".join(lines_markdown).strip()
    text_content = "\n".join(lines_text).strip()
    return markdown_text, text_content


def _extract_image_urls(root: BeautifulSoup, base_url: str) -> list[str]:
    image_urls: list[str] = []
    # 哥，针对头条的图集和长文，我们得把所有可能的图片属性都扫一遍
    for image in root.find_all("img"):
        candidate = (
            image.get("data-src")
            or image.get("data-lazy-src")
            or image.get("data-actualsrc")
            or image.get("src")
            or image.get("data-original")
            or ""
        ).strip()
        if not candidate or candidate.startswith("data:image"):
            continue
        absolute = urljoin(base_url, candidate)
        if absolute not in image_urls:
            image_urls.append(absolute)
    return image_urls


def _download_images(image_urls: list[str], images_dir: Path, settings: Settings) -> list[Path]:
    images_dir.mkdir(parents=True, exist_ok=True)
    downloaded: list[Path] = []
    for index, image_url in enumerate(image_urls, start=1):
        try:
            response = requests.get(
                image_url,
                timeout=settings.article_timeout_seconds,
                headers={"User-Agent": "Mozilla/5.0 ToutiaoPipeline/0.1"},
            )
            response.raise_for_status()
        except requests.RequestException:
            continue
        suffix = _guess_suffix(image_url, response.headers.get("Content-Type", ""))
        path = images_dir / f"{index:02d}{suffix}"
        path.write_bytes(response.content)
        downloaded.append(path.resolve())
    return downloaded


def _guess_suffix(image_url: str, content_type: str) -> str:
    path_suffix = Path(urlparse(image_url).path).suffix.lower()
    if path_suffix in {".jpg", ".jpeg", ".png", ".gif", ".webp"}:
        return path_suffix
    guessed = mimetypes.guess_extension(content_type.split(";")[0].strip())
    return guessed or ".bin"


def _article_dir(output_dir: Path, title: str) -> Path:
    safe = "".join(ch if ch.isascii() and ch.isalnum() else "-" for ch in title.lower())
    safe = "-".join(part for part in safe.split("-") if part)[:48] or "article"
    return output_dir / "articles" / safe


def _should_use_dynamic_page(article: Article, url: str) -> bool:
    # 哥，如果正文是空的，或者一张图都没薅到，那基本就是碰到懒加载的硬骨头了，必须开动态
    if not article.body_text.strip() or not article.image_urls:
        return True
    return "toutiao.com/trending/" in url or article.title in {"今日头条", "头条热榜", "未命名文章"}


def _fetch_article_from_dynamic_page(settings: Settings, url: str) -> Article:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return Article(
            url=url,
            title="今日头条",
            summary="",
            body_markdown="",
            body_text="",
            image_urls=[],
            image_paths=[],
            markdown_path=settings.output_dir / "articles" / "article" / "article.md",
            metadata_path=settings.output_dir / "articles" / "article" / "article.json",
        )

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=90_000)
        page.wait_for_timeout(3000)
        
        # 哥，针对头条的长文大坑：更暴力地寻找并点击“展开全文”
        print("正在尝试暴力破解‘展开全文’...")
        try:
            # 1. 尝试所有可能的文本和 class
            for text in ["展开阅读全文", "展开全文", "查看更多", "展开"]:
                try:
                    btns = page.get_by_text(text, exact=False).all()
                    for btn in btns:
                        if btn.is_visible():
                            btn.click()
                            print(f"强力点击了‘{text}’按钮")
                            page.wait_for_timeout(2000) # 点完等两秒，让内容飞出来
                except Exception:
                    continue
        except Exception:
            pass
            
        # 哥，最后截一张“展开后”的实况图，以防万一
        print("记录展开后的页面实况...")
        page.screenshot(path=str(settings.output_dir / "debug-expanded.png"), full_page=False)
            
        # 哥，核心改进：强制模拟滚动，把懒加载的内容全“骗”出来
        print("正在深度扫描页面，模拟滚动以加载所有图文内容...")
        try:
            page.evaluate("""
                async () => {
                    await new Promise((resolve) => {
                        let totalHeight = 0;
                        let distance = 300;
                        let timer = setInterval(() => {
                            let scrollHeight = document.body.scrollHeight;
                            window.scrollBy(0, distance);
                            totalHeight += distance;
                            if(totalHeight >= scrollHeight || totalHeight > 10000){
                                clearInterval(timer);
                                resolve();
                            }
                        }, 150);
                    });
                }
            """)
        except Exception as e:
            print(f"滚动过程中出现微小波动（已跳过）: {e}")
            
        page.wait_for_timeout(2000) # 给图片渲染一点缓冲时间
        
        title = page.title().strip() or "今日头条"
        html = page.content()
        visible_text = page.locator("body").inner_text(timeout=10_000)
        browser.close()

    soup = BeautifulSoup(html, "html.parser")
    content_root = _pick_content_root(soup)
    image_urls = _extract_image_urls(content_root, url)
    article_dir = _article_dir(settings.output_dir, title or "article")
    image_paths = _download_images(image_urls, article_dir / "images", settings)
    summary, body_markdown, body_text = _extract_dynamic_text(title, visible_text)

    markdown_path = article_dir / "article.md"
    metadata_path = article_dir / "article.json"
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(body_markdown.strip() + "\n", encoding="utf-8")
    metadata_path.write_text(
        json.dumps(
            {
                "url": url,
                "title": title,
                "summary": summary,
                "body_markdown": body_markdown,
                "body_text": body_text,
                "image_urls": image_urls,
                "image_paths": [str(path) for path in image_paths],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return Article(
        url=url,
        title=title,
        summary=summary,
        body_markdown=body_markdown,
        body_text=body_text,
        image_urls=image_urls,
        image_paths=image_paths,
        markdown_path=markdown_path,
        metadata_path=metadata_path,
    )


def _extract_dynamic_text(title: str, visible_text: str) -> tuple[str, str, str]:
    lines = [line.strip() for line in visible_text.splitlines()]
    lines = [line for line in lines if line]

    start_index = 0
    for marker in ("事件详情", "相关内容"):
        if marker in lines:
            start_index = max(start_index, lines.index(marker) + 1)
    end_index = len(lines)
    for marker in ("查看更多", "网友讨论", "头条热榜", "首页", "反馈", "下载"):
        if marker in lines[start_index:]:
            end_index = min(end_index, lines.index(marker))

    content_lines = lines[start_index:end_index]
    content_lines = [line for line in content_lines if len(line) > 6]
    if not content_lines:
        content_lines = [line for line in lines if len(line) > 10][:20]

    summary = content_lines[0][:180] if content_lines else ""
    markdown_lines = []
    body_lines = []
    for index, line in enumerate(content_lines):
        if index == 0:
            markdown_lines.append(f"## {line}")
        else:
            markdown_lines.append(line)
        body_lines.append(line)
    body_markdown = "\n\n".join(markdown_lines).strip()
    body_text = "\n".join(body_lines).strip()
    return summary, body_markdown, body_text
