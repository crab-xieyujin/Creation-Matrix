from __future__ import annotations

import json
from dataclasses import dataclass
from html import unescape
from pathlib import Path
from typing import Any

from .config import Settings, ToutiaoAccount
from .formatter import markdown_to_plain_text


@dataclass(slots=True)
class PublishArtifacts:
    metadata_path: Path
    manual_dir: Path
    html_path: Path
    text_path: Path
    payload_path: Path


def load_draft_metadata(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def export_manual_publish_assets(
    settings: Settings,
    metadata_path: Path,
) -> PublishArtifacts:
    metadata = load_draft_metadata(metadata_path)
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
    with _launch_context(settings, account) as context:
        page = context.new_page()
        page.goto(account.publish_url, wait_until="domcontentloaded")
        print(f"已打开账号 '{account.name}' 的发布页。")
        print("请在浏览器里完成登录，确认进入创作者后台后，回到终端按 Enter。")
        input()


def publish_draft(
    settings: Settings,
    metadata_path: Path,
    account: ToutiaoAccount,
) -> PublishArtifacts:
    metadata = load_draft_metadata(metadata_path)
    title = str(metadata["title"]).strip()
    body_markdown = str(metadata["body_markdown"]).strip()
    body_html = _build_publish_body_html(
        str(metadata.get("body_html", "")).strip(),
        metadata.get("image_urls", []),
    )
    summary = str(metadata.get("summary", "")).strip()
    tags = [str(item).strip() for item in metadata.get("tags", []) if str(item).strip()]
    category = str(metadata.get("category", settings.toutiao_category)).strip()
    _validate_publish_text(title, body_markdown)

    artifacts = export_manual_publish_assets(settings, metadata_path)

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
            
            print(f"DEBUG: 当前页面标题: {page.title()}", flush=True)
            _save_debug_screenshot(page, "debug-after-wait")

            _prepare_publish_page(page)
            _fill_title(page, title)
            _fill_body(page, body_html, body_markdown)
            _fill_summary(page, summary)
            _fill_tags(page, tags)
            _fill_category(page, category)
            
            # 上传本地图片（如果有的话）
            image_paths = [Path(p) for p in metadata.get("image_paths", [])]
            _upload_images(page, image_paths)
            
            # 哥，这里是“进修”后的核心动作：勾选原创、广告、选封面
            _set_publication_options(page, image_paths)
            
            _wait_for_autosave(page)

            if account.mode == "publish":
                # 哥，这回咱们走“绝对稳健”路线：每个按钮一生只点一次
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
                    # 哥，点之前先存下当前 URL
                    old_url = page.url
                    publish_btn.dispatch_event("click")
                    print("已点击‘预览并发布’，手已离机，绝不重点。")
                    
                    # 哥，死等一会儿，看页面动不动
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
                    confirm_btn.dispatch_event("click")
                    print("已点击终极确认按钮，任务达成，进入观察期...")
                
                # 4. 哥，这里咱们开启“静默观察模式”，哪怕等 15 秒，也绝不动手
                print("正在观察页面反馈，请稍候...")
                for _ in range(30): # 15 秒观察期
                    if "profile_v4/graphic/articles" in page.url:
                        print("哥！检测到已跳回管理页，大捷！")
                        break
                    if page.get_by_text("提交成功", exact=False).count() > 0:
                        print("哥！抓到‘提交成功’字样，收工！")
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
):
    sync_playwright = _sync_playwright()
    playwright = sync_playwright().start()
    try:
        account.user_data_dir.mkdir(parents=True, exist_ok=True)
        context = _launch_persistent_browser_context(
            playwright,
            user_data_dir=account.user_data_dir,
            headless=settings.toutiao_headless,
        )
        return _ContextManager(
            playwright,
            context,
            keep_open_on_error=keep_open_on_error,
        )
    except Exception:
        playwright.stop()
        raise


