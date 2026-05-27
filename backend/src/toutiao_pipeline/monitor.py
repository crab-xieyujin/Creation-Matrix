from __future__ import annotations

import json
import re
import time
from pathlib import Path
from datetime import datetime
from typing import Any

from .config import Settings
from .models import Topic
from .db import save_topics_to_db


def load_monitor_accounts(output_dir: Path) -> list[dict[str, Any]]:
    """加载监控的大V列表。"""
    config_file = output_dir / "monitor_accounts.json"
    if not config_file.exists():
        config_file.parent.mkdir(parents=True, exist_ok=True)
        config_file.write_text("[]", encoding="utf-8")
        return []
    try:
        data = json.loads(config_file.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception as e:
        print(f"加载监控账号配置文件异常: {e}")
        return []


def save_monitor_accounts(output_dir: Path, accounts: list[dict[str, Any]]) -> None:
    """保存监控的大V列表。"""
    config_file = output_dir / "monitor_accounts.json"
    config_file.parent.mkdir(parents=True, exist_ok=True)
    try:
        config_file.write_text(json.dumps(accounts, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as e:
        print(f"保存监控账号配置文件异常: {e}")


def extract_token_from_url(url: str) -> str:
    """从主页URL中提取 token 或者 ID。"""
    url = url.strip()
    # 匹配 /token/MS4wLjABAAAA...
    token_match = re.search(r"/token/([^/]+)", url)
    if token_match:
        return token_match.group(1)
    
    # 匹配 /c/user/([^/]+)
    user_match = re.search(r"/user/([^/]+)", url)
    if user_match:
        return user_match.group(1)
        
    return url


def sync_monitored_account(settings: Settings, account: dict[str, Any]) -> int:
    """抓取同步单个大V账号，将其最新作品转化为高优先级话题并入库。"""
    user_token = account.get("id")
    url = account.get("url")
    name = account.get("name", "未知作者")
    
    if not user_token:
        print(f"监控账号无有效ID，跳过同步: {account}")
        return 0

    print(f"开始同步监控大V [{name}] (ID: {user_token})...")
    
    # 获取抓取结果
    articles = fetch_monitored_articles(settings, url or f"https://www.toutiao.com/c/user/token/{user_token}/")
    if not articles:
        print(f"未从大V [{name}] 主页抓取到任何新文章")
        return 0

    # 转化为 Topic 格式
    topics = []
    for art in articles:
        title = art.get("title", "").strip()
        if not title:
            continue
        
        # 组装 Topic 的 raw payload
        raw_payload = {
            "title": title,
            "content": art.get("abstract", "") or art.get("content", ""),
            "url": art.get("url", ""),
            "cover": art.get("cover", ""),
            "source": f"大V监控: {name}",
            "source_type": "fixed_account",
            "tags": list(dict.fromkeys((art.get("tags") or ["大V监控"]) + ([name] if name and name != "未知作者" else []))),
            "fetched_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
            "comment_count": art.get("comment_count", 0),
            "read_count": art.get("read_count", 0)
        }
        
        topics.append(
            Topic(
                title=title,
                hot="0",  # 大V监控没有热榜值，设为0
                url=art.get("url", ""),
                cover=art.get("cover", ""),
                source=f"大V监控: {name}",
                raw=raw_payload
            )
        )

    # 批量入库 (内部会自动判定 fixed_account 优先级为 1，进行去重)
    db_path = settings.output_dir / "toutiao.db"
    inserted = save_topics_to_db(db_path, topics, default_source_type="fixed_account")
    
    print(f"大V [{name}] 同步完毕：抓取 {len(topics)} 条，新入库 {inserted} 条。")
    return inserted


def fetch_monitored_articles(settings: Settings, target_url: str) -> list[dict[str, Any]]:
    """使用 Playwright 无认证加载大V主页，通过 API 网络流量截获 + DOM 解析双轨制提取发文。"""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("缺少 Playwright 依赖，无法执行大V抓取")
        return []

    articles: list[dict[str, Any]] = []
    captured_json_list: list[dict[str, Any]] = []

    # 1. 网络请求流量监听函数 (Hook)
    def on_response(response):
        # 拦截包含 feed 或者是文章列表接口的数据
        if "/pc/feed/" in response.url or "/feed/" in response.url:
            try:
                payload = response.json()
                if isinstance(payload, dict) and "data" in payload:
                    captured_json_list.append(payload)
            except Exception:
                pass

    print(f"正在启动 Playwright 临时抓取浏览器 (URL: {target_url})...")
    
    with sync_playwright() as p:
        # 使用普通的 launch 启动干净的无痕临时环境，完全不会冲突或锁死矩阵账号的 persistent 目录！
        browser = p.chromium.launch(
            headless=settings.toutiao_headless,
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"]
        )
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        
        # 监听流量
        context.on("response", on_response)
        
        page = context.new_page()
        try:
            # 设定 20 秒超时
            page.goto(target_url, wait_until="domcontentloaded", timeout=20000)
            print("页面已加载，等待列表渲染...")
            
            # 强行等待 3.5 秒让 AJAX 数据加载渲染并触发 API
            page.wait_for_timeout(3500)
            
            # 模拟页面滚动，触发懒加载/签名 API，增加数据抓取概率
            page.evaluate("window.scrollTo(0, 500)")
            page.wait_for_timeout(1500)
            
        except Exception as e:
            print(f"Playwright 加载页面异常: {e}")
            # 出错时尝试继续，有可能已经拿到接口数据或部分DOM已经渲染

        # --- 轨道一：流量截获解析 (高精确度，带摘要和清晰原图) ---
        if captured_json_list:
            print(f"【轨道一】流量拦截成功，捕获到 {len(captured_json_list)} 个数据包...")
            for payload in captured_json_list:
                for entry in payload.get("data", []):
                    title = entry.get("title") or entry.get("Title")
                    if not title:
                        continue
                    
                    # 抓取文章 URL
                    item_id = entry.get("item_id") or entry.get("group_id") or entry.get("GroupId")
                    url = f"https://www.toutiao.com/group/{item_id}/" if item_id else entry.get("Url", "")
                    
                    # 抓取封面图
                    cover = ""
                    middle_img = entry.get("middle_image") or entry.get("Image")
                    if isinstance(middle_img, dict):
                        cover = middle_img.get("url", "")
                    elif isinstance(middle_img, str):
                        cover = middle_img

                    # 抓取评论数与阅读/展现数
                    comment_count = entry.get("comment_count") or entry.get("CommentCount") or 0
                    read_count = entry.get("read_count") or entry.get("ReadCount") or entry.get("view_count") or 0

                    # 合并结果
                    articles.append({
                        "title": str(title).strip(),
                        "abstract": entry.get("abstract", "") or entry.get("Abstract", ""),
                        "url": url,
                        "cover": cover,
                        "tags": ["大V监控"],
                        "comment_count": comment_count,
                        "read_count": read_count
                    })
                    
        # --- 轨道二：DOM 树解析 (兜底，当头条接口改版时依然保命) ---
        if not articles:
            print("【轨道二】未捕获到接口流量，启动 DOM 树兜底提取...")
            try:
                # 头条主页改版频繁，我们采用宽泛的多选择器定位
                # 寻找包含 toutiao.com/group/ 的 a 标签，或者 feed-card
                eval_js = """
                () => {
                    const list = [];
                    // 1. 查找所有可能是文章链接的 a 元素
                    const elements = document.querySelectorAll('a[href*="/group/"], a[href*="/w/"], .feed-card-wrapper a');
                    elements.forEach(el => {
                        const href = el.href;
                        const titleEl = el.querySelector('span, h1, h2, h3, p, .title');
                        const titleText = titleEl ? titleEl.innerText : el.innerText;
                        
                        if (titleText && titleText.trim().length > 6) {
                            // 查找祖先卡片看看有没有图片
                            let cover = '';
                            let parent = el.parentElement;
                            for (let i = 0; i < 5; i++) {
                                if (!parent) break;
                                const img = parent.querySelector('img');
                                if (img && img.src) {
                                    cover = img.src;
                                    break;
                                }
                                parent = parent.parentElement;
                            }
                            
                            list.push({
                                title: titleText.trim(),
                                url: href,
                                cover: cover,
                                abstract: ''
                            });
                        }
                    });
                    return list;
                }
                """
                dom_items = page.evaluate(eval_js)
                # 去重
                seen_titles = set()
                for item in dom_items:
                    t = item["title"]
                    if t not in seen_titles:
                        seen_titles.add(t)
                        item["tags"] = ["大V监控"]
                        articles.append(item)
                print(f"【轨道二】DOM 树提取完毕，解析到 {len(articles)} 条文章")
            except Exception as e:
                print(f"DOM 树解析异常: {e}")

        # 关闭浏览器
        browser.close()

    # 终极去重，防止拦截流量时产生重复
    unique_articles = []
    seen = set()
    for art in articles:
        clean_title = art["title"].lower().strip()
        if clean_title not in seen:
            seen.add(clean_title)
            unique_articles.append(art)

    print(f"[{target_url}] 抓取流程结束，共捕获唯一发文 {len(unique_articles)} 篇。")
    return unique_articles
