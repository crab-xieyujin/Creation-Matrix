from __future__ import annotations

import json
import hashlib
import mimetypes
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from PIL import Image
from duckduckgo_search import DDGS

from .config import Settings
from .models import Article, Topic


def fetch_article_from_url(
    settings: Settings,
    url: str,
    fallback_title: str | None = None,
    topic: "Topic | None" = None,
) -> Article:
    """抓取单篇文章。topic 若传入，会写进 article.json 的 topic 字段，实现话题→原文强绑定。"""
    _assert_allowed_source(settings, url)
    # 构造默认 topic_data（若未传 topic，用 URL 和 fallback_title 推导）
    if topic is not None:
        topic_data: dict = {
            "title": topic.title,
            "hot": topic.hot,
            "url": topic.url,
            "cover": topic.cover,
            "source": topic.source,
        }
    else:
        topic_data = {}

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
        fallback_title=fallback_title,
        topic_data=topic_data,
    )
    if _should_use_dynamic_page(article, url):
        dynamic_article = _fetch_article_from_dynamic_page(
            settings, url, fallback_title, topic_data=topic_data
        )
        if dynamic_article.body_text.strip():
            return dynamic_article
    return article


def fetch_article_from_topic(settings: Settings, topic: "Topic") -> Article:
    """按话题对象抓取原文，同时把话题信息写入 article.json，实现强绑定。"""
    if not topic.url:
        raise ValueError("这个热点没有详情链接，无法抓取文章。")
    return fetch_article_from_url(settings, topic.url, fallback_title=topic.title, topic=topic)