def _launch_persistent_browser_context(playwright, *, user_data_dir: Path, headless: bool):
    launch_errors: list[str] = []
    launch_options = {
        "user_data_dir": str(user_data_dir),
        "headless": headless,
        "args": [
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-setuid-sandbox",
        ],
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
            launch_errors.append(f"{channel or 'chromium'}: {exc}")
    raise RuntimeError(
        "Unable to launch a persistent browser context. "
        + " | ".join(launch_errors)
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
        if exc_type is None or not self.keep_open_on_error:
            self.context.close()
        self.playwright.stop()


def _fill_title(page, title: str) -> None:
    _dismiss_editor_overlays(page)
    # 哥，头条宪法：标题绝对不能超，我这里强行截断到 29 字，留点余地
    if len(title) > 29:
        print(f"警告：标题超长 ({len(title)})，物理截断至 29 字...")
        title = title[:29]
        
    selectors = [
        ".title-input textarea",
        "textarea[placeholder*='标题']",
        "div[data-placeholder*='标题']",
        "input[placeholder*='标题']",
    ]
    for selector in selectors:
        locator = page.locator(selector).first
        if not locator.count():
            continue
        locator.click(force=True)
        # 哥，清空后再填，用 execCommand 确保事件完美触发
        locator.evaluate("el => { el.value = ''; el.focus(); document.execCommand('selectAll', false, null); document.execCommand('delete', false, null); }")
        page.keyboard.type(title, delay=50)
        locator.dispatch_event("input")
        page.keyboard.press("Enter")
        page.wait_for_timeout(1000)
        return
    raise RuntimeError("没有找到标题输入框，请检查发布页选择器。")


def _fill_body(page, body_html: str, body_markdown: str) -> None:
    _dismiss_editor_overlays(page)
    plain_text = markdown_to_plain_text(body_markdown)
    selectors = [
        ".ProseMirror",
        "[contenteditable='true'][role='textbox']",
        "[contenteditable='true']",
    ]
    for selector in selectors:
        locator = page.locator(selector).first
        if not locator.count():
            continue
        locator.click(force=True)
        _clear_rich_text_editor(page, locator)
        # 哥，重点在这里：直接注入 HTML，排版秒成，不给它“保存300次”的机会
        if _try_fill_rich_text_with_html(locator, body_html):
            return
        if _try_paste_rich_text_html(page, locator, body_html):
            return
        _type_text_like_human(page, plain_text)
        return
    raise RuntimeError("没有找到正文编辑器，请检查发布页选择器。")


def _set_publication_options(page, image_paths: list[str]) -> None:
    # 哥，这里我按照头条的“最新合规要求”来，把该勾的勾上，该撤的撤掉
    print("正在配置发布选项（原创、广告、声明、微头条）...")
    
    # 1. 声明原创 (找“头条首发”或“声明原创”)
    try:
        original_checkbox = page.get_by_text("头条首发", exact=False).first
        if original_checkbox.count() and not original_checkbox.is_checked():
            original_checkbox.click()
            print("已勾选：头条首发/声明原创")
    except Exception:
        pass

    # 2. 作品声明：取材网络 (哥，这个很重要，合规保命)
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

    # 4. 同时发布微头条 (哥，这个咱们不要，得取消)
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

    # 5. 封面图设置 (如果有3张图就选三图，否则单图)
    try:
        if len(image_paths) >= 3:
            three_img_btn = page.get_by_text("三图", exact=True).first
            if three_img_btn.count():
                three_img_btn.click()
                print("已选择：三图封面模式")
        else:
            one_img_btn = page.get_by_text("单图", exact=True).first
            if one_img_btn.count():
                one_img_btn.click()
                print("已选择：单图封面模式")
    except Exception:
        pass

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
    try:
        # 哥，这里也要清理一下，防止面板挡住
        _dismiss_editor_overlays(page)
        
        # 尝试点“单图”
        single_cover = None
        for text in ["单图", "一图"]:
            btn = page.get_by_text(text, exact=False).first
            if btn.count() and btn.is_visible():
                single_cover = btn
                break
        
        if single_cover:
            single_cover.click(timeout=5_000)
            page.wait_for_timeout(1000)
    except Exception:
        pass

    try:
        # 哥，头条的封面添加按钮可能有多种类名，咱们多找几个
        add_cover = None
        for sel in [".article-cover-add", ".cover-add", "[class*='cover-add']"]:
            loc = page.locator(sel).first
            if loc.count() and loc.is_visible():
                add_cover = loc
                break
        
        if not add_cover:
            return False
            
        add_cover.click(timeout=5_000)
        page.wait_for_timeout(2_000)
        
        # 找上传文件的 input
        file_input = page.locator("input[type='file']").first
        if not file_input.count():
            return False
            
        file_input.set_input_files(str(image_paths[0]))
        print(f"封面图上传中: {image_paths[0].name}")
        page.wait_for_timeout(5_000)
        
        # 哥，上传完得点“确定”
        for text in ["确定", "确认", "完成"]:
            btn = page.get_by_role("button", name=text).first
            if btn.count() and btn.is_visible():
                btn.click()
                page.wait_for_timeout(2000)
                break
        
        return True
    except Exception as e:
        print(f"封面上传异常: {e}")
        return False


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

    # 哥，这里改用 execCommand('insertHTML')，这是最硬核的注入方式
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
        # 哥，暴力美学：直接隐藏所有可能的遮挡层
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
            continue
        question_marks = compact.count("?")
        cjk_chars = sum(1 for ch in compact if "\u4e00" <= ch <= "\u9fff")
        if question_marks / len(compact) > 0.2 and cjk_chars < max(8, len(compact) // 20):
            raise RuntimeError(
                f"Refusing to publish because the draft {field_name} looks corrupted "
                "(mostly question marks, very little Chinese text)."
            )


def _build_publish_body_html(body_html: str, image_urls: list[Any] | None) -> str:
    # 哥，先把 HTML 里的段落稍微撑开一点，增加呼吸感
    normalized_html = body_html.strip().replace("</p><p>", "</p><br><p>")
    
    remote_urls = _normalize_remote_image_urls(image_urls)
    if not remote_urls:
        return normalized_html

    # 哥，这里是核心：处理图文混排
    import re
    # 支持多种占位符格式
    placeholder_pattern = r"\[(?:IMAGE_PLACEHOLDER|插图|图片|IMAGE_\d+)\]"
    
    # 哥，把图片一张张塞进坑里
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
    
    # 哥，如果 AI 没打坑，或者图比坑多，咱们把剩下的图均匀撒在段落中间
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
                new_paragraphs.append(f'<p align="center"><img src="{url}" referrerpolicy="no-referrer" /></p>')
                img_ptr += 1
        
        final_html = "</p>".join(new_paragraphs)

    return final_html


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
    # 哥，暴力循环点击，不发出去不罢休
    for _ in range(5):
        page.wait_for_timeout(2000)
        
        # 寻找弹窗内的“确认发布”、“确定”、“发布”等字样
        for btn_text in ["确认发布", "确定", "发布", "预览并定时发布"]:
            btn = page.get_by_text(btn_text, exact=False).first
            if btn.count() and btn.is_visible():
                # 哥，用 dispatch_event('click') 是必中技，管你在不在视口，直接触发！
                btn.dispatch_event("click")
                print(f"强力点击了确认按钮: {btn_text}")
                page.wait_for_timeout(2000)
        
        # 如果 URL 变了，说明可能已经发出去跳转了
        if "profile_v4/graphic/articles" in page.url or "profile_v4/graphic/publish" not in page.url:
            return True
    return False

def _verify_and_screenshot_article_list(page) -> None:
    # 哥，等它跳到列表页，看一眼是不是真的有了
    try:
        page.wait_for_url("**/profile_v4/graphic/articles*", timeout=15000)
        page.wait_for_timeout(3000) # 等列表加载完
        _save_debug_screenshot(page, "final-article-list-proof")
        print("哥！已经跳回文章列表页了，发布铁证已留存！")
    except Exception as e:
        print(f"跳转列表页超时，但可能已发成功: {e}")
        _save_debug_screenshot(page, "publish-timeout-check")

from datetime import datetime
