"""
检查 cookies 数据库的真实内容结构，判断是否加密
"""
import os
import sqlite3
import shutil
import tempfile
from pathlib import Path

BROWSER_BASE = Path(r"D:\item\toutiao\.browser\toutiao")

for folder in BROWSER_BASE.iterdir():
    cookie_db = folder / "Default" / "Network" / "Cookies"
    if not cookie_db.exists():
        continue

    print(f"\n=== {folder.name} ===")
    tmp = tempfile.mktemp(suffix=".db")
    shutil.copy2(str(cookie_db), tmp)
    try:
        conn = sqlite3.connect(tmp)
        cur = conn.cursor()
        # 查表结构
        cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        print("Tables:", [r[0] for r in cur.fetchall()])
        # 查所有列
        cur.execute("PRAGMA table_info(cookies)")
        cols = [r[1] for r in cur.fetchall()]
        print("Columns:", cols)
        # 查几条样本（toutiao 相关）
        cur.execute("SELECT name, host_key, length(value), length(encrypted_value) FROM cookies WHERE host_key LIKE '%toutiao%' LIMIT 5")
        rows = cur.fetchall()
        print(f"Toutiao cookies ({len(rows)} shown):")
        for name, host, vlen, evlen in rows:
            print(f"  {name} @ {host} | value_len={vlen} encrypted_value_len={evlen}")
        conn.close()
    except Exception as e:
        print(f"Error: {e}")
    finally:
        try:
            os.unlink(tmp)
        except Exception:
            pass
    break  # 只检查第一个
