"""
拦截 /spice/image 接口的响应，获取图片上传成功后的 JSON 格式
这样我们就可以复刻这个 API 调用
"""
from pathlib import Path
from toutiao_pipeline.config import load_settings, resolve_toutiao_account

settings = load_settings()
account = resolve_toutiao_account(settings, None)

print(f"Using account: {account.name}")
print("\n>>> 打开浏览器后，请上传一张图片（点编辑器图片按钮 -> 本地上传）")
print(">>> 等待 60 秒\n")

from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    context = pw.chromium.launch_persistent_context(
        user_data_dir=str(account.user_data_dir),
        headless=False,
        args=["--disable-blink-features=AutomationControlled"],
    )
    page = context.new_page()

    def on_response(response):
        if "/spice/image" in response.url:
            print(f"\n[SPICE IMAGE RESPONSE] {response.url}")
            try:
                body = response.body()
                print(f"  Response body: {body.decode('utf-8', errors='replace')[:2000]}")
            except Exception as e:
                print(f"  Error reading body: {e}")
        if "/mp/agw/article/publish" in response.url and response.request.method == "POST":
            print(f"\n[PUBLISH RESPONSE] {response.url}")
            try:
                body = response.body()
                print(f"  Response body: {body.decode('utf-8', errors='replace')[:1000]}")
            except Exception as e:
                print(f"  Error reading body: {e}")

    def on_request(request):
        if "/spice/image" in request.url:
            print(f"\n[SPICE IMAGE REQUEST]")
            print(f"  URL: {request.url}")
            print(f"  Method: {request.method}")
            headers = request.headers
            # 打印关键 headers
            for k in ["content-type", "x-csrftoken", "referer", "cookie"]:
                if k in headers:
                    v = headers[k]
                    print(f"  {k}: {v[:120]}")

    page.on("request", on_request)
    page.on("response", on_response)

    page.goto("https://mp.toutiao.com/profile_v4/graphic/publish", wait_until="domcontentloaded")
    print(f"Page loaded: {page.url}")
    page.wait_for_timeout(60_000)

    context.close()
