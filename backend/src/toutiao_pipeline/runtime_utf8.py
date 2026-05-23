from __future__ import annotations

import os
import sys


def configure_utf8_environment() -> None:
    """Make Windows and child processes consistently prefer UTF-8."""
    os.environ.setdefault("PYTHONUTF8", "1")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")


def configure_utf8_stdio() -> None:
    """Reconfigure stdio so terminal output does not depend on the host code page."""
    for stream_name in ("stdin", "stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if stream is None or not hasattr(stream, "reconfigure"):
            continue
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            continue


def configure_utf8_runtime() -> None:
    configure_utf8_environment()
    configure_utf8_stdio()
