from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from dotenv import load_dotenv


def _bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _csv(name: str) -> list[str]:
    raw = os.getenv(name, "")
    return [item.strip() for item in raw.split(",") if item.strip()]


@dataclass(slots=True)
class Settings:
    hotlist_provider: str
    hotlist_api_url: str
    hotlist_api_key: str
    hotlist_limit: int
    min_hot_value: int
    topic_keywords: list[str]
    topic_blocklist: list[str]
    article_source_allowlist: list[str]
    article_timeout_seconds: int
    openai_api_key: str
    openai_base_url: str
    openai_model: str
    openai_timeout_seconds: int
    prompt_template: Path
    output_dir: Path
    toutiao_publish_url: str
    toutiao_headless: bool
    toutiao_wait_for_login: bool
    toutiao_mode: str
    toutiao_user_data_dir: Path
    toutiao_accounts_file: Path
    toutiao_category: str
    toutiao_default_tags: list[str]
    toutiao_schedule_state: Path
    toutiao_db_file: Path
    image_style_modifier: str
    image_generate_model: str
    ark_api_key: str


@dataclass(slots=True)
class ToutiaoAccount:
    name: str
    user_data_dir: Path
    publish_url: str
    mode: str
    enabled: bool = True
    writer_persona: str = ""  # 帐号専属写作风格，注入到写手 Agent 的 system_prompt
    config_override: dict[str, Any] = field(default_factory=dict)


def _resolve_oai_config() -> tuple[str, str, str]:
    """按优先级回退解析 openai_* 三件套：OPENAI > MINIMAX > DOUBAO"""
    import os
    oai_key = (
        os.getenv("OPENAI_API_KEY", "").strip()
        or os.getenv("MINIMAX_API_KEY", "").strip()
        or os.getenv("DOUBAO_API_KEY", "").strip()
    )
    minimax_active = bool(os.getenv("MINIMAX_API_KEY", "").strip())
    doubao_active = bool(os.getenv("DOUBAO_API_KEY", "").strip())
    oai_base = (
        os.getenv("OPENAI_BASE_URL", "").strip()
        or (os.getenv("MINIMAX_BASE_URL", "").strip() if minimax_active else "")
        or (os.getenv("DOUBAO_BASE_URL", "").strip() if doubao_active else "")
        or "https://api.openai.com/v1"
    ).rstrip("/")
    oai_model = (
        os.getenv("OPENAI_MODEL", "").strip()
        or (os.getenv("MINIMAX_MODEL", "").strip() if minimax_active else "")
        or (os.getenv("DOUBAO_MODEL", "").strip() if doubao_active else "")
        or "gpt-4o-mini"
    )
    return oai_key, oai_base, oai_model


def load_settings() -> Settings:
    from dotenv import find_dotenv
    load_dotenv(find_dotenv())
    output_dir = Path(os.getenv("OUTPUT_DIR", "output")).resolve()
    # openai_* 按优先级自动回退 OPENAI > MINIMAX > DOUBAO
    _oai_key, _oai_base, _oai_model = _resolve_oai_config()
    return Settings(
        hotlist_provider=os.getenv("HOTLIST_PROVIDER", "toutiao-official"),
        hotlist_api_url=os.getenv(
            "HOTLIST_API_URL",
            "https://www.toutiao.com/hot-event/hot-board/?origin=toutiao_pc",
        ),
        hotlist_api_key=os.getenv("HOTLIST_API_KEY", "").strip(),
        hotlist_limit=int(os.getenv("HOTLIST_LIMIT", "20")),
        min_hot_value=int(os.getenv("MIN_HOT_VALUE", "0")),
        topic_keywords=_csv("TOPIC_KEYWORDS"),
        topic_blocklist=_csv("TOPIC_BLOCKLIST"),
        article_source_allowlist=[
            item.lower() for item in _csv("ARTICLE_SOURCE_ALLOWLIST")
        ],
        article_timeout_seconds=int(os.getenv("ARTICLE_TIMEOUT_SECONDS", "30")),
        openai_api_key=_oai_key,
        openai_base_url=_oai_base,
        openai_model=_oai_model,
        openai_timeout_seconds=int(os.getenv("OPENAI_TIMEOUT_SECONDS", "120")),
        prompt_template=Path(
            os.getenv("PROMPT_TEMPLATE", "prompts/rewrite_prompt.txt")
        ).resolve(),
        output_dir=output_dir,
        toutiao_publish_url=os.getenv(
            "TOUTIAO_PUBLISH_URL",
            "https://mp.toutiao.com/profile_v4/graphic/publish",
        ),
        toutiao_headless=_bool("TOUTIAO_HEADLESS", False),
        toutiao_wait_for_login=_bool("TOUTIAO_WAIT_FOR_LOGIN", True),
        toutiao_mode=os.getenv("TOUTIAO_MODE", "draft").strip().lower(),
        toutiao_user_data_dir=Path(
            os.getenv("TOUTIAO_USER_DATA_DIR", ".browser/toutiao")
        ).resolve(),
        toutiao_accounts_file=Path(
            os.getenv("TOUTIAO_ACCOUNTS_FILE", "accounts.json")
        ).resolve(),
        toutiao_category=os.getenv("TOUTIAO_CATEGORY", "科技").strip(),
        toutiao_default_tags=_csv("TOUTIAO_DEFAULT_TAGS"),
        toutiao_schedule_state=Path(
            os.getenv("TOUTIAO_SCHEDULE_STATE", "output/scheduler/rotation_state.json")
        ).resolve(),
        toutiao_db_file=Path(
            os.getenv("TOUTIAO_DB_FILE", "output/toutiao.db")
        ).resolve(),
        image_style_modifier=os.getenv(
            "IMAGE_STYLE_MODIFIER",
            "3D render, minimalist tech style, claymation texture, octane render, trending on artstation, studio lighting"
        ).strip(),
        image_generate_model=os.getenv("IMAGE_GENERATE_MODEL", "dall-e-3").strip(),
        ark_api_key=os.getenv("ARK_API_KEY", "").strip(),
    )


