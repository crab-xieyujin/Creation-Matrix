import sys
import os
from pathlib import Path
import sqlite3
import json
import requests

# 确保能导入 toutiao_pipeline
sys.path.append(str(Path(__file__).resolve().parent.parent / "src"))

from toutiao_pipeline.config import load_settings

def parse_json_array(content: str) -> list:
    content = content.strip()
    import re
    content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()
    if "```json" in content:
        content = content.split("```json", 1)[1].split("```", 1)[0].strip()
    elif "```" in content:
        content = content.split("```", 1)[1].split("```", 1)[0].strip()
    try:
        parsed = json.loads(content)
        return parsed if isinstance(parsed, list) else []
    except Exception:
        return []

def main():
    settings = load_settings()
    db_path = settings.output_dir / "toutiao.db"
    if not db_path.exists():
        print("数据库不存在")
        return

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 查询所有尚未消费的话题
    cursor.execute("""
        SELECT id, title, tags, raw 
        FROM topics 
        WHERE id NOT IN (SELECT topic_id FROM topic_consumption)
    """)
    rows = cursor.fetchall()
    
    topics_to_update = []
    for r in rows:
        topics_to_update.append({
            "id": r["id"],
            "title": r["title"],
            "tags": r["tags"] or "",
            "raw": json.loads(r["raw"]) if r["raw"] else {}
        })

    if not topics_to_update:
        print("没有需要补充标签的未消费话题。")
        return

    print(f"找到 {len(topics_to_update)} 个待补充标签的话题，开始调用 AI...")

    batch_size = 20
    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }

    updated_count = 0

    for i in range(0, len(topics_to_update), batch_size):
        batch = topics_to_update[i : i + batch_size]
        titles = [t["title"] for t in batch]

        prompt = f"""你是一名资深内容运营专家。
任务：请为以下每个热点新闻话题分配2~4个丰富、可扩展的语义标签。发挥发散性思维，不要局限于内置标签。

话题列表：
{json.dumps(titles, ensure_ascii=False, indent=2)}

要求：
1. 返回一个 JSON 数组，数组长度必须与话题列表完全一致，并一一对应。
2. 数组的每个元素也是一个数组，包含至少2个以上的字符串标签（如：["社会", "职场", "热点争议"]）。
3. 直接输出合法的 JSON，不要带任何 Markdown 代码块，不要包含任何多余解释说明！
"""
        try:
            response = requests.post(
                f"{settings.openai_base_url}/chat/completions",
                headers=headers,
                json={
                    "model": settings.openai_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.5,
                },
                timeout=60,
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"].strip()
            print("AI Response:", content)
            tags_list = parse_json_array(content)

            if isinstance(tags_list, list) and len(tags_list) == len(batch):
                for idx, t in enumerate(batch):
                    assigned_tags = tags_list[idx]
                    if isinstance(assigned_tags, list):
                        # 保留原有标签
                        existing_str = t["tags"]
                        existing = [x.strip() for x in existing_str.split(",") if x.strip()] if existing_str else []
                        combined = list(set(existing + [str(x) for x in assigned_tags if str(x).strip().lower() != "label"]))
                        combined_str = ",".join(combined)

                        # 更新 raw
                        t["raw"]["tags"] = combined

                        cursor.execute(
                            "UPDATE topics SET tags = ?, raw = ? WHERE id = ?",
                            (combined_str, json.dumps(t["raw"], ensure_ascii=False), t["id"])
                        )
                        updated_count += 1
                conn.commit()
                print(f"已处理批次 {i//batch_size + 1}/{len(topics_to_update)//batch_size + 1}")
            else:
                print(f"批次 {i//batch_size + 1} 返回长度不匹配。")
        except Exception as e:
            print(f"批次 {i//batch_size + 1} 请求失败: {e}")

    conn.close()
    print(f"执行完毕！成功为 {updated_count} 个历史话题补充了标签。")

if __name__ == "__main__":
    main()
