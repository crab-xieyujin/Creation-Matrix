from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
from typing import Any

from .models import Topic


def get_db_connection(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path) -> None:
    """初始化 SQLite 数据库与核心数据表。"""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    
    # 1. 话题总池表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT UNIQUE,
            content TEXT,
            url TEXT,
            cover TEXT,
            source TEXT,
            source_type TEXT,
            priority INTEGER,
            tags TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            raw TEXT
        )
    """)
    
    # 2. 消费记录映射表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS topic_consumption (
            topic_id INTEGER,
            account_id TEXT,
            consumed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (topic_id, account_id)
        )
    """)
    
    # 索引优化
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_topics_created_at_priority ON topics (created_at, priority)")
    
    conn.commit()
    conn.close()


GENERIC_TAGS = {"大V监控", "榜单监控", "今日头条", "社会", "财经", "科技", "娱乐", "体育", "民生", "生活", "热点", "新闻", "label", "toutiao", "抖音", "网易", "腾讯", "百度", "搜狐", "头条"}

def _get_specific_tags(tags_str: str | None) -> set[str]:
    if not tags_str:
        return set()
    return {t.strip() for t in tags_str.split(",") if t.strip() and t.strip() not in GENERIC_TAGS}

def _bigrams(s: str) -> set[str]:
    if not s: return set()
    if len(s) < 2: return {s}
    return {s[i:i+2] for i in range(len(s)-1)}

def _are_topics_similar(t1_title: str, t1_tags: str, t2_title: str, t2_tags: str) -> bool:
    s1 = _get_specific_tags(t1_tags)
    s2 = _get_specific_tags(t2_tags)
    if s1 and s2 and (s1 & s2):
        return True
    
    b1 = _bigrams(t1_title)
    b2 = _bigrams(t2_title)
    if b1 and b2:
        sim = len(b1 & b2) / len(b1 | b2)
        if sim >= 0.35:
            return True
    return False

