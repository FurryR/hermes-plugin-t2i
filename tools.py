from __future__ import annotations

from tools.registry import tool_error, tool_result

T2I_RENDER_SCHEMA = {
    "name": "t2i_render",
    "description": "将 Markdown 文本渲染为 PNG 图片。适用于长文本、代码片段、表格等需要保持格式的内容。返回图片路径。",
    "parameters": {
        "type": "object",
        "properties": {
            "markdown": {
                "type": "string",
                "description": "要渲染的 Markdown 内容",
            },
            "theme": {
                "type": "string",
                "enum": ["light", "dark"],
                "description": "配色主题（默认从 T2I_THEME 读取）",
            },
        },
        "required": ["markdown"],
    },
}


def check_t2i_requirements() -> bool:
    try:
        import playwright  # noqa: F401
    except ImportError:
        return False
    return True


async def handle_t2i_render(args: dict, **kw) -> str:
    markdown = args.get("markdown", "")
    if not markdown:
        return tool_error("markdown is required")

    from .renderer import async_render_markdown

    try:
        path = await async_render_markdown(markdown)
        return tool_result({"image_path": path, "success": True})
    except Exception as exc:
        return tool_error(str(exc))
