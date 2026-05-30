import json
from ..base import BaseCrawler, HotspotItem
from typing import List

class ToutiaoEntCrawler(BaseCrawler):
    platform = "toutiao_ent"
    
    def fetch(self) -> List[HotspotItem]:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            print("缺少 Playwright 依赖，无法执行头条娱乐频道抓取")
            return []

        target_url = "https://www.toutiao.com/ch/news_entertainment/"
        items = []
        captured_json_list = []

        def on_response(response):
            if "/pc/list/feed" in response.url or "/feed/" in response.url:
                try:
                    payload = response.json()
                    if isinstance(payload, dict) and "data" in payload:
                        captured_json_list.append(payload)
                except Exception:
                    pass

        print(f"正在启动 Playwright 抓取头条娱乐频道 (URL: {target_url})...")
        
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--disable-blink-features=AutomationControlled", "--no-sandbox"]
            )
            context = browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            
            context.on("response", on_response)
            page = context.new_page()
            
            try:
                page.goto(target_url, wait_until="domcontentloaded", timeout=20000)
                page.wait_for_timeout(3500)
                page.evaluate("window.scrollTo(0, 800)")
                page.wait_for_timeout(2000)
                page.evaluate("window.scrollTo(0, 1600)")
                page.wait_for_timeout(2000)
            except Exception as e:
                print(f"Playwright 加载页面异常: {e}")

            if captured_json_list:
                for payload in captured_json_list:
                    for entry in payload.get("data", []):
                        title = entry.get("title") or entry.get("Title")
                        if not title:
                            continue
                        
                        item_id = entry.get("item_id") or entry.get("group_id") or entry.get("GroupId")
                        url = f"https://www.toutiao.com/group/{item_id}/" if item_id else entry.get("Url", "")
                        
                        cover = ""
                        middle_img = entry.get("middle_image") or entry.get("Image")
                        if isinstance(middle_img, dict):
                            cover = middle_img.get("url", "")
                        elif isinstance(middle_img, str):
                            cover = middle_img
                            
                        if not cover and entry.get("image_list"):
                            img_list = entry.get("image_list")
                            if isinstance(img_list, list) and len(img_list) > 0:
                                cover = img_list[0].get("url", "")

                        comment_count = entry.get("comment_count") or entry.get("CommentCount") or 0
                        read_count = entry.get("read_count") or entry.get("ReadCount") or entry.get("view_count") or 0

                        items.append(HotspotItem(
                            title=str(title).strip(),
                            url=url,
                            hot_score=str(read_count),
                            platform=self.platform,
                            cover=cover,
                            metrics=[
                                {"label": "评论", "value": comment_count},
                                {"label": "阅读", "value": read_count},
                            ]
                        ))
            
            browser.close()

        # 去重
        unique_items = []
        seen = set()
        for item in items:
            clean_title = item.title.lower().strip()
            if clean_title not in seen:
                seen.add(clean_title)
                unique_items.append(item)
                
        print(f"头条娱乐频道抓取完毕，共捕获 {len(unique_items)} 条数据。")
        return unique_items
