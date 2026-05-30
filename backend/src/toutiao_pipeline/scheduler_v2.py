from __future__ import annotations

import json
import sys
import subprocess
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

from .config import Settings, load_toutiao_accounts


def get_beijing_time() -> datetime:
    tz_bj = timezone(timedelta(hours=8))
    return datetime.now(tz_bj)


# ── Loop status helpers ───────────────────────────────────────────────────────

def _loop_status_path(settings: Settings) -> Path:
    return settings.output_dir / "loop_status.json"


def _loop_stop_flag_path(settings: Settings) -> Path:
    return settings.output_dir / "loop_stop.flag"


def read_loop_status(settings: Settings) -> dict[str, Any]:
    path = _loop_status_path(settings)
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"running": False, "phase": "idle"}


def _write_loop_status(settings: Settings, data: dict[str, Any]) -> None:
    path = _loop_status_path(settings)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _should_stop(settings: Settings) -> bool:
    return _loop_stop_flag_path(settings).exists()


def _clear_stop_flag(settings: Settings) -> None:
    flag = _loop_stop_flag_path(settings)
    if flag.exists():
        flag.unlink()


def stop_loop(settings: Settings) -> None:
    """Write stop flag — the loop will exit after the current account finishes."""
    flag = _loop_stop_flag_path(settings)
    already_stopping = flag.exists()
    flag.parent.mkdir(parents=True, exist_ok=True)
    flag.write_text("stop", encoding="utf-8")
    
    status = read_loop_status(settings)
    if status.get("running"):
        if already_stopping:
            # Force reset if user clicked stop again (e.g. process died)
            status["running"] = False
            status["phase"] = "stopped"
        else:
            status["phase"] = "stopping"
        _write_loop_status(settings, status)


# ── Quota helpers ─────────────────────────────────────────────────────────────

def load_quota(settings: Settings) -> dict[str, Any]:
    quota_path = settings.output_dir / "daily_quota.json"
    if not quota_path.exists():
        return _empty_quota()
    try:
        data = json.loads(quota_path.read_text(encoding="utf-8"))
        today = get_beijing_time().strftime("%Y-%m-%d")
        if data.get("date") != today:
            return _empty_quota()
        return data
    except Exception:
        return _empty_quota()


def _empty_quota() -> dict[str, Any]:
    return {
        "date": get_beijing_time().strftime("%Y-%m-%d"),
        "last_fetch_time": "",
        "accounts": {},
    }


def save_quota(settings: Settings, data: dict[str, Any]) -> None:
    quota_path = settings.output_dir / "daily_quota.json"
    quota_path.parent.mkdir(parents=True, exist_ok=True)
    quota_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# ── Core heartbeat (single round) ────────────────────────────────────────────

def run_heartbeat(settings: Settings, quota_limit: int = 5) -> None:
    """Execute one publishing round across all enabled accounts."""
    print("=== 开始心跳查账 ===")
    quota_data = load_quota(settings)
    now = get_beijing_time()

    # Fetch topics if stale (>2h)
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
            print("抓取任务执行失败，将继续尝试发布。")

    accounts_data = quota_data.setdefault("accounts", {})
    all_accounts = load_toutiao_accounts(settings)
    enabled_accounts = [acc for acc in all_accounts.values() if acc.enabled]

    for account in enabled_accounts:
        acc_state = accounts_data.setdefault(account.name, {"published": 0})
        published_count = acc_state.get("published", 0)

        if published_count < quota_limit:
            print(f"账号 [{account.name}] 今日配额: {published_count}/{quota_limit}，开始发文...")
            cmd = [sys.executable, "-m", "toutiao_pipeline", "run", "--account", account.name]
            result = subprocess.run(cmd)

            if result.returncode == 0:
                print(f"账号 [{account.name}] 发文成功！")
                acc_state["published"] += 1
                save_quota(settings, quota_data)
                time.sleep(10)
            else:
                print(f"账号 [{account.name}] 发文失败（可能触发并发锁或浏览器异常），跳过。")
                continue
        else:
            print(f"账号 [{account.name}] 今日已达标 ({quota_limit}/{quota_limit})，跳过。")

    print("=== 心跳查账结束 ===")


# ── Continuous loop ───────────────────────────────────────────────────────────

