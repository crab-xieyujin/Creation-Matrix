from __future__ import annotations

import json
import logging
import time
from typing import Any, Dict, List

import requests
from requests import Response

from .ai_label import ensure_ai_visible_label_markdown
from .config import Settings
from .settings_manager import SettingsManager

logger = logging.getLogger(__name__)


class AgentChatError(RuntimeError):
    """Raised when the upstream model service cannot complete a chat request."""


class AgentExecutor:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.settings_mgr = SettingsManager(settings.output_dir)
        
        # 统一模型配置：优先从 models.json 中获取已启用的 default-openai 配置，没有则回退到 .env
        self.api_key = settings.openai_api_key
        self.base_url = settings.openai_base_url
        self.model = settings.openai_model
        
        default_model = self.settings_mgr.get_model_by_id("default-openai")
        if default_model and default_model.get("status") == "active":
            self.api_key = default_model.get("apiKey", self.api_key)
            self.base_url = default_model.get("baseUrl", self.base_url)
            self.model = default_model.get("name", self.model)

    def _resolve_model_for_role(self, role: str) -> tuple[str, str, str]:
        """根据 Agent role 从 agents.json → models.json 解析出 (api_key, base_url, model_name)。
        找不到时回退到实例默认值。"""
        agent = self.settings_mgr.get_agent_by_role(role)
        if not agent:
            logger.warning("Agent role '%s' not found in agents.json, using default model.", role)
            return self.api_key, self.base_url, self.model
        
        model_id = agent.get("model_id", "")
        if not model_id:
            return self.api_key, self.base_url, self.model
        
        model_cfg = self.settings_mgr.get_model_by_id(model_id)
        if not model_cfg:
            logger.warning(
                "Model '%s' for agent role '%s' not found in models.json, using default.",
                model_id, role
            )
            return self.api_key, self.base_url, self.model
        
        return (
            model_cfg.get("apiKey", self.api_key),
            model_cfg.get("baseUrl", self.base_url),
            model_cfg.get("name", self.model),
        )

    def chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: str,
        skills: List[str],
        model_override: str | None = None,
        role: str | None = None,
    ) -> str:
        """发送对话请求。
        
        优先级：role（Agent角色路由）> model_override（直接指定模型ID）> 实例默认模型
        """
        api_key = self.api_key
        base_url = self.base_url
        target_model = self.model

        # 优先按 Agent role 解析模型（writer → MiniMax, editor → DeepSeek V4 等）
        if role:
            api_key, base_url, target_model = self._resolve_model_for_role(role)
            logger.info("Agent role '%s' resolved to model '%s'", role, target_model)
        elif model_override:
            persisted_model = self.settings_mgr.get_model_by_id(model_override)
            if persisted_model:
                api_key = persisted_model.get("apiKey", api_key)
                base_url = persisted_model.get("baseUrl", base_url)
                target_model = persisted_model.get("name", target_model)
            else:
                target_model = model_override

        full_messages: List[Dict[str, Any]] = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload: Dict[str, Any] = {
            "model": target_model,
            "messages": full_messages,
        }

        tools = self._get_tools_definition(skills)
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        try:
            response = self._post_chat_completion(base_url, headers, payload)
            response.raise_for_status()
            res_data = response.json()
            message = res_data["choices"][0]["message"]

            if message.get("tool_calls"):
                return self._handle_tool_calls(
                    message["tool_calls"],
                    full_messages,
                    headers,
                    base_url,
                    target_model,
                )

            return ensure_ai_visible_label_markdown(message.get("content", ""))
        except AgentChatError:
            raise
        except requests.HTTPError as exc:
            logger.exception("Agent chat HTTP error")
            status = exc.response.status_code if exc.response is not None else "unknown"
            raise AgentChatError(f"模型服务返回异常（HTTP {status}），请稍后重试或检查模型配置。") from exc
        except Exception as exc:
            logger.exception("Agent chat failed")
            raise AgentChatError(f"Agent 调用失败：{exc}") from exc

    def _post_chat_completion(self, base_url: str, headers: Dict[str, str], payload: Dict[str, Any]) -> Response:
        url = f"{base_url.rstrip('/')}/chat/completions"
        read_timeout = max(int(getattr(self.settings, "openai_timeout_seconds", 120) or 120), 60)
        timeout = (10, read_timeout)
        attempts = 2

        for attempt in range(1, attempts + 1):
            try:
                return requests.post(url, headers=headers, json=payload, timeout=timeout)
            except (requests.Timeout, requests.ConnectionError) as exc:
                logger.warning(
                    "Agent chat request failed on attempt %s/%s: %s",
                    attempt,
                    attempts,
                    exc,
                )
                if attempt >= attempts:
                    raise AgentChatError(
                        f"模型服务请求超时或网络不可达（已重试 {attempts} 次，读超时 {read_timeout}s）。"
                        "请稍后重试；如果持续出现，请检查 open.bigmodel.cn 网络连通性或调高 OPENAI_TIMEOUT_SECONDS。"
                    ) from exc
                time.sleep(1.5 * attempt)

        raise AgentChatError("模型服务请求失败，请稍后重试。")

    def _get_tools_definition(self, skills: List[str]) -> List[Dict[str, Any]]:
        tools: List[Dict[str, Any]] = []
        if "search" in skills:
            tools.append(
                {
                    "type": "function",
                    "function": {
                        "name": "web_search",
                        "description": "Search the web for timely background information.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "query": {"type": "string", "description": "Search keywords"},
                            },
                            "required": ["query"],
                        },
                    },
                }
            )

        if "draw" in skills:
            tools.append(
                {
                    "type": "function",
                    "function": {
                        "name": "generate_image",
                        "description": "Generate an image asset from a prompt.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "prompt": {"type": "string", "description": "Image prompt"},
                            },
                            "required": ["prompt"],
                        },
                    },
                }
            )

        return tools

    def _handle_tool_calls(
        self,
        tool_calls: List[Any],
        messages: List[Dict[str, Any]],
        headers: Dict[str, str],
        base_url: str,
        target_model: str,
    ) -> str:
        messages.append(
            {
                "role": "assistant",
                "tool_calls": tool_calls,
            }
        )

        for tool_call in tool_calls:
            func_name = tool_call["function"]["name"]
            arguments = json.loads(tool_call["function"]["arguments"])

            result = ""
            if func_name == "web_search":
                query = arguments.get("query", "")
                result = f"[Search result mock] Latest background information about {query}."
            elif func_name == "generate_image":
                prompt = arguments.get("prompt", "")
                result = f"[Generated image mock] IMAGE_URL_PLACEHOLDER, prompt: {prompt}"

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "name": func_name,
                    "content": result,
                }
            )

        payload = {
            "model": target_model,
            "messages": messages,
        }

        response = self._post_chat_completion(base_url, headers, payload)
        response.raise_for_status()
        return ensure_ai_visible_label_markdown(response.json()["choices"][0]["message"]["content"])
