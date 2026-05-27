import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import List, Dict, Any

from .channels.toutiao import ToutiaoCrawler
from .channels.douyin import DouyinCrawler
from .channels.baidu import BaiduCrawler
from .channels.netease import NeteaseCrawler
from .channels.tencent import TencentCrawler
from .channels.sohu import SohuCrawler
from .channels.toutiao_ent import ToutiaoEntCrawler


class HotspotManager:
    def __init__(self, config_path: str = "hotspot_config.json", cache_ttl_seconds: int = 180):
        self.config_path = Path(config_path)
        self.crawlers = {
            "toutiao": ToutiaoCrawler(),
            "douyin": DouyinCrawler(),
            "baidu": BaiduCrawler(),
            "netease": NeteaseCrawler(),
            "tencent": TencentCrawler(),
            "sohu": SohuCrawler(),
            "toutiao_ent": ToutiaoEntCrawler(),
        }
        self.config = self._load_config()
        self.cache_ttl_seconds = cache_ttl_seconds
        
        # 本地持久化缓存文件，防止重启服务（双击bat）时缓存被清空
        self.cache_file = Path("output/hotspots_cache.json")
        self._cache_data = self._load_cache_file()
        self._cache_timestamp = self._get_cache_file_mtime()
        
        self._cache_lock = threading.Lock()
        self._refresh_lock = threading.Lock()
        self._refreshing = False

    def _load_cache_file(self) -> Dict[str, List[Dict[str, Any]]]:
        if self.cache_file.exists():
            try:
                import json
                return json.loads(self.cache_file.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {}

    def _get_cache_file_mtime(self) -> float:
        if self.cache_file.exists():
            try:
                return self.cache_file.stat().st_mtime
            except Exception:
                pass
        return 0.0

    def _load_config(self) -> Dict[str, bool]:
        if self.config_path.exists():
            try:
                return json.loads(self.config_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {name: False for name in self.crawlers.keys()}

    def save_config(self, config: Dict[str, bool]):
        self.config = config
        self.config_path.write_text(json.dumps(config, indent=2), encoding="utf-8")

    def get_channels(self) -> List[Dict[str, Any]]:
        names = {
            "toutiao": "今日头条",
            "douyin": "抖音",
            "baidu": "百家号",
            "netease": "网易新闻",
            "tencent": "腾讯新闻",
            "sohu": "搜狐号",
            "toutiao_ent": "头条娱乐频道",
        }
        return [
            {"id": name, "name": names.get(name, name.capitalize()), "enabled": self.config.get(name, False)}
            for name in self.crawlers.keys()
        ]

    def _enabled_crawlers(self) -> Dict[str, Any]:
        return {
            name: crawler
            for name, crawler in self.crawlers.items()
            if self.config.get(name, False)
        }

    def _fetch_channel(self, name: str, crawler: Any) -> List[Dict[str, Any]]:
        try:
            items = crawler.fetch()
            return [item.to_dict() for item in items]
        except Exception as e:
            print(f"Error crawling {name}: {e}")
            return []

    def _fetch_all_enabled_fresh(self) -> Dict[str, List[Dict[str, Any]]]:
        enabled = self._enabled_crawlers()
        if not enabled:
            return {}

        results: Dict[str, List[Dict[str, Any]]] = {name: [] for name in enabled.keys()}
        max_workers = min(len(enabled), 6)

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_map = {
                executor.submit(self._fetch_channel, name, crawler): name
                for name, crawler in enabled.items()
            }
            for future in as_completed(future_map):
                name = future_map[future]
                try:
                    results[name] = future.result()
                except Exception as e:
                    print(f"Error resolving crawler future {name}: {e}")
                    results[name] = []

        return results

    def _is_cache_fresh(self) -> bool:
        return bool(self._cache_data) and (time.time() - self._cache_timestamp) < self.cache_ttl_seconds

    def _update_cache(self, data: Dict[str, List[Dict[str, Any]]]):
        with self._cache_lock:
            self._cache_data = data
            self._cache_timestamp = time.time()
            # 将新抓取的数据持久化保存到本地文件
            try:
                self.cache_file.parent.mkdir(parents=True, exist_ok=True)
                self.cache_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            except Exception as e:
                print(f"Failed to write hotspots cache file: {e}")

    def _refresh_cache(self):
        if not self._refresh_lock.acquire(blocking=False):
            return

        self._refreshing = True
        try:
            data = self._fetch_all_enabled_fresh()
            self._update_cache(data)
        finally:
            self._refreshing = False
            self._refresh_lock.release()

    def refresh_cache_async(self):
        if self._refreshing:
            return
        thread = threading.Thread(target=self._refresh_cache, daemon=True)
        thread.start()

    def fetch_all_enabled(self, force_refresh: bool = False) -> Dict[str, List[Dict[str, Any]]]:
        with self._cache_lock:
            cached = dict(self._cache_data)
            is_fresh = self._is_cache_fresh()

        if force_refresh:
            self._refresh_cache()
            with self._cache_lock:
                return dict(self._cache_data)

        if is_fresh:
            return cached

        # 核心改动：永远只在后台线程中抓取（refresh_cache_async），并立即返回当前缓存的数据。
        # 即使是首次运行或刚刚双击启动，也会立即返回空字典，防止同步阻塞 HTTP API 响应。
        self.refresh_cache_async()
        return cached
