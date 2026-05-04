from ..base import BaseCrawler, HotspotItem
from typing import List


class NeteaseCrawler(BaseCrawler):
    platform = "netease"

    def fetch(self) -> List[HotspotItem]:
        url = "https://gw.m.163.com/nc-main/api/v1/hqc/no-repeat-hot-list"
        data = self._get(url)
        if not data or "data" not in data or "items" not in data["data"]:
            return []

        items = []
        for entry in data["data"]["items"]:
            title = entry.get("title", "")
            content_id = entry.get("contentId", "")
            url = f"https://www.163.com/dy/article/{content_id}.html" if content_id else ""
            hot_score = str(entry.get("hotValue", ""))
            comments = int(entry.get("commentCount") or 0)
            likes = int(entry.get("votecount") or 0)
            shares = int(entry.get("threadVote") or 0)
            read_count = str(entry.get("click", ""))

            items.append(
                HotspotItem(
                    title=title,
                    url=url,
                    hot_score=hot_score,
                    comments=comments,
                    likes=likes,
                    shares=shares,
                    read_count=read_count,
                    platform=self.platform,
                    cover=entry.get("img", ""),
                    author=entry.get("source", ""),
                    metrics=[
                        {"label": "评论", "value": comments},
                        {"label": "点赞", "value": likes},
                        {"label": "转发", "value": shares},
                        {"label": "阅读", "value": read_count},
                        {"label": "热度", "value": hot_score},
                    ],
                )
            )
        return items
