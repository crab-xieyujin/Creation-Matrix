from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

class SettingsManager:
    def __init__(self, output_dir: Path):
        self.settings_dir = output_dir / "settings"
        self.settings_dir.mkdir(parents=True, exist_ok=True)
        
        self.profile_file = self.settings_dir / "profile.json"
        self.models_file = self.settings_dir / "models.json"
        self.system_file = self.settings_dir / "system.json"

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
        if not self.models_file.exists():
            # 默认从环境变量初始化一个
            import os
            from dotenv import load_dotenv
            load_dotenv()
            
            default_model = {
                "id": "default-openai",
                "name": os.getenv("OPENAI_MODEL", "gpt-3.5-turbo"),
                "provider": "OpenAI",
                "apiKey": os.getenv("OPENAI_API_KEY", ""),
                "baseUrl": os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
                "status": "active",
                "type": "LLM",
                "capabilities": ["文本", "逻辑推理"],
                "description": "系统默认模型（来源于 .env 配置）"
            }
            return [default_model]
        return json.loads(self.models_file.read_text(encoding="utf-8"))

    def save_models(self, models: List[Dict[str, Any]]) -> None:
        self.models_file.write_text(json.dumps(models, ensure_ascii=False, indent=2), encoding="utf-8")

    def get_model_by_id(self, model_id: str) -> Dict[str, Any] | None:
        models = self.get_models()
        for m in models:
            if m["id"] == model_id:
                return m
        return None
