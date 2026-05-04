from ..base import BaseCrawler, HotspotItem
from typing import List

class ToutiaoCrawler(BaseCrawler):
    platform = "toutiao"
    
    def fetch(self) -> List[HotspotItem]:
        url = "https://www.toutiao.com/hot-event/hot-board/?origin=toutiao_pc"
        data = self._get(url)
        if not data or "data" not in data:
            return []
        
        items = []
        for entry in data["data"]:
            # 头条热榜字段
            title = entry.get("Title", "")
            url = entry.get("Url", "")
            hot_score = entry.get("HotValue", "")
            
            # 模拟获取点赞评论，因为热榜接口通常不带详细指标，除非去爬详情页
            # 这里先填充基本信息，后续如果需要详细指标，可能需要二次抓取
            items.append(HotspotItem(
                title=title,
                url=url,
                hot_score=hot_score,
                platform=self.platform,
                cover=entry.get("Image", {}).get("url", ""),
                metrics=[
                    {"label": "热榜值", "value": hot_score},
                ],
            ))
        return items
