import requests
import json

try:
    res = requests.get("http://127.0.0.1:8000/api/hotspots/data")
    print(json.dumps(res.json(), indent=2, ensure_ascii=False))
except Exception as e:
    print(f"Error: {e}")
