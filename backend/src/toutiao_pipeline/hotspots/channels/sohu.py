from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from ..base import BaseCrawler, HotspotItem
from typing import List


class SohuCrawler(BaseCrawler):
    platform = "sohu"

    def fetch(self) -> List[HotspotItem]:
        url = "https://www.sohu.com/c/8/1460"
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return []

        soup = BeautifulSoup(response.text, "html.parser")
        items = []
        seen_titles = set()

        for anchor in soup.find_all("a", href=True):
            title = " ".join(anchor.get_text(" ", strip=True).split())
            href = anchor.get("href", "").strip()
            if not title or len(title) < 8:
                continue
            if title in seen_titles:
                continue
            if not (
                href.startswith("/a/")
                or href.startswith("//www.sohu.com/a/")
                or href.startswith("https://www.sohu.com/a/")
            ):
                continue

            seen_titles.add(title)
            items.append(
                HotspotItem(
                    title=title,
                    url=urljoin("https://www.sohu.com", href),
                    platform=self.platform,
                    metrics=[],
                )
            )

            if len(items) >= 20:
                break

        return items
