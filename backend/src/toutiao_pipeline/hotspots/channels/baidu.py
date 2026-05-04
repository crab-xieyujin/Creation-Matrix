from ..base import BaseCrawler, HotspotItem
from typing import List

class BaiduCrawler(BaseCrawler):
    platform = "baidu"
    
    def fetch(self) -> List[HotspotItem]:
        url = "https://top.baidu.com/api/board?platform=pc&tab=realtime"
        data = self._get(url)
        if not data or "data" not in data or "cards" not in data["data"]:
            return []
        
        items = []
        for card in data["data"]["cards"]:
            if card.get("component") != "hotList":
                continue
            for entry in card.get("content", []):
                title = entry.get("word", "")
                url = entry.get("rawUrl", "")
                hot_score = entry.get("hotScore", "")
                
                items.append(HotspotItem(
                    title=title,
                    url=url,
                    hot_score=hot_score,
                    platform=self.platform,
                    cover=entry.get("img", ""),
                    metrics=[
                        {"label": "热搜指数", "value": hot_score},
                    ],
                ))
        return items