def parse_article_html(
    settings: Settings,
    url: str,
    html: str,
    output_dir: Path,
    fallback_title: str | None = None,
    topic_data: dict | None = None,
) -> Article:
    """解析 HTML 并保存原文。topic_data 若传入，写进 article.json 的 topic 字段。"""
    soup = BeautifulSoup(html, "html.parser")
    title = _pick_title(soup)

    # 当提取的网页标题是通用/无效名称时，若有 fallback_title 则选用
    if (not title or title in (
        "今日头条", "今日头条 - 安全验证", "今日头条-安全验证",
        "头条热榜", "未命名文章", "安全验证", "抖音", "抖音安全验证"
    )) and fallback_title:
        title = fallback_title

    summary = _pick_summary(soup)
    content_root = _pick_content_root(soup)
    body_markdown, body_text = _extract_body(content_root)
    image_urls_raw = _extract_image_urls(content_root, url)
    article_dir = _article_dir(output_dir, title or "article")

    # 下载并校验原图
    image_pairs = _download_images(image_urls_raw, article_dir / "images", settings)

    # 原文有多少图就用多少图；但如果一张图都没有，必须兜底 1 张作为封面
    if not image_pairs:
        print("警告：原文无有效配图，启动互联网搜图兜底获取封面...", flush=True)
        fallback_paths = _search_fallback_images(title or "热点新闻", 1, article_dir / "images", settings)
        for p in fallback_paths:
            image_pairs.append((f"https://fallback.images/{p.name}", p))

    image_pairs = _dedupe_image_pairs(image_pairs)
    final_urls = [pair[0] for pair in image_pairs]
    final_paths = [pair[1] for pair in image_pairs]

    markdown_path = article_dir / "article.md"
    metadata_path = article_dir / "article.json"
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(body_markdown.strip() + "\n", encoding="utf-8")

    # 若没传话题，用文章自身 title/url 构造最小 topic（保证字段始终存在）
    resolved_topic = topic_data or {"title": title or fallback_title or "", "url": url, "source": "manual"}

    metadata_path.write_text(
        json.dumps(
            {
                "url": url,
                "title": title,
                "summary": summary,
                "topic": resolved_topic,          # ← 话题绑定，核心字段
                "body_markdown": body_markdown,
                "body_text": body_text,
                "image_urls": final_urls,
                "image_paths": [str(path) for path in final_paths],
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
        image_urls=final_urls,
        image_paths=final_paths,
        markdown_path=markdown_path,
        metadata_path=metadata_path,
        topic_raw=resolved_topic,
    )


def load_article(path: Path) -> Article:
    payload = json.loads(path.read_text(encoding="utf-8"))
    # 兼容旧 article.json（无 topic 字段）：用文章自身 title/url 兜底
    topic_raw = payload.get("topic") or {
        "title": payload.get("title", ""),
        "url": payload.get("url", ""),
        "source": "manual",
    }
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
        topic_raw=topic_raw,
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
    seen: set[str] = set()

    def add_url(candidate: str) -> None:
        candidate = (candidate or "").strip()
        # 还原 HTML 实体编码（&amp; → &），确保签名参数完整
        candidate = candidate.replace("&amp;", "&")
        if not candidate or candidate.startswith("data:image"):
            return
        
        # 过滤 UI 资源、Logo、头像等非文章配图
        lower_url = candidate.lower()
        if any(keyword in lower_url for keyword in ("logo", "avatar", "favicon", "icon", "loading", "sprite", "ttfe", "/static/")):
            return
            
        for raw in _split_image_candidates(candidate):
            # 还原 srcset 中可能残留的 &amp;
            raw = raw.replace("&amp;", "&")
            absolute = urljoin(base_url, raw)
            if absolute and absolute not in seen:
                seen.add(absolute)
                image_urls.append(absolute)
            cleaned = _clean_image_url(absolute)  # 基于完整 absolute URL 清洗，而非 raw 片段
            if cleaned and cleaned != absolute and cleaned not in seen:
                seen.add(cleaned)
                image_urls.append(cleaned)

    # 针对头条的图集和长文，把常见懒加载、srcset 和内联 JSON 里的图片都扫一遍。
    for image in root.find_all("img"):
        for attr in (
            "data-src",
            "data-lazy-src",
            "data-actualsrc",
            "data-original",
            "data-original-src",
            "data-img-url",
            "data-url",
            "src",
            "srcset",
            "data-srcset",
        ):
            add_url(image.get(attr, ""))

    # 从原始 HTML 字符串中用正则捞签名图片（含 x-signature 参数的完整链接）
    raw_html = str(root)
    for match in re.finditer(
        r'https?://[^\s\'"<>]+?(?:jpg|jpeg|png|webp|gif)(?:[^\s\'"<>]*)?',
        raw_html,
        flags=re.IGNORECASE,
    ):
        url_candidate = match.group(0).replace("\\/", "/").replace("&amp;", "&")
        # 过滤掉明显的 CDN 缩略图规格（不含签名的才清洗）
        add_url(url_candidate)
    return image_urls


def _split_image_candidates(value: str) -> list[str]:
    if not value:
        return []
    if "," not in value:
        return [value.split()[0]]
    candidates: list[str] = []
    for part in value.split(","):
        item = part.strip().split()[0] if part.strip() else ""
        if item:
            candidates.append(item)
    return candidates


def _clean_image_url(url: str) -> str:
    """剥离 CDN 裁剪和水印参数，获取高清原图"""
    import re
    # ⚠️ 带 x-signature 签名的头条私有链接：完整保留，任何参数都不能动！
    # 包括域名含 -sign. 的，以及参数中含 x-signature= 的
    if "-sign.toutiaoimg" in url or "x-signature=" in url or "x-expires=" in url:
        return url
    # 针对头条/字节系普通 CDN (byteimg.com 或 toutiaoimg.com 等)
    if "pstatp.com" in url or "byteimg.com" in url or "toutiaoimg.com" in url or "toutiaoimg.cn" in url:
        url = re.sub(r"p\d+\.pstatp\.com", "p3.toutiaoimg.com", url)
        url = re.sub(r"p\d+\.toutiaoimg\.(com|cn)", "p3.toutiaoimg.com", url)
        # 去掉图片 CDN 的裁剪/水印 spec（波浪线后的参数），但只针对非签名链接
        if "~" in url:
            url = re.sub(r"~.*$", "", url)
        if "?" in url:
            url = url.split("?")[0]
    # 针对通用 CDN 参数 (w=...&h=... 或 image_size=...)
    url = re.sub(r"[?&](w|h|width|height|image_size|x-oss-process)=[^&]*", "", url)
    return url


def _crop_bottom_watermark(image_path: Path) -> None:
    """物理裁剪图片底部 6% 的高度，以自动擦除头条的像素水印，同时避开 GIF 动图以防帧损坏。"""
    try:
        if image_path.suffix.lower() == ".gif":
            return
        
        with Image.open(image_path) as img:
            if getattr(img, "is_animated", False):
                return
            
            width, height = img.size
            if width <= 0 or height <= 0:
                return
            
            # 计算裁剪高度：裁掉底部 6%，保留 94%
            crop_height = int(height * 0.94)
            if crop_height < 100:  # 保护过小的图片不被过度裁剪
                return
            
            box = (0, 0, width, crop_height)
            cropped_img = img.crop(box)
            cropped_img.save(image_path, format=img.format)
            print(f"DEBUG: 成功物理裁剪图片 {image_path.name}，新尺寸 {width}x{crop_height} (原 {width}x{height})", flush=True)
    except Exception as e:
        print(f"DEBUG: 裁剪图片 {image_path.name} 失败: {e}", flush=True)


def _is_image_suitable(path: Path) -> bool:
    """校验图片尺寸是否满足头条基本要求 (最小 452x316)"""
    try:
        with Image.open(path) as img:
            width, height = img.size
            # 头条官方红线：452x316；推荐：672x462
            if width < 452 or height < 316:
                print(f"DEBUG: 图片 {path.name} 尺寸太小 ({width}x{height})，已剔除", flush=True)
                return False
            # 简单水印检测启发式：如果边缘对比度极其异常（待实现，先做尺寸）
            return True
    except Exception as e:
        print(f"DEBUG: 无法校验图片 {path.name}: {e}", flush=True)
        return False


def _search_baidu_fallback_images(query: str, count: int, images_dir: Path) -> list[Path]:
    """当 DuckDuckGo 被屏蔽或限制时，自动降级到百度图片搜索获取高质量中文配图"""
    print(f"正在启动百度图片搜索引擎进行高清补位: '{query}'...", flush=True)
    downloaded: list[Path] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://image.baidu.com/search/index"
    }
    import urllib.parse
    encoded_query = urllib.parse.quote(query)
    url = f"https://image.baidu.com/search/acjson?tn=resultjson_com&ipn=rj&ct=201326592&fp=result&queryWord={encoded_query}&cl=2&lm=-1&ie=utf-8&oe=utf-8&st=-1&ic=0&word={encoded_query}&face=0&istype=2&nc=1&pn=1&rn=30"
    try:
        session = requests.Session()
        session.headers.update(headers)
        # 预访百度主页，初始化会话 Cookie 绕过反爬限制
        try:
            session.get("https://image.baidu.com/", timeout=5)
        except Exception:
            pass
            
        resp = session.get(url, timeout=10)
        resp.raise_for_status()
        try:
            data = resp.json()
        except Exception:
            import re
            cleaned_text = re.sub(r'\\x[0-9a-fA-F]{2}', '', resp.text)
            data = json.loads(cleaned_text)
            
        items = data.get("data", [])
        for item in items:
            if len(downloaded) >= count:
                break
            img_url = item.get("middleURL") or item.get("hoverURL") or item.get("objURL") or item.get("thumbURL")
            if not img_url or not img_url.startswith("http"):
                continue
                
            try:
                img_resp = session.get(img_url, timeout=10)
                img_resp.raise_for_status()
                
                suffix = _guess_suffix(img_url, img_resp.headers.get("Content-Type", ""))
                path = images_dir / f"fallback_baidu_{len(downloaded)+1}{suffix}"
                path.write_bytes(img_resp.content)
                
                if _is_image_suitable(path):
                    downloaded.append(path.resolve())
                    print(f"  成功获取百度高清配图: {img_url[:60]}...", flush=True)
                else:
                    path.unlink(missing_ok=True)
            except Exception:
                continue
    except Exception as e:
        print(f"百度图片补位异常: {e}", flush=True)
    return downloaded


def _search_fallback_images(query: str, count: int, images_dir: Path, settings: Settings) -> list[Path]:
    """当原图不足时，从互联网搜索高清大图补位"""
    print(f"正在为关键词 '{query}' 搜索互联网图片补位...", flush=True)
    downloaded: list[Path] = []
    try:
        with DDGS() as ddgs:
            # 加上 size='large' 权重，增加高清几率
            results = list(ddgs.images(query, region="wt-wt", safesearch="off", size="Large", max_results=count * 3))
            
            for i, res in enumerate(results):
                if len(downloaded) >= count:
                    break
                url = res.get("image")
                if not url:
                    continue
                
                try:
                    resp = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
                    resp.raise_for_status()
                    
                    suffix = _guess_suffix(url, resp.headers.get("Content-Type", ""))
                    path = images_dir / f"fallback_{len(downloaded)+1}{suffix}"
                    path.write_bytes(resp.content)
                    
                    if _is_image_suitable(path):
                        downloaded.append(path.resolve())
                        print(f"成功获取补位大图: {url[:60]}...", flush=True)
                    else:
                        path.unlink(missing_ok=True)
                except Exception:
                    continue
    except Exception as e:
        print(f"互联网搜图异常: {e}", flush=True)
        
    # 核心增强：如果 DDG 搜图失败（如遭遇 403 频控），自动启动百度图片搜索作为高强度中文兜底
    if len(downloaded) < count:
        needed = count - len(downloaded)
        baidu_downloaded = _search_baidu_fallback_images(query, needed, images_dir)
        downloaded.extend(baidu_downloaded)
        
    return downloaded


def _download_images(image_urls: list[str], images_dir: Path, settings: Settings) -> list[tuple[str, Path]]:
    images_dir.mkdir(parents=True, exist_ok=True)
    results: list[tuple[str, Path]] = []
    
    # 记录已经处理过的 URL，防止重复下载（以规范化后的 URL 去重）
    processed_urls: set[str] = set()
    
    for i, image_url in enumerate(image_urls):
        # 规范化：还原可能残留的 HTML 实体
        image_url = image_url.replace("&amp;", "&")
        if image_url in processed_urls:
            continue
        processed_urls.add(image_url)
        
        try:
            # 为带签名的头条图片构造正确的 Referer（必须带完整文章 path，否则签名校验失败）
            if "x-signature=" in image_url or "-sign.toutiaoimg" in image_url:
                referer = "https://www.toutiao.com/"
            else:
                referer = "https://www.toutiao.com/"
            
            response = requests.get(
                image_url,
                timeout=settings.article_timeout_seconds,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                    "Referer": referer,
                    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
                    "Accept-Language": "zh-CN,zh;q=0.9",
                    "sec-ch-ua": '"Chromium";v="124", "Google Chrome";v="124", "Not-A.Brand";v="99"',
                    "sec-fetch-dest": "image",
                    "sec-fetch-mode": "no-cors",
                    "sec-fetch-site": "cross-site",
                },
            )
            response.raise_for_status()
            
            suffix = _guess_suffix(image_url, response.headers.get("Content-Type", ""))
            path = images_dir / f"orig_{i+1:02d}{suffix}"
            path.write_bytes(response.content)
            
            # 物理裁剪底部 6% 的高度以自动擦除头条像素水印
            _crop_bottom_watermark(path)
            
            # 只有尺寸合格的才留下
            if _is_image_suitable(path):
                results.append((image_url, path.resolve()))
                print(f"DEBUG: 图片下载成功 orig_{i+1:02d}{suffix} ({response.headers.get('Content-Length', '?')} bytes)", flush=True)
            else:
                path.unlink(missing_ok=True)
        except Exception as e:
            print(f"DEBUG: 下载图片失败 {image_url[:80]}: {e}", flush=True)
            continue
            
    return results