def save_topics_to_db(db_path: Path, topics: list[Topic], default_source_type: str = "daily_channel") -> int:
    """批量去重入库话题，支持相似话题去重并保留高热度。"""
    init_db(db_path)
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    
    # 预加载最近 3 天的话题用于判重
    cursor.execute("SELECT id, title, tags, raw FROM topics WHERE created_at >= datetime('now', '-3 days')")
    recent_topics = [dict(row) for row in cursor.fetchall()]
    
    inserted_count = 0
    for topic in topics:
        # 判定优先级：固定账号（Fixed Account）判定为优先级 1，日常渠道（Daily Channel）判定为 2
        # 我们这里通过传入的 source_type 来做默认区分，后期也可以根据 source 名称智能匹配
        source_type = topic.raw.get("source_type", default_source_type)
        priority = 1 if source_type == "fixed_account" else 2
        
        # 标签合并：取 topic 原有的标签，转换成逗号分隔格式便于 LIKE 检索
        raw_tags = topic.raw.get("tags") or []
        if isinstance(raw_tags, str):
            raw_tags = [item.strip() for item in raw_tags.split(",") if item.strip()]
        tags_str = ",".join(raw_tags)
        
        is_duplicate = False
        new_hot = 0
        try:
            new_hot = int(topic.raw.get("hot_score") or topic.raw.get("hot") or 0)
        except Exception:
            pass

        for rt in recent_topics:
            if _are_topics_similar(topic.title, tags_str, rt["title"], rt["tags"]):
                is_duplicate = True
                
                rt_hot = 0
                try:
                    rt_raw_dict = json.loads(rt["raw"]) if rt["raw"] else {}
                    rt_hot = int(rt_raw_dict.get("hot_score") or rt_raw_dict.get("hot") or 0)
                except Exception:
                    pass
                
                # 如果新话题热度更高，我们用新话题替换老话题
                if new_hot > rt_hot:
                    try:
                        cursor.execute(
                            """
                            UPDATE topics SET title=?, content=?, url=?, cover=?, source=?, source_type=?, priority=?, tags=?, raw=?
                            WHERE id=?
                            """,
                            (topic.title, topic.raw.get("content", ""), topic.url, topic.cover, topic.source, source_type, priority, tags_str, json.dumps(topic.raw, ensure_ascii=False), rt["id"])
                        )
                        # 更新本地缓存，以便后续的新话题与更新后的话题进行对比
                        rt["title"] = topic.title
                        rt["tags"] = tags_str
                        rt["raw"] = json.dumps(topic.raw, ensure_ascii=False)
                    except Exception as e:
                        print(f"更新高热度话题 [{topic.title}] 异常: {e}")
                break
                
        if is_duplicate:
            continue
            
        try:
            cursor.execute(
                """
                INSERT OR IGNORE INTO topics (title, content, url, cover, source, source_type, priority, tags, raw)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    topic.title,
                    topic.raw.get("content", ""),
                    topic.url,
                    topic.cover,
                    topic.source,
                    source_type,
                    priority,
                    tags_str,
                    json.dumps(topic.raw, ensure_ascii=False)
                )
            )
            if cursor.rowcount > 0:
                inserted_count += 1
                recent_topics.append({
                    "id": cursor.lastrowid,
                    "title": topic.title,
                    "tags": tags_str,
                    "raw": json.dumps(topic.raw, ensure_ascii=False)
                })
        except Exception as e:
            print(f"入库话题 [{topic.title}] 异常: {e}")
            
    conn.commit()
    conn.close()
    return inserted_count


def get_next_topic_for_account(
    db_path: Path,
    account_id: str,
    target_tags: list[str],
    days_limit: int = 7
) -> dict[str, Any] | None:
    """捞取当前账号符合定位、未被消费、7天内、优先级最高的话题。"""
    init_db(db_path)
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    
    # 构造 SQL 条件
    # 7 天期限限制
    time_threshold = (datetime.now() - timedelta(days=days_limit)).strftime("%Y-%m-%d %H:%M:%S")
    
    # 拉取当前账号最近24小时消费过的话题，用于同账号防重
    recent_time_threshold = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
        SELECT t.title, t.tags 
        FROM topic_consumption c
        JOIN topics t ON c.topic_id = t.id
        WHERE c.account_id = ? AND c.consumed_at >= ?
    """, (account_id, recent_time_threshold))
    recently_consumed = [dict(row) for row in cursor.fetchall()]
    
    # 支持多标签匹配，这里使用 SQL LIKE 拼接
    tag_conditions = []
    params: list[Any] = [time_threshold]
    
    for tag in target_tags:
        tag_conditions.append("t.tags LIKE ?")
        params.append(f"%{tag}%")
        
    tag_clause = f" AND ({' OR '.join(tag_conditions)})" if tag_conditions else ""
    
    # 修改 SQL 以确保单话题只能被一个账号消费
    sql = f"""
        SELECT t.* 
        FROM topics t
        LEFT JOIN topic_consumption c 
          ON t.id = c.topic_id
        WHERE c.topic_id IS NULL  -- 任何账号均未消费过
          AND t.created_at >= ?   -- 在有效期内
          {tag_clause}
        ORDER BY 
          t.priority ASC,         -- 优先处理 fixed_account (1)
          t.created_at DESC       -- 其次按最新时间排序
        LIMIT 50
    """
    
    try:
        cursor.execute(sql, params)
        candidate_rows = cursor.fetchall()
        for row in candidate_rows:
            result = dict(row)
            
            # 严格防撞车：和此账号最近24小时消费的话题做对比
            is_duplicate = False
            for rc in recently_consumed:
                if _are_topics_similar(result["title"], result["tags"], rc["title"], rc["tags"]):
                    is_duplicate = True
                    break
            
            if is_duplicate:
                continue
                
            # 解析 raw 字符串
            try:
                result["raw"] = json.loads(result["raw"])
            except Exception:
                result["raw"] = {}
            return result
    except Exception as e:
        print(f"捞取账号 [{account_id}] 话题异常: {e}")
    finally:
        conn.close()
        
    return None


def mark_topic_as_consumed(db_path: Path, topic_id: int, account_id: str) -> None:
    """标记话题已被特定账号消费。"""
    init_db(db_path)
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            """
            INSERT OR REPLACE INTO topic_consumption (topic_id, account_id, consumed_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            """,
            (topic_id, account_id)
        )
        conn.commit()
    except Exception as e:
        print(f"标记消费话题 [{topic_id}] 账号 [{account_id}] 异常: {e}")
    finally:
        conn.close()


