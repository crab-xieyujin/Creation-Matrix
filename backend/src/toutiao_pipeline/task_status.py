from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


def _status_dir(output_dir: Path) -> Path:
    path = output_dir / "task_status"
    path.mkdir(parents=True, exist_ok=True)
    return path


def status_file_path(output_dir: Path, account_name: str) -> Path:
    safe_name = "".join(char if char.isalnum() or char in {"-", "_"} else "_" for char in account_name)
    return _status_dir(output_dir) / f"{safe_name}.json"


def write_task_status(
    output_dir: Path,
    account_name: str,
    step: str,
    status: str = "running",
    message: str = "",
) -> dict[str, Any]:
    payload = {
        "account_name": account_name,
        "step": step,
        "status": status,
        "message": message,
        "updated_at": datetime.now().strftime("%H:%M:%S"),
    }
    status_file_path(output_dir, account_name).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return payload


def read_task_status(output_dir: Path, account_name: str) -> dict[str, Any] | None:
    path = status_file_path(output_dir, account_name)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