def run_loop(settings: Settings, quota_limit: int = 5, interval_hours: float = 2.0) -> None:
    """
    Run one publishing round, then wait interval_hours, then repeat.
    Checks for a stop flag between accounts and before each new round.
    """
    _clear_stop_flag(settings)
    round_num = 0

    while True:
        # ── Check stop before starting a new round ────────────────────────
        if _should_stop(settings):
            _write_loop_status(settings, {
                "running": False, "phase": "stopped", "round": round_num,
            })
            print("=== 检测到停止信号，轮询已终止 ===")
            return

        round_num += 1
        now = get_beijing_time()
        all_accounts = load_toutiao_accounts(settings)
        enabled_accounts = [acc for acc in all_accounts.values() if acc.enabled]
        accounts_status: dict[str, str] = {acc.name: "pending" for acc in enabled_accounts}

        print(f"\n{'='*45}")
        print(f"  第 {round_num} 轮轮询开始  {now.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*45}\n")

        status_data: dict[str, Any] = {
            "running": True,
            "phase": "publishing",
            "round": round_num,
            "round_started_at": now.isoformat(),
            "next_round_at": None,
            "current_account": None,
            "accounts_status": accounts_status,
        }
        _write_loop_status(settings, status_data)

        # ── Fetch topics if stale ─────────────────────────────────────────
        quota_data = load_quota(settings)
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
            print("正在抓取全网热点...")
            result = subprocess.run([sys.executable, "-m", "toutiao_pipeline", "fetch-topics"])
            if result.returncode == 0:
                quota_data["last_fetch_time"] = now.isoformat()
                save_quota(settings, quota_data)
                print("热点抓取完成。")
            else:
                print("热点抓取失败，将继续使用历史数据。")

        # ── Execute each account ──────────────────────────────────────────
        # 注意：每次循环都重新读取 quota_data，确保跨轮次数据最新
        quota_data = load_quota(settings)
        accounts_data = quota_data.setdefault("accounts", {})

        for account in enabled_accounts:
            if _should_stop(settings):
                break

            # ── 每日配额检查：超额账号本轮跳过 ──────────────────────────
            acc_state = accounts_data.setdefault(account.name, {"published": 0})
            published_today = acc_state.get("published", 0)
            if published_today >= quota_limit:
                print(f">>> 账号 [{account.name}] 今日已发文 {published_today}/{quota_limit}，已达配额上限，本轮跳过。")
                accounts_status[account.name] = "quota_reached"
                _write_loop_status(settings, status_data)
                continue

            accounts_status[account.name] = "running"
            status_data["current_account"] = account.name
            _write_loop_status(settings, status_data)

            print(f"\n>>> [{round_num}轮] 账号 [{account.name}] 开始执行（今日已发 {published_today}/{quota_limit}）...")
            cmd = [sys.executable, "-m", "toutiao_pipeline", "run", "--account", account.name]
            result = subprocess.run(cmd)

            if result.returncode == 0:
                print(f">>> 账号 [{account.name}] 执行成功！")
                accounts_status[account.name] = "success"
                acc_state["published"] = published_today + 1
                save_quota(settings, quota_data)
                _write_loop_status(settings, status_data)
                time.sleep(10)
            else:
                print(f">>> 账号 [{account.name}] 执行失败，跳过。")
                accounts_status[account.name] = "failed"
                _write_loop_status(settings, status_data)

        # ── Stop check after round ────────────────────────────────────────
        if _should_stop(settings):
            _write_loop_status(settings, {
                "running": False, "phase": "stopped", "round": round_num,
                "accounts_status": accounts_status,
            })
            print("=== 检测到停止信号，轮询已终止 ===")
            return

        # ── Wait for next round ───────────────────────────────────────────
        next_round_at = get_beijing_time() + timedelta(hours=interval_hours)
        print(f"\n=== 第 {round_num} 轮完成，下一轮将在 {next_round_at.strftime('%H:%M:%S')} 开始 ===\n")

        status_data.update({
            "phase": "waiting",
            "next_round_at": next_round_at.isoformat(),
            "current_account": None,
        })
        _write_loop_status(settings, status_data)

        wait_seconds = int(interval_hours * 3600)
        while wait_seconds > 0:
            if _should_stop(settings):
                _write_loop_status(settings, {
                    "running": False, "phase": "stopped", "round": round_num,
                    "accounts_status": accounts_status,
                })
                print("=== 检测到停止信号，轮询已终止 ===")
                return
            time.sleep(min(5, wait_seconds))
            wait_seconds -= 5
