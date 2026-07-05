from __future__ import annotations

import logging
import time as _time

from .renderer import _get_config
from .tools import T2I_RENDER_SCHEMA, check_t2i_requirements, handle_t2i_render

logger = logging.getLogger(__name__)


def _on_transform_llm_output(response_text: str, **kw) -> str | None:
    cfg = _get_config()
    import re
    _media_pat = r"[`\"']?MEDIA:\s*(?:`[^`\n]+`|\"[^\"]+\"|'[^']+'|(?:~/|/|\w:[/\\])\S+)[`\"']?\s*"
    _media_tags = [t.strip() for t in re.findall(_media_pat, response_text, re.IGNORECASE)]
    text = re.sub(_media_pat, "", response_text, flags=re.IGNORECASE).strip()
    if len(text) < cfg["threshold"]:
        return None
    try:
        from .renderer import render_markdown
        t0 = _time.perf_counter()
        path = render_markdown(text)
        elapsed = _time.perf_counter() - t0
        logger.info("t2i: rendered %d chars to %s in %.2fs", len(text), path, elapsed)
        result = f"MEDIA:`{path}`"
        if _media_tags:
            result += "\n" + "\n".join(_media_tags)
        return result
    except Exception as exc:
        logger.warning("t2i: auto-render failed: %s", exc)
        return None


def register(ctx):
    ctx.register_tool(
        name="t2i_render",
        toolset="t2i",
        schema=T2I_RENDER_SCHEMA,
        handler=handle_t2i_render,
        check_fn=check_t2i_requirements,
        is_async=True,
        emoji="🖼️",
    )
    ctx.register_hook("transform_llm_output", _on_transform_llm_output)
