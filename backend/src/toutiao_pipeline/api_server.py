from __future__ import annotations

from typing import Any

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
from .agent_executor import AgentExecutor
from .generator import generate_markdown, render_prompt, save_draft
from .hotlists import fetch_topics
from .hotspots.manager import HotspotManager
from .publisher import publish_draft
from .scheduler import pick_next_account
from .settings_manager import SettingsManager

app = FastAPI(title="Toutiao Matrix API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class RunRequest(BaseModel):
    account_name: str | None = None
    index: int = 0
    fetch_article: bool = False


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

    accounts_file = settings.toutiao_accounts_file
    existing_data = []
    if accounts_file.exists():
        existing_data = json.loads(accounts_file.read_text(encoding="utf-8"))

    found = False
    for i, item in enumerate(existing_data):
        if item["name"] == acc.name:
            existing_data[i] = acc.model_dump()
            found = True
            break

    if not found:
        existing_data.append(acc.model_dump())

    accounts_file.write_text(json.dumps(existing_data, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"status": "success"}


@app.delete("/api/accounts/{name}")
async def delete_account(name: str):
    settings = load_settings()
    import json

    accounts_file = settings.toutiao_accounts_file
    if not accounts_file.exists():
        return {"status": "success"}

    existing_data = json.loads(accounts_file.read_text(encoding="utf-8"))
    new_data = [item for item in existing_data if item["name"] != name]
    accounts_file.write_text(json.dumps(new_data, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"status": "success"}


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

        subprocess.run(["python", "-m", "toutiao_pipeline", "init-account", "--account", name])

    background_tasks.add_task(run_init)
    return {"status": "started", "message": "浏览器已启动，请在服务器控制台扫码"}


@app.get("/api/topics")
async def get_topics():
    settings = load_settings()
    try:
        topics = fetch_topics(settings)
        return [t.to_dict() for t in topics]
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
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/history")
async def get_history():
    settings = load_settings()
    drafts_dir = settings.output_dir / "drafts"
    if not drafts_dir.exists():
        return []

    history = []
    files = sorted(drafts_dir.glob("*.json"), reverse=True)[:50]
    for f in files:
        try:
            import json

            data = json.loads(f.read_text(encoding="utf-8"))
            history.append(
                {
                    "id": f.stem,
                    "title": data.get("title"),
                    "topic": data.get("topic", {}).get("title"),
                    "timestamp": f.stem.split("-")[0],
                    "account": data.get("account", "unknown"),
                }
            )
        except Exception:
            continue
    return history


def run_pipeline_task(account_name: str | None, index: int, fetch_article: bool):
    settings = load_settings()
    accounts = load_toutiao_accounts(settings)

    if account_name:
        account = accounts.get(account_name)
    else:
        account = pick_next_account(accounts, settings.toutiao_schedule_state)

    if not account:
        print(f"Error: Account {account_name} not found")
        return

    effective_settings = get_effective_settings(settings, account)

    try:
        topics = fetch_topics(effective_settings)
        if index >= len(topics):
            return
        topic = topics[index]

        prompt = render_prompt(effective_settings.prompt_template, topic)
        markdown = generate_markdown(effective_settings, prompt)
        draft = save_draft(effective_settings, topic, markdown, account_name=account.name)

        publish_draft(effective_settings, draft.metadata_path, account)
        print(f"Successfully published for {account.name}")
    except Exception as e:
        print(f"Task failed: {e}")


@app.post("/api/run")
async def run_pipeline(req: RunRequest, background_tasks: BackgroundTasks):
    background_tasks.add_task(run_pipeline_task, req.account_name, req.index, req.fetch_article)
    return {"status": "started", "message": f"Pipeline task for {req.account_name or 'next rotating account'} has started in background."}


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


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8081)
