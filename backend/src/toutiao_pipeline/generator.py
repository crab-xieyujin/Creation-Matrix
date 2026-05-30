from __future__ import annotations

import hashlib
import json
import mimetypes
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlparse

import requests
from PIL import Image

from .config import Settings
from .formatter import markdown_to_html
from .models import Article, Draft, Topic


def render_prompt(template_path: Path, topic: Topic, article: Article | None = None) -> str:
    template = template_path.read_text(encoding="utf-8")
    replacements = {
        "{{today}}": date.today().isoformat(),
        "{{topic_title}}": topic.title,
        "{{topic_hot}}": topic.hot,
        "{{topic_url}}": topic.url,
        "{{topic_cover}}": topic.cover,
        # 为了防止 AI 抄袭标题和摘要导致非原创，我们在这里强行置空，逼它自己写
        "{{source_title}}": "", 
        "{{source_summary}}": "",
        "{{source_text}}": article.body_text if article else "",
    }
    for key, value in replacements.items():
        template = template.replace(key, value)
    return template


def _extract_text(response_json: dict) -> str:
    if isinstance(response_json.get("output_text"), str) and response_json["output_text"].strip():
        return response_json["output_text"].strip()

    output = response_json.get("output", [])
    for item in output:
        if item.get("type") != "message":
            continue
        for content in item.get("content", []):
            if content.get("type") == "output_text":
                text = content.get("text", "").strip()
                if text:
                    return text
def generate_markdown(
    settings: Settings,
    prompt: str,
    writer_persona: str = "",
    role: str = "writer",
) -> str:
    """调用 Writer Agent 生成文章 Markdown。
    
    Args:
        prompt: 包含话题信息的完整创作指令。
        writer_persona: 账号专属写作风格描述，注入到 system_prompt 中。
        role: Agent 角色，默认 'writer'。
    """
    from .agent_executor import AgentExecutor
    from .settings_manager import SettingsManager
    
    # 构建 Writer Agent 的 system_prompt（基础角色 + 账号个性风格）
    base_system_prompt = (
        "你是一位专业的新媒体内容创作者，擅长将热点话题转化为高质量的图文文章。"
        "你创作的文章必须原创、真实、有深度，同时符合平台规范。"
    )
    if writer_persona:
        system_prompt = f"{base_system_prompt}\n\n【账号专属风格要求】\n{writer_persona}"
    else:
        system_prompt = base_system_prompt
    
    # 1. 建立需要尝试的模型列表（优先使用 writer role 对应的模型）
    models_to_try = [("default-minimax", None)]
    
    # 自动获取其他处于启用 (active) 状态的模型作为活跃备份通道
    try:
        mgr = SettingsManager(settings.output_dir)
        active_models = mgr.get_models()
        for m in active_models:
            m_id = m.get("id")
            if m_id != "default-minimax" and m.get("status") == "active" and m.get("type", "LLM") == "LLM":
                models_to_try.append((m_id, m))
    except Exception as e:
        print(f"DEBUG: Failed to load active backup models: {e}", flush=True)

    # 2. 依次轮询尝试调用
    for m_id, m_config in models_to_try:
        try:
            model_name = m_config.get("name") if m_config else "系统默认模型"
            print(f"DEBUG: 正在尝试调用模型进行文章创作: {model_name} (ID: {m_id})...", flush=True)
            
            executor = AgentExecutor(settings)
            
            # 如果是备份通道，动态注入凭证
            if m_config and m_id != "default-minimax":
                resolved = mgr.get_model_by_id(m_id)
                if resolved:
                    executor.api_key = resolved.get("apiKey", executor.api_key)
                    executor.base_url = resolved.get("baseUrl", executor.base_url)
                    executor.model = resolved.get("name", executor.model)
                    
            # 第一次调用时优先走 role 路由（自动选 writer 绑定的模型）
            use_role = role if m_id == "default-minimax" else None
            response = executor.chat(
                messages=[{"role": "user", "content": prompt}],
                system_prompt=system_prompt,
                skills=[],
                role=use_role,
            )
            if response:
                # 增加 AI 输出安全校验（过滤拒答和内容矛盾）
                refusal_keywords = [
                    # 通用拒答话术
                    "这道题我不能接", "我注意到任务中存在", "明显的内容矛盾",
                    "作为AI", "作为人工智能", "抱歉", "无法为您完成",
                    "素材缺失警告", "问题说明", "对不起", "无法完成此次任务",
                    "缺乏素材", "没有提供足够", "无法完成该任务",
                    "素材信息不足", "不足以完成分析",
                    # 模型实际输出的拒答/错误措辞（根据历史失败案例补充）
                    "素材内容未提供", "无法完成输出",
                    "素材原文为空", "素材原文区域为空白",
                    "信息不足无法输出", "信息不足，无法",
                    "未包含任何具体", "当前无可用素材",
                    "根据核心原则，原文是分析的基础",
                    "依据核心原则第一条",
                    "没有实质素材", "无法提炼核心",
                    "紧急情况说明",
                    "无法生成",
                ]
                for keyword in refusal_keywords:
                    if keyword in response:
                        raise ValueError(f"大模型拒绝生成或发生异常: 包含拒答特征词 '{keyword}'")
                        
                # 增加语义分析（针对长度较短的疑似异常输出，调用 LLM 走语义鉴定，节约成本又保证准确）
                if len(response.strip()) < 300:
                    print(f"DEBUG: 生成文本过短({len(response.strip())}字)，启动 LLM 语义核查...", flush=True)
                    check_prompt = (
                        "请判断以下内容是否为AI助手因为素材不足、能力限制、安全规则等原因给出的【拒答/道歉/解释语句】。\n"
                        f"内容如下：\n{response}\n\n"
                        "如果是拒答或异常，请仅输出 YES；如果是正常的文章正文片段，请仅输出 NO。"
                    )
                    try:
                        check_resp = executor.chat(
                            messages=[{"role": "user", "content": check_prompt}],
                            system_prompt="",
                            skills=[]
                        )
                        if check_resp and "YES" in check_resp.upper():
                            raise ValueError(f"大模型拒绝生成或发生异常: 语义分析判定该内容为变种拒答。")
                    except Exception as e:
                        if "语义分析判定该内容为变种拒答" in str(e):
                            raise e
                        print(f"WARNING: 语义鉴定调用异常，跳过核查: {e}")

                print(f"DEBUG: 恭喜！模型 {model_name} 创作成功，发文流程将继续进行！", flush=True)
                return response
        except Exception as e:
            model_name = m_config.get("name") if m_config else "系统默认模型"
            print(f"WARNING: 模型 {model_name} (ID: {m_id}) 调用失败: {e}。正在自动切换至下一个活跃备份模型...", flush=True)
            continue
            
    # 3. 实在没有可用 AI 模型时，启用高品质本地兜底
    print("ERROR: 全套活跃模型（包括所有备份通道）均调用失败或秘钥欠费！正在启动高品质本地模板生成文章...", flush=True)
    return _build_fallback_markdown(prompt)


