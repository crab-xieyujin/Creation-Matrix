
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

user_data_dir = Path("d:/item/toutiao/.browser/toutiao/科技号-AI视角").resolve()
print(f"尝试启动目录: {user_data_dir}")

try:
    with sync_playwright() as p:
        browser = p.chromium.launch_persistent_context(
            user_data_dir=str(user_data_dir),
            headless=False,
            channel="chrome"
        )
        print("启动成功！")
        page = browser.new_page()
        page.goto("https://www.toutiao.com")
        print(f"当前页面标题: {page.title()}")
        browser.close()
except Exception as e:
    print(f"启动失败: {type(e).__name__}: {e}")
