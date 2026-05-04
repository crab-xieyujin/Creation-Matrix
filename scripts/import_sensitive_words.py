from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RECORDS = ROOT / "output" / "compliance_records.json"

ENABLED = "启用"
CONTAINS = "包含匹配"


@dataclass(frozen=True)
class SourceRepo:
    name: str
    url: str
    license: str
    branch: str | None = None
    include_roots: tuple[str, ...] = ()


SOURCES = (
    SourceRepo(
        name="Konsheng/Sensitive-lexicon",
        url="https://github.com/Konsheng/Sensitive-lexicon.git",
        license="MIT",
        include_roots=("Organized", "Vocabulary", "ThirdPartyCompatibleFormats"),
    ),
    SourceRepo(
        name="houbb/sensitive-word-data",
        url="https://github.com/houbb/sensitive-word-data.git",
        license="Apache-2.0",
        include_roots=("src/main/resources",),
    ),
)


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def load_records(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"sensitive_rules": [], "audit_logs": []}
    return json.loads(path.read_text(encoding="utf-8"))


def save_records(path: Path, records: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")


def next_rule_number(records: dict[str, Any]) -> int:
    current = 0
    for rule in records.get("sensitive_rules", []):
        raw_id = str(rule.get("rule_id", ""))
        if raw_id.startswith("RULE-") and raw_id[5:].isdigit():
            current = max(current, int(raw_id[5:]))
    return current + 1


def clone_repo(source: SourceRepo, target: Path) -> None:
    command = ["git", "clone", "--depth", "1"]
    if source.branch:
        command.extend(["--branch", source.branch])
    command.extend([source.url, str(target)])
    subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def iter_text_files(repo_dir: Path, source: SourceRepo) -> list[Path]:
    roots = [repo_dir / root for root in source.include_roots] or [repo_dir]
    files: list[Path] = []
    for root in roots:
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and path.suffix.lower() in {".txt", ".dic"}:
                files.append(path)
    return files


def read_lines(path: Path) -> list[str]:
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return path.read_text(encoding=encoding).splitlines()
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="ignore").splitlines()


def clean_word(line: str) -> str:
    value = line.strip()
    if not value or value.startswith(("#", "//", "--")):
        return ""
    if "\t" in value:
        value = value.split("\t", 1)[0].strip()
    return value.strip(" \ufeff,，;；|")


def is_useful_word(word: str) -> bool:
    if not word:
        return False
    if len(word) > 80:
        return False
    if word.isascii() and len(word) < 3:
        return False
    return len(word) >= 2


def classify(path: Path, word: str) -> tuple[str, str, str]:
    haystack = f"{path.as_posix()} {word}".lower()
    if any(token in haystack for token in ("政治", "涉政", "反动")):
        return "政治", "高", "进入人工审核"
    if any(token in haystack for token in ("色情", "低俗", "sex", "porn", "涉黄")):
        return "色情低俗", "高", "拒绝输出"
    if any(token in haystack for token in ("枪", "爆", "毒品", "赌博", "违法", "犯罪", "恐怖")):
        return "违法犯罪", "高", "拒绝提交"
    if any(token in haystack for token in ("暴力", "恐吓", "自杀", "死亡")):
        return "暴力恐怖", "高", "进入人工审核"
    if any(token in haystack for token in ("广告", "网址", "诈骗", "欺诈", "营销")):
        return "欺诈违规", "中", "进入人工审核"
    if any(token in haystack for token in ("辱骂", "脏", "骂", "dirty", "profane")):
        return "低俗辱骂", "低", "弱化提示"
    if any(token in haystack for token in ("谣言", "虚假")):
        return "虚假信息", "中", "进入人工审核"
    return "不良信息", "中", "进入人工审核"


def collect_words(work_dir: Path) -> list[dict[str, str]]:
    collected: list[dict[str, str]] = []
    for source in SOURCES:
        repo_dir = work_dir / source.name.replace("/", "__")
        clone_repo(source, repo_dir)
        for file_path in iter_text_files(repo_dir, source):
            relative_path = file_path.relative_to(repo_dir)
            for line in read_lines(file_path):
                word = clean_word(line)
                if not is_useful_word(word):
                    continue
                category, risk_level, action = classify(relative_path, word)
                collected.append(
                    {
                        "keyword": word,
                        "category": category,
                        "risk_level": risk_level,
                        "action": action,
                        "status": ENABLED,
                        "match_mode": CONTAINS,
                        "note": f"开源导入: {source.name}/{relative_path.as_posix()} ({source.license})",
                        "updated_by": "open-source-import",
                    }
                )
    return collected


def merge_rules(records: dict[str, Any], imported: list[dict[str, str]], *, limit: int | None) -> int:
    rules = records.setdefault("sensitive_rules", [])
    existing = {str(rule.get("keyword", "")).strip().casefold() for rule in rules}
    next_number = next_rule_number(records)
    added = 0
    timestamp = now()

    for item in imported:
        key = item["keyword"].strip().casefold()
        if key in existing:
            continue
        rules.append(
            {
                "rule_id": f"RULE-{next_number:03d}",
                "keyword": item["keyword"],
                "category": item["category"],
                "risk_level": item["risk_level"],
                "action": item["action"],
                "status": item["status"],
                "match_mode": item["match_mode"],
                "note": item["note"],
                "updated_by": item["updated_by"],
                "updated_at": timestamp,
            }
        )
        existing.add(key)
        next_number += 1
        added += 1
        if limit is not None and added >= limit:
            break

    if added:
        records.setdefault("audit_logs", []).insert(
            0,
            {
                "log_id": f"LOG{datetime.now().strftime('%Y%m%d%H%M%S')}",
                "operator_id": "open-source-import",
                "module": "敏感词管理",
                "target_id": "sensitive_rules",
                "action": "开源词库导入",
                "before_value": "",
                "after_value": f"新增 {added} 条，来源: {', '.join(source.name for source in SOURCES)}",
                "ip": "",
                "created_at": timestamp,
                "result": "成功",
            },
        )
    return added


def main() -> None:
    parser = argparse.ArgumentParser(description="Import open-source sensitive word lists.")
    parser.add_argument("--records", type=Path, default=DEFAULT_RECORDS)
    parser.add_argument("--limit", type=int, default=None, help="Optional cap for a first import.")
    args = parser.parse_args()

    if shutil.which("git") is None:
        raise SystemExit("git is required to update the open-source word lists")

    records = load_records(args.records)
    with tempfile.TemporaryDirectory(prefix="sensitive-word-import-") as temp:
        imported = collect_words(Path(temp))
    added = merge_rules(records, imported, limit=args.limit)
    save_records(args.records, records)
    print(json.dumps({"imported_candidates": len(imported), "added": added}, ensure_ascii=False))


if __name__ == "__main__":
    main()
