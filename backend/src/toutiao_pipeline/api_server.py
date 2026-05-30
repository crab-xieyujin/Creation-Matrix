from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .articles import load_article
from .config import (
    ToutiaoAccount,
    get_effective_settings,
    load_settings,
    load_toutiao_accounts,
)
from .compliance import (
    create_complaint,
    create_sensitive_rule,
    delete_sensitive_rule,
    find_trace,
    list_records,
    list_sensitive_rules_page,
    list_risk_hits_page,
    update_sensitive_rule,
    update_risk_hit,
)
from datetime import datetime
from .agent_executor import AgentChatError, AgentExecutor
from .conversations import ConversationStore
from .generator import generate_markdown, render_prompt, save_draft, edit_draft_with_agent
from .hotlists import fetch_topics
from .hotspots.manager import HotspotManager
from .publisher import publish_draft
from .scheduler import pick_next_account
from .scheduler_v2 import read_loop_status, stop_loop
from .settings_manager import SettingsManager
from .task_status import read_task_status, write_task_status
from .db import (
    list_topics_pool,
    add_topic_to_pool,
    delete_topic_from_pool,
    assign_topic_to_account,
    update_assignment_status,
    expire_stale_assignments,
    upsert_draft,
    update_draft_status,
    list_drafts_by_status,
    get_draft_by_id,
)
from .monitor import (
    load_monitor_accounts,
    save_monitor_accounts,
    sync_monitored_account,
    extract_token_from_url,
)

app = FastAPI(title="Toutiao Matrix API")

# 全局任务状态追踪
TASK_STATUS: Dict[str, Dict[str, Any]] = {}

def update_task_status(account_name: str, step: str, status: str = "running", message: str = ""):
    settings = load_settings()
    payload = write_task_status(settings.output_dir, account_name, step, status=status, message=message)
    TASK_STATUS[account_name] = payload
    return payload

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class RunRequest(BaseModel):
    account_name: str | None = None
    index: int = 0
    fetch_article: bool = True


class AccountModel(BaseModel):
    name: str
    enabled: bool = True
    mode: str = "draft"
    config_override: dict[str, Any] = {}


class ComplaintModel(BaseModel):
    user_id: str = "anonymous"
    content_id: str
    type: str
    description: str
    contact: str = ""


class SensitiveRuleModel(BaseModel):
    keyword: str
    category: str
    risk_level: str
    action: str
    status: str = "启用"
    match_mode: str = "精确匹配"
    note: str = ""
    updated_by: str = "admin"


class ChatRequest(BaseModel):
    messages: List[Dict[str, str]]
    system_prompt: str = ""
    skills: List[str] = []
    model: str | None = None


class ConversationMessageRequest(BaseModel):
    content: str
    system_prompt: str = ""
    skills: List[str] = []
    model: str | None = None


class ProfileModel(BaseModel):
    name: str
    role: str
    email: str
    phone: str
    avatar: str = ""


class ModelConfigModel(BaseModel):
    id: str
    name: str
    provider: str
    apiKey: str
    baseUrl: str
    status: str = "active"
    type: str = "LLM"
    capabilities: List[str] = []
    description: str = ""


class TopicAddRequest(BaseModel):
    title: str
    content: str = ""
    url: str = ""
    cover: str = ""
    source: str = "manual"
    source_type: str = "manual"
    priority: int = 2
    tags: List[str] = []


class MonitorAddRequest(BaseModel):
    name: str
    url: str


@app.get("/api/accounts")
async def get_accounts():
    settings = load_settings()
    accounts = load_toutiao_accounts(settings)
    return [
        {
            "name": acc.name,
            "enabled": acc.enabled,
            "mode": acc.mode,
            "config_override": acc.config_override,
        }
        for acc in accounts.values()
    ]


