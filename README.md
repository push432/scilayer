# scilayer

Canva-first, layered scientific illustration CLI pipeline with built-in Antigravity global instructions (`AGENTS.md`) and workflow skill (`.agents/skills/scilayer/SKILL.md`).

## Quick Start

```bash
# Create Python 3.12 environment and install core + dev deps
uv venv --python 3.12
uv pip install -e ".[dev,vector,plots]"

# Optional: lightweight background removal (CPU/ONNX, safe for 6 GB VRAM)
uv pip install -e ".[rembg]"

# Run tests
uv run pytest tests/ -v
```

## Core Commands

```bash
uv run scilayer init my_fig --prompt "Mitochondrial electron transport chain" --preset biorender_clean
uv run scilayer validate my_fig
uv run scilayer guide my_fig
uv run scilayer render-plot my_fig proton_plot
uv run scilayer render-svg my_fig membrane_svg
uv run scilayer clean-alpha my_fig mitochondrion --source /path/to/nano_banana.png --mode chroma
uv run scilayer qa my_fig
uv run scilayer export my_fig --targets pptx,bundle
```

## Outputs

- `exports/design.pptx` — **Primary Canva import** (native editable text boxes, native arrow connectors, aspect-preserved transparent RGBA PNGs, capped at ≤ 1,400 elements & ≤ 300 MB).
- `exports/canva_bundle/` — Ordered individual transparent PNGs + Canva-sanitized SVG 1.1 vectors (≤ 3 MB) + `README_CANVA.md`.
- `exports/design.psd` — Optional secondary export (requires Node.js 20+ and `npm install`).

## Optional Environment Variables

Copy `.env.example` to `.env`:
- `FAL_KEY` — Enables cloud `Qwen-Image-Layered` pixel-level image decomposition in `scilayer decompose` (no heavy local GPU model required). Without `FAL_KEY`, image input seamlessly uses the zero-key hybrid VLM breakdown + per-layer rebuild path.
