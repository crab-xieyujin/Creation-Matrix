import requests

urls = {
    "netease": "https://m.163.com/fe/api/hot/news/list",
    "tencent": "https://r.inews.qq.com/getHotEntry",
    "sohu": "https://v2.sohu.com/integration-api/mix/region/94",
    "baidu": "https://top.baidu.com/api/board?platform=pc&tab=realtime"
}

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

for name, url in urls.items():
    print(f"Testing {name}...")
    try:
        res = requests.get(url, headers=headers, timeout=10)
        print(f"Status: {res.status_code}")
        if res.status_code == 200:
            try:
                data = res.json()
                print(f"Data keys: {data.keys() if isinstance(data, dict) else 'Not a dict'}")
                if name == "netease":
                    print(f"Netease data: {data.get('data', {}).get('items', [])[:1]}")
                elif name == "tencent":
                    print(f"Tencent data: {data.get('data', {}).get('list', [])[:1]}")
                elif name == "sohu":
                    print(f"Sohu data: {data.get('data', [])[:1]}")
            except:
                print("Failed to parse JSON")
                print(f"Text preview: {res.text[:200]}")
        else:
            print(f"Text preview: {res.text[:200]}")
    except Exception as e:
        print(f"Error: {e}")
    print("-" * 20)
