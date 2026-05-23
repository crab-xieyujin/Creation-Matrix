"""
测试头条图片上传 API
从真实的 Playwright browser profile 提取 Cookie，测试上传接口
"""
import os
import sys
import json
import glob
import sqlite3
import shutil
import tempfile
import requests
from pathlib import Path


BROWSER_BASE = Path(r"D:\item\toutiao\.browser\toutiao")


def get_cookies_from_profile(account_folder: Path) -> dict:
    """从 Chrome Profile 里提取 mp.toutiao.com 的明文 cookie"""
    cookie_db = account_folder / "Default" / "Network" / "Cookies"
    if not cookie_db.exists():
        print(f"  Cookies DB not found: {cookie_db}")
        return {}

    # Chrome 锁住中，复制一份再读
    tmp = tempfile.mktemp(suffix=".db")
    shutil.copy2(str(cookie_db), tmp)

    cookies = {}
    try:
        conn = sqlite3.connect(tmp)
        cur = conn.cursor()
        cur.execute(
            "SELECT name, value, host_key FROM cookies WHERE host_key LIKE '%toutiao%'"
        )
        for name, value, host in cur.fetchall():
            if value:
                cookies[name] = value
        conn.close()
    except Exception as e:
        print(f"  读取 cookies 失败: {e}")
    finally:
        try:
            os.unlink(tmp)
        except Exception:
            pass

    return cookies


def test_upload_api(session: requests.Session, image_path: Path) -> None:
    """测试头条已知的图片上传接口"""
    endpoints = [
        # 文章图片内容上传
        ("POST", "https://mp.toutiao.com/mp/agc/article/upload_material", "multipart"),
        ("POST", "https://mp.toutiao.com/mp/upload_image/", "multipart"),
        # 创作平台 V4 接口（抓包常见）
        ("POST", "https://mp.toutiao.com/profile_v4/graphic/upload-image", "multipart"),
        # 先 GET 验证登录态
        ("GET",  "https://mp.toutiao.com/profile_v4/index", None),
    ]

    for method, url, upload_type in endpoints:
        print(f"\n  [{method}] {url}")
        try:
            if method == "GET":
                resp = session.get(url, timeout=10, allow_redirects=True)
                print(f"    Status: {resp.status_code}")
                if "login" in resp.url.lower() or resp.status_code in (401, 403):
                    print("    ⚠️  重定向到登录页，Cookie 可能已失效")
                elif resp.status_code == 200:
                    print("    ✅ 登录态有效（未被重定向到登录页）")
            elif upload_type == "multipart":
                with open(image_path, "rb") as f:
                    files = {"image": (image_path.name, f, "image/jpeg")}
                    resp = session.post(url, files=files, timeout=15)
                print(f"    Status: {resp.status_code}")
                text = resp.text[:600]
                print(f"    Response: {text}")
                if resp.status_code == 200:
                    try:
                        data = resp.json()
                        print(f"    ✅ JSON: {json.dumps(data, ensure_ascii=False, indent=2)[:400]}")
                    except Exception:
                        pass
        except Exception as e:
            print(f"    ❌ 异常: {e}")


def main():
    # 找一个有 Cookie 的账号文件夹
    if not BROWSER_BASE.exists():
        print(f"Browser base dir not found: {BROWSER_BASE}")
        sys.exit(1)

    account_folders = [f for f in BROWSER_BASE.iterdir() if f.is_dir()]
    print(f"找到 {len(account_folders)} 个账号文件夹: {[f.name for f in account_folders]}")

    # 找一张测试图片
    image_candidates = (
        list(BROWSER_BASE.parent.parent.glob("**/*.jpg"))[:3] +
        list(BROWSER_BASE.parent.parent.glob("**/*.jpeg"))[:3] +
        list(BROWSER_BASE.parent.parent.glob("**/*.png"))[:3]
    )
    image_candidates = [p for p in image_candidates if ".browser" not in str(p) and "node_modules" not in str(p)]

    if not image_candidates:
        print("找不到测试图片，临时创建一张...")
        from PIL import Image as PILImage
        test_img = Path(r"D:\item\toutiao\test_upload.jpg")
        img = PILImage.new("RGB", (800, 600), color=(73, 109, 137))
        img.save(test_img, "JPEG")
        image_path = test_img
    else:
        image_path = image_candidates[0]

    print(f"使用测试图片: {image_path}")

    for folder in account_folders:
        print(f"\n========= 账号: {folder.name} =========")
        cookies = get_cookies_from_profile(folder)
        if not cookies:
            print("  无有效 Cookie，跳过")
            continue

        key_cookies = {k: v for k, v in cookies.items() if k in ("sessionid", "sid_guard", "uid_tt", "passport_csrf_token", "csrftoken", "sso_auth")}
        print(f"  关键 cookies: {list(key_cookies.keys())} (共 {len(cookies)} 个)")

        session = requests.Session()
        session.cookies.update(cookies)
        session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
            "Referer": "https://mp.toutiao.com/profile_v4/graphic/publish",
            "Origin": "https://mp.toutiao.com",
        })

        test_upload_api(session, image_path)
        print("\n  测试完成，只测第一个有效账号")
        break


if __name__ == "__main__":
    main()
