from ..base import BaseCrawler, HotspotItem
from typing import List

class DouyinCrawler(BaseCrawler):
    platform = "douyin"
    
    def fetch(self) -> List[HotspotItem]:
        # 抖音网页版热搜接口
        url = "https://www.douyin.com/aweme/v1/web/hot/search/list/"
        # 抖音可能需要一些特定的 cookie 或 referer
        self.headers["Referer"] = "https://www.douyin.com/hot"
        
        data = self._get(url)
        if not data or "data" not in data or "word_list" not in data["data"]:
            return []
        
        items = []
        for entry in data["data"]["word_list"]:
            title = entry.get("word", "")
            hot_score = str(entry.get("hot_value", ""))
            
            # 抖音热搜链接通常需要拼接
            url = f"https://www.douyin.com/hot/{entry.get('sentence_id')}"
            
            items.append(HotspotItem(
                title=title,
                url=url,
                hot_score=hot_score,
                platform=self.platform,
                metrics=[
                    {"label": "热度值", "value": hot_score},
                ],
            ))
        return items
