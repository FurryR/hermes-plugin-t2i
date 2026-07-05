from __future__ import annotations

import os
import threading

__all__ = ["render_markdown", "close_browser"]

config = {
    "width": int(os.getenv("T2I_WIDTH", "720")),
    "dpi": int(os.getenv("T2I_DPI", "2")),
    "theme": os.getenv("T2I_THEME", "light"),
    "threshold": int(os.getenv("T2I_THRESHOLD", "150")),
}

_CDN_LIGHT = "https://cdn.bootcdn.net/ajax/libs/github-markdown-css/5.8.1/github-markdown-light.min.css"
_CDN_DARK = "https://cdn.bootcdn.net/ajax/libs/github-markdown-css/5.8.1/github-markdown-dark.min.css"

_browser = None
_playwright = None
_loop = None
_ready = threading.Event()
_lock = threading.Lock()


def _get_config():
    return dict(config)


def _build_html(markdown: str, theme: str) -> str:
    css_url = _CDN_DARK if theme == "dark" else _CDN_LIGHT
    try:
        import markdown as _md
        body = _md.markdown(markdown, extensions=["extra", "codehilite"])
    except ImportError:
        import html as html_mod
        body = f"<pre>{html_mod.escape(markdown)}</pre>"
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="{css_url}">
<style>
.markdown-body{{box-sizing:border-box;min-width:200px;max-width:100%;margin:0 auto;padding:24px 32px}}
code{{white-space:pre-wrap;word-break:break-word}}
pre>code{{white-space:pre}}
</style>
</head><body>
<article class="markdown-body">{body}</article>
</body></html>"""


async def _ensure_browser():
    global _browser, _playwright
    if _browser is not None:
        return _browser
    from playwright.async_api import async_playwright
    _playwright = await async_playwright().start()
    _browser = await _playwright.chromium.launch()
    return _browser


def _start_loop():
    global _loop
    import asyncio
    _loop = asyncio.new_event_loop()
    asyncio.set_event_loop(_loop)
    _ready.set()
    _loop.run_forever()


_worker = threading.Thread(target=_start_loop, daemon=True, name="t2i-render")
_worker.start()
_ready.wait()


async def _render_task(markdown: str) -> str:
    cfg = _get_config()
    theme = cfg["theme"]
    html = _build_html(markdown, theme)
    browser = await _ensure_browser()
    page = await browser.new_page(
        viewport={"width": cfg["width"], "height": 1080},
        device_scale_factor=cfg["dpi"],
    )
    try:
        await page.set_content(html, wait_until="networkidle")
        box = await page.evaluate("""() => {
            const el = document.querySelector('.markdown-body');
            if (!el) return null;
            const rect = el.getBoundingClientRect();
            const pad = 16;
            return {
                x: Math.max(0, rect.x - pad),
                y: Math.max(0, rect.y - pad),
                width: Math.ceil(rect.width + pad * 2),
                height: Math.ceil(rect.height + pad * 2),
            };
        }""")
        if box:
            await page.set_viewport_size({
                "width": cfg["width"],
                "height": box["y"] + box["height"],
            })
        import tempfile
        out_path = tempfile.mktemp(suffix=".png", prefix="hermes_t2i_")
        await page.screenshot(path=out_path, clip=box, full_page=False)
    finally:
        await page.close()
    return out_path


def render_markdown(markdown: str) -> str:
    import asyncio
    future = asyncio.run_coroutine_threadsafe(_render_task(markdown), _loop)
    return future.result()


async def async_render_markdown(markdown: str) -> str:
    import asyncio
    future = asyncio.run_coroutine_threadsafe(_render_task(markdown), _loop)
    return await asyncio.wrap_future(future)


def close_browser():
    global _browser, _playwright, _loop
    with _lock:
        if _loop and not _loop.is_closed():
            async def _close():
                global _browser, _playwright
                if _browser:
                    await _browser.close()
                    _browser = None
                if _playwright:
                    await _playwright.stop()
                    _playwright = None
                _loop.stop()
            import asyncio
            asyncio.run_coroutine_threadsafe(_close(), _loop)
