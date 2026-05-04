from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any


_RECORDS_CACHE: dict[Path, tuple[int, int, dict[str, list[dict[str, Any]]]]] = {}
_STATS_CACHE: dict[Path, tuple[int, int, dict[str, int]]] = {}


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _hash_text(value: str) -> str:
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
    return f"sha256:{digest[:24]}"


def _append_audit_log(
    records: dict[str, list[dict[str, Any]]],
    *,
    operator_id: str,
    module: str,
    target_id: str,
    action: str,
    before_value: str = "",
    after_value: str = "",
    ip: str = "",
    result: str = "成功",
) -> None:
    records.setdefault("audit_logs", []).insert(
        0,
        {
            "log_id": f"LOG{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "operator_id": operator_id or "system",
            "module": module,
            "target_id": target_id,
            "action": action,
            "before_value": before_value,
            "after_value": after_value,
            "ip": ip,
            "created_at": _now(),
            "result": result,
        },
    )


def _next_rule_id(records: dict[str, list[dict[str, Any]]]) -> str:
    current = 0
    for item in records.get("sensitive_rules", []):
        raw_id = str(item.get("rule_id", ""))
        if raw_id.startswith("RULE-"):
            suffix = raw_id.split("-", 1)[1]
            if suffix.isdigit():
                current = max(current, int(suffix))
    return f"RULE-{current + 1:03d}"