def load_toutiao_accounts(settings: Settings) -> dict[str, ToutiaoAccount]:
    if settings.toutiao_accounts_file.exists():
        payload = json.loads(settings.toutiao_accounts_file.read_text(encoding="utf-8"))
        if not isinstance(payload, list):
            raise ValueError("accounts.json 必须是数组。")
        base_dir = settings.toutiao_accounts_file.parent
        accounts: dict[str, ToutiaoAccount] = {}
        for item in payload:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).strip()
            if not name:
                continue
            raw_user_data_dir = Path(
                item.get("user_data_dir", settings.toutiao_user_data_dir / name)
            )
            if not raw_user_data_dir.is_absolute():
                raw_user_data_dir = (base_dir / raw_user_data_dir).resolve()
            accounts[name] = ToutiaoAccount(
                name=name,
                user_data_dir=raw_user_data_dir.resolve(),
                publish_url=str(
                    item.get("publish_url", settings.toutiao_publish_url)
                ).strip(),
                mode=str(item.get("mode", settings.toutiao_mode)).strip().lower(),
                enabled=bool(item.get("enabled", True)),
                writer_persona=str(item.get("config_override", {}).get("writer_persona", "")).strip(),
                config_override=dict(item.get("config_override", {})),
            )
        if accounts:
            return accounts

    default_account = ToutiaoAccount(
        name="default",
        user_data_dir=settings.toutiao_user_data_dir,
        publish_url=settings.toutiao_publish_url,
        mode=settings.toutiao_mode,
        enabled=True,
    )
    return {default_account.name: default_account}


def resolve_toutiao_account(
    settings: Settings,
    account_name: str | None,
) -> ToutiaoAccount:
    accounts = load_toutiao_accounts(settings)
    enabled_accounts = {
        name: account for name, account in accounts.items() if account.enabled
    }
    if not enabled_accounts:
        raise RuntimeError("没有启用的头条账号，请检查 accounts.json。")

    if account_name:
        account = enabled_accounts.get(account_name)
        if account is None:
            available = ", ".join(sorted(enabled_accounts))
            raise KeyError(f"账号 '{account_name}' 不存在，可用账号: {available}")
        return account

    if len(enabled_accounts) == 1:
        return next(iter(enabled_accounts.values()))

    if "default" in enabled_accounts:
        return enabled_accounts["default"]

    available = ", ".join(sorted(enabled_accounts))
    raise RuntimeError(f"检测到多个账号，请用 --account 指定: {available}")


def get_effective_settings(settings: Settings, account: ToutiaoAccount) -> Settings:
    if not account.config_override:
        return settings
    
    overrides = {}
    for key, value in account.config_override.items():
        if hasattr(settings, key):
            # Handle Path objects if necessary
            if key in ("prompt_template", "output_dir", "toutiao_user_data_dir"):
                value = Path(value).resolve()
            overrides[key] = value
            
    return replace(settings, **overrides)
