# hermes-plugin-t2i

A [Hermes Agent](https://github.com/NousResearch/hermes-agent) plugin that renders Markdown text to PNG images via a persistent Playwright/Chromium instance. Designed for platforms with long-message risk controls (e.g. QQ) where image-based output avoids truncation or content filtering.

## Features

- Renders Markdown (including code blocks, tables, lists) to high-quality PNG
- Light and dark theme support
- Automatic inline rendering — when an LLM response exceeds a configurable character threshold, it's rendered as an image and injected via the `MEDIA:` token
- Manual render tool — use `t2i_render` to explicitly convert Markdown to an image
- Persistent browser instance — Chromium stays warm across renders for low latency
- CJK font support via `T2I_FONT_DIR`

## Installation

```bash
# Clone into the Hermes plugins directory
git clone https://github.com/<your-org>/hermes-plugin-t2i.git ~/.hermes/plugins/t2i

# Install dependencies
cd ~/.hermes/plugins/t2i
pip install -e ".[render]"
playwright install chromium
```

Or add to an existing Hermes project:

```bash
pip install "hermes-plugin-t2i[render] @ git+https://github.com/<your-org>/hermes-plugin-t2i.git"
```

## Configuration

Set these environment variables before starting Hermes:

| Variable | Default | Description |
|---|---|---|
| `T2I_WIDTH` | `720` | Viewport width (px). Affects line wrapping and layout. |
| `T2I_DPI` | `2` | Output resolution (device scale factor). 1, 2, or 3. |
| `T2I_THEME` | `light` | Color theme — `light` or `dark`. |
| `T2I_THRESHOLD` | `300` | Character threshold for auto-render. Messages shorter than this pass through as plain text. |
| `T2I_FONT_DIR` | — | Extra font directories (colon-separated). Use to load CJK fonts not detected by the system, e.g. `/usr/share/fonts/noto-cjk`. |

## Usage

### Manual tool

The plugin registers the `t2i_render` tool. Call it with:

```json
{
  "markdown": "# Hello\n\nThis is **Markdown** content to render.",
  "theme": "light"
}
```

Returns the path to the generated PNG image.

### Auto-render

When an LLM response exceeds `T2I_THRESHOLD` characters, the plugin automatically converts it to a PNG and replaces the text with a `MEDIA:` token pointing to the image. Media tags embedded in the response (e.g. `MEDIA:` tokens from other tools) are preserved and appended after the rendered image.

## How it works

1. A background thread runs an asyncio event loop
2. A persistent Playwright Chromium browser is launched on first render
3. Markdown is converted to HTML with GitHub-flavored Markdown CSS
4. Chromium renders the HTML in a headless page and takes a screenshot clipped to the content area
5. The PNG is saved to a temporary file and the path is returned

## Dependencies

- `markdown` — Markdown to HTML conversion (with `extra` and `codehilite` extensions)
- `playwright` — Headless Chromium automation
