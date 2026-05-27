from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

import requests

from .config import Settings
from .models import Topic
from .compliance import load_records
from .generator import find_existing_draft

SEMANTIC_DEDUPE_DRAFT_LIMIT = 80
SEMANTIC_DEDUPE_BATCH_SIZE = 20


def _hot_to_int(value: str) -> int:
    cleaned = (value or "").strip().replace(",", "")
    if not cleaned:
        return 0
    match = re.match(r"(?P<number>\d+(?:\.\d+)?)(?P<unit>[万亿]?)", cleaned)
    if not match:
        digits = re.sub(r"\D", "", cleaned)
        return int(digits) if digits else 0
    number = float(match.group("number"))
    unit = match.group("unit")
    multiplier = {"": 1, "万": 10_000, "亿": 100_000_000}[unit]
    return int(number * multiplier)


def fetch_topics(settings: Settings) -> list[Topic]:
    # 如果是 multi 模式，走聚合逻辑
    if settings.hotlist_provider == "multi":
        from .hotspots.manager import HotspotManager
        manager = HotspotManager()
        # 获取所有启用的渠道数据
        all_data = manager.fetch_all_enabled(force_refresh=True)
        
        topics: list[Topic] = []
        for platform, items in all_data.items():
            for item in items:
                # 先给每条话题注入基础来源标签，即使后续 AI 打标失败也保证有标签可过滤
                base_tags = list(set(["榜单监控", platform]))
                existing_tags = item.get("tags") or []
                if isinstance(existing_tags, str):
                    existing_tags = [t.strip() for t in existing_tags.split(",") if t.strip()]
                item["tags"] = list(set(existing_tags + base_tags))
                topics.append(
                    Topic(
                        title=str(item.get("title", "")).strip(),
                        hot=str(item.get("hot_score", "")).strip(),
                        url=str(item.get("url", "")).strip(),
                        cover=str(item.get("cover", "")).strip(),
                        source=platform,
                        raw=item,
                    )
                )
        
        # 按照热度简单排序一下（如果有热度值的话）
        # 截取总量上限
        topics = topics[: settings.hotlist_limit]
        
        final_topics = filter_topics(topics, settings)
            
        if settings.openai_api_key and final_topics:
            return assign_tags_semantically(final_topics, settings)
        return final_topics

    return []


def _is_topic_fresh_and_safe(topic: Topic, settings: Settings, sensitive_rules: list[dict]) -> bool:
    """内部辅助：检查话题是否新鲜（未写过）且安全（不含拦截类敏感词）"""
    # 1. 精确查重 (不要重复)
    if find_existing_draft(settings, topic):
        print(f"Deduplication: Skipping already drafted topic: {topic.title}")
        return False
        
    # 2. 合规 (不要侵权/违规)
    title = topic.title.lower()
    for rule in sensitive_rules:
        if rule.get("status") == "停用" or rule.get("status") == "禁用":
            continue
        keyword = str(rule.get("keyword", "")).lower()
        if not keyword:
            continue
        if keyword in title:
            # 如果规则动作是“拦截”，则直接剔除
            if rule.get("action") == "拦截":
                print(f"Compliance: Skipping topic with blocked keyword '{keyword}': {topic.title}")
                return False
    
    return True