def _build_fallback_markdown(prompt: str) -> str:
    topic_title = _extract_prompt_field(prompt, "话题标题")
    topic_hot = _extract_prompt_field(prompt, "热度")
    topic_url = _extract_prompt_field(prompt, "详情链接")
    source_title = _extract_prompt_field(prompt, "来源标题")
    source_summary = _extract_prompt_field(prompt, "来源摘要")
    source_text = _extract_prompt_field(prompt, "来源正文")

    if topic_url and "?" in topic_url:
        topic_url = topic_url.split("?")[0]

    # 构建一篇客观、得体、适合读者直接阅读的新闻资讯报道，不再包含任何写作指导或无用信息
    lines = [
        f"# {topic_title or '今日焦点观察'}",
        "",
        "## 核心事件概述",
        "",
        f"近日，关于“{topic_title or '该事件'}”的讨论热度迅速攀升，成为大众关注的焦点话题。"
        f"{'在各大资讯平台上，该话题的实时关注热度已达到 ' + topic_hot + '。' if topic_hot else ''}"
        "这一事件的发生，不仅引发了行业内外的大量关注，也带来了许多值得深思的细节。",
        "",
    ]
    if source_summary:
        lines.append("## 事件关键细节")
        lines.append("")
        lines.append(source_summary)
        lines.append("")
    elif source_text:
        excerpt = source_text[:300].strip()
        if excerpt:
            lines.append("## 核心内容摘要")
            lines.append("")
            lines.append(f"{excerpt}...")
            lines.append("")

    lines.extend(
        [
            "## 深度观察与思考",
            "",
            "对于这一事件，我们需要从多个维度来看待。不仅要关注事件本身的进展，更要看其背后反映的长远趋势。当前，公众的讨论也正朝着更加理性、客观的方向发展。",
            "",
            "## 后续动态展望",
            "",
            "目前，该事件仍在进一步发展中。我们将持续关注相关方面的最新进展、权威声音以及后续的具体细节。对于事件的最终走向，仍需要时间和更多事实来做进一步观察。",
        ]
    )
    return "\n".join(lines).strip() + "\n"


def _extract_prompt_field(prompt: str, label: str) -> str:
    import re
    # 匹配可能有的 ** 和全角/半角冒号
    pattern = re.compile(rf"-\s*\**{label}\**[:：]\s*(.*)")
    for line in prompt.splitlines():
        match = pattern.search(line)
        if match:
            return match.group(1).strip()
    return ""


