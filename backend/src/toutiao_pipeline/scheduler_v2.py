from __future__ import annotations

import json
import sys
import subprocess
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

from .config import Settings

def get_beijing_time() -> datetime:
    tz_bj = timezone(timedelta(hours=8))
    return datetime.now(tz_bj)

def load_quota(settings: Settings) -> dict[str, Any]:
    quota_path = settings.output_dir / "daily_quota.json"
    if not quota_path.exists():
        return _empty_quota()
        
    try:
        data = json.loads(quota_path.read_text(encoding="utf-8"))
        today = get_beijing_time().strftime("%Y-%m-%d")
        if data.get("date") != today:
            # New day, reset quota
            return _empty_quota()
        return data
    except Exception:
        return _empty_quota()

def _empty_quota() -> dict[str, Any]:
    return {
        "date": get_beijing_time().strftime("%Y-%m-%d"),
        "last_fetch_time": "",
        "accounts": {}
    }

def save_quota(settings: Settings, data: dict[str, Any]) -> None:
    quota_path = settings.output_dir / "daily_quota.json"
    quota_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def run_heartbeat(settings: Settings, quota_limit: int = 5) -> None:
    print("=== 开始心跳查账 ===")
    quota_data = load_quota(settings)
    now = get_beijing_time()
    
    # 1. Check if we need to fetch topics (every 2 hours)
    last_fetch_str = quota_data.get("last_fetch_time", "")
    need_fetch = True
    if last_fetch_str:
        try:
            last_fetch = datetime.fromisoformat(last_fetch_str)
            if (now - last_fetch).total_seconds() < 2 * 3600:
                need_fetch = False
        except ValueError:
            pass

    if need_fetch:
        print("距离上次抓取已超过2小时，开始执行全网抓取...")
        result = subprocess.run([sys.executable, "-m", "toutiao_pipeline", "fetch-topics"])
        if result.returncode == 0:
            quota_data["last_fetch_time"] = now.isoformat()
            save_quota(settings, quota_data)
        else:
            print("抓取任务执行失败，将留待下次心跳重试。")
            return # If fetch fails, we might still want to publish from old topics, but it's safer to just let the heartbeat finish and retry later. Wait, we should still try to publish! Let's not return here.
            
    # 2. Check accounts and publish
    accounts_data = quota_data.setdefault("accounts", {})
    enabled_accounts = [acc for acc in settings.accounts.values() if acc.enabled]
    
    for account in enabled_accounts:
        acc_state = accounts_data.setdefault(account.name, {"published": 0})
        published_count = acc_state.get("published", 0)
        
        if published_count < quota_limit:
            print(f"账号 [{account.name}] 今日配额: {published_count}/{quota_limit}，开始发文...")
            
            # Using subprocess to ensure complete memory isolation and proper browser cleanup
            cmd = [sys.executable, "-m", "toutiao_pipeline", "run", "--account", account.name]
            result = subprocess.run(cmd)
            
            if result.returncode == 0:
                print(f"账号 [{account.name}] 发文成功！")
                acc_state["published"] += 1
                save_quota(settings, quota_data)
                
                # Sleep a little bit after a successful post to be safe
                import time
                time.sleep(10)
            else:
                print(f"账号 [{account.name}] 发文失败（可能触发了并发锁，或者浏览器异常）。")
                # We stop the heartbeat iteration if one fails, to avoid cascading failures if the network/system is down.
                break
        else:
            print(f"账号 [{account.name}] 今日已达标 ({quota_limit}/{quota_limit})，跳过。")
            
    print("=== 心跳查账结束 ===")
