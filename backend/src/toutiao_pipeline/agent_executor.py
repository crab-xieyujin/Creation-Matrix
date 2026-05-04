from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

import requests

from .config import Settings
from .settings_manager import SettingsManager

logger = logging.getLogger(__name__)

class AgentExecutor:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.settings_mgr = SettingsManager(settings.output_dir)
        self.api_key = settings.openai_api_key
        self.base_url = settings.openai_base_url
        self.model = settings.openai_model

    def chat(self, messages: List[Dict[str, str]], system_prompt: str, skills: List[str], model_override: str | None = None) -> str:
        """
        处理 Agent 对话逻辑。
        """
        api_key = self.api_key
        base_url = self.base_url
        target_model = self.model

        # 如果指定了模型 ID，尝试从持久化配置中加载
        if model_override:
            persisted_model = self.settings_mgr.get_model_by_id(model_override)
            if persisted_model:
                api_key = persisted_model.get("apiKey", api_key)
                base_url = persisted_model.get("baseUrl", base_url)
                target_model = persisted_model.get("name", target_model)
            else:
                # 如果找不到，直接当作模型名称使用（向下兼容）
                target_model = model_override

        # 1. 组装消息列表
        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        
        full_messages.extend(messages)

        # 2. 定义工具 (Skills)
        tools = self._get_tools_definition(skills)

        # 3. 发送请求
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        
        payload = {
            "model": target_model,
            "messages": full_messages,
        }
        
        # 如果有技能且模型支持工具，则带上工具定义
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        try:
            response = requests.post(
                f"{base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            res_data = response.json()
            
            # 处理回复
            choice = res_data["choices"][0]
            message = choice["message"]
            
            # 如果 AI 想调用工具
            if message.get("tool_calls"):
                return self._handle_tool_calls(message["tool_calls"], full_messages, headers, base_url, target_model)
            
            return message.get("content", "")

        except Exception as e:
            logger.error(f"Agent chat failed: {e}")
            return f"Agent 暂时掉线了：{str(e)}"

    def _get_tools_definition(self, skills: List[str]) -> List[Dict[str, Any]]:
        """
        根据勾选的技能返回 OpenAI 格式的工具定义。
        """
        tools = []
        if "search" in skills:
            tools.append({
                "type": "function",
                "function": {
                    "name": "web_search",
                    "description": "搜索互联网获取实时资讯、新闻或深度背景信息。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "搜索关键词"}
                        },
                        "required": ["query"]
                    }
                }
            })
        
        if "draw" in skills:
            tools.append({
                "type": "function",
                "function": {
                    "name": "generate_image",
                    "description": "根据描述生成高质量的图片素材。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "prompt": {"type": "string", "description": "图片描述词"}
                        },
                        "required": ["prompt"]
                    }
                }
            })
            
        return tools

    def _handle_tool_calls(self, tool_calls: List[Any], messages: List[Dict[str, str]], headers: Dict[str, str], base_url: str, target_model: str) -> str:
        """
        执行工具调用并返回最终结果。
        """
        # 哥，先把 AI 的工具调用意图存进上下文
        messages.append({
            "role": "assistant",
            "tool_calls": tool_calls
        })
        
        for tool_call in tool_calls:
            func_name = tool_call["function"]["name"]
            arguments = json.loads(tool_call["function"]["arguments"])
            
            # 执行模拟技能
            result = ""
            if func_name == "web_search":
                query = arguments.get("query")
                result = f"【搜索结果：关于 {query} 的最新资讯显示...（此处为模拟数据）】"
            elif func_name == "generate_image":
                prompt = arguments.get("prompt")
                result = f"【已生成图片：[IMAGE_URL_PLACEHOLDER] 描述：{prompt}】"
            
            # 将工具执行结果存进上下文
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "name": func_name,
                "content": result
            })

        # 再次请求 AI 整合结果
        payload = {
            "model": target_model,
            "messages": messages,
        }
        
        response = requests.post(
            f"{base_url}/chat/completions",
            headers=headers,
            json=payload,
            timeout=60
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
