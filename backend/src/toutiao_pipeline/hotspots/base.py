import requests
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime

class HotspotItem:
    def __init__(
        self,
        title: str,
        url: str,
        hot_score: str = "",
        likes: int = 0,
        comments: int = 0,
        shares: int = 0,
        read_count: str = "",
        cover: str = "",
        author: str = "",
        platform: str = "",
        metrics: Optional[List[Dict[str, Any]]] = None,
    ):
        self.title = title
        self.url = url
        self.hot_score = hot_score
        self.likes = likes
        self.comments = comments
        self.shares = shares
        self.read_count = read_count
        self.cover = cover
        self.author = author
        self.platform = platform
        self.metrics = metrics or []
        self.timestamp = datetime.now().isoformat()

    def to_dict(self):
        return self.__dict__

class BaseCrawler(ABC):
    platform = "base"
    
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }

    @abstractmethod
    def fetch(self) -> List[HotspotItem]:
        pass

    def _get(self, url: str, params: Optional[Dict] = None) -> Any:
        try:
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None
