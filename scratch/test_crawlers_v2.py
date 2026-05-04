import requests

urls = {
    "netease_new": "https://c.m.163.com/nc/article/headline/T1348647853363/0-20.html",
    "tencent_new": "https://view.inews.qq.com/getIndexNewslist",
    "sohu_new": "https://v2.sohu.com/public-api/feed?scene=CH_REALTIME_HOT&sceneId=94&size=20",
}

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://www.sohu.com/"
}

for name, url in urls.items():
    print(f"Testing {name}...")
    try:
        res = requests.get(url, headers=headers, timeout=10)
        print(f"Status: {res.status_code}")
        if res.status_code == 200:
            try:
                data = res.json()
                print(f"Data type: {type(data)}")
                if isinstance(data, dict):
                    print(f"Keys: {list(data.keys())}")
                elif isinstance(data, list):
                    print(f"Length: {len(data)}")
                
                # Sample data
                if name == "netease_new":
                    print(f"Sample: {data.get('T1348647853363', [])[:1]}")
                elif name == "tencent_new":
                    print(f"Sample: {data.get('data', [])[:1]}")
                elif name == "sohu_new":
                    print(f"Sample: {data[:1]}")
            except Exception as e:
                print(f"Failed to parse JSON: {e}")
                print(f"Text preview: {res.text[:200]}")
    except Exception as e:
        print(f"Error: {e}")
    print("-" * 20)