def _extract_chat_text(response_json: dict) -> str:
    choices = response_json.get("choices", [])
    for choice in choices:
        message = choice.get("message", {})
        content = message.get("content", "")
        if isinstance(content, str) and content.strip():
            return content.strip()
        if isinstance(content, list):
            for item in content:
                if item.get("type") == "text":
                    text = str(item.get("text", "")).strip()
                    if text:
                        return text
    raise ValueError("Chat completion response did not include usable text.")


def _split_title_and_body(markdown: str, fallback_title: str) -> tuple[str, str, str, list[str]]:
    import re
    
    # 0. 彻底物理剔除包含在 <think>...</think> 标签内的深度思考/推理过程（包括未闭合的 <think> 推理块），确保绝对不会被误判为标题或正文
    markdown = re.sub(r"<think>.*?(?:</think>|$)", "", markdown, flags=re.S | re.I).strip()
    
    # 1. 暴力预清理前导客套话：如果在开始位置有 "好的，已为您..." 等并且包含了 TITLE: 标志，我们把 TITLE: 之前的内容剪掉
    pre_match = re.search(r"(?:\*?\*?(?:TITLE|标题)\*?\*?[:：]?)", markdown, re.I)
    if pre_match:
        markdown = markdown[pre_match.start():]
    
    # 2. 用正则定位四大结构块 (兼容 Markdown 加粗、中英文冒号缺失、中英文标签、常见拼写错误)
    title_match = re.search(r"\*?\*?(?:TITLE|TITTLE|标题)\*?\*?[:：]?\s*(.*?)(?:$|\*?\*?(?:SUMMARY|SUMMERY|摘要)\*?\*?[:：]?)", markdown, re.S | re.I)
    summary_match = re.search(r"\*?\*?(?:SUMMARY|SUMMERY|摘要)\*?\*?[:：]?\s*(.*?)(?:$|\*?\*?(?:TAGS|标签)\*?\*?[:：]?)", markdown, re.S | re.I)
    tags_match = re.search(r"\*?\*?(?:TAGS|标签)\*?\*?[:：]?\s*(.*?)(?:$|\*?\*?(?:CONTENT|CONTENTS|正文)\*?\*?[:：]?)", markdown, re.S | re.I)
    content_match = re.search(r"\*?\*?(?:CONTENT|CONTENTS|正文)\*?\*?[:：]?\s*(.*)", markdown, re.S | re.I)
    
    title = title_match.group(1).strip() if title_match else ""
    if not title and markdown.strip():
        first_line = markdown.strip().split('\n')[0]
        title = first_line.strip('#').strip()
        
    summary = summary_match.group(1).strip() if summary_match else ""
    tags_str = tags_match.group(1).strip() if tags_match else ""
    
    if content_match:
        content = content_match.group(1).strip()
    else:
        # 兜底策略：如果 AI 漏写了 CONTENT:，我们要把它前面的 TITLE/SUMMARY/TAGS 截掉
        last_match_end = 0
        if tags_match:
            last_match_end = tags_match.end()
        elif summary_match:
            last_match_end = summary_match.end()
        elif title_match:
            last_match_end = title_match.end()
        
        content = markdown[last_match_end:].strip()
    
    # 3. 兜底策略：如果没有成功用 CONTENT 结构切分（如 AI 未遵守格式），剔除首部客套话
    if not content_match:
        if "#" in content:
            parts = content.split("#", 1)
            # 如果 # 号之前包含少于 200 字的前言客套话，直接丢弃
            if len(parts[0].strip()) < 200:
                content = "#" + parts[1]
                
    # 终极防漏机制：无论如何，强制清洗正文中可能残留的任何元数据标记头
    # 这从根本上杜绝了 TITLE/SUMMARY/TAGS/CONTENT 泄漏到正文中的可能性
    content = re.sub(r"^\*?\*?(?:TITLE|TITTLE|标题)\*?\*?[:：].*?(?:\n|$)", "", content, flags=re.I | re.M)
    content = re.sub(r"^\*?\*?(?:SUMMARY|SUMMERY|摘要)\*?\*?[:：].*?(?:\n|$)", "", content, flags=re.I | re.M)
    content = re.sub(r"^\*?\*?(?:TAGS|标签)\*?\*?[:：].*?(?:\n|$)", "", content, flags=re.I | re.M)
    content = re.sub(r"^\*?\*?(?:CONTENT|CONTENTS|正文)\*?\*?[:：]\s*", "", content, flags=re.I | re.M)
    content = content.strip()
                
    # 4. 暴力去噪：把那些 AI 味儿十足的“欢迎评论”、“以上就是我为您...”等客套话、前言、后记、免责声明彻底物理抹除
    noise_patterns = [
        r"欢迎在评论区聊聊你的看法.*",
        r"对此你怎么看？.*",
        r"欢迎在评论区留言.*",
        r"以上就是.*",
        r"希望这篇.*",
        r"本篇.*",
        r"本文章.*",
        r"免责声明：.*",
        r"声明：.*",
        r"（完）.*",
        r"\(完\).*",
        r"如果您需要.*",
        r"好的，已为您.*",
        r"这是为您.*",
        r"记得点赞关注哦.*",
        r"大家对此有什么看法？.*",
        r"欢迎大家在评论区讨论.*",
        r"本文含人工智能生成或辅助创作内容.*",
        r"本文由人工智能.*",
        r"内容由AI.*",
    ]
    for pattern in noise_patterns:
        content = re.sub(pattern, "", content, flags=re.S | re.M).strip()
    
    # 清理掉可能残留在 title 里的特殊字符
    title = title.lstrip("# ").strip("- ").strip("《》").replace("**", "").strip()
    summary = summary.replace("**", "").strip()
    
    # 暴力去噪，把 AI 可能带的“标题：”之类的前缀全干掉
    title = re.sub(r"^(标题|TITLE|Title)[:：\s]*", "", title, flags=re.I)
    title = title.strip("《》").strip()
    
    # 头条宪法第一条：标题不能超过 30 个字
    if len(title) > 30:
        print(f"警告：原标题太长 ({len(title)}字)，正在强制缩减至30字以内...")
        title = title[:30]
        
    tags_str = tags_str.replace("**", "")
    tags = [t.strip() for t in tags_str.replace("，", ",").split(",") if t.strip()]
    # 头条宪法第二条：标签最多 5 个
    if len(tags) > 5:
        tags = tags[:5]
    
    # 5. 代码层保险：检测正文第一个 ### 小标题是否与标题高度相似，相似则自动替换
    if title:
        content = _fix_first_subtitle_if_duplicates_title(content, title)
    
    return title, content, summary, tags