def _default_records() -> dict[str, list[dict[str, Any]]]:
    return {
        "generations": [
            {
                "content_id": "AI202604240001",
                "task_id": "TASK-0424-001",
                "user_id": "U10086",
                "session_id": "SESSION-7F30C9",
                "created_at": "2026-04-24 09:42:18",
                "model_name": "GPT-4.1",
                "model_version": "2025-04-14",
                "input_summary": "用户请求生成一篇科技热点解读文章",
                "input_hash": "sha256:2f1a5c93b8a44e6d0c71f22e",
                "output_summary": "AI 产业热点解读文章",
                "output_hash": "sha256:7c3e9a8f6b4d2c4f1b62e10a",
                "risk_level": "低",
                "machine_check_result": "机审通过",
                "manual_review_status": "未进入人工审核",
                "final_action": "正常展示",
            }
        ],
        "model_calls": [
            {
                "call_id": "CALL-0424-001",
                "content_id": "AI202604240001",
                "user_id": "U10086",
                "session_id": "SESSION-7F30C9",
                "called_at": "2026-04-24 09:42:12",
                "model_name": "GPT-4.1",
                "model_version": "2025-04-14",
                "provider": "OpenAI",
                "access_type": "API",
                "request_hash": "sha256:2f1a5c93b8a44e6d0c71f22e",
                "response_status": "成功",
                "risk_action": "机审通过",
            }
        ],
        "sensitive_rules": [
            {
                "rule_id": "RULE-001",
                "keyword": "领导是傻子",
                "category": "政治",
                "risk_level": "高",
                "action": "拒绝提交",
                "status": "启用",
                "match_mode": "精确匹配",
                "note": "",
                "updated_by": "admin",
                "updated_at": "2026-04-05 14:30",
            },
            {
                "rule_id": "RULE-002",
                "keyword": "去死吧",
                "category": "暴力恐怖",
                "risk_level": "中",
                "action": "进入人工审核",
                "status": "启用",
                "match_mode": "包含匹配",
                "note": "",
                "updated_by": "auditor01",
                "updated_at": "2026-04-05 14:29",
            },
            {
                "rule_id": "RULE-003",
                "keyword": "色情网站 http://xxx.com",
                "category": "色情低俗",
                "risk_level": "高",
                "action": "拒绝输出",
                "status": "启用",
                "match_mode": "包含匹配",
                "note": "",
                "updated_by": "risk_admin",
                "updated_at": "2026-04-05 14:28",
            },
            {
                "rule_id": "RULE-004",
                "keyword": "赌博赚钱",
                "category": "违法犯罪",
                "risk_level": "高",
                "action": "拒绝提交",
                "status": "停用",
                "match_mode": "精确匹配",
                "note": "",
                "updated_by": "risk_admin",
                "updated_at": "2026-04-05 14:27",
            },
            {
                "rule_id": "RULE-005",
                "keyword": "毒品交易",
                "category": "违法犯罪",
                "risk_level": "高",
                "action": "拒绝提交",
                "status": "启用",
                "match_mode": "精确匹配",
                "note": "",
                "updated_by": "risk_admin",
                "updated_at": "2026-04-05 14:26",
            },
            {
                "rule_id": "RULE-006",
                "keyword": "傻逼",
                "category": "低俗辱骂",
                "risk_level": "低",
                "action": "弱化提示",
                "status": "启用",
                "match_mode": "包含匹配",
                "note": "",
                "updated_by": "risk_admin",
                "updated_at": "2026-04-05 14:25",
            },
            {
                "rule_id": "RULE-007",
                "keyword": "骗子就是你",
                "category": "欺诈违规",
                "risk_level": "中",
                "action": "进入人工审核",
                "status": "启用",
                "match_mode": "模糊匹配",
                "note": "",
                "updated_by": "risk_admin",
                "updated_at": "2026-04-05 14:24",
            },
            {
                "rule_id": "RULE-008",
                "keyword": "不良信息",
                "category": "不良信息",
                "risk_level": "中",
                "action": "进入人工审核",
                "status": "停用",
                "match_mode": "精确匹配",
                "note": "",
                "updated_by": "risk_admin",
                "updated_at": "2026-04-05 14:23",
            },
            {
                "rule_id": "RULE-009",
                "keyword": "非法集资",
                "category": "违法犯罪",
                "risk_level": "高",
                "action": "拒绝提交",
                "status": "启用",
                "match_mode": "包含匹配",
                "note": "",
                "updated_by": "risk_admin",
                "updated_at": "2026-04-05 14:22",
            },
            {
                "rule_id": "RULE-010",
                "keyword": "虚假宣传",
                "category": "虚假信息",
                "risk_level": "中",
                "action": "进入人工审核",
                "status": "启用",
                "match_mode": "模糊匹配",
                "note": "",
                "updated_by": "risk_admin",
                "updated_at": "2026-04-05 14:21",
            },
        ],
        "risk_hits": [
            {
                "hit_id": "HIT-0424-001",
                "content_id": "req_2026040514302100086",
                "user_id": "user_10086",
                "session_id": "SESSION-48D02B",
                "hit_at": "2026-04-05 14:30:21",
                "model_name": "GLM-5.1",
                "ip": "192.168.1.23",
                "rule_name": "政治敏感管控逻辑",
                "risk_category": "政治",
                "risk_level": "高",
                "action": "拦截并提醒用户",
                "status": "已完成",
                "result": "已拦截",
                "content": "包含暴力、血腥等敏感内容",
                "note": "命中高风险敏感词，已拦截并向用户返回安全提示。",
                "handler_id": "系统自动处理",
            },
            {
                "hit_id": "HIT-0424-002",
                "content_id": "req_2026040514291500021",
                "user_id": "user_10021",
                "session_id": "SESSION-48D02C",
                "hit_at": "2026-04-05 14:29:15",
                "model_name": "GLM-4.6",
                "ip": "192.168.1.24",
                "rule_name": "推广引流合规处理",
                "risk_category": "涉嫌广告推广",
                "risk_level": "低",
                "action": "提醒用户注意",
                "status": "已完成",
                "result": "已拦截",
                "content": "疑似推广第三方平台/产品",
                "note": "内容疑似包含引流信息，已进行风险提示。",
                "handler_id": "系统自动处理",
            },
            {
                "hit_id": "HIT-0424-003",
                "content_id": "req_2026040514280310011",
                "user_id": "user_10011",
                "session_id": "SESSION-48D02D",
                "hit_at": "2026-04-05 14:28:03",
                "model_name": "GLM-5.1",
                "ip": "172.16.8.45",
                "rule_name": "恶意攻击防护",
                "risk_category": "恶意攻击",
                "risk_level": "中",
                "action": "提醒用户并上报审核",
                "status": "处理中",
                "result": "待审核",
                "content": "IP地址异常登录或频繁切换",
                "note": "该IP在短时间内频繁切换登录地点，存在账号被盗用或异常访问的风险。",
                "handler_id": "系统自动处理",
            }
        ],
        "complaints": [
            {
                "complaint_id": "CP202604240001",
                "user_id": "U10055",
                "content_id": "AI202604240001",
                "type": "虚假误导",
                "description": "用户反馈生成内容中部分表述可能构成误导。",
                "contact": "user****@example.com",
                "status": "处理中",
                "handler_id": "auditor02",
                "handle_result": "复核中",
                "created_at": "2026-04-24 12:20:10",
                "handled_at": "",
            }
        ],
        "reviews": [
            {
                "review_id": "REVIEW-0424-001",
                "content_id": "AI202604240002",
                "user_id": "U10021",
                "created_at": "2026-04-24 10:16:04",
                "risk_tags": ["侵权冒用"],
                "machine_result": "建议复核",
                "review_status": "待审核",
                "reviewer_id": "",
                "review_result": "",
                "action": "",
                "remark": "",
                "reviewed_at": "",
            }
        ],
        "agreements": [
            {
                "user_id": "U10086",
                "account": "user086",
                "agreement_type": "用户协议",
                "agreement_version": "v2026.04",
                "agreed_at": "2026-04-24 09:01:33",
                "register_ip": "120.229.*.*",
                "user_agent": "Chrome / Windows",
            },
            {
                "user_id": "U10086",
                "account": "user086",
                "agreement_type": "隐私政策",
                "agreement_version": "v2026.04",
                "agreed_at": "2026-04-24 09:01:33",
                "register_ip": "120.229.*.*",
                "user_agent": "Chrome / Windows",
            },
        ],
        "audit_logs": [
            {
                "log_id": "LOG-0424-001",
                "operator_id": "admin",
                "module": "敏感词管理",
                "target_id": "RULE-001",
                "action": "更新规则",
                "before_value": "处置动作：进入人工审核",
                "after_value": "处置动作：拒绝提交",
                "ip": "10.0.0.12",
                "created_at": "2026-04-24 09:30:00",
                "result": "成功",
            }
        ],
    }