def list_topics_pool(
    db_path: Path,
    page: int = 1,
    page_size: int = 10,
    keyword: str = "",
    tag: str = "",
    priority: int = None,
    source_type: str = "",
    status: str = "all",
    consumed_status: str = "all"
) -> tuple[list[dict[str, Any]], int]:
    """多维查询话题池列表，支持分页、模糊搜索、状态筛选、优先级与消费状态筛选。"""
    init_db(db_path)
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    conditions = []
    params = []

    # 1. 关键字过滤 (标题或正文)
    if keyword:
        conditions.append("(title LIKE ? OR content LIKE ?)")
        params.append(f"%{keyword}%")
        params.append(f"%{keyword}%")

    # 2. 标签过滤
    if tag:
        conditions.append("tags LIKE ?")
        params.append(f"%{tag}%")

    # 3. 优先级过滤
    if priority is not None:
        conditions.append("priority = ?")
        params.append(priority)

    # 4. 来源类型过滤
    if source_type:
        conditions.append("source_type = ?")
        params.append(source_type)

    # 5. 生命时效状态过滤 (7天有效期)
    # 数据库存的是 UTC 时间 (CURRENT_TIMESTAMP)
    time_threshold = (datetime.utcnow() - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
    if status == "active":
        conditions.append("created_at >= ?")
        params.append(time_threshold)
    elif status == "expired":
        conditions.append("created_at < ?")
        params.append(time_threshold)

    # 6. 消费状态过滤
    if consumed_status == "unconsumed":
        conditions.append("id NOT IN (SELECT DISTINCT topic_id FROM topic_consumption)")
    elif consumed_status == "consumed":
        conditions.append("id IN (SELECT DISTINCT topic_id FROM topic_consumption)")

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    # 计算总数
    count_sql = f"SELECT COUNT(*) FROM topics {where_clause}"
    try:
        cursor.execute(count_sql, params)
        total = cursor.fetchone()[0]
    except Exception as e:
        print(f"查询话题池总数异常: {e}")
        total = 0

    # 分页查询话题
    offset = (page - 1) * page_size
    query_sql = f"""
        SELECT * FROM topics 
        {where_clause}
        ORDER BY created_at DESC
        LIMIT ? OFFSET ?
    """
    query_params = params + [page_size, offset]

    items = []
    try:
        cursor.execute(query_sql, query_params)
        rows = cursor.fetchall()
        for row in rows:
            item = dict(row)
            # 解析 raw 字段
            try:
                item["raw"] = json.loads(item["raw"]) if item["raw"] else {}
            except Exception:
                item["raw"] = {}
            
            # 计算是否过期 (UTC 比较)
            created_at_dt = datetime.strptime(item["created_at"], "%Y-%m-%d %H:%M:%S")
            now_utc = datetime.utcnow()
            is_expired = (now_utc - created_at_dt).days >= 7
            item["is_expired"] = is_expired
            # 计算剩余寿命 (小时)
            remaining_hours = max(0, 168 - int((now_utc - created_at_dt).total_seconds() / 3600))
            item["remaining_hours"] = remaining_hours

            # 查询它的消费记录
            item["consumed_accounts"] = []
            cursor.execute(
                "SELECT account_id, consumed_at FROM topic_consumption WHERE topic_id = ? ORDER BY consumed_at ASC",
                (item["id"],)
            )
            c_rows = cursor.fetchall()
            item["consumed_accounts"] = [
                {"account_id": c["account_id"], "consumed_at": c["consumed_at"]}
                for c in c_rows
            ]
            
            # 把 tags 从逗号分隔转为数组，方便前端使用
            item["tags_list"] = [t.strip() for t in item["tags"].split(",") if t.strip()] if item["tags"] else []
            
            # 提取展示指标
            item["hot"] = str(item["raw"].get("hot_score", item["raw"].get("hot", "")))
            item["comment_count"] = item["raw"].get("comment_count", 0)
            item["read_count"] = item["raw"].get("read_count", 0)
            
            items.append(item)
    except Exception as e:
        print(f"分页查询话题池列表异常: {e}")

    conn.close()
    return items, total


def add_topic_to_pool(
    db_path: Path,
    title: str,
    content: str = "",
    url: str = "",
    cover: str = "",
    source: str = "manual",
    source_type: str = "manual",
    priority: int = 2,
    tags: list[str] = None
) -> bool:
    """手动往话题池中塞入一条自定义话题。"""
    init_db(db_path)
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    tags_list = tags or []
    tags_str = ",".join([t.strip() for t in tags_list if t.strip()])
    raw_payload = {
        "title": title,
        "content": content,
        "url": url,
        "cover": cover,
        "source": source,
        "source_type": source_type,
        "priority": priority,
        "tags": tags_list
    }

    success = False
    try:
        cursor.execute(
            """
            INSERT INTO topics (title, content, url, cover, source, source_type, priority, tags, raw)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                title.strip(),
                content.strip(),
                url.strip(),
                cover.strip(),
                source.strip(),
                source_type.strip(),
                priority,
                tags_str,
                json.dumps(raw_payload, ensure_ascii=False)
            )
        )
        conn.commit()
        if cursor.rowcount > 0:
            success = True
    except Exception as e:
        print(f"手动塞入话题 [{title}] 异常: {e}")
    finally:
        conn.close()
    return success


def delete_topic_from_pool(db_path: Path, topic_id: int) -> bool:
    """物理删除话题池中的某个话题，并同步删除它的消费记录。"""
    init_db(db_path)
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    success = False
    try:
        # 1. 删除话题记录
        cursor.execute("DELETE FROM topics WHERE id = ?", (topic_id,))
        rows_affected = cursor.rowcount
        
        # 2. 删除对应的消费记录
        cursor.execute("DELETE FROM topic_consumption WHERE topic_id = ?", (topic_id,))
        
        conn.commit()
        if rows_affected > 0:
            success = True
    except Exception as e:
        print(f"物理删除话题 [{topic_id}] 异常: {e}")
    finally:
        conn.close()
    return success