def _load_recent_draft_refs(settings: Settings) -> list[dict[str, str]]:
    drafts_dir = settings.output_dir / "drafts"
    if not drafts_dir.exists():
        return []

    refs: list[dict[str, str]] = []
    paths = sorted(
        drafts_dir.glob("draft-*.json"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    for path in paths:
        if len(refs) >= SEMANTIC_DEDUPE_DRAFT_LIMIT:
            break
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(payload, dict):
            continue

        category = str(payload.get("category", "")).strip()
        if category and settings.toutiao_category and category != settings.toutiao_category:
            continue

        topic_payload = payload.get("topic") or {}
        topic_title = ""
        if isinstance(topic_payload, dict):
            topic_title = str(topic_payload.get("title", "")).strip()
        draft_title = str(payload.get("title", "")).strip()
        title = topic_title or draft_title
        if not title:
            continue
        refs.append(
            {
                "topic_title": title,
                "draft_title": draft_title,
                "summary": str(payload.get("summary", "")).strip()[:160],
            }
        )
    return refs


def _parse_json_array(content: str) -> list:
    import re as _re
    # 剥掉 MiniMax/DeepSeek 等推理模型的 <think>...</think> 思维链，避免 JSON 解析失败
    content = _re.sub(r"<think>.*?</think>", "", content, flags=_re.S | _re.I).strip()
    if "```json" in content:
        content = content.split("```json", 1)[1].split("```", 1)[0].strip()
    elif "```" in content:
        content = content.split("```", 1)[1].split("```", 1)[0].strip()
    parsed = json.loads(content)
    return parsed if isinstance(parsed, list) else []


def _filter_semantic_duplicates(topics: list[Topic], settings: Settings) -> list[Topic]:
    """Use existing drafts to remove candidates about the same concrete event."""
    if not topics or not settings.openai_api_key:
        return topics

    draft_refs = _load_recent_draft_refs(settings)
    if not draft_refs:
        return topics

    duplicate_titles: set[str] = set()
    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }

    for i in range(0, len(topics), SEMANTIC_DEDUPE_BATCH_SIZE):
        batch = topics[i : i + SEMANTIC_DEDUPE_BATCH_SIZE]
        candidate_titles = [topic.title for topic in batch]
        prompt = f"""你是一名新闻选题去重编辑。

任务：判断“候选热点”里哪些已经被“历史草稿”写过。

候选热点：
{json.dumps(candidate_titles, ensure_ascii=False, indent=2)}

历史草稿：
{json.dumps(draft_refs, ensure_ascii=False, indent=2)}

判重标准：
1. 只有同一具体新闻事件、同一交易/官宣/争议、同一连续话题簇，才算重复。
2. 标题、角度、措辞不同，但核心事实相同，也算重复。
3. 只是同一运动项目、同一球队、同一人物，但事件不同，不算重复。
4. 直接返回 JSON 数组，格式：
[
  {{"title": "候选标题", "matched": "历史标题", "reason": "一句话原因"}}
]
5. 没有重复时返回 []，不要输出解释。
"""
        try:
            response = requests.post(
                f"{settings.openai_base_url}/chat/completions",
                headers=headers,
                json={
                    "model": settings.openai_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0,
                },
                timeout=60,
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"].strip()
            duplicate_items = _parse_json_array(content)
        except Exception as e:
            print(f"语义历史查重批次 {i // SEMANTIC_DEDUPE_BATCH_SIZE + 1} 失败: {e}")
            continue

        for item in duplicate_items:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title", "")).strip()
            if title in candidate_titles:
                duplicate_titles.add(title)
                matched = str(item.get("matched", "")).strip()
                reason = str(item.get("reason", "")).strip()
                print(f"Semantic deduplication: Skipping {title} (matched: {matched}; {reason})")

    if not duplicate_titles:
        return topics
    return [topic for topic in topics if topic.title not in duplicate_titles]


def filter_topics(topics: list[Topic], settings: Settings) -> list[Topic]:
    filtered: list[Topic] = []
    keywords = [item.lower() for item in settings.topic_keywords]
    blocklist = [item.lower() for item in settings.topic_blocklist]
    
    # 加载合规规则
    compliance_data = load_records(settings.output_dir)
    sensitive_rules = compliance_data.get("sensitive_rules", [])

    for topic in topics:
        title = topic.title.lower()
        if not topic.title:
            continue
        
        # 1. 热度检查
        if _hot_to_int(topic.hot) < settings.min_hot_value:
            continue
            
        # 2. 基础黑名单检查
        if blocklist and any(word in title for word in blocklist):
            continue
            
        # 3. 关键词相关性检查 (仅当设置了关键词时)
        if keywords and not any(word in title for word in keywords):
            continue
            
        # 4. 重复性与合规性检查 (查重 + 敏感词拦截)
        if not _is_topic_fresh_and_safe(topic, settings, sensitive_rules):
            continue
            
        filtered.append(topic)
    return _filter_semantic_duplicates(filtered, settings)


def filter_topics_semantically(topics: list[Topic], settings: Settings) -> list[Topic]:
    """采用分批审核模式，防止候选池过大导致 AI 响应超时。"""
    if not topics:
        return []
        
    # 把用户填的“关键词”当作话题定位描述
    topic_description = "、".join(settings.topic_keywords)
    blocklist = [item.lower() for item in settings.topic_blocklist]
    
    # 基础过滤：先剔除黑名单、热度太低、已写过、违规的
    pre_filtered = []
    compliance_data = load_records(settings.output_dir)
    sensitive_rules = compliance_data.get("sensitive_rules", [])
    
    for t in topics:
        # 1. 热度
        if _hot_to_int(t.hot) < settings.min_hot_value:
            continue
        # 2. 黑名单
        if blocklist and any(word in t.title.lower() for word in blocklist):
            continue
        # 3. 查重与合规
        if not _is_topic_fresh_and_safe(t, settings, sensitive_rules):
            continue
            
        pre_filtered.append(t)

    pre_filtered = _filter_semantic_duplicates(pre_filtered, settings)
    
    if not pre_filtered:
        return []

    batch_size = 30
    all_selected_titles = []
    
    for i in range(0, len(pre_filtered), batch_size):
        batch = pre_filtered[i:i+batch_size]
        batch_titles = [t.title for t in batch]
        
        prompt = f"""你是一名专业的新闻编辑。
目标账号领域：【{topic_description}】

任务：请从下述热点标题中挑选出与账号领域“语义相关”的话题。
列表：{json.dumps(batch_titles, ensure_ascii=False, indent=2)}

要求：
1. 直接返回 JSON 数组格式，如: ["标题1", "标题2"]
2. 只要语义相关即可（例如定位是“AI”，则“Sora模型”应入选）。
3. 【重要】排除掉任何明显具有侵权风险、版权争议、或是极度低俗、违规的话题。
4. 不要输出解释。如果没有相关的，返回 []。
"""
        try:
            headers = {
                "Authorization": f"Bearer {settings.openai_api_key}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": settings.openai_model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1,
            }
            # 增加超时到 60 秒，分批请求更稳
            response = requests.post(
                f"{settings.openai_base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=60,
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"].strip()
            
            selected = _parse_json_array(content)
            if isinstance(selected, list):
                all_selected_titles.extend(selected)
                
        except Exception as e:
            print(f"语义筛选批次 {i//batch_size + 1} 失败: {e}")
            # 这一批次失败了就跳过，或者您可以根据需要决定是否全盘降级
            continue

    # 根据选中的标题匹配原始 Topic 对象
    final_filtered = [t for t in pre_filtered if t.title in all_selected_titles]
    
    print(f"分批语义筛选完成：从 {len(topics)} 个中识别出 {len(final_filtered)} 个相关话题。")
    return final_filtered if final_filtered else filter_topics(topics, settings)


def assign_tags_semantically(topics: list[Topic], settings: Settings) -> list[Topic]:
    """利用大模型为经过筛选的话题批量打上丰富的语义标签。"""
    if not topics or not settings.openai_api_key:
        return topics

    print(f"开始为 {len(topics)} 个话题分配 AI 语义标签...")
    batch_size = 20
    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }

    for i in range(0, len(topics), batch_size):
        batch = topics[i : i + batch_size]
        # 提取标题
        titles = [t.title for t in batch]

        prompt = f"""你是一名资深内容运营专家。
任务：请为以下每个热点新闻话题分配标签，每组包含1~2个宏观领域标签和2~3个发散微观标签。

话题列表：
{json.dumps(titles, ensure_ascii=False, indent=2)}

要求：
1. 返回一个 JSON 数组，数组长度必须与话题列表完全一致，并一一对应。
2. 数组的每个元素也是一个数组，代表该话题的标签列表。
3. 【强制约束】：你必须首先从以下固定的宏观标签库中，挑选 1~2 个最匹配的标签：["科技", "AI", "财经", "历史", "娱乐", "社会", "体育"]。
4. 【发散补充】：随后，结合话题内容，自己发散补充 2~3 个更具体的微观标签（如："雷军", "降息", "转会", "热点争议"等）。
5. 最终生成的标签数组示例：["科技", "AI", "雷军", "新品发布"]。
6. 直接输出合法的 JSON，不要带任何 Markdown 代码块，不要包含任何多余解释说明！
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
            tags_list = _parse_json_array(content)
            
            if isinstance(tags_list, list) and len(tags_list) == len(batch):
                for idx, t in enumerate(batch):
                    assigned_tags = tags_list[idx]
                    if isinstance(assigned_tags, list):
                        # 保留原有的标签
                        existing = t.raw.get("tags") or []
                        if isinstance(existing, str):
                            existing = [x.strip() for x in existing.split(",") if x.strip()]
                        combined = list(set(existing + [str(x) for x in assigned_tags]))
                        t.raw["tags"] = combined
            else:
                print(f"语义打标批次 {i // batch_size + 1} 结果长度不匹配，跳过本批次打标。")
        except Exception as e:
            print(f"语义打标批次 {i // batch_size + 1} 失败: {e}")
            continue

    return topics


def save_topics(topics: list[Topic], output_dir: Path) -> Path:
    topics_dir = output_dir / "topics"
    topics_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = topics_dir / f"topics-{timestamp}.json"
    path.write_text(
        json.dumps([topic.to_dict() for topic in topics], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return path


def _pick_cover(item: dict) -> str:
    image = item.get("Image") or {}
    if isinstance(image, dict):
        for key in ("url", "Url"):
            value = str(image.get(key, "")).strip()
            if value:
                return value
    label_uri = item.get("LabelUri") or {}
    if isinstance(label_uri, dict):
        value = str(label_uri.get("url", "")).strip()
        if value:
            return value
    return str(item.get("cover", item.get("LabelUrl", ""))).strip()