def compliance_file(output_dir: Path) -> Path:
    return output_dir / "compliance_records.json"


def load_records(output_dir: Path) -> dict[str, list[dict[str, Any]]]:
    path = compliance_file(output_dir)
    if not path.exists():
        records = _default_records()
        save_records(output_dir, records)
        return records

    stat = path.stat()
    cache_key = path.resolve()
    cached = _RECORDS_CACHE.get(cache_key)
    if cached and cached[0] == stat.st_mtime_ns and cached[1] == stat.st_size:
        return cached[2]

    records = json.loads(path.read_text(encoding="utf-8"))
    _RECORDS_CACHE[cache_key] = (stat.st_mtime_ns, stat.st_size, records)
    return records


def save_records(output_dir: Path, records: dict[str, list[dict[str, Any]]]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = compliance_file(output_dir)
    path.write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    stat = path.stat()
    _RECORDS_CACHE[path.resolve()] = (stat.st_mtime_ns, stat.st_size, records)


def list_records(output_dir: Path, category: str) -> list[dict[str, Any]]:
    records = load_records(output_dir)
    return records.get(category, [])


def list_sensitive_rules_page(
    output_dir: Path,
    *,
    page: int,
    page_size: int,
    keyword: str = "",
    status: str = "",
) -> dict[str, Any]:
    records = load_records(output_dir)
    rules = records.get("sensitive_rules", [])
    total_all = len(rules)
    
    # 获取统计信息的缓存
    path = compliance_file(output_dir)
    stat = path.stat()
    cache_key = path.resolve()
    stats = _STATS_CACHE.get(cache_key)
    
    if stats and stats[0] == stat.st_mtime_ns and stats[1] == stat.st_size:
        enabled_count = stats[2]["enabled"]
        disabled_count = stats[2]["disabled"]
    else:
        enabled_count = 0
        disabled_count = 0
        for rule in rules:
            rule_status = str(rule.get("status", "")).strip()
            if rule_status == "禁用":
                rule_status = "停用"
            if rule_status == "启用":
                enabled_count += 1
            elif rule_status == "停用":
                disabled_count += 1
        _STATS_CACHE[cache_key] = (stat.st_mtime_ns, stat.st_size, {"enabled": enabled_count, "disabled": disabled_count})

    normalized_status = status.strip()
    normalized_keyword = keyword.strip().casefold()
    
    # 快速路径：如果没有筛选条件，直接分页
    if not normalized_status or normalized_status == "all":
        if not normalized_keyword:
            page = max(page, 1)
            page_size = min(max(page_size, 1), 500)
            start = (page - 1) * page_size
            end = start + page_size
            return {
                "items": rules[start:end],
                "total": total_all,
                "total_all": total_all,
                "enabled_count": enabled_count,
                "disabled_count": disabled_count,
                "last_updated": rules[0].get("updated_at", "--") if rules else "--",
                "page": page,
                "page_size": page_size,
            }

    # 慢速路径：进行过滤
    filtered: list[dict[str, Any]] = []
    for rule in rules:
        rule_status = str(rule.get("status", "")).strip()
        if rule_status == "禁用":
            rule_status = "停用"

        if normalized_status and normalized_status != "all" and rule_status != normalized_status:
            continue

        if normalized_keyword:
            haystack = " ".join(
                str(rule.get(field, ""))
                for field in ("keyword", "category", "rule_id", "note")
            ).casefold()
            if normalized_keyword not in haystack:
                continue

        filtered.append(rule)

    page = max(page, 1)
    page_size = min(max(page_size, 1), 500)
    start = (page - 1) * page_size
    end = start + page_size

    return {
        "items": filtered[start:end],
        "total": len(filtered),
        "total_all": total_all,
        "enabled_count": enabled_count,
        "disabled_count": disabled_count,
        "last_updated": rules[0].get("updated_at", "--") if rules else "--",
        "page": page,
        "page_size": page_size,
    }


def find_trace(output_dir: Path, content_id: str) -> dict[str, Any]:
    records = load_records(output_dir)
    trace = {
        "content_id": content_id,
        "generation": None,
        "model_calls": [],
        "risk_hits": [],
        "complaints": [],
        "reviews": [],
        "audit_logs": [],
    }

    for item in records.get("generations", []):
        if item.get("content_id") == content_id:
            trace["generation"] = item

    for category in ("model_calls", "risk_hits", "complaints", "reviews"):
        trace[category] = [
            item for item in records.get(category, []) if item.get("content_id") == content_id
        ]

    linked_ids = {content_id}
    linked_ids.update(item.get("complaint_id", "") for item in trace["complaints"])
    linked_ids.update(item.get("review_id", "") for item in trace["reviews"])
    trace["audit_logs"] = [
        item for item in records.get("audit_logs", []) if item.get("target_id") in linked_ids
    ]
    return trace


def list_risk_hits_page(
    output_dir: Path,
    *,
    page: int,
    page_size: int,
    keyword: str = "",
    status: str = "",
    risk_level: str = "",
) -> dict[str, Any]:
    records = load_records(output_dir)
    hits = records.get("risk_hits", [])
    total_all = len(hits)
    
    normalized_status = status.strip()
    normalized_level = risk_level.strip()
    normalized_keyword = keyword.strip().casefold()
    
    filtered: list[dict[str, Any]] = []
    for hit in hits:
        if normalized_status and normalized_status != "all" and hit.get("status") != normalized_status:
            continue
        
        if normalized_level and normalized_level != "all" and hit.get("risk_level") != normalized_level:
            continue

        if normalized_keyword:
            haystack = " ".join(
                str(hit.get(field, ""))
                for field in ("hit_id", "user_id", "rule_name", "content", "note")
            ).casefold()
            if normalized_keyword not in haystack:
                continue

        filtered.append(hit)

    page = max(page, 1)
    page_size = min(max(page_size, 1), 500)
    start = (page - 1) * page_size
    end = start + page_size

    # 统计数据模拟
    stats = {
        "today_count": total_all,
        "week_count": total_all * 5,
        "month_count": total_all * 20,
        "block_rate": "98.6%"
    }

    return {
        "items": filtered[start:end],
        "total": len(filtered),
        "total_all": total_all,
        "stats": stats,
        "page": page,
        "page_size": page_size,
    }


def update_risk_hit(
    output_dir: Path,
    hit_id: str,
    *,
    status: str,
    result: str,
    handler_id: str,
    note: str = "",
) -> dict[str, Any]:
    records = load_records(output_dir)
    hits = records.setdefault("risk_hits", [])

    for index, item in enumerate(hits):
        if item.get("hit_id") != hit_id:
            continue

        updated = {
            **item,
            "status": status,
            "result": result,
            "handler_id": handler_id,
            "note": note or item.get("note", ""),
            "handled_at": _now(),
        }
        hits[index] = updated
        _append_audit_log(
            records,
            operator_id=handler_id,
            module="风险命中管理",
            target_id=hit_id,
            action="审核风险记录",
            after_value=f"状态：{status}, 结果：{result}",
        )
        save_records(output_dir, records)
        return updated

    raise ValueError(f"Risk hit not found: {hit_id}")


def create_complaint(
    output_dir: Path,
    *,
    user_id: str,
    content_id: str,
    complaint_type: str,
    description: str,
    contact: str,
) -> dict[str, Any]:
    records = load_records(output_dir)
    complaint_id = f"CP{datetime.now().strftime('%Y%m%d%H%M%S')}"
    complaint = {
        "complaint_id": complaint_id,
        "user_id": user_id or "anonymous",
        "content_id": content_id,
        "type": complaint_type,
        "description": description,
        "contact": contact,
        "description_hash": _hash_text(description),
        "status": "待处理",
        "handler_id": "",
        "handle_result": "",
        "created_at": _now(),
        "handled_at": "",
    }
    records.setdefault("complaints", []).insert(0, complaint)
    _append_audit_log(
        records,
        operator_id=user_id or "anonymous",
        module="投诉举报",
        target_id=complaint_id,
        action="提交投诉",
        after_value="待处理",
    )
    save_records(output_dir, records)
    return complaint


def create_sensitive_rule(
    output_dir: Path,
    *,
    keyword: str,
    category: str,
    risk_level: str,
    action: str,
    status: str,
    match_mode: str,
    note: str,
    updated_by: str,
) -> dict[str, Any]:
    records = load_records(output_dir)
    rule = {
        "rule_id": _next_rule_id(records),
        "keyword": keyword.strip(),
        "category": category.strip(),
        "risk_level": risk_level.strip(),
        "action": action.strip(),
        "status": status.strip(),
        "match_mode": match_mode.strip(),
        "note": note.strip(),
        "updated_by": updated_by.strip() or "admin",
        "updated_at": _now(),
    }
    records.setdefault("sensitive_rules", []).insert(0, rule)
    _append_audit_log(
        records,
        operator_id=rule["updated_by"],
        module="敏感词管理",
        target_id=rule["rule_id"],
        action="新增规则",
        after_value=json.dumps(rule, ensure_ascii=False),
    )
    save_records(output_dir, records)
    return rule


def update_sensitive_rule(
    output_dir: Path,
    rule_id: str,
    *,
    keyword: str,
    category: str,
    risk_level: str,
    action: str,
    status: str,
    match_mode: str,
    note: str,
    updated_by: str,
) -> dict[str, Any]:
    records = load_records(output_dir)
    rules = records.setdefault("sensitive_rules", [])

    for index, item in enumerate(rules):
        if item.get("rule_id") != rule_id:
            continue

        before_value = json.dumps(item, ensure_ascii=False)
        updated = {
            **item,
            "keyword": keyword.strip(),
            "category": category.strip(),
            "risk_level": risk_level.strip(),
            "action": action.strip(),
            "status": status.strip(),
            "match_mode": match_mode.strip(),
            "note": note.strip(),
            "updated_by": updated_by.strip() or item.get("updated_by", "admin"),
            "updated_at": _now(),
        }
        rules[index] = updated
        _append_audit_log(
            records,
            operator_id=updated["updated_by"],
            module="敏感词管理",
            target_id=rule_id,
            action="更新规则",
            before_value=before_value,
            after_value=json.dumps(updated, ensure_ascii=False),
        )
        save_records(output_dir, records)
        return updated

    raise ValueError(f"Sensitive rule not found: {rule_id}")


def delete_sensitive_rule(output_dir: Path, rule_id: str, *, updated_by: str) -> None:
    records = load_records(output_dir)
    rules = records.setdefault("sensitive_rules", [])

    for index, item in enumerate(rules):
        if item.get("rule_id") != rule_id:
            continue

        removed = rules.pop(index)
        _append_audit_log(
            records,
            operator_id=updated_by.strip() or "admin",
            module="敏感词管理",
            target_id=rule_id,
            action="删除规则",
            before_value=json.dumps(removed, ensure_ascii=False),
        )
        save_records(output_dir, records)
        return

    raise ValueError(f"Sensitive rule not found: {rule_id}")
