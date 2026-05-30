from markdown import markdown

def markdown_to_html(markdown_text: str) -> str:
    # 换回标准库，加上 nl2br 确保换行不丢，加上 extra 确保标题和加粗稳如泰山
    extensions = ["extra", "nl2br", "sane_lists"]
    html = markdown(markdown_text, extensions=extensions)
    return html


def markdown_to_plain_text(markdown_text: str) -> str:
    import re
    # 彻底去除所有的 Markdown 图片标签
    markdown_text = re.sub(r'!\[.*?\]\(.*?\)', '', markdown_text)
    lines = markdown_text.splitlines()
    normalized = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#"):
            normalized.append(stripped.lstrip("# ").strip())
            continue
        if stripped.startswith(("- ", "* ")):
            normalized.append(f"- {stripped[2:].strip()}")
            continue
        normalized.append(line)
    return "\n".join(normalized).strip()
