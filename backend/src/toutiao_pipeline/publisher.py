from __future__ import annotations

import json
import hashlib
from dataclasses import dataclass
from datetime import datetime
from html import unescape
from pathlib import Path
from typing import Any

from PIL import Image

from .ai_label import strip_ai_visible_label_markdown
from .config import Settings, ToutiaoAccount
from .formatter import markdown_to_html, markdown_to_plain_text

_TITLE_SELECTORS = [
    ".title-input textarea",
    ".title-input [contenteditable='true']",
    "[class*='title'] textarea",
    "[class*='title'] [contenteditable='true']",
    "textarea[placeholder*='鏍囬']",
    "input[placeholder*='鏍囬']",
    "div[data-placeholder*='鏍囬']",
    "[contenteditable='true'][data-placeholder*='鏍囬']",
]

_BODY_SELECTORS = [
    ".ProseMirror",
    "[contenteditable='true'][role='textbox']",
    "[contenteditable='true']",
]


@dataclass(slots=True)
class PublishArtifacts:
    metadata_path: Path
    manual_dir: Path
    html_path: Path
    text_path: Path
    payload_path: Path


def load_draft_metadata(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def remove_draft_ai_visible_label(
    metadata: dict[str, Any],
    metadata_path: Path,
    settings: Settings,
) -> dict[str, Any]:
    body_markdown = str(metadata.get("body_markdown", ""))
    stripped_markdown = strip_ai_visible_label_markdown(body_markdown)
    if stripped_markdown != body_markdown:
        metadata["body_markdown"] = stripped_markdown
        metadata["body_html"] = markdown_to_html(stripped_markdown)
        metadata_path.write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    return metadata


def export_manual_publish_assets(
    settings: Settings,
    metadata_path: Path,
) -> PublishArtifacts:
    metadata = load_draft_metadata(metadata_path)
    metadata = remove_draft_ai_visible_label(metadata, metadata_path, settings)
    title = str(metadata["title"]).strip()
    body_markdown = str(metadata["body_markdown"]).strip()
    body_html = _build_publish_body_html(
        str(metadata.get("body_html", "")).strip(),
        metadata.get("image_urls", []),
    )
    summary = str(metadata.get("summary", "")).strip()

    _validate_publish_text(title, body_markdown)

    manual_dir = settings.output_dir / "manual_input"
    manual_dir.mkdir(parents=True, exist_ok=True)

    stem = metadata_path.stem
    html_path = manual_dir / f"{stem}.html"
    text_path = manual_dir / f"{stem}.txt"
    payload_path = manual_dir / f"{stem}.json"

    plain_text = markdown_to_plain_text(body_markdown)
    html_document = _build_manual_html_document(title, body_html)

    html_path.write_text(html_document, encoding="utf-8")
    text_path.write_text(plain_text + "\n", encoding="utf-8")
    payload_path.write_text(
        json.dumps(
            {
                "title": title,
                "summary": summary,
                "body_html_file": str(html_path),
                "body_text_file": str(text_path),
                "body_html": body_html,
                "body_text": plain_text,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return PublishArtifacts(
        metadata_path=metadata_path,
        manual_dir=manual_dir,
        html_path=html_path,
        text_path=text_path,
        payload_path=payload_path,
    )


def init_account_session(settings: Settings, account: ToutiaoAccount) -> None:
    import threading
    import time
    import sys

    # 在初始化模式下，强制使用有界面模式，方便用户登录
    with _launch_context(settings, account, headless=False) as context:
        page = context.new_page()
        page.goto(account.publish_url, wait_until="domcontentloaded")
        print(f"已打开账号 '{account.name}' 的发布页。")
        print("请在浏览器里完成登录，确认进入创作者后台。")
        print("提示：你可以随时关闭浏览器，或在终端按 Enter 结束。")

        # 状态共享
        state = {"done": False}

        def wait_for_input():
            try:
                # 只有在有 TTY 的情况下（比如手动运行 CLI）才尝试读取输入
                if sys.stdin.isatty():
                    input()
                else:
                    # 如果是在后台（API 调用），我们就在这里等，直到 state["done"] 被外界改变
                    while not state["done"]:
                        time.sleep(1)
            except (EOFError, KeyboardInterrupt):
                pass
            state["done"] = True

        # 起一个线程等回车或保持存活
        input_thread = threading.Thread(target=wait_for_input, daemon=True)
        input_thread.start()

        # 主循环等浏览器关闭或回车
        try:
            while not state["done"]:
                # 如果没有页面了，说明浏览器被关了
                if not context.pages:
                    break
                time.sleep(0.5)
        except KeyboardInterrupt:
            pass
        finally:
            state["done"] = True


def publish_draft(
    settings: Settings,
    metadata_path: Path,
    account: ToutiaoAccount,
) -> PublishArtifacts:
    metadata = load_draft_metadata(metadata_path)
    metadata = remove_draft_ai_visible_label(metadata, metadata_path, settings)
    title = str(metadata["title"]).strip()
    body_markdown = str(metadata["body_markdown"]).strip()
    body_html_source = str(metadata.get("body_html", "")).strip()
    summary = str(metadata.get("summary", "")).strip()
    tags = [str(item).strip() for item in metadata.get("tags", []) if str(item).strip()]
    category = str(metadata.get("category", settings.toutiao_category)).strip()
    _validate_publish_text(title, body_markdown)

    artifacts = export_manual_publish_assets(settings, metadata_path)
    
    image_pairs = _prepare_publish_image_pairs(
        metadata.get("image_urls", []),
        [Path(p) for p in metadata.get("image_paths", [])],
        settings,
    )
    image_urls = [url for url, _ in image_pairs]
    image_paths = [path for _, path in image_pairs]

    with _launch_context(settings, account, keep_open_on_error=True) as context:
        page = None
        try:
            page = context.new_page()
            page.goto(account.publish_url, wait_until="domcontentloaded")
            print(f"DEBUG: 页面已打开: {page.url}", flush=True)
            _save_debug_screenshot(page, "debug-after-goto")

            if settings.toutiao_wait_for_login:
                print("DEBUG: 等待 10 秒让登录态生效...", flush=True)
                page.wait_for_timeout(10_000)

            _ensure_publish_editor_ready(page, account.publish_url)
            _prepare_publish_page(page)
            _fill_title(page, title)
            
            # --- 核心改进：预上传图片并替换 URL ---
            print("正在预上传本地图片到头条 CDN...", flush=True)
            internal_url_map = _upload_images_and_get_internal_urls(page, image_paths, image_urls)
            internal_urls = [
                internal_url_map[url]
                for url in image_urls
                if url in internal_url_map
            ]
            body_html = _build_publish_body_html(
                _remove_existing_image_tags(body_html_source),
                internal_urls,
            )
            if internal_urls:
                print(f"成功获取 {len(internal_urls)} 张内部图片链接，将只使用平台内部图片发文。", flush=True)
            elif image_urls:
                print("警告：本地图片未能完成平台上传，本次发布将移除正文图片，避免外链提交异常。", flush=True)
            # ------------------------------------
            
            print(f"DEBUG: 当前页面标题: {page.title()}", flush=True)
            _save_debug_screenshot(page, "debug-after-wait")

            _fill_body(page, body_html, body_markdown)
            _fill_summary(page, summary)
            _fill_tags(page, tags)
            _fill_category(page, category)
            
            # 封面图逻辑保持稳健
            _set_publication_options(page, image_paths, no_cover=metadata.get("no_cover", False))
            
            _wait_for_autosave(page)

            if account.mode == "publish":
                # 这回咱们走“绝对稳健”路线：每个按钮一生只点一次
                print("正在执行终极稳健发布流程...")
                
                # 1. 清理浮层
                _dismiss_editor_overlays(page)
                page.wait_for_timeout(1000)
                
                # 2. 点击“预览并发布” (一生只点一次！)
                publish_btn = None
                for btn_text in ["预览并发布", "发布", "发表"]:
                    btn = page.locator(f"button:has-text('{btn_text}')").first
                    if btn.count() and btn.is_visible():
                        publish_btn = btn
                        break
                
                if publish_btn:
                    # 点之前先存下当前 URL
                    old_url = page.url
                    # 改用物理点击，这种点击更扎实，能触发网页的 React/Vue 监听器
                    publish_btn.click(force=True)
                    print("已物理点击‘预览并发布’。")
                    page.wait_for_timeout(2000)
                    
                    # 死等一会儿，看页面动不动
                    try:
                        # 如果按钮消失了，或者页面变了，说明生效了
                        page.wait_for_function(
                            f"() => window.location.href !== '{old_url}' || document.querySelector('button.publish-btn') === null",
                            timeout=5000
                        )
                    except Exception:
                        pass
                
                # 3. 处理可能出现的“确认发布”弹窗 (如果有的话，也只点一次)
                confirm_btn = None
                for btn_text in ["确认发布", "确认并发布", "确定", "提交"]:
                    btn = page.locator(f"button:has-text('{btn_text}')").first
                    if btn.count() and btn.is_visible():
                        confirm_btn = btn
                        break
                
                if confirm_btn:
                    confirm_btn.click(force=True)
                    print("已点击终极确认按钮。")
                    page.wait_for_timeout(2000)
                
                # 4. 这里咱们开启“静默观察模式”，哪怕等 15 秒，也绝不动手
                print("正在观察页面反馈，请稍候...")
                for _ in range(30): # 15 秒观察期
                    if "profile_v4/graphic/articles" in page.url:
                        print("检测到已跳回管理页，大捷！")
                        break
                    if page.get_by_text("提交成功", exact=False).count() > 0:
                        print("抓到‘提交成功’字样，收工！")
                        break
                    page.wait_for_timeout(500)
                
                _verify_and_screenshot_article_list(page)
            else:
                _save_draft_or_wait_for_autosave(page)

            try:
                page.wait_for_load_state("networkidle", timeout=15_000)
            except _playwright_timeout_error():
                pass
        except Exception:
            if page is not None:
                _save_debug_screenshot(page, "publish-error")
                _print_manual_debug_paths(artifacts)
                # input("浏览器已保留，排查完成后按 Enter 结束当前命令...")
            raise
        else:
            _save_debug_screenshot(page, "publish-success")
            _print_manual_debug_paths(artifacts)
            # input("页面已保留，方便继续确认结果；完成后按 Enter 结束当前命令...")

    return artifacts


def _launch_context(
    settings: Settings,
    account: ToutiaoAccount,
    *,
    keep_open_on_error: bool = False,
    headless: bool | None = None,
):
    if headless is None:
        headless = settings.toutiao_headless
    
    # 为每个账号计算一个固定的唯一调试端口 (10000-20000 之间)
    # 这样即使一个账号卡住了，也不会干扰另一个账号拉起
    port = 10000 + (int(hashlib.md5(account.name.encode()).hexdigest(), 16) % 10000)

    # --- 核心改进：清理文件锁，防止死锁 ---
    lock_files = [
        account.user_data_dir / "SingletonLock",
        account.user_data_dir / "lockfile",
        account.user_data_dir / "Default" / "Preferences.lock"
    ]
    for lock_file in lock_files:
        if lock_file.exists():
            try:
                lock_file.unlink(missing_ok=True)
            except Exception:
                # 如果删不掉，说明真有进程占着
                raise RuntimeError(f"账号目录被锁定，请确保已关闭账号 '{account.name}' 的所有浏览器窗口后再重试。")
    # ------------------------------------

    sync_playwright = _sync_playwright()
    playwright = sync_playwright().start()
    try:
        account.user_data_dir.mkdir(parents=True, exist_ok=True)
        context = _launch_persistent_browser_context(
            playwright,
            user_data_dir=account.user_data_dir,
            headless=headless,
            port=port,
        )
        return _ContextManager(
            playwright,
            context,
            keep_open_on_error=keep_open_on_error,
        )
    except Exception:
        playwright.stop()
        raise


def _launch_persistent_browser_context(playwright, *, user_data_dir: Path, headless: bool, port: int | None = None):
    launch_errors: list[str] = []
    launch_args = [
        "--disable-blink-features=AutomationControlled",
        "--no-sandbox",
        "--disable-setuid-sandbox",
    ]
    if port:
        launch_args.append(f"--remote-debugging-port={port}")

    print(f"DEBUG: 准备启动浏览器. 目录: {user_data_dir}, Headless: {headless}, Port: {port}", flush=True)
    
    launch_options = {
        "user_data_dir": str(user_data_dir),
        "headless": headless,
        "args": launch_args,
        "timeout": 30000, # 增加 30 秒硬超时，不准死等
    }
    for channel in ("chrome", "msedge", None):
        try:
            if channel is None:
                return playwright.chromium.launch_persistent_context(**launch_options)
            return playwright.chromium.launch_persistent_context(
                channel=channel,
                **launch_options,
            )
        except Exception as exc:
            # 如果是超时或者被占用，直接记录并尝试下一个
            launch_errors.append(f"{channel or 'chromium'}: {exc}")
    
    error_summary = " | ".join(launch_errors)
    if "is already in use" in error_summary or "locked" in error_summary.lower():
        raise RuntimeError(f"浏览器目录被占用。请检查任务管理器，结束所有残留的 Chrome/Edge 进程。详情: {error_summary}")
    
    raise RuntimeError(
        "Unable to launch a persistent browser context. "
        + error_summary
    )


def _sync_playwright():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            "缺少 Playwright 依赖，请先执行 `pip install -e .[publish]`。"
        ) from exc
    return sync_playwright


def _playwright_timeout_error():
    try:
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
    except ImportError as exc:
        raise RuntimeError(
            "缺少 Playwright 依赖，请先执行 `pip install -e .[publish]`。"
        ) from exc
    return PlaywrightTimeoutError


class _ContextManager:
    def __init__(self, playwright, context, *, keep_open_on_error: bool = False) -> None:
        self.playwright = playwright
        self.context = context
        self.keep_open_on_error = keep_open_on_error

    def __enter__(self):
        return self.context

    def __exit__(self, exc_type, exc, tb) -> None:
        try:
            # 核心改进：如果有异常且开启了保留模式，我们不关闭上下文，也不关闭 playwright 驱动
            if exc_type is not None and self.keep_open_on_error:
                print("\n" + "!" * 40)
                print("检测到异常，已按照设置保留浏览器界面供排查。")
                print("排查完毕后，请在任务管理器结束相关的 Chrome/Edge 进程。")
                print("!" * 40 + "\n")
                return # 提前返回，不执行后面的 close 和 stop
                
            if exc_type is None or not self.keep_open_on_error:
                self.context.close()
        finally:
            if exc_type is None or not self.keep_open_on_error:
                self.playwright.stop()


def _fill_title(page, title: str) -> None:
    _dismiss_editor_overlays(page)
    # 头条宪法：标题绝对不能超，我这里强行截断到 29 字，留点余地
    if len(title) > 29:
        print(f"警告：标题超长 ({len(title)})，物理截断至 29 字...")
        title = title[:29]

    for selector in _TITLE_SELECTORS:
        locator = page.locator(selector).first
        if not locator.count():
            continue

        _set_text_like_input(locator, title)
        page.wait_for_timeout(800)
        return
    raise RuntimeError("没有找到标题输入框，请检查发布页选择器。")


def _fill_body(page, body_html: str, body_markdown: str) -> None:
    _dismiss_editor_overlays(page)
    plain_text = markdown_to_plain_text(body_markdown)
    for selector in _BODY_SELECTORS:
        locator = page.locator(selector).first
        if not locator.count():
            continue
        locator.click(force=True)
        _clear_rich_text_editor(page, locator)
        # 重点在这里：直接注入 HTML，排版秒成，不给它“保存300次”的机会
        if _try_fill_rich_text_with_html(locator, body_html):
            # --- 核心改进：注入后“唤醒”编辑器 ---
            print("正在唤醒编辑器并同步图片状态...", flush=True)
            locator.evaluate("""el => {
                el.dispatchEvent(new Event('input', { bubbles: true }));
                el.dispatchEvent(new Event('change', { bubbles: true }));
                // 找到所有图，稍微“晃动”一下
                const imgs = el.querySelectorAll('img');
                imgs.forEach(img => {
                    img.dispatchEvent(new Event('load', { bubbles: true }));
                });
                el.focus();
            }""")
            # 模拟敲一个空格再删掉，这是最稳妥的触发编辑器脏检查的方法
            page.keyboard.press(" ")
            page.keyboard.press("Backspace")
            page.wait_for_timeout(1000)
            return
        if _try_paste_rich_text_html(page, locator, body_html):
            return
        _type_text_like_human(page, plain_text)
        return
    raise RuntimeError("没有找到正文编辑器，请检查发布页选择器。")


def _set_publication_options(page, image_paths: list[str], no_cover: bool = False) -> None:
    # 这里我按照头条的“最新合规要求”来，把该勾的勾上，该撤的撤掉
    print("正在配置发布选项（原创、广告、声明、微头条）...")
    
    # 1. 声明原创 (找“头条首发”或“声明原创”)
    try:
        original_checkbox = page.get_by_text("头条首发", exact=False).first
        if original_checkbox.count() and not original_checkbox.is_checked():
            original_checkbox.click()
            print("已勾选：头条首发/声明原创")
    except Exception:
        pass

    # 2. 作品声明：取材网络 (这个很重要，合规保命)
    try:
        network_source = page.get_by_text("取材网络", exact=False).first
        if network_source.count():
            network_source.click()
            print("已勾选作品声明：取材网络")
    except Exception:
        pass

    # 3. 投放广告收益
    try:
        ad_checkbox = page.get_by_text("投放广告", exact=False).first
        if ad_checkbox.count() and not ad_checkbox.is_checked():
            ad_checkbox.click()
            print("已勾选：投放广告获得收益")
    except Exception:
        pass

    # 4. 同时发布微头条 (这个咱们不要，得取消)
    try:
        micro_toutiao = page.get_by_text("同时发布到微头条", exact=False).first
        if micro_toutiao.count() and micro_toutiao.is_checked():
            micro_toutiao.uncheck()
            print("已取消勾选：同时发布到微头条")
    except Exception:
        # 如果 uncheck 不行，试试暴力点击
        try:
            micro_label = page.locator("label:has-text('同时发布到微头条')").first
            if micro_label.count():
                # 检查内部 checkbox 状态
                is_checked = page.evaluate("el => el.querySelector('input').checked", micro_label.element_handle())
                if is_checked:
                    micro_label.click()
                    print("暴力点击取消了微头条勾选")
        except Exception:
            pass

    # 5. 封面图设置 (过滤掉不合规的图)
    try:
        from PIL import Image
        suitable_paths = []
        for p in image_paths:
            path = Path(p)
            if not path.exists(): continue
            try:
                with Image.open(path) as img:
                    if img.size[0] >= 452 and img.size[1] >= 316:
                        suitable_paths.append(path)
            except: continue
            
        if len(suitable_paths) >= 3:
            three_img_btn = page.get_by_text("三图", exact=True).first
            if three_img_btn.count():
                three_img_btn.click()
                print(f"已选择：三图封面模式 (合规图数: {len(suitable_paths)})")
            _try_upload_cover_images(page, suitable_paths[:3])
        elif len(suitable_paths) >= 1:
            one_img_btn = page.get_by_text("单图", exact=True).first
            if one_img_btn.count():
                one_img_btn.click()
                print("已选择：单图封面模式")
            _try_upload_cover_images(page, suitable_paths[:1])
        else:
            raise RuntimeError("未找到任何尺寸合规的封面图，系统不允许无封面发布！")
    except Exception as e:
        print(f"封面模式设置异常: {e}")
        raise

def _fill_summary(page, summary: str) -> None:
    if not summary:
        return
    _dismiss_editor_overlays(page)
    _fill_optional_text_field(
        page,
        summary,
        [
            "textarea[placeholder*='摘要']",
            "input[placeholder*='摘要']",
            "textarea[placeholder*='简介']",
            "input[placeholder*='简介']",
        ],
    )


def _fill_tags(page, tags: list[str]) -> None:
    if not tags:
        return
    _dismiss_editor_overlays(page)
    selectors = [
        "input[placeholder*='标签']",
        "input[placeholder*='关键词']",
    ]
    for selector in selectors:
        locator = page.locator(selector).first
        if not locator.count():
            continue
            locator.click(force=True)
        for tag in tags:
            locator.fill(tag)
            page.keyboard.press("Enter")
        return


def _fill_category(page, category: str) -> None:
    if not category:
        return
    _dismiss_editor_overlays(page)
    selectors = [
        "input[placeholder*='分类']",
        "[role='combobox']",
    ]
    for selector in selectors:
        locator = page.locator(selector).first
        if not locator.count():
            continue
            locator.click(force=True)
        page.keyboard.type(category, delay=60)
        page.keyboard.press("Enter")
        return


def _prepare_publish_image_pairs(
    image_urls: list[Any] | None,
    image_paths: list[Path],
    settings: Settings | None = None,
) -> list[tuple[str, Path]]:
    remote_urls = _normalize_remote_image_urls(image_urls)
    pairs: list[tuple[str, Path]] = []
    seen_hashes: set[str] = set()
    seen_urls: set[str] = set()

    for index, path in enumerate(image_paths):
        # 核心改进：物理兼容绝对路径不一致，如果在当前环境找不到，尝试根据 drafts/images 或 articles/images 重建定位
        if not path.exists() and settings is not None:
            p_str = str(path)
            for marker in ("drafts\\images", "drafts/images", "articles\\images", "articles/images"):
                if marker in p_str:
                    subpath = p_str.split(marker, 1)[1].lstrip("\\/")
                    marker_parts = marker.replace("\\", "/").split("/")
                    reconstructed = settings.output_dir.joinpath(*marker_parts).joinpath(*subpath.replace("\\", "/").split("/"))
                    if reconstructed.exists():
                        print(f"DEBUG: 成功物理修复本地图片路径，自 {path} 修正为 {reconstructed}", flush=True)
                        path = reconstructed
                        break

        if not path.exists() or not _is_local_image_publishable(path):
            continue
        content_hash = _file_sha256(path)
        if content_hash and content_hash in seen_hashes:
            print(f"DEBUG: 发布前图片内容重复，已跳过 {path.name}", flush=True)
            continue
        url = remote_urls[index] if index < len(remote_urls) else f"local://{path.name}"
        if url in seen_urls:
            continue
        seen_urls.add(url)
        if content_hash:
            seen_hashes.add(content_hash)
        pairs.append((url, path))
    return pairs


def _is_local_image_publishable(path: Path) -> bool:
    try:
        with Image.open(path) as img:
            width, height = img.size
        if width < 452 or height < 316:
            print(f"DEBUG: 发布前剔除小图 {path.name} ({width}x{height})", flush=True)
            return False
        return True
    except Exception as exc:
        print(f"DEBUG: 发布前无法识别图片 {path.name}: {exc}", flush=True)
        return False


def _file_sha256(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except Exception:
        return ""


def _upload_images_and_get_internal_urls(page, image_paths, image_urls):
    """
    直接调用头条 /spice/image API 上传图片，无需浏览器 UI 点击交互。
    通过 page.evaluate 在浏览器内部 fetch，天然携带登录 Cookie。
    抓包确认接口:
      POST /spice/image?upload_source=20020003&aid=1231&device_platform=web
    返回: {"code":0, "data":{"image_uri":"...", "image_url":"..."}}
    """
    import base64 as _b64

    internal_map = {}
    existing_paths = [p for p in image_paths if p.exists()]

    if not existing_paths:
        return internal_map

    UPLOAD_URL = (
        "https://mp.toutiao.com/spice/image"
        "?upload_source=20020003&aid=1231&device_platform=web"
    )
    MIME_MAP = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".webp": "image/webp",
    }

    JS_UPLOAD = """async ([b64, mime, filename, uploadUrl]) => {
        try {
            const binary = atob(b64);
            const bytes = new Uint8Array(binary.length);
            for (let i = 0; i < binary.length; i++) {
                bytes[i] = binary.charCodeAt(i);
            }
            const blob = new Blob([bytes], { type: mime });
            const form = new FormData();
            form.append("image", blob, filename);
            const resp = await fetch(uploadUrl, {
                method: "POST",
                body: form,
                credentials: "include",
            });
            const json = await resp.json();
            return { ok: true, status: resp.status, data: json };
        } catch (e) {
            return { ok: false, error: String(e) };
        }
    }"""

    for i, path in enumerate(existing_paths):
        print(f"正在通过 API 上传第 {i+1} 张图: {path.name}...", flush=True)
        try:
            image_bytes = path.read_bytes()
            image_b64 = _b64.b64encode(image_bytes).decode()
            mime = MIME_MAP.get(path.suffix.lower(), "image/jpeg")

            result = page.evaluate(JS_UPLOAD, [image_b64, mime, path.name, UPLOAD_URL])

            if not result.get("ok"):
                print(f"  上传失败（JS 异常）: {result.get('error')}", flush=True)
                continue

            data = result.get("data", {})
            code = data.get("code")
            if code != 0:
                print(f"  上传失败 code={code} msg={data.get('message')}", flush=True)
                continue

            img_data = data.get("data", {})
            platform_url = (
                img_data.get("image_url")
                or img_data.get("origin_image_url")
                or ""
            )
            img_uri = img_data.get("image_uri", "")
            if not platform_url and img_uri:
                platform_url = f"https://p3.toutiaoimg.com/{img_uri}~tplv-tt-shrink:960:0.image"

            if platform_url:
                if i < len(image_urls):
                    internal_map[image_urls[i]] = platform_url
                print(f"  上传成功: {platform_url[:80]}...", flush=True)
            else:
                print(f"  上传成功但无 URL, raw={img_data}", flush=True)

        except Exception as e:
            print(f"  上传第 {i+1} 张图异常: {e}", flush=True)

    return internal_map


def _focus_body_editor(page) -> bool:
    for selector in _BODY_SELECTORS:
        try:
            locator = page.locator(selector).first
            if locator.count() and locator.is_visible(timeout=1_000):
                locator.click(force=True)
                page.wait_for_timeout(300)
                return True
        except Exception:
            continue
    return False


def _trigger_editor_image_upload(page, path: Path) -> bool:
    # 先走已经存在的 file input；很多编辑器把 input 隐藏在 DOM 里，不需要点按钮。
    if _set_first_file_input(page, path):
        print(f"已通过现有文件输入框触发上传: {path.name}", flush=True)
        return True

    # 再主动点正文工具栏里的图片按钮，并捕获原生 file chooser。
    trigger_selectors = [
        "button:has-text('图片')",
        "button:has-text('上传图片')",
        "button:has-text('插入图片')",
        "[role='button']:has-text('图片')",
        "[aria-label*='图片']",
        "[title*='图片']",
        "[class*='image']",
        "[class*='Image']",
        "[class*='photo']",
        "[class*='Photo']",
    ]
    
    def _try_trigger_upload(trigger) -> bool:
        try:
            with page.expect_file_chooser(timeout=3_000) as chooser_info:
                trigger.click(force=True)
            chooser_info.value.set_files(str(path))
            page.wait_for_timeout(3000)
            print(f"已通过点击触发原生上传: {path.name}", flush=True)
            return True
        except Exception:
            # 点击后可能打开了一个带有“本地上传”的弹窗，而不是原生系统对话框
            local_upload = page.get_by_text("本地上传", exact=False).first
            if local_upload.count() and local_upload.is_visible(timeout=1000):
                try:
                    with page.expect_file_chooser(timeout=3_000) as modal_chooser:
                        local_upload.click(force=True)
                    modal_chooser.value.set_files(str(path))
                    page.wait_for_timeout(3000)
                    print(f"已通过弹窗'本地上传'按钮触发上传: {path.name}", flush=True)
                    return True
                except Exception:
                    pass
            
            # 如果还是不行，可能页面动态插入了 input[type=file]
            if _set_first_file_input(page, path):
                print(f"已在点击按钮后找到文件输入框: {path.name}", flush=True)
                return True
        return False

    for selector in trigger_selectors:
        try:
            trigger = page.locator(selector).first
            if not trigger.count() or not trigger.is_visible(timeout=1_000):
                continue
            if _try_trigger_upload(trigger):
                return True
        except Exception:
            continue

    # 最后尝试文本按钮。这个覆盖一些非 button 的菜单项。
    for text in ("图片", "上传图片", "插入图片"):
        try:
            trigger = page.get_by_text(text, exact=False).first
            if not trigger.count() or not trigger.is_visible(timeout=1_000):
                continue
            if _try_trigger_upload(trigger):
                return True
        except Exception:
            continue

    return False


def _set_first_file_input(page, path: Path) -> bool:
    try:
        inputs = page.locator("input[type='file']")
        count = inputs.count()
        if not count:
            return False
        for index in range(count - 1, -1, -1):
            file_input = inputs.nth(index)
            try:
                file_input.set_input_files(str(path))
                return True
            except Exception:
                continue
    except Exception:
        return False
    return False


def _get_editor_image_sources(page) -> list[str]:
    try:
        return page.evaluate("""() => {
            const editor = document.querySelector('.ProseMirror') || document.querySelector('[contenteditable="true"]');
            if (!editor) return [];
            const imgs = Array.from(editor.querySelectorAll('img'));
            return imgs.map(img => img.currentSrc || img.src).filter(Boolean);
        }""")
    except Exception:
        return []


def _wait_for_new_editor_image_src(page, before_srcs: set[str]) -> str | None:
    for i in range(20):
        page.wait_for_timeout(1000)
        current_srcs = _get_editor_image_sources(page)
        new_srcs = [src for src in reversed(current_srcs) if src and src not in before_srcs]
        for src in new_srcs:
            if _looks_like_platform_image_src(src):
                return src
        if new_srcs and i % 3 == 0:
            print(f"    [DEBUG] 发现新图片但未被识别为平台链接: {new_srcs}", flush=True)
    return None


def _looks_like_platform_image_src(src: str) -> bool:
    src = src.lower()
    return any(marker in src for marker in ("byteimg.com", "toutiaoimg.com", "pstatp.com", "toutiao.com"))


def _upload_images(page, image_paths: list[Path]) -> None:
    existing = [path for path in image_paths if path.exists()]
    if not existing:
        return
    _dismiss_editor_overlays(page)
    if _try_upload_cover_images(page, existing):
        return
    file_input = page.locator("input[type='file']").first
    if file_input.count():
        try:
            file_input.set_input_files([str(path) for path in existing[:9]])
            return
        except Exception:
            pass

    for trigger_text in ("图片", "上传图片", "插入图片", "封面"):
        trigger = page.get_by_text(trigger_text, exact=False)
        if not trigger.count():
            continue
        try:
            trigger.first.click()
            file_input = page.locator("input[type='file']").first
            if file_input.count():
                file_input.set_input_files([str(path) for path in existing[:9]])
                return
        except Exception:
            continue


def _try_upload_cover_images(page, image_paths: list[Path]) -> bool:
    if not image_paths:
        return False

    try:
        # 这里也要清理一下，防止面板挡住
        _dismiss_editor_overlays(page)
    except Exception:
        pass

    try:
        add_cover = _find_cover_add_control(page)
        if not add_cover:
            print("未找到封面添加入口，跳过封面上传")
            return False

        add_cover.click(timeout=5_000, force=True)
        page.wait_for_timeout(1_500)

        uploaded_any = False
        for path in image_paths:
            if _upload_file_in_open_cover_dialog(page, path):
                uploaded_any = True
                print(f"封面图已提交上传: {path.name}", flush=True)
                page.wait_for_timeout(1_500)
            else:
                print(f"封面弹窗未能完成上传: {path.name}", flush=True)

        if not uploaded_any:
            return False

        _confirm_cover_dialog(page)
        page.wait_for_timeout(2_000)
        return True
    except Exception as e:
        print(f"封面上传异常: {e}")
        return False


def _find_cover_add_control(page):
    selectors = [
        ".article-cover-add",
        ".cover-add",
        "[class*='cover-add']",
        "[class*='CoverAdd']",
        "[class*='cover'] [class*='add']",
    ]
    for sel in selectors:
        try:
            loc = page.locator(sel).first
            if loc.count() and loc.is_visible():
                return loc
        except Exception:
            continue

    for text in ("添加封面", "上传封面", "选择封面", "封面", "+"):
        try:
            loc = page.get_by_text(text, exact=False).first
            if loc.count() and loc.is_visible(timeout=1_000):
                return loc
        except Exception:
            continue
    return None


def _upload_file_in_open_cover_dialog(page, path: Path) -> bool:
    # 弹窗打开后，优先找最新出现的 file input。封面上传控件通常在弹窗底部。
    if _set_last_file_input(page, path):
        page.wait_for_timeout(3_000)
        return True

    upload_texts = (
        "上传图片",
        "本地上传",
        "点击上传",
        "选择图片",
        "上传封面",
        "从电脑上传",
        "重新上传",
    )
    for text in upload_texts:
        try:
            trigger = page.get_by_text(text, exact=False).last
            if not trigger.count() or not trigger.is_visible(timeout=1_000):
                continue
            try:
                with page.expect_file_chooser(timeout=4_000) as chooser_info:
                    trigger.click(force=True)
                chooser_info.value.set_files(str(path))
                page.wait_for_timeout(3_000)
                return True
            except Exception:
                trigger.click(force=True)
                page.wait_for_timeout(800)
                if _set_last_file_input(page, path):
                    page.wait_for_timeout(3_000)
                    return True
        except Exception:
            continue

    return False


def _set_last_file_input(page, path: Path) -> bool:
    try:
        inputs = page.locator("input[type='file']")
        count = inputs.count()
        if not count:
            return False
        for index in range(count - 1, -1, -1):
            try:
                inputs.nth(index).set_input_files(str(path))
                print(f"已向弹窗文件输入框设置图片: {path.name}", flush=True)
                return True
            except Exception:
                continue
    except Exception:
        return False
    return False


def _confirm_cover_dialog(page) -> bool:
    confirm_texts = ("确定", "确认", "完成", "保存", "使用", "选用", "下一步", "裁剪完成")
    clicked = False
    for _ in range(3):
        for text in confirm_texts:
            try:
                btn = page.get_by_role("button", name=text).last
                if btn.count() and btn.is_visible(timeout=800):
                    btn.click(force=True)
                    clicked = True
                    page.wait_for_timeout(1_500)
                    continue
                loc = page.get_by_text(text, exact=False).last
                if loc.count() and loc.is_visible(timeout=800):
                    loc.click(force=True)
                    clicked = True
                    page.wait_for_timeout(1_500)
                    continue
            except Exception:
                continue
    if clicked:
        print("已确认封面上传弹窗", flush=True)
    return clicked


def _fill_optional_text_field(page, value: str, selectors: list[str]) -> None:
    for selector in selectors:
        locator = page.locator(selector).first
        if not locator.count():
            continue
        locator.click(force=True)
        locator.fill(value)
        return


def _click_first(page, labels: list[str]) -> None:
    _dismiss_editor_overlays(page)
    for label in labels:
        by_role = page.get_by_role("button", name=label)
        if by_role.count():
            by_role.first.click()
            return
        by_text = page.get_by_text(label, exact=False)
        if by_text.count():
            by_text.first.click()
            return
    for selector in (".publish-btn-last", ".publish-btn.byte-btn-primary", ".byte-btn-primary"):
        locator = page.locator(selector).first
        if locator.count():
            locator.click(force=True)
            return
    raise RuntimeError(f"没有找到按钮: {labels}")


def _save_draft_or_wait_for_autosave(page) -> None:
    try:
        _click_first(page, ["保存草稿", "存草稿"])
        return
    except RuntimeError:
        _wait_for_autosave(page)
        return


def _clear_rich_text_editor(page, locator) -> None:
    _dismiss_editor_overlays(page)
    locator.click()
    page.keyboard.press("Control+A")
    page.keyboard.press("Backspace")
    page.wait_for_timeout(300)


def _type_text_like_human(page, value: str) -> None:
    paragraphs = value.split("\n")
    for index, paragraph in enumerate(paragraphs):
        if paragraph:
            page.keyboard.type(paragraph, delay=45)
        if index == len(paragraphs) - 1:
            continue
        page.keyboard.press("Enter")
        page.wait_for_timeout(200)


def _assert_editor_contains_text(locator, expected: str) -> None:
    expected_compact = _compact_text(expected)
    if len(expected_compact) < 20:
        return
    actual = locator.inner_text(timeout=5_000)
    actual_compact = _compact_text(actual)
    if len(actual_compact) >= max(20, len(expected_compact) // 2):
        return
    raise RuntimeError(
        "Editor content did not stick after input. "
        "The page likely ignored the simulated input."
    )


def _try_fill_rich_text_with_html(locator, body_html: str) -> bool:
    expected_text = _compact_text(_html_to_text(body_html))
    if not expected_text:
        return False

    # 这里改用 execCommand('insertHTML')，这是最硬核的注入方式
    inserted = locator.evaluate(
        """(el, html) => {
            const target =
              el.matches?.("[contenteditable='true']") ? el : el.querySelector?.("[contenteditable='true']");
            const focusTarget = target || el;
            focusTarget.focus?.();
            
            // 先尝试 insertHTML
            try {
                document.execCommand('selectAll', false, null);
                document.execCommand('delete', false, null);
                const ok = document.execCommand('insertHTML', false, html);
                if (ok && focusTarget.innerText.length > 10) return true;
            } catch (e) {}

            // 兜底：直接改 innerHTML
            if ("innerHTML" in focusTarget) {
                focusTarget.innerHTML = html;
                focusTarget.dispatchEvent(new Event("input", { bubbles: true }));
                focusTarget.dispatchEvent(new Event("change", { bubbles: true }));
                return true;
            }
            return false;
        }""",
        body_html,
    )
    if not inserted:
        return False

    actual_text = _compact_text(locator.inner_text(timeout=5_000))
    if expected_text[:80] and expected_text[:80] in actual_text:
        return True
    if len(actual_text) >= max(20, len(expected_text) // 2):
        return True
    return False


def _try_paste_rich_text_html(page, locator, body_html: str) -> bool:
    expected_text = _compact_text(_html_to_text(body_html))
    if not expected_text:
        return False

    inserted = locator.evaluate(
        """(el, payload) => {
            const target =
              el.matches?.("[contenteditable='true']") ? el : el.querySelector?.("[contenteditable='true']");
            const focusTarget = target || el;
            focusTarget.focus?.();
            const data = new DataTransfer();
            data.setData("text/html", payload.html);
            data.setData("text/plain", payload.text);
            const event = new ClipboardEvent("paste", {
              clipboardData: data,
              bubbles: true,
              cancelable: true,
            });
            return focusTarget.dispatchEvent(event);
        }""",
        {"html": body_html, "text": _html_to_text(body_html)},
    )
    page.wait_for_timeout(1_200)
    if not inserted:
        return False

    actual_text = _compact_text(locator.inner_text(timeout=5_000))
    if expected_text[:80] and expected_text[:80] in actual_text:
        return True
    if len(actual_text) >= max(20, len(expected_text) // 2):
        return True
    return False


def _build_manual_html_document(title: str, body_html: str) -> str:
    safe_title = json.dumps(title, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <style>
    body {{
      margin: 40px auto;
      max-width: 820px;
      padding: 0 24px 40px;
      font: 16px/1.8 "Microsoft YaHei", "PingFang SC", sans-serif;
      color: #222;
      background: #fff;
    }}
    h1 {{ font-size: 32px; line-height: 1.3; margin-bottom: 24px; }}
    img {{ max-width: 100%; height: auto; }}
    blockquote {{
      margin: 20px 0;
      padding: 12px 16px;
      border-left: 4px solid #d0d7de;
      background: #f6f8fa;
    }}
    pre {{
      white-space: pre-wrap;
      word-break: break-word;
      background: #f6f8fa;
      padding: 12px 16px;
      border-radius: 8px;
    }}
  </style>
</head>
<body>
  <h1>{title}</h1>
  <article id="article-body">{body_html}</article>
  <script>
    window.manualPublishPayload = {{
      title: {safe_title},
      html: document.getElementById("article-body").innerHTML
    }};
  </script>
</body>
</html>
"""


def _html_to_text(value: str) -> str:
    text = value.replace("<br>", "\n").replace("<br/>", "\n").replace("<br />", "\n")
    inside_tag = False
    chars: list[str] = []
    for ch in text:
        if ch == "<":
            inside_tag = True
            continue
        if ch == ">":
            inside_tag = False
            continue
        if not inside_tag:
            chars.append(ch)
    return unescape("".join(chars))


def _compact_text(value: str) -> str:
    return "".join(value.split())


def _print_manual_debug_paths(artifacts: PublishArtifacts) -> None:
    print(f"手动排查素材目录: {artifacts.manual_dir}")
    print(f"带格式 HTML 文件: {artifacts.html_path}")
    print(f"纯文本文件: {artifacts.text_path}")
    print(f"汇总 JSON 文件: {artifacts.payload_path}")


def _prepare_publish_page(page) -> None:
    _dismiss_editor_overlays(page)
    _clear_draft_recovery_if_needed(page)
    _dismiss_editor_overlays(page)


def _ensure_publish_editor_ready(page, publish_url: str) -> None:
    _dismiss_editor_overlays(page)
    page.wait_for_timeout(1_500)

    if _has_publish_editor(page):
        return

    try:
        page.goto(publish_url, wait_until="networkidle", timeout=20_000)
    except Exception:
        page.goto(publish_url, wait_until="domcontentloaded")
        page.wait_for_timeout(3_000)

    _dismiss_editor_overlays(page)
    if _has_publish_editor(page):
        return

    current_title = ""
    current_url = page.url
    try:
        current_title = page.title()
    except Exception:
        pass
    raise RuntimeError(
        f"未能进入头条发布编辑页，当前 URL: {current_url}，页面标题: {current_title}"
    )


def _has_publish_editor(page) -> bool:
    for selector in _TITLE_SELECTORS + _BODY_SELECTORS:
        try:
            locator = page.locator(selector).first
            if locator.count() and locator.is_visible(timeout=1_000):
                return True
        except Exception:
            continue
    return False


def _set_text_like_input(locator, value: str) -> None:
    locator.click(force=True)
    tag_name = locator.evaluate("el => el.tagName.toLowerCase()")
    is_editable = locator.evaluate(
        "el => el.isContentEditable || el.getAttribute('contenteditable') === 'true'"
    )

    if is_editable and tag_name not in {"input", "textarea"}:
        locator.evaluate(
            """(el, nextValue) => {
                el.focus();
                el.innerHTML = '';
                el.textContent = nextValue;
                el.dispatchEvent(new InputEvent('input', { bubbles: true, data: nextValue, inputType: 'insertText' }));
                el.dispatchEvent(new Event('change', { bubbles: true }));
                el.blur();
            }""",
            value,
        )
        return

    locator.evaluate("el => { el.value = ''; el.focus(); }")
    locator.fill(value)
    locator.dispatch_event("input")
    locator.evaluate("el => el.blur()")


def _clear_draft_recovery_if_needed(page) -> None:
    try:
        page.evaluate(
            """() => {
                localStorage.removeItem("mpdraft");
                localStorage.removeItem("mpformdraft");
                localStorage.removeItem("graphic_default_content");
            }"""
        )
    except Exception:
        pass

    for label in ("新建文章", "取消", "关闭"):
        try:
            button = page.get_by_role("button", name=label)
            if button.count():
                button.first.click(timeout=1_500)
                page.wait_for_timeout(300)
        except Exception:
            continue


def _dismiss_editor_overlays(page) -> None:
    try:
        # 暴力美学：直接隐藏所有可能的遮挡层
        page.evaluate(
            """() => {
                const blockers = [
                    '.byte-drawer-mask',
                    '.byte-drawer-wrapper',
                    '.ai-assistant-drawer',
                    '.upload-image-panel',
                    '.modal-mask',
                    '.modal-wrapper',
                    '.byte-modal-mask',
                    '.byte-modal-wrapper',
                    '.auxo-modal-mask',
                    '.auxo-modal-wrap',
                    '.semi-portal'
                ];
                blockers.forEach(sel => {
                    document.querySelectorAll(sel).forEach(el => {
                        el.style.display = 'none';
                        el.style.visibility = 'hidden';
                        el.style.pointerEvents = 'none';
                    });
                });
            }"""
        )
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
    except Exception:
        pass


def _wait_for_autosave(page, timeout_ms: int = 30_000) -> None:
    try:
        page.wait_for_function(
            """() => {
                const text = document.body?.innerText || "";
                return text.includes("草稿已保存");
            }""",
            timeout=timeout_ms,
        )
        return
    except Exception:
        pass

    page.wait_for_timeout(2_000)

    for label in ("关闭", "收起", "稍后再说", "知道了"):
        try:
            button = page.get_by_role("button", name=label)
            if button.count():
                button.first.click(timeout=1_500)
                page.wait_for_timeout(200)
        except Exception:
            continue


def _validate_publish_text(title: str, body_markdown: str) -> None:
    for field_name, value in (("title", title), ("body", body_markdown)):
        compact = "".join(ch for ch in value if not ch.isspace())
        if len(compact) < 20:
            if field_name == "body":
                raise RuntimeError("Refusing to publish because the draft body is suspiciously short (less than 20 chars).")
            continue
        question_marks = compact.count("?")
        cjk_chars = sum(1 for ch in compact if "\u4e00" <= ch <= "\u9fff")
        if question_marks / len(compact) > 0.2 and cjk_chars < max(8, len(compact) // 20):
            raise RuntimeError(
                f"Refusing to publish because the draft {field_name} looks corrupted "
                "(mostly question marks, very little Chinese text)."
            )


def _build_publish_body_html(body_html: str, image_urls: list[Any] | None) -> str:
    # 先把 HTML 里的段落稍微撑开一点，增加呼吸感
    normalized_html = body_html.strip().replace("</p><p>", "</p><br><p>")
    
    remote_urls = _normalize_remote_image_urls(image_urls)
    existing_urls = _extract_existing_image_urls(normalized_html)
    remote_urls = [url for url in remote_urls if _canonical_image_url(url) not in existing_urls]

    # 这里是核心：处理图文混排
    import re
    # 支持多种占位符格式
    placeholder_pattern = r"\[(?:IMAGE_PLACEHOLDER|插图|图片|IMAGE_\d+)\]"
    if not remote_urls:
        return re.sub(placeholder_pattern, "", normalized_html)
    
    # 把图片一张张塞进坑里
    current_img_idx = 0
    def replace_placeholder(match):
        nonlocal current_img_idx
        if current_img_idx < len(remote_urls):
            url = remote_urls[current_img_idx]
            current_img_idx += 1
            return f'</p><p align="center"><img src="{url}" referrerpolicy="no-referrer" /></p><p>'
        return "" # 没图了就销毁坑位

    # 先替换显式占位符
    final_html = re.sub(placeholder_pattern, replace_placeholder, normalized_html)
    
    # 如果 AI 没打坑，或者图比坑多，咱们把剩下的图均匀撒在段落中间
    remaining_urls = remote_urls[current_img_idx:]
    if remaining_urls:
        paragraphs = final_html.split("</p>")
        new_paragraphs = []
        # 每隔 2-3 个段落插一张图
        img_interval = max(1, len(paragraphs) // (len(remaining_urls) + 1))
        
        img_ptr = 0
        for i, p in enumerate(paragraphs):
            new_paragraphs.append(p)
            if i > 0 and i % img_interval == 0 and img_ptr < len(remaining_urls):
                url = remaining_urls[img_ptr]
                new_paragraphs.append(f'<p align="center"><img src="{url}" referrerpolicy="no-referrer" />')
                img_ptr += 1
        
        final_html = "</p>".join(new_paragraphs)

    return final_html


def _remove_existing_image_tags(html: str) -> str:
    import re

    return re.sub(
        r"<p[^>]*>\s*<img\b[^>]*>\s*</p>|<img\b[^>]*>",
        "",
        html,
        flags=re.IGNORECASE,
    )


def _normalize_remote_image_urls(image_urls: list[Any] | None) -> list[str]:
    if not image_urls:
        return []
    normalized: list[str] = []
    for item in image_urls:
        url = str(item).strip()
        if not url.startswith(("http://", "https://")):
            continue
        if url not in normalized:
            normalized.append(url)
    return normalized


def _extract_existing_image_urls(html: str) -> set[str]:
    import re

    urls: set[str] = set()
    for match in re.finditer(r"<img\b[^>]*\bsrc=[\"']([^\"']+)[\"']", html, flags=re.IGNORECASE):
        urls.add(_canonical_image_url(unescape(match.group(1))))
    return urls


def _canonical_image_url(url: str) -> str:
    return unescape(str(url).strip())
def _save_debug_screenshot(page, name: str) -> None:
    try:
        verify_dir = Path("output/verify")
        verify_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%H%M%S")
        path = verify_dir / f"{timestamp}-{name}.png"
        page.screenshot(path=path, full_page=True)
        print(f"已保存调试截图: {path}")
    except Exception:
        pass


def _handle_post_publish_dialogs(page) -> bool:
    # 暴力循环点击，不发出去不罢休
    for _ in range(5):
        page.wait_for_timeout(2000)
        
        # 寻找弹窗内的“确认发布”、“确定”、“发布”等字样
        for btn_text in ["确认发布", "确定", "发布", "预览并定时发布"]:
            btn = page.get_by_text(btn_text, exact=False).first
            if btn.count() and btn.is_visible():
                # 用 dispatch_event('click') 是必中技，管你在不在视口，直接触发！
                btn.dispatch_event("click")
                print(f"强力点击了确认按钮: {btn_text}")
                page.wait_for_timeout(2000)
        
        # 如果 URL 变了，说明可能已经发出去跳转了
        if "profile_v4/graphic/articles" in page.url or "profile_v4/graphic/publish" not in page.url:
            return True
    return False

def _verify_and_screenshot_article_list(page) -> None:
    # 等它跳到列表页，看一眼是不是真的有了
    try:
        page.wait_for_url("**/profile_v4/graphic/articles*", timeout=15000)
        page.wait_for_timeout(3000) # 等列表加载完
        _save_debug_screenshot(page, "final-article-list-proof")
        print("已经跳回文章列表页了，发布铁证已留存！")
    except Exception as e:
        print(f"跳转列表页超时，但可能已发成功: {e}")
        _save_debug_screenshot(page, "publish-timeout-check")
