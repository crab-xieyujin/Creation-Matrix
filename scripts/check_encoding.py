from __future__ import annotations

import subprocess
import sys
from pathlib import Path

TEXT_SUFFIXES = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".json",
    ".md",
    ".yml",
    ".yaml",
    ".txt",
    ".bat",
    ".ps1",
    ".toml",
    ".env",
}


def tracked_files() -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    files: list[Path] = []
    for raw in result.stdout.splitlines():
        path = Path(raw)
        suffix = path.suffix.lower()
        if path.parts and path.parts[0] in {".browser", "output", "scratch"}:
            continue
        if suffix in TEXT_SUFFIXES or path.name in {".env", ".env.example", ".editorconfig", ".gitattributes"}:
            files.append(path)
    return files


def main() -> int:
    decode_failures: list[str] = []
    for path in tracked_files():
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            decode_failures.append(f"{path}: {exc}")
            continue
        if "\ufffd" in text:
            decode_failures.append(f"{path}: contains replacement character U+FFFD")

    if decode_failures:
        print("UTF-8 decode failures:")
        for item in decode_failures:
            print(f"  - {item}")
        return 1

    print("Encoding check passed: tracked text files decode as UTF-8 and no common mojibake markers were found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