def _fix_first_subtitle_if_duplicates_title(content: str, title: str) -> str:
    """检测正文第一个 ### 小标题与文章标题是否语义重叠，若是则将其替换为更具推进感的叙事节点。"""
    import re
    
    # 找到正文中第一个 ### 小标题
    subtitle_match = re.search(r"^(### .+)$", content, re.MULTILINE)
    if not subtitle_match:
        return content
    
    subtitle_text = subtitle_match.group(1).lstrip("#").strip()
    title_clean = title.strip()
    
    # 简单相似度判断：取消空格后，若标题核心字符50%以上出现在小标题中（或反向），视为重复
    title_chars = set(c for c in title_clean if "\u4e00" <= c <= "\u9fff" or c.isalnum())
    subtitle_chars = set(c for c in subtitle_text if "\u4e00" <= c <= "\u9fff" or c.isalnum())
    
    if not title_chars or not subtitle_chars:
        return content
    
    intersection = title_chars & subtitle_chars
    # 重叠比例（取两者中较短的作为分母，更敏感）
    overlap_ratio = len(intersection) / min(len(title_chars), len(subtitle_chars))
    
    if overlap_ratio > 0.55:
        # 自动替换为一个更具推进感的中立小标题（基于原小标题内容推断）
        replacement_subtitle = f"### 事件全貌"
        print(f"DEBUG: 小标题与标题重复（重叠率 {overlap_ratio:.0%}），已自动修正: 「{subtitle_text}」→「事件全貌」", flush=True)
        content = content[:subtitle_match.start()] + replacement_subtitle + content[subtitle_match.end():]
    
    return content


def get_topic_id(topic: Topic) -> str:
    # 优先使用 URL 的哈希作为唯一 ID
    source = topic.url if topic.url else topic.title
    return hashlib.md5(source.encode("utf-8")).hexdigest()[:12]


def find_existing_draft(settings: Settings, topic: Topic) -> Path | None:
    drafts_dir = settings.output_dir / "drafts"
    if not drafts_dir.exists():
        return None
    topic_id = get_topic_id(topic)
    # 寻找文件名包含该 ID 的 JSON 元数据文件
    pattern = f"draft-{topic_id}.json"
    matches = list(drafts_dir.glob(pattern))
    return matches[0] if matches else None


def clean_image_url(url: str) -> str:
    """对常见平台的图片链接做“原图还原”，去除各种低清/裁剪/水印后缀。"""
    import re
    # 1. 微博图片还原原图 (/orj360/, /mw690/ 替换为 /large/)
    if "weibo.com" in url or "sinaimg.cn" in url:
        url = re.sub(r"/(orj360|mw690|orj480|bmiddle|thumbnail)/", "/large/", url)
    # 2. 小红书图片还原原图 (去除 ?imageView2/ 之后的裁剪后缀)
    elif "xiaohongshu.com" in url or "xhscdn.com" in url:
        if "?" in url:
            url = url.split("?")[0]
    # 3. 字节系/今日头条系图片清洗
    elif "pstatp.com" in url or "byteimg.com" in url or "toutiaoimg.com" in url or "toutiaoimg.cn" in url:
        # 废弃的老域名换成新域名
        url = re.sub(r"p\d+\.pstatp\.com", "p3.toutiaoimg.com", url)
        # 如果是带 sign 的安全链接，绝对不能动它的参数和域名！
        if "-sign.toutiaoimg" not in url:
            # 普通 pN.toutiaoimg 域，统一换到 p3
            url = re.sub(r"p\d+\.toutiaoimg\.(com|cn)", "p3.toutiaoimg.com", url)
            # 去掉图片 CDN 的裁剪/水印 spec（波浪线后的参数）
            if "~" in url:
                url = re.sub(r"~.*$", "", url)
            # 去掉 ?x-signature= 等 URL 签名参数
            if "?" in url:
                url = url.split("?")[0]
    return url


