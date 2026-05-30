"""
直接替换 publisher.py 中的 _upload_images_and_get_internal_urls 函数
"""
from pathlib import Path

PUB_PATH = Path(r"d:\item\Creation-Matrix\backend\src\toutiao_pipeline\publisher.py")

NEW_FUNC = r'''def _upload_images_and_get_internal_urls(page, image_paths, image_urls):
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
'''

content = PUB_PATH.read_text(encoding="utf-8", errors="replace")

start_marker = "def _upload_images_and_get_internal_urls("
next_marker = "def _focus_body_editor("

start_idx = content.index(start_marker)
end_idx = content.index(next_marker)

new_content = content[:start_idx] + NEW_FUNC + "\n\n" + content[end_idx:]
PUB_PATH.write_text(new_content, encoding="utf-8")

# 验证
lines = new_content.count("\n")
check = "正在通过 API 上传" in new_content
print(f"Done. Total lines: {lines}, sanity check: {check}")