def _dedupe_image_pairs(image_pairs: list[tuple[str, Path]]) -> list[tuple[str, Path]]:
    results: list[tuple[str, Path]] = []
    seen_urls: set[str] = set()
    seen_hashes: set[str] = set()
    for image_url, path in image_pairs:
        normalized_url = image_url.strip()
        if normalized_url in seen_urls:
            continue
        content_hash = _image_content_hash(path)
        if content_hash and content_hash in seen_hashes:
            print(f"DEBUG: 图片内容重复，已跳过 {path.name}", flush=True)
            continue
        seen_urls.add(normalized_url)
        if content_hash:
            seen_hashes.add(content_hash)
        results.append((image_url, path))
    return results


def _image_content_hash(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except Exception:
        return ""


def _guess_suffix(image_url: str, content_type: str) -> str:
    path_suffix = Path(urlparse(image_url).path).suffix.lower()
    if path_suffix in {".jpg", ".jpeg", ".png", ".gif", ".webp"}:
        return path_suffix
    guessed = mimetypes.guess_extension(content_type.split(";")[0].strip())
    return guessed or ".bin"


def _article_dir(output_dir: Path, title: str) -> Path:
    safe = "".join(ch if ch.isalnum() else "-" for ch in title.strip())
    safe = "-".join(part for part in safe.split("-") if part)[:48]
    if not safe:
        import hashlib
        safe = "article-" + hashlib.md5(title.encode("utf-8")).hexdigest()[:10]
    return output_dir / "articles" / safe


def _should_use_dynamic_page(article: Article, url: str) -> bool:
    # 如果正文是空的，或者一张真图都没薅到（只有兜底图），那基本就是碰到懒加载的硬骨头了，必须开动态
    if not article.body_text.strip():
        return True
        
    has_real_images = any(not img_url.startswith("https://fallback.images/") for img_url in article.image_urls)
    if not has_real_images:
        return True
        
    return "toutiao.com/trending/" in url or article.title in {"今日头条", "头条热榜", "未命名文章"}


def _fetch_article_from_dynamic_page(
    settings: Settings,
    url: str,
    fallback_title: str | None = None,
    topic_data: dict | None = None,
) -> Article:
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
        
        # 针对头条的长文大坑：更暴力地寻找并点击“展开全文”
        print("正在尝试暴力破解‘展开全文’...")
        try:
            # 1. 尝试所有可能的文本 and class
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
            
        # 最后截一张“展开后”的实况图，い防万一
        print("记录展开后的页面实况...")
        page.screenshot(path=str(settings.output_dir / "debug-expanded.png"), full_page=False)
            
        # 核心改进：强制模拟滚动，把懒加载的内容全“骗”出来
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
        if (not title or title in ("今日头条", "今日头条 - 安全验证", "今日头条-安全验证", "头条热榜", "未命名文章", "安全验证", "抖音", "抖音安全验证")) and fallback_title:
            title = fallback_title
            
        html = page.content()
        visible_text = page.locator("body").inner_text(timeout=10_000)
        browser.close()

    soup = BeautifulSoup(html, "html.parser")
    content_root = _pick_content_root(soup)
    image_urls_raw = _extract_image_urls(content_root, url)
    article_dir = _article_dir(settings.output_dir, title or "article")
    
    # 核心改进：下载并校验原图
    image_pairs = _download_images(image_urls_raw, article_dir / "images", settings)
    
    # 原文有多少图就用多少图，不再强行凑 3 张；但如果一张图都没有，必须兜底 1 张作为封面
    if not image_pairs:
        print("警告：动态页面无有效配图，启动互联网搜图兜底获取封面...", flush=True)
        fallback_paths = _search_fallback_images(title or "热点新闻", 1, article_dir / "images", settings)
        for p in fallback_paths:
            image_pairs.append((f"https://fallback.images/{p.name}", p))
            
    image_pairs = _dedupe_image_pairs(image_pairs)
    final_urls = [pair[0] for pair in image_pairs]
    final_paths = [pair[1] for pair in image_pairs]
    summary, body_markdown, body_text = _extract_dynamic_text(title, visible_text)

    # 若没传话题，用文章自身 title/url 构造最小 topic
    resolved_topic = topic_data or {"title": title or fallback_title or "", "url": url, "source": "manual"}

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
                "topic": resolved_topic,          # ← 话题绑定字段
                "body_markdown": body_markdown,
                "body_text": body_text,
                "image_urls": final_urls,
                "image_paths": [str(path) for path in final_paths],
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
        image_urls=final_urls,
        image_paths=final_paths,
        markdown_path=markdown_path,
        metadata_path=metadata_path,
        topic_raw=resolved_topic,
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