@app.post("/api/accounts")
async def save_account(acc: AccountModel):
    settings = load_settings()
    import json
    import logging

    logger = logging.getLogger("toutiao.api")
    accounts_file = settings.toutiao_accounts_file
    existing_data = []

    # 1. 安全读取现有数据
    try:
        if accounts_file.exists():
            content = accounts_file.read_text(encoding="utf-8").strip()
            if content:
                existing_data = json.loads(content)
                if not isinstance(existing_data, list):
                    logger.warning(f"accounts.json is not a list ({type(existing_data)}), resetting to empty list")
                    existing_data = []
    except Exception as e:
        logger.error(f"Failed to load accounts.json: {e}")
        # 如果文件损坏，报错而不是静默覆盖，让用户知道
        raise HTTPException(status_code=500, detail=f"加载账号文件失败: {e}")

    # 2. 查找并更新（保留模型外字段）
    found = False
    new_data_dict = acc.model_dump()
    for i, item in enumerate(existing_data):
        if isinstance(item, dict) and item.get("name") == acc.name:
            # 合并字段：保留已有的但不在模型中的字段（如 user_data_dir）
            updated_item = item.copy()
            updated_item.update(new_data_dict)
            existing_data[i] = updated_item
            found = True
            break

    if not found:
        existing_data.append(new_data_dict)

    # 3. 安全保存
    try:
        accounts_file.write_text(json.dumps(existing_data, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Failed to write accounts.json: {e}")
        raise HTTPException(status_code=500, detail=f"写入账号文件失败: {e}")


@app.delete("/api/accounts/{name}")
async def delete_account(name: str):
    settings = load_settings()
    import json
    import logging

    logger = logging.getLogger("toutiao.api")
    accounts_file = settings.toutiao_accounts_file
    if not accounts_file.exists():
        return {"status": "success"}

    try:
        content = accounts_file.read_text(encoding="utf-8").strip()
        if not content:
            return {"status": "success"}
            
        existing_data = json.loads(content)
        if not isinstance(existing_data, list):
            return {"status": "success"}

        new_data = [item for item in existing_data if isinstance(item, dict) and item.get("name") != name]
        accounts_file.write_text(json.dumps(new_data, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Failed to delete account {name}: {e}")
        raise HTTPException(status_code=500, detail=f"删除账号失败: {e}")


@app.get("/api/compliance/sensitive-rules-page")
async def get_compliance_sensitive_rules_page(
    page: int = 1,
    page_size: int = 10,
    keyword: str = "",
    status: str = "all",
):
    settings = load_settings()
    return list_sensitive_rules_page(
        settings.output_dir,
        page=page,
        page_size=page_size,
        keyword=keyword,
        status=status,
    )


@app.get("/api/compliance/risk-hits-page")
async def get_compliance_risk_hits_page(
    page: int = 1,
    page_size: int = 10,
    keyword: str = "",
    status: str = "all",
    risk_level: str = "all",
):
    settings = load_settings()
    return list_risk_hits_page(
        settings.output_dir,
        page=page,
        page_size=page_size,
        keyword=keyword,
        status=status,
        risk_level=risk_level,
    )


@app.put("/api/compliance/risk-hits/{hit_id}")
async def update_compliance_risk_hit(hit_id: str, payload: dict[str, Any]):
    settings = load_settings()
    try:
        hit = update_risk_hit(
            settings.output_dir,
            hit_id,
            status=payload.get("status", "已完成"),
            result=payload.get("result", "已拦截"),
            handler_id=payload.get("handler_id", "admin"),
            note=payload.get("note", ""),
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return {"status": "success", "hit": hit}


@app.get("/api/compliance/records/{category}")
async def get_compliance_records(category: str):
    allowed = {
        "generations",
        "model_calls",
        "sensitive_rules",
        "risk_hits",
        "complaints",
        "reviews",
        "agreements",
        "audit_logs",
    }
    if category not in allowed:
        raise HTTPException(status_code=404, detail="Unknown compliance category")

    settings = load_settings()
    return list_records(settings.output_dir, category)


@app.get("/api/compliance/trace/{content_id}")
async def get_compliance_trace(content_id: str):
    settings = load_settings()
    return find_trace(settings.output_dir, content_id)


@app.post("/api/compliance/complaints")
async def submit_compliance_complaint(payload: ComplaintModel):
    settings = load_settings()
    complaint = create_complaint(
        settings.output_dir,
        user_id=payload.user_id,
        content_id=payload.content_id,
        complaint_type=payload.type,
        description=payload.description,
        contact=payload.contact,
    )
    return {"status": "success", "complaint": complaint}


@app.post("/api/compliance/sensitive-rules")
async def create_compliance_sensitive_rule(payload: SensitiveRuleModel):
    settings = load_settings()
    rule = create_sensitive_rule(
        settings.output_dir,
        keyword=payload.keyword,
        category=payload.category,
        risk_level=payload.risk_level,
        action=payload.action,
        status=payload.status,
        match_mode=payload.match_mode,
        note=payload.note,
        updated_by=payload.updated_by,
    )
    return {"status": "success", "rule": rule}


@app.put("/api/compliance/sensitive-rules/{rule_id}")
async def update_compliance_sensitive_rule(rule_id: str, payload: SensitiveRuleModel):
    settings = load_settings()
    try:
        rule = update_sensitive_rule(
            settings.output_dir,
            rule_id,
            keyword=payload.keyword,
            category=payload.category,
            risk_level=payload.risk_level,
            action=payload.action,
            status=payload.status,
            match_mode=payload.match_mode,
            note=payload.note,
            updated_by=payload.updated_by,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return {"status": "success", "rule": rule}


@app.delete("/api/compliance/sensitive-rules/{rule_id}")
async def delete_compliance_sensitive_rule(rule_id: str, updated_by: str = "admin"):
    settings = load_settings()
    try:
      delete_sensitive_rule(settings.output_dir, rule_id, updated_by=updated_by)
    except ValueError as exc:
      raise HTTPException(status_code=404, detail=str(exc)) from exc

    return {"status": "success"}


@app.post("/api/init-login/{name}")
async def init_login(name: str, background_tasks: BackgroundTasks):
    def run_init():
        import subprocess

        # 确保 PYTHONPATH 包含 backend/src，以便能找到 toutiao_pipeline 包
        env = os.environ.copy()
        src_dir = str(Path(__file__).parent.parent)
        if "PYTHONPATH" in env:
            env["PYTHONPATH"] = f"{src_dir}{os.pathsep}{env['PYTHONPATH']}"
        else:
            env["PYTHONPATH"] = src_dir

        subprocess.run(
            [sys.executable, "-m", "toutiao_pipeline", "init-account", "--account", name],
            env=env
        )

    background_tasks.add_task(run_init)
    return {"status": "started", "message": "浏览器已启动，请在服务器控制台扫码"}


@app.get("/api/topics/pool")
async def get_topics_pool(
    page: int = 1,
    page_size: int = 10,
    keyword: str = "",
    tag: str = "",
    priority: int = None,
    source_type: str = "",
    status: str = "all",
    consumed_status: str = "all",
):
    settings = load_settings()
    db_path = settings.output_dir / "toutiao.db"
    try:
        items, total = list_topics_pool(
            db_path=db_path,
            page=page,
            page_size=page_size,
            keyword=keyword,
            tag=tag,
            priority=priority,
            source_type=source_type,
            status=status,
            consumed_status=consumed_status,
        )
        return {
            "status": "success",
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": items,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取话题池失败: {e}")


@app.post("/api/topics/pool")
async def add_topic(req: TopicAddRequest):
    settings = load_settings()
    db_path = settings.output_dir / "toutiao.db"
    success = add_topic_to_pool(
        db_path=db_path,
        title=req.title,
        content=req.content,
        url=req.url,
        cover=req.cover,
        source=req.source,
        source_type=req.source_type,
        priority=req.priority,
        tags=req.tags,
    )
    if not success:
        raise HTTPException(status_code=400, detail="添加话题失败，可能标题已存在")
    return {"status": "success"}


@app.delete("/api/topics/pool/{topic_id}")
async def delete_topic(topic_id: int):
    settings = load_settings()
    db_path = settings.output_dir / "toutiao.db"
    success = delete_topic_from_pool(db_path, topic_id)
    if not success:
        raise HTTPException(status_code=404, detail="未找到要删除的话题")
    return {"status": "success"}


@app.get("/api/topics/monitors")
async def get_monitors():
    settings = load_settings()
    return load_monitor_accounts(settings.output_dir)


@app.post("/api/topics/monitors")
async def add_monitor(req: MonitorAddRequest):
    settings = load_settings()
    accounts = load_monitor_accounts(settings.output_dir)
    
    token = extract_token_from_url(req.url)
    if not token:
        raise HTTPException(status_code=400, detail="非法的头条号主页URL")
        
    # 检查是否重复
    for acc in accounts:
        if acc.get("id") == token:
            raise HTTPException(status_code=400, detail="该监控账号已在列表中")
            
    new_acc = {
        "id": token,
        "name": req.name.strip(),
        "url": req.url.strip(),
        "last_fetched_at": None,
    }
    accounts.append(new_acc)
    save_monitor_accounts(settings.output_dir, accounts)
    return {"status": "success", "monitor": new_acc}


@app.delete("/api/topics/monitors/{monitor_id}")
async def delete_monitor(monitor_id: str):
    settings = load_settings()
    accounts = load_monitor_accounts(settings.output_dir)
    
    new_accounts = [acc for acc in accounts if acc.get("id") != monitor_id]
    if len(new_accounts) == len(accounts):
        raise HTTPException(status_code=404, detail="未找到要删除的监控账号")
        
    save_monitor_accounts(settings.output_dir, new_accounts)
    return {"status": "success"}


@app.post("/api/topics/monitors/sync")
async def sync_monitors(background_tasks: BackgroundTasks):
    settings = load_settings()
    accounts = load_monitor_accounts(settings.output_dir)
    
    if not accounts:
        return {"status": "success", "message": "监控账号列表为空，无需同步", "synced_count": 0}
        
    def do_sync():
        total_inserted = 0
        updated_accounts = []
        for acc in accounts:
            try:
                inserted = sync_monitored_account(settings, acc)
                total_inserted += inserted
                acc["last_fetched_at"] = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            except Exception as ex:
                print(f"同步监控账号 [{acc.get('name')}] 异常: {ex}")
            updated_accounts.append(acc)
        # 保存带有最新同步时间的配置文件
        save_monitor_accounts(settings.output_dir, updated_accounts)
        print(f"后台大V同步任务圆满完成，共抓取并新入库 {total_inserted} 条话题！")

    background_tasks.add_task(do_sync)
    return {"status": "started", "message": "大V文章同步任务已在后台拉起，请稍候"}


@app.get("/api/topics")
async def get_topics():
    settings = load_settings()
    try:
        topics = fetch_topics(settings)
        return [t.to_dict() for t in topics]
    except AgentChatError as e:
        raise HTTPException(status_code=504, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


hotspot_mgr = HotspotManager()


@app.get("/api/hotspots/channels")
async def get_hotspot_channels():
    return hotspot_mgr.get_channels()


@app.post("/api/hotspots/channels")
async def save_hotspot_channels(config: dict[str, bool]):
    hotspot_mgr.save_config(config)
    return {"status": "success"}


@app.get("/api/hotspots/data")
async def get_hotspot_data(force_refresh: bool = False):
    try:
        return hotspot_mgr.fetch_all_enabled(force_refresh=force_refresh)
    except AgentChatError as e:
        raise HTTPException(status_code=504, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/history")
async def get_history():
    settings = load_settings()
    drafts_dir = settings.output_dir / "drafts"
    if not drafts_dir.exists():
        return []

    history = []
    # 1. 获取所有 .json 文件并按修改时间倒序排列
    files = sorted(
        drafts_dir.glob("*.json"),
        key=lambda x: x.stat().st_mtime,
        reverse=True
    )[:100]  # 返回最近 100 条

    for f in files:
        try:
            import json
            from datetime import datetime

            data = json.loads(f.read_text(encoding="utf-8"))
            
            # 2. 确定创建时间
            created_at_str = data.get("created_at")
            if created_at_str:
                dt = datetime.fromisoformat(created_at_str)
            else:
                # 兜底：使用文件的修改时间
                dt = datetime.fromtimestamp(f.stat().st_mtime)
            
            history.append(
                {
                    "id": f.stem,
                    "title": data.get("title"),
                    "topic": data.get("topic", {}).get("title"),
                    "timestamp": dt.strftime("%m-%d %H:%M"),  # 格式化为 05-05 23:10
                    "account": data.get("account", "unknown"),
                    "created_at": dt.isoformat(), # 保留完整时间供前端排序或处理
                }
            )
        except Exception as e:
            print(f"Error loading history file {f}: {e}")
            continue
    return history


def run_pipeline_task(account_name: str | None, index: int, fetch_article: bool):
    """双 Agent 工作流：话题锁定 → Writer Agent → Editor Agent → 自动发布。"""
    settings = load_settings()
    accounts = load_toutiao_accounts(settings)
    db_path = settings.output_dir / "toutiao.db"

    if account_name:
        account = accounts.get(account_name)
    else:
        account = pick_next_account(accounts, settings.toutiao_schedule_state, persist=False)

    if not account:
        print(f"Error: Account {account_name} not found")
        return

    name = account.name
    update_task_status(name, "初始化", message="准备开始执行双 Agent 流水线")

    # 清理超时分配记录（熔断机制）
    expired_count = expire_stale_assignments(db_path)
    if expired_count:
        print(f"INFO: 清理了 {expired_count} 条超时话题分配记录。", flush=True)

    effective_settings = get_effective_settings(settings, account)
    effective_settings.toutiao_headless = False

    try:
        # ── Step 1: 选题 ────────────────────────────────────────────────────
        update_task_status(name, "选题中", message="正在根据账号定位筛选热点话题")
        topics = fetch_topics(effective_settings)
        if index >= len(topics):
            update_task_status(name, "异常", status="failed", message="未找到匹配的话题")
            return
        topic = topics[index]

        # ── Step 2: 话题强绑定（exclusive lock）──────────────────────────────
        update_task_status(name, "锁定话题", message=f"正在为账号【{name}】锁定话题【{topic.title}】")
        topic_db_id = getattr(topic, 'id', None) or getattr(topic, 'topic_id', None)
        topic_locked = False
        if topic_db_id:
            topic_locked = assign_topic_to_account(db_path, topic_db_id, name, expire_hours=8)
            if not topic_locked:
                update_task_status(name, "话题冲突", status="failed",
                                   message=f"话题【{topic.title}】已被其他账号锁定，跳过")
                return
            update_assignment_status(db_path, topic_db_id, "DRAFT_READY")

        # ── Step 3: Writer Agent 生成草稿 ────────────────────────────────────
        update_task_status(name, "Writer 创作中",
                           message=f"写手 Agent 正在围绕【{topic.title}】进行创作（风格: {account.writer_persona[:20] + '...' if len(account.writer_persona) > 20 else account.writer_persona or '通用'}）")
        from .articles import load_article
        article = None
        if fetch_article and topic.url:
            try:
                article = load_article(effective_settings, topic)
            except Exception as e:
                print(f"WARNING: 抓取原文失败（{e}），使用话题摘要继续创作。", flush=True)

        prompt = render_prompt(effective_settings.prompt_template, topic, article)
        markdown = generate_markdown(
            effective_settings,
            prompt,
            writer_persona=account.writer_persona,
            role="writer",
        )

        update_task_status(name, "保存草稿", message="Writer 完成，正在保存原始草稿")
        draft = save_draft(effective_settings, topic, markdown, article, account_name=name)

        # 记录草稿到 DB
        draft_id = draft.metadata_path.stem  # e.g. draft-abc123-账号名
        if topic_db_id:
            upsert_draft(db_path, draft_id, topic_db_id, name,
                         raw_path=str(draft.metadata_path), status="PENDING_EDIT")
            update_assignment_status(db_path, topic_db_id, "PENDING_EDIT", draft_id=draft_id)

        # ── Step 4: Editor Agent 审核+润色 ──────────────────────────────────
        update_task_status(name, "Editor 审核中",
                           message="审稿+润色 Agent（DeepSeek V4）正在对草稿进行审核和修改")

        # 读取草稿 Markdown 内容送给 Editor
        raw_md = draft.markdown_path.read_text(encoding="utf-8") if draft.markdown_path.exists() else markdown
        revised_md, editor_note, verdict = edit_draft_with_agent(
            effective_settings,
            draft_content=raw_md,
            topic_title=topic.title,
            account_name=name,
        )

        if verdict.startswith("FAIL"):
            # 熔断：Editor 判定无法修复
            fail_reason = verdict
            if topic_db_id:
                update_assignment_status(db_path, topic_db_id, "EXPIRED", fail_reason=fail_reason)
                update_draft_status(db_path, draft_id, "EXPIRED", editor_note=editor_note)
            update_task_status(name, "话题熔断", status="failed",
                               message=f"Editor Agent 判定无法修复: {fail_reason}")
            return

        # PASS：将 Editor 修改后的终稿写回文件
        update_task_status(name, "保存终稿", message="Editor 通过，正在保存修改后终稿")
        final_md_path = draft.markdown_path.parent / (draft.markdown_path.stem + "-final.md")
        final_md_path.write_text(revised_md, encoding="utf-8")

        # 更新草稿 metadata 中的正文（用 Editor 修改后版本）
        import json as _json
        meta = _json.loads(draft.metadata_path.read_text(encoding="utf-8"))
        from .generator import _split_title_and_body, markdown_to_html
        revised_title, revised_body, revised_summary, revised_tags = _split_title_and_body(
            revised_md, topic.title
        )
        meta["title"] = revised_title or meta["title"]
        meta["body_markdown"] = revised_body or meta["body_markdown"]
        meta["body_html"] = markdown_to_html(revised_body or meta["body_markdown"])
        meta["editor_note"] = editor_note
        meta["editor_verdict"] = verdict
        draft.metadata_path.write_text(_json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

        if topic_db_id:
            update_assignment_status(db_path, topic_db_id, "APPROVED")
            update_draft_status(db_path, draft_id, "APPROVED",
                                editor_note=editor_note, final_path=str(final_md_path))

        # ── Step 5: 自动发布 ─────────────────────────────────────────────────
        update_task_status(name, "拉起浏览器", message="Editor 审核通过，正在启动自动化环境发布")
        publish_draft(effective_settings, draft.metadata_path, account)

        if topic_db_id:
            update_assignment_status(db_path, topic_db_id, "PUBLISHED")
            update_draft_status(db_path, draft_id, "PUBLISHED")

        update_task_status(name, "发布成功", status="success",
                           message=f"文章《{meta.get('title', topic.title)}》已经过 Editor 审核并成功发布")

    except Exception as e:
        import traceback
        error_msg = str(e)
        print(f"Task failed: {error_msg}")
        traceback.print_exc()
        update_task_status(name, "执行失败", status="failed", message=error_msg)


@app.post("/api/run")
async def run_pipeline(req: RunRequest):
    # 如果是轮询模式没传名字，先提前确定名字以便追踪状态
    if not req.account_name:
        settings = load_settings()
        accounts = load_toutiao_accounts(settings)
        account = pick_next_account(accounts, settings.toutiao_schedule_state, persist=False)
        target_name = account.name if account else "unknown"
    else:
        target_name = req.account_name

    settings = load_settings()
    src_dir = str(Path(__file__).parent.parent)
    env = os.environ.copy()
    if env.get("PYTHONPATH"):
        env["PYTHONPATH"] = f"{src_dir}{os.pathsep}{env['PYTHONPATH']}"
    else:
        env["PYTHONPATH"] = src_dir

    command = [sys.executable, "-m", "toutiao_pipeline"]
    if req.account_name:
        command.extend(["run", "--account", req.account_name, "--index", str(req.index)])
    else:
        command.extend(["run-rotating", "--index", str(req.index)])
    if req.fetch_article:
        command.append("--fetch-article")

    try:
        subprocess.Popen(
            command,
            cwd=str(Path(__file__).resolve().parents[3]),
            env=env,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"启动独立任务失败: {exc}") from exc

    update_task_status(target_name, "启动中", message="正在拉起独立 CLI 执行进程")
    return {
        "status": "started",
        "account_name": target_name,
        "message": f"Pipeline task for {target_name} has started."
    }


# ── Continuous loop endpoints ──────────────────────────────────────────────────

@app.post("/api/scheduler/start_loop")
async def start_run_loop(background_tasks: BackgroundTasks, interval: float = 2.0):
    """Start the continuous loop process (run all accounts → wait interval hours → repeat)."""
    settings = load_settings()
    # Check if already running
    current = read_loop_status(settings)
    if current.get("running"):
        return {"status": "already_running", "message": "轮询已在运行中，如需重启请先停止"}

    src_dir = str(Path(__file__).parent.parent)
    env = os.environ.copy()
    if env.get("PYTHONPATH"):
        env["PYTHONPATH"] = f"{src_dir}{os.pathsep}{env['PYTHONPATH']}"
    else:
        env["PYTHONPATH"] = src_dir

    try:
        subprocess.Popen(
            [sys.executable, "-m", "toutiao_pipeline", "run-loop", "--interval", str(interval)],
            cwd=str(Path(__file__).resolve().parents[3]),
            env=env,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"启动轮询进程失败: {exc}") from exc

    return {"status": "started", "message": f"轮询已启动，间隔 {interval} 小时一轮"}


@app.post("/api/run-loop/stop")
async def stop_run_loop():
    """Signal the running loop to stop after the current account finishes."""
    settings = load_settings()
    stop_loop(settings)
    return {"status": "stopping", "message": "停止信号已发送，轮询将在当前账号完成后退出"}


@app.get("/api/run-loop/status")
async def get_run_loop_status():
    """Return the current loop status (phase, round, current_account, next_round_at, accounts_status)."""
    settings = load_settings()
    return read_loop_status(settings)


@app.get("/api/tasks/status/{account_name}")
async def get_task_status(account_name: str):
    settings = load_settings()
    status = read_task_status(settings.output_dir, account_name) or TASK_STATUS.get(account_name)
    if not status:
        return {"step": "idle", "status": "none", "message": "无正在进行的任务"}
    return status


@app.post("/api/agent/chat")
async def agent_chat(req: ChatRequest):
    settings = load_settings()
    executor = AgentExecutor(settings)
    
    try:
        response = executor.chat(
            messages=req.messages,
            system_prompt=req.system_prompt,
            skills=req.skills,
            model_override=req.model
        )
        return {"status": "success", "content": response}
    except AgentChatError as e:
        raise HTTPException(status_code=504, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/conversations/{conversation_id}/messages")
async def get_conversation_messages(conversation_id: str):
    settings = load_settings()
    store = ConversationStore(settings.output_dir)
    return {
        "status": "success",
        "conversation_id": conversation_id,
        "messages": store.get_messages(conversation_id),
    }


@app.post("/api/conversations/{conversation_id}/messages")
async def send_conversation_message(conversation_id: str, req: ConversationMessageRequest):
    content = req.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="Message content is required")

    settings = load_settings()
    store = ConversationStore(settings.output_dir)
    executor = AgentExecutor(settings)

    try:
        result = store.send_message(
            conversation_id=conversation_id,
            content=content,
            system_prompt=req.system_prompt,
            skills=req.skills,
            model=req.model,
            executor=executor,
        )
        return {"status": "success", **result}
    except AgentChatError as e:
        raise HTTPException(status_code=504, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- Settings Management ---

@app.get("/api/settings/profile")
async def get_profile():
    settings = load_settings()
    mgr = SettingsManager(settings.output_dir)
    return mgr.get_profile()


@app.post("/api/settings/profile")
async def save_profile(profile: ProfileModel):
    settings = load_settings()
    mgr = SettingsManager(settings.output_dir)
    mgr.save_profile(profile.model_dump())
    return {"status": "success"}


@app.get("/api/settings/models")
async def get_models():
    settings = load_settings()
    mgr = SettingsManager(settings.output_dir)
    return mgr.get_models()


@app.post("/api/settings/models")
async def save_model(model: ModelConfigModel):
    settings = load_settings()
    mgr = SettingsManager(settings.output_dir)
    models = mgr.get_models()
    
    # 查找并更新或添加
    found = False
    for i, m in enumerate(models):
        if m["id"] == model.id:
            models[i] = model.model_dump()
            found = True
            break
    
    if not found:
        models.append(model.model_dump())
    
    mgr.save_models(models)
    return {"status": "success"}


@app.delete("/api/settings/models/{model_id}")
async def delete_model(model_id: str):
    settings = load_settings()
    mgr = SettingsManager(settings.output_dir)
    models = mgr.get_models()
    new_models = [m for m in models if m["id"] != model_id]
    mgr.save_models(new_models)
    return {"status": "success"}


# ── 审稿中心 API ──────────────────────────────────────────────────────────────

@app.get("/api/review/drafts")
async def list_review_drafts(
    status: str = "all",
    page: int = 1,
    page_size: int = 20,
):
    """列出草稿列表，支持按状态过滤。
    
    status 可选值: all / PENDING_EDIT / APPROVED / PUBLISHED / EXPIRED
    """
    settings = load_settings()
    db_path = settings.output_dir / "toutiao.db"
    try:
        items, total = list_drafts_by_status(db_path, status=status, page=page, page_size=page_size)
        return {"status": "success", "total": total, "page": page, "page_size": page_size, "items": items}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取草稿列表失败: {e}")


@app.get("/api/review/drafts/{draft_id}")
async def get_review_draft(draft_id: str):
    """获取单篇草稿详情（含 Editor 审核意见和文件内容）。"""
    settings = load_settings()
    db_path = settings.output_dir / "toutiao.db"
    draft = get_draft_by_id(db_path, draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="草稿不存在")

    # 尝试读取草稿文件内容
    result = dict(draft)
    for path_key, content_key in [("raw_path", "raw_content"), ("final_path", "final_content")]:
        path_str = draft.get(path_key, "")
        if path_str:
            from pathlib import Path as _Path
            p = _Path(path_str)
            if p.exists():
                try:
                    result[content_key] = p.read_text(encoding="utf-8")
                except Exception:
                    result[content_key] = None
    return {"status": "success", "draft": result}


@app.post("/api/review/drafts/{draft_id}/publish")
async def manually_publish_draft(draft_id: str, background_tasks: BackgroundTasks):
    """手动触发发布一篇 APPROVED 状态的草稿。"""
    settings = load_settings()
    db_path = settings.output_dir / "toutiao.db"
    draft = get_draft_by_id(db_path, draft_id)
    if not draft:
        raise HTTPException(status_code=404, detail="草稿不存在")
    if draft.get("status") not in ("APPROVED", "PENDING_EDIT"):
        raise HTTPException(status_code=400, detail=f"只有 APPROVED/PENDING_EDIT 状态的草稿才能手动发布，当前状态: {draft.get('status')}")

    # 找到对应的 metadata_path 并触发发布
    raw_path = draft.get("raw_path", "")
    if not raw_path:
        raise HTTPException(status_code=400, detail="草稿文件路径为空，无法发布")

    from pathlib import Path as _Path
    metadata_path = _Path(raw_path)
    if not metadata_path.exists():
        raise HTTPException(status_code=404, detail=f"草稿文件不存在: {raw_path}")

    account_id = draft.get("account_id", "")
    accounts = load_toutiao_accounts(settings)
    account = accounts.get(account_id)
    if not account:
        raise HTTPException(status_code=404, detail=f"账号 '{account_id}' 不存在")

    def do_publish():
        try:
            effective_settings = get_effective_settings(settings, account)
            effective_settings.toutiao_headless = False
            publish_draft(effective_settings, metadata_path, account)
            update_draft_status(db_path, draft_id, "PUBLISHED")
            topic_id = draft.get("topic_id")
            if topic_id:
                update_assignment_status(db_path, topic_id, "PUBLISHED")
            print(f"INFO: 草稿 [{draft_id}] 手动发布成功。", flush=True)
        except Exception as e:
            print(f"ERROR: 草稿 [{draft_id}] 手动发布失败: {e}", flush=True)

    background_tasks.add_task(do_publish)
    return {"status": "started", "message": f"草稿 [{draft_id}] 已开始手动发布"}


# ── Agent 管理 API ───────────────────────────────────────────────────────────

@app.get("/api/settings/agents")
async def get_agents():
    """获取 Agent 注册表（Writer / Editor 等）。"""
    settings = load_settings()
    mgr = SettingsManager(settings.output_dir)
    return mgr.get_agents()


@app.post("/api/settings/agents")
async def save_agents(agents: List[Dict[str, Any]]):
    """保存 Agent 配置。"""
    settings = load_settings()
    mgr = SettingsManager(settings.output_dir)
    mgr.save_agents(agents)
    return {"status": "success"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8081)