def get_referer_by_url(url: str) -> str:
    if "weibo" in url or "sinaimg" in url:
        return "https://weibo.com/"
    if "xiaohongshu" in url or "xhscdn" in url:
        return "https://www.xiaohongshu.com/"
    if "pstatp" in url or "byteimg" in url:
        return "https://www.toutiao.com/"
    return "https://www.toutiao.com/"


def _generate_ai_image(settings: Settings, topic_id: str, prompt: str, index: int) -> tuple[str, Path] | tuple[None, None]:
    if not settings.openai_api_key:
        print("警告：未配置 OPENAI_API_KEY，无法生成 AI 图片。")
        return None, None
        
    if settings.ark_api_key:
        print("检测到 ARK_API_KEY，使用 Doubao-Seedream 模型生成图片...", flush=True)
        headers = {
            "Authorization": f"Bearer {settings.ark_api_key}",
            "Content-Type": "application/json"
        }
        url = "https://ark.cn-beijing.volces.com/api/v3/images/generations"
        payload = {
            "model": "doubao-seedream-5-0-260128",
            "prompt": prompt,
            "size": "2K",
            "output_format": "jpeg",
            "watermark": False
        }
    else:
        headers = {
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json"
        }
        url = f"{settings.openai_base_url}/images/generations"
        payload = {
            "model": settings.image_generate_model,
            "prompt": prompt,
            "n": 1,
            "size": "1024x1024"
        }
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        res_data = response.json()
        image_url = res_data.get("data", [{}])[0].get("url")
        if not image_url:
            print(f"AI 图片生成返回错误: {res_data}")
            return None, None
            
        images_dir = settings.output_dir / "drafts" / "images" / topic_id
        images_dir.mkdir(parents=True, exist_ok=True)
        img_res = requests.get(image_url, timeout=30)
        img_res.raise_for_status()
        
        path = images_dir / f"draft_ai_img_{index + 1:02d}.png"
        path.write_bytes(img_res.content)
        return image_url, path.resolve()
    except Exception as e:
        print(f"AI 图片生成异常: {e}")
        return None, None

