import requests

urls = {
    "tencent_v3": "https://pacaio.match.qq.com/irs/rcd?ext=news&num=20",
    "netease_v3": "https://c.m.163.com/ug/api/w/hot/list/news",
    "sohu_v3": "https://v2.sohu.com/public-api/feed?scene=CH_REALTIME_HOT&sceneId=94&size=20",
}

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
}

for name, url in urls.items():
    print(f"Testing {name}...")
    try:
        res = requests.get(url, headers=headers, timeout=10)
        print(f"Status: {res.status_code}")
        if res.status_code == 200:
            try:
                data = res.json()
                print(f"Data keys: {data.keys()}")
                if name == "tencent_v3":
                    print(f"Sample: {data.get('data', [])[:1]}")
                elif name == "netease_v3":
                    print(f"Sample: {data.get('data', {}).get('items', [])[:1]}")
                elif name == "sohu_v3":
                    print(f"Sample: {data.get('data', [])[:1]}")
            except Exception as e:
                print(f"Failed to parse JSON: {e}")
    except Exception as e:
        print(f"Error: {e}")
    print("-" * 20)
