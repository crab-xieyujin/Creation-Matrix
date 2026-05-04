from ..base import BaseCrawler, HotspotItem
from typing import List


class TencentCrawler(BaseCrawler):
    platform = "tencent"

    def fetch(self) -> List[HotspotItem]:
        url = "https://i.news.qq.com/web_feed/getHotModuleList"
        params = {
            "base_req[from]": "pc",
            "forward": "2",
            "channel_id": "news_news_top",
            "item_count": 20,
            "flush_num": 1,
            "qimei36": "toutiao-dashboard",
            "device_id": "toutiao-dashboard",
        }
        data = self._get(url, params=params)
        if not data or "data" not in data:
            return []

        items = []
        for entry in data["data"]:
            interaction = entry.get("interation_info", {})
            link_info = entry.get("link_info", {})
            title = entry.get("title", "")
            page_url = link_info.get("url") or link_info.get("share_url") or ""
            hot_score = str(interaction.get("read_num", ""))
            comments = int(interaction.get("commet_num") or 0)
            shares = int(interaction.get("share_num") or 0)
            reads = str(interaction.get("read_num", ""))
            collects = int(interaction.get("collect_num") or 0)
            cover = ""
            pic_info = entry.get("pic_info", {})
            big_images = pic_info.get("big_img") or []
            if big_images:
                cover = big_images[0]

            items.append(
                HotspotItem(
                    title=title,
                    url=page_url,
                    hot_score=hot_score,
                    comments=comments,
                    shares=shares,
                    read_count=reads,
                    platform=self.platform,
                    cover=cover,
                    metrics=[
                        {"label": "评论", "value": comments},
                        {"label": "分享", "value": shares},
                        {"label": "阅读", "value": reads},
                        {"label": "收藏", "value": collects},
                    ],
                )
            )
        return items
