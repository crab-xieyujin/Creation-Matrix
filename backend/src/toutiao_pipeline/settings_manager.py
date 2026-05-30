from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

# 默认 agents.json 在 backend/src/toutiao_pipeline/ 目录下
_DEFAULT_AGENTS_FILE = Path(__file__).parent / "agents.json"


class SettingsManager:
    def __init__(self, output_dir: Path):
        self.settings_dir = output_dir / "settings"
        self.settings_dir.mkdir(parents=True, exist_ok=True)
        
        self.profile_file = self.settings_dir / "profile.json"
        self.models_file = self.settings_dir / "models.json"
        self.system_file = self.settings_dir / "system.json"
        # agents.json 存放在 output/settings/ 下（用户可覆盖），回退到内置默认
        self.agents_file = self.settings_dir / "agents.json"

    def get_profile(self) -> Dict[str, Any]:
        if not self.profile_file.exists():
            return {
                "name": "指挥官",
                "role": "总编辑 / 系统管理员",
                "email": "commander@matrix.ai",
                "phone": "+86 138 **** 8888",
                "avatar": ""
            }
        return json.loads(self.profile_file.read_text(encoding="utf-8"))

    def save_profile(self, data: Dict[str, Any]) -> None:
        self.profile_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def get_models(self) -> List[Dict[str, Any]]:
        import os
        from dotenv import load_dotenv
        load_dotenv()

        models = []
        if self.models_file.exists():
            try:
                models = json.loads(self.models_file.read_text(encoding="utf-8"))
            except Exception:
                models = []
        
        # 1. 查找或初始化 default-minimax，并强制从 .env 动态覆盖敏感字段，杜绝核心秘钥泄露风险
        default_found = False
        for m in models:
            if m.get("id") == "default-minimax":
                m["name"] = os.getenv("MINIMAX_MODEL", os.getenv("OPENAI_MODEL", m.get("name")))
                m["apiKey"] = os.getenv("MINIMAX_API_KEY", os.getenv("OPENAI_API_KEY", m.get("apiKey")))
                m["baseUrl"] = os.getenv("MINIMAX_BASE_URL", os.getenv("OPENAI_BASE_URL", m.get("baseUrl")))
                default_found = True
                break
                
        if not default_found:
            default_model = {
                "id": "default-minimax",
                "name": os.getenv("MINIMAX_MODEL", os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")),
                "provider": "MiniMax",
                "apiKey": os.getenv("MINIMAX_API_KEY", os.getenv("OPENAI_API_KEY", "")),
                "baseUrl": os.getenv("MINIMAX_BASE_URL", os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")),
                "status": "active",
                "type": "LLM",
                "capabilities": ["文本", "逻辑推理"],
                "description": "系统默认模型（从 .env 自动动态注入，防泄露）"
            }
            models.insert(0, default_model)
            
        # 2. 查找或初始化 doubao-seedream 图片生成模型
        seedream_found = False
        for m in models:
            if m.get("id") == "doubao-seedream":
                m["apiKey"] = os.getenv("ARK_API_KEY", m.get("apiKey"))
                seedream_found = True
                break
                
        if not seedream_found:
            seedream_model = {
                "id": "doubao-seedream",
                "name": "doubao-seedream-5-0-260128",
                "provider": "Volcengine",
                "apiKey": os.getenv("ARK_API_KEY", ""),
                "baseUrl": "https://ark.cn-beijing.volces.com/api/v3",
                "status": "active",
                "type": "Image",
                "capabilities": ["图像生成", "高清画质"],
                "description": "火山引擎豆包 Seedream 文生图模型（动态注入防泄露）"
            }
            models.append(seedream_model)
            
        return models

    def save_models(self, models: List[Dict[str, Any]]) -> None:
        import copy
        # 深度复制以防污染内存中的 models 列表
        to_save = copy.deepcopy(models)
        for m in to_save:
            m_id = m.get("id")
            if m_id == "default-minimax":
                m["apiKey"] = "env:MINIMAX_API_KEY"
                m["baseUrl"] = "env:MINIMAX_BASE_URL"
            elif m_id == "custom-doubao":
                m["apiKey"] = "env:DOUBAO_API_KEY"
                m["baseUrl"] = "env:DOUBAO_BASE_URL"
            elif m_id == "zhipu-glm-5":
                m["apiKey"] = "env:ZHIPU_API_KEY"
                m["baseUrl"] = "env:ZHIPU_BASE_URL"
            elif m_id == "doubao-seedream":
                m["apiKey"] = "env:ARK_API_KEY"
        self.models_file.write_text(json.dumps(to_save, ensure_ascii=False, indent=2), encoding="utf-8")

    def get_model_by_id(self, model_id: str) -> Dict[str, Any] | None:
        models = self.get_models()
        for m in models:
            if m["id"] == model_id:
                # 动态解析 env: 占位符仅用于后端接口调用，确保 UI 编辑和保存时占位符不会被明文破坏
                import os
                import copy
                resolved = copy.deepcopy(m)
                for field in ("apiKey", "baseUrl"):
                    val = str(resolved.get(field, "")).strip()
                    if val.startswith("env:"):
                        env_var = val.split("env:", 1)[1].strip()
                        resolved[field] = os.getenv(env_var, "")
                return resolved
        return None

    # ── Agent 管理 ────────────────────────────────────────────────────────────

    def get_agents(self) -> List[Dict[str, Any]]:
        """获取 Agent 注册表。优先读取用户自定义（output/settings/agents.json），
        回退到内置的 toutiao_pipeline/agents.json。"""
        # 优先读取用户覆盖版本
        if self.agents_file.exists():
            try:
                return json.loads(self.agents_file.read_text(encoding="utf-8"))
            except Exception:
                pass
        # 回退到内置版本
        if _DEFAULT_AGENTS_FILE.exists():
            try:
                return json.loads(_DEFAULT_AGENTS_FILE.read_text(encoding="utf-8"))
            except Exception:
                pass
        # 最终兜底：内置默认值
        return [
            {
                "id": "writer",
                "name": "写手 Agent",
                "role": "writer",
                "model_id": "default-minimax",
                "enabled": True,
                "description": "负责根据话题和账号专属风格生成原始图文草稿",
            },
            {
                "id": "editor",
                "name": "审稿+润色 Agent",
                "role": "editor",
                "model_id": "deepseek-v4",
                "enabled": True,
                "description": "负责审核草稿质量，直接输出修改后终稿。PASS 自动发布，FAIL 标记 EXPIRED",
            },
        ]

    def save_agents(self, agents: List[Dict[str, Any]]) -> None:
        """保存用户自定义 Agent 配置到 output/settings/agents.json。"""
        self.agents_file.write_text(
            json.dumps(agents, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def get_agent_by_role(self, role: str) -> Dict[str, Any] | None:
        """根据 role 获取对应 Agent 配置（如 'writer' / 'editor'）。"""
        for agent in self.get_agents():
            if agent.get("role") == role and agent.get("enabled", True):
                return agent
        return None