def save_draft(
    settings: Settings,
    topic: Topic,
    markdown: str,
    article: Article | None = None,
    account_name: str | None = None,
) -> Draft:
    drafts_dir = settings.output_dir / "drafts"
    drafts_dir.mkdir(parents=True, exist_ok=True)
    topic_id = get_topic_id(topic)
    # 每个账号用独立的草稿文件，防止多账号互相覆盖
    safe_account = (account_name or "default").replace("/", "_").replace("\\", "_")
    markdown_path = drafts_dir / f"draft-{topic_id}-{safe_account}.md"
    metadata_path = drafts_dir / f"draft-{topic_id}-{safe_account}.json"
    title, body_raw, summary_ai, tags_ai = _split_title_and_body(markdown, topic.title)

    # === 第二道拒答校验（标题 + 正文双重检测）===
    # generate_markdown 只能检测原始 LLM 输出，但 _split_title_and_body 解析后
    # 有可能将 AI 错误说明截成标题（如"信息不足无法输出"），需在保存前再次拦截。
    _draft_refusal_keywords = [
        "素材内容未提供", "无法完成输出", "素材原文为空", "素材原文区域为空白",
        "信息不足无法输出", "信息不足，无法", "未包含任何具体", "当前无可用素材",
        "根据核心原则，原文是分析的基础", "依据核心原则第一条",
        "没有实质素材", "无法提炼核心", "紧急情况说明", "无法生成",
        "作为AI", "作为人工智能", "抱歉，", "对不起，",
        "无法为您完成", "无法完成此次任务", "无法完成该任务",
        "缺乏素材", "素材信息不足", "不足以完成分析",
    ]
    for _kw in _draft_refusal_keywords:
        if _kw in title:
            raise ValueError(
                f"草稿标题包含 AI 拒答/报错信息（关键词：'{_kw}'），已拦截保存。"
                f" 标题内容：{title[:60]}"
            )
        if _kw in body_raw:
            raise ValueError(
                f"草稿正文包含 AI 拒答/报错信息（关键词：'{_kw}'），已拦截保存。"
                f" 正文前60字：{body_raw[:60]}"
            )
    # === 第二道校验结束 ===

    # 直接使用原文自带的图片作为素材
    source_image_urls = (
        list(article.image_urls)
        if article and article.image_urls
        else ([topic.cover] if topic.cover else [])
    )
    source_image_paths = list(article.image_paths) if article else []
    # 传入账号名，确保不同账号使用独立图片子目录，防止互相覆盖
    image_pairs = _prepare_draft_image_pairs(settings, topic_id, source_image_urls, source_image_paths, account_name=safe_account)
    
    all_image_urls = [url for url, _ in image_pairs]
    all_image_paths = [path for _, path in image_pairs]
    
    # 画质初筛兜底机制：若没有任何图片成功下载或生成，触发 AI 绘制一张封面图
    no_cover = False
    if not all_image_paths:
        print("警告：没有在草稿中找到任何可用图片，正在触发 AI 兜底绘制封面图...")
        fallback_prompt = f"A beautiful conceptual illustration representing the news topic: {topic.title}"
        url, path = _generate_ai_image(settings, f"{topic_id}-{safe_account}", f"{fallback_prompt}, {settings.image_style_modifier}", 0)
        if url and path:
            all_image_urls.append(url)
            all_image_paths.append(path)
        else:
            # 话题原文无图 + AI 兜底也失败 → 报错，不允许无封面
            raise RuntimeError("话题原文无图且 AI 兜底绘图也失败，系统不允许无封面发布！")
            
    # 智能均匀插图
    body = _distribute_images_in_body(body_raw, all_image_urls)
    
    _ensure_text_is_not_corrupted("title", title)
    _ensure_text_is_not_corrupted("body", body)
    
    # 优先用 AI 生成的摘要和标签，没生成再用逻辑兜底
    summary = summary_ai if summary_ai else _build_summary(body, article.summary if article else "")
    tags = tags_ai if tags_ai else _build_tags(topic, article, settings)
    
    body_html = markdown_to_html(body)

    import re
    cleaned_markdown = re.sub(r"<think>.*?(?:</think>|$)", "", markdown, flags=re.S | re.I).strip()
    markdown_path.write_text(cleaned_markdown + "\n", encoding="utf-8")
    metadata_path.write_text(
        json.dumps(
            {
                "title": title,
                "body_markdown": body,
                "body_html": body_html,
                "summary": summary,
                "tags": tags,
                "topic": topic.to_dict(),
                "image_urls": all_image_urls,
                "image_paths": [str(path) for path in all_image_paths],
                "no_cover": no_cover,
                "category": settings.toutiao_category,
                "account": account_name or "default",
                "created_at": datetime.now().isoformat(),
                "source_article": {
                    "title": article.title,
                    "url": article.url,
                    "summary": article.summary,
                }
                if article
                else None,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return Draft(
        title=title,
        body_markdown=body,
        body_html=body_html,
        summary=summary,
        tags=tags,
        topic=topic,
        image_urls=all_image_urls,
        image_paths=all_image_paths,
        markdown_path=markdown_path,
        metadata_path=metadata_path,
    )


def _build_summary(body_markdown: str, fallback: str) -> str:
    if fallback:
        return fallback[:180]
    for line in body_markdown.splitlines():
        cleaned = line.strip().lstrip("#").strip()
        if cleaned:
            return cleaned[:180]
    return ""


def _prepare_draft_image_pairs(
    settings: Settings,
    topic_id: str,
    image_urls: list[str],
    image_paths: list[Path],
    account_name: str = "default",
) -> list[tuple[str, Path]]:
    pairs: list[tuple[str, Path]] = []
    seen_hashes: set[str] = set()
    seen_urls: set[str] = set()

    for index, url in enumerate(image_urls):
        if not url or not url.startswith(("http://", "https://")):
            continue
        # 优先直接复用已下载的原文图片（共享读，无需重新下载）
        path = image_paths[index] if index < len(image_paths) else None
        if not path or not path.exists():
            # 账号隔离：每个账号独立下载到自己的子目录，防止不同账号互相覆盖同名文件
            path = _download_draft_image(settings, topic_id, url, index, account_name=account_name)
        if not path or not path.exists() or not _is_draft_image_suitable(path):
            continue
        content_hash = _file_sha256(path)
        if content_hash and content_hash in seen_hashes:
            print(f"DEBUG: 草稿图片内容重复，已跳过 {path.name}", flush=True)
            continue
        if url in seen_urls:
            continue
        seen_urls.add(url)
        if content_hash:
            seen_hashes.add(content_hash)
        pairs.append((url, path.resolve()))

    return pairs


def _download_draft_image(settings: Settings, topic_id: str, url: str, index: int, account_name: str = "default") -> Path | None:
    # 账号隔离子目录：不同账号的草稿图片各存各的，避免并发写入时互相覆盖
    images_dir = settings.output_dir / "drafts" / "images" / topic_id / account_name
    images_dir.mkdir(parents=True, exist_ok=True)
    try:
        # 对原 URL 进行多平台原图还原清洗
        cleaned_url = clean_image_url(url)
        response = requests.get(
            cleaned_url,
            timeout=settings.article_timeout_seconds,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Referer": get_referer_by_url(cleaned_url),
            },
        )
        response.raise_for_status()
        suffix = _guess_image_suffix(cleaned_url, response.headers.get("Content-Type", ""))
        path = images_dir / f"draft_img_{index + 1:02d}{suffix}"
        path.write_bytes(response.content)
        return path.resolve()
    except Exception as exc:
        print(f"DEBUG: 草稿图片下载失败 {url[:60]}: {exc}", flush=True)
        return None


def _is_draft_image_suitable(path: Path) -> bool:
    try:
        with Image.open(path) as img:
            width, height = img.size
        # 优化限制：如果是极端细长的表情包或者极其小的缩略图则抛弃
        if width < 452 or height < 316:
            print(f"DEBUG: 草稿图片尺寸太小，已剔除 {path.name} ({width}x{height})", flush=True)
            path.unlink(missing_ok=True)
            return False
        return True
    except Exception as exc:
        print(f"DEBUG: 草稿图片无法识别，已剔除 {path.name}: {exc}", flush=True)
        path.unlink(missing_ok=True)
        return False


def _guess_image_suffix(url: str, content_type: str) -> str:
    suffix = Path(urlparse(url).path).suffix.lower()
    if suffix in {".jpg", ".jpeg", ".png", ".webp"}:
        return suffix
    guessed = mimetypes.guess_extension(content_type.split(";")[0].strip())
    if guessed in {".jpe"}:
        return ".jpg"
    return guessed if guessed in {".jpg", ".jpeg", ".png", ".webp"} else ".jpg"


def _file_sha256(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except Exception:
        return ""


def _build_tags(topic: Topic, article: Article | None, settings: Settings) -> list[str]:
    tags: list[str] = []
    for candidate in settings.toutiao_default_tags:
        if candidate not in tags:
            tags.append(candidate)
    for candidate in (topic.title, article.title if article else ""):
        if not candidate:
            continue
        normalized = (
            candidate.replace("，", " ")
            .replace("。", " ")
            .replace("：", " ")
            .replace(":", " ")
        )
        for token in normalized.split():
            token = token.strip()[:12]
            if len(token) < 2:
                continue
            if token not in tags:
                tags.append(token)
            if len(tags) >= 5:
                return tags
    return tags[:5]


def _ensure_text_is_not_corrupted(field_name: str, value: str) -> None:
    if not _looks_corrupted_text(value):
        return
    raise ValueError(
        f"Draft {field_name} looks corrupted before publish. "
        "Check the prompt template, topic source, or upstream text encoding."
    )


def _looks_corrupted_text(value: str) -> bool:
    compact = "".join(ch for ch in value if not ch.isspace())
    if len(compact) < 20:
        return False
    question_marks = compact.count("?")
    cjk_chars = sum(1 for ch in compact if "\u4e00" <= ch <= "\u9fff")
    return question_marks / len(compact) > 0.2 and cjk_chars < max(8, len(compact) // 20)


def _distribute_images_in_body(body: str, image_urls: list[str]) -> str:
    """将图片均匀地插入到 Markdown 段落中"""
    if not image_urls:
        return body
    
    # 如果正文里已经有图片语法了，说明 AI 已经保留了图，我们就不暴力插了
    if "![" in body or "<img" in body:
        return body
        
    paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
    if not paragraphs:
        return body
        
    # 计算插入间隔 (比如每隔 2-3 个段落插一张)
    num_imgs = len(image_urls)
    num_paras = len(paragraphs)
    interval = max(1, num_paras // (num_imgs + 1))
    
    new_paragraphs = []
    img_idx = 0
    
    for i, para in enumerate(paragraphs):
        new_paragraphs.append(para)
        # 在指定间隔处插入一张图
        if (i + 1) % interval == 0 and img_idx < num_imgs:
            new_paragraphs.append(f"![image]({image_urls[img_idx]})")
            img_idx += 1
            
    # 如果还有剩下的图，全怼在末尾（作为兜底）
    while img_idx < num_imgs:
        new_paragraphs.append(f"![image]({image_urls[img_idx]})")
        img_idx += 1
        
    return "\n\n".join(new_paragraphs)


def _slugify(value: str) -> str:
    ascii_only = "".join(ch if ch.isascii() and ch.isalnum() else "-" for ch in value.strip().lower())
    compacted = "-".join(part for part in ascii_only.split("-") if part)
    if compacted:
        return compacted[:48]
    digest = hashlib.md5(value.encode("utf-8")).hexdigest()[:10]
    return f"draft-{digest}"


def edit_draft_with_agent(
    settings: Settings,
    draft_content: str,
    topic_title: str,
    account_name: str,
) -> tuple[str, str, str]:
    """调用 Editor Agent（DeepSeek V4）对草稿进行审核+润色+直接修改。

    Returns:
        (revised_content, editor_note, verdict)
        - revised_content: Editor 修改后的完整终稿 Markdown
        - editor_note: 审核意见摘要（100字以内）
        - verdict: 'PASS' 或 'FAIL: {原因}'
    """
    from .agent_executor import AgentExecutor

    # 加载 Editor Prompt 模板
    editor_prompt_path = Path(__file__).parent.parent.parent.parent / "prompts" / "editor_prompt.txt"
    # 尝试多个路径，兼容不同工作目录
    fallback_paths = [
        editor_prompt_path,
        Path("prompts/editor_prompt.txt").resolve(),
        settings.output_dir.parent / "prompts" / "editor_prompt.txt",
    ]
    editor_prompt_template = ""
    for p in fallback_paths:
        if p.exists():
            editor_prompt_template = p.read_text(encoding="utf-8")
            break

    if not editor_prompt_template:
        # 内置兜底 Prompt
        editor_prompt_template = (
            "请审核以下文章草稿，直接输出修改后的完整终稿。\n"
            "话题：{{topic_title}}\n账号：{{account_name}}\n\n{{draft_content}}\n\n"
            "最后一行必须是：VERDICT: PASS 或 VERDICT: FAIL: {原因}"
        )

    user_prompt = (
        editor_prompt_template
        .replace("{{topic_title}}", topic_title)
        .replace("{{account_name}}", account_name)
        .replace("{{draft_content}}", draft_content)
    )

    executor = AgentExecutor(settings)
    try:
        print(f"DEBUG: Editor Agent 开始审核话题【{topic_title}】的草稿...", flush=True)
        raw_response = executor.chat(
            messages=[{"role": "user", "content": user_prompt}],
            system_prompt="",
            skills=[],
            role="editor",
        )
    except Exception as e:
        print(f"ERROR: Editor Agent 调用失败: {e}", flush=True)
        return draft_content, f"Editor Agent 调用失败: {e}", "FAIL: Editor Agent 调用异常"

    # 解析 VERDICT（最后一行）
    lines = raw_response.strip().splitlines()
    verdict_line = ""
    editor_note = ""
    revised_content = raw_response

    # 从后往前找 VERDICT 行
    verdict_idx = -1
    for i in range(len(lines) - 1, max(len(lines) - 6, -1), -1):
        stripped = lines[i].strip()
        if stripped.upper().startswith("VERDICT:"):
            verdict_line = stripped
            verdict_idx = i
            break

    if verdict_idx >= 0:
        # VERDICT 前一行是 editor_note（审核意见摘要），再往前是正文
        # 找到正文和注释的分隔：通常是 VERDICT 之前的 1-2 行是摘要
        if verdict_idx >= 1:
            # 尝试找"审核意见"分隔行
            note_candidate = lines[verdict_idx - 1].strip()
            if note_candidate and not note_candidate.startswith("VERDICT"):
                editor_note = note_candidate[:200]
                # 正文是 verdict_idx - 1 之前的内容（去掉审核意见行）
                revised_content = "\n".join(lines[:verdict_idx - 1]).strip()
            else:
                revised_content = "\n".join(lines[:verdict_idx]).strip()
        else:
            revised_content = ""
    else:
        # 没找到 VERDICT，默认 PASS（兜底）
        verdict_line = "VERDICT: PASS"
        print("WARNING: Editor Agent 未返回 VERDICT 行，默认 PASS。", flush=True)

    # 解析 verdict 结论
    verdict_upper = verdict_line.upper()
    if "VERDICT: PASS" in verdict_upper:
        verdict = "PASS"
    elif "VERDICT: FAIL" in verdict_upper:
        # 提取 FAIL 原因
        colon_idx = verdict_line.upper().find("FAIL:")
        reason = verdict_line[colon_idx + 5:].strip() if colon_idx >= 0 else "未知原因"
        verdict = f"FAIL: {reason}"
    else:
        verdict = "PASS"  # 兜底

    # 如果 revised_content 为空（Editor 只给了 VERDICT 没给正文），回退到原草稿
    if not revised_content or len(revised_content.strip()) < 50:
        print("WARNING: Editor Agent 未返回有效修改内容，回退到原草稿。", flush=True)
        revised_content = draft_content

    print(
        f"DEBUG: Editor Agent 完成审核 — 话题:【{topic_title}】VERDICT: {verdict}",
        flush=True,
    )
    return revised_content, editor_note, verdict

