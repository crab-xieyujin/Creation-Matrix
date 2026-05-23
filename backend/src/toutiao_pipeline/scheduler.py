from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .config import ToutiaoAccount


def pick_next_account(
    accounts: dict[str, ToutiaoAccount],
    state_path: Path,
    persist: bool = True,
) -> ToutiaoAccount:
    enabled = [accounts[name] for name in sorted(accounts) if accounts[name].enabled]
    if not enabled:
        raise RuntimeError("没有可用于轮询的启用账号。")

    state_path.parent.mkdir(parents=True, exist_ok=True)
    if state_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))
        last_account = state.get("last_account")
    else:
        last_account = None

    if last_account:
        for index, account in enumerate(enabled):
            if account.name == last_account:
                selected = enabled[(index + 1) % len(enabled)]
                break
        else:
            selected = enabled[0]
    else:
        selected = enabled[0]

    if persist:
        state_path.write_text(
            json.dumps({"last_account": selected.name}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return selected


def install_windows_task(
    task_name: str,
    schedule_time: str,
    script_path: Path,
    workdir: Path,
    topic_index: int,
) -> None:
    command = (
        f'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "{script_path}" '
        f'-Workdir "{workdir}" -TopicIndex {topic_index}'
    )
    subprocess.run(
        [
            "schtasks",
            "/Create",
            "/F",
            "/SC",
            "DAILY",
            "/TN",
            task_name,
            "/ST",
            schedule_time,
            "/TR",
            command,
        ],
        check=True,
    )


def query_windows_task(task_name: str) -> str:
    result = subprocess.run(
        ["schtasks", "/Query", "/TN", task_name, "/FO", "LIST", "/V"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout
