# Scientific Illustration Layered Workflow — Canva-First Plan (v2)

## Goal Description

Build a **Canva-first CLI pipeline** (`scilayer`) connected to an **Antigravity workflow with global instructions** (`AGENTS.md` + `.agents/skills/scilayer/SKILL.md`) that turns either a **text prompt** or an **uploaded image** into a **genuinely editable, multi-layer Canva design**.

### Locked-In Design Choices (From Your Feedback)

| Decision | Choice | Why |
| :--- | :--- | :--- |
| **Primary Editor** | **Canva** (no Adobe CC) | You already have a Canva subscription; leverage Canva's native AI/Magic tools, image generation, and live editor after import. |
| **Hardware Budget** | **6 GB VRAM GPU** | Too small for local `Qwen-Image-Layered` (~20B, ≥16 GB VRAM). Use **CPU/lightweight ONNX** (`rembg`, `vtracer`, Pillow, `cairosvg`) locally, and route heavy artwork/decomposition to Antigravity/Nano Banana or optional cloud APIs. |
| **Graphs & Data Plots** | **Code-generated** (`matplotlib` / `seaborn`) | Saved as crisp transparent 300-DPI PNG + SVG for exact scientific accuracy. |
| **Vectors & Flat Graphics** | **Antigravity SVG authoring** (+ `vtracer`) | Clean SVG 1.1 (Presentation Attributes, ≤ 3 MB) + transparent raster fallback for PPTX/PSD stacking. |
| **Complex Illustrations** | **Nano Banana** (`image-generator` subagent) | Handles shaded, organic, anatomical, cellular, and 3D-style focal art; isolated on clean solid background then alpha-decontaminated locally. |
| **Image Input Mode** | **Always break down into layers** | Supports **cloud `Qwen-Image-Layered` API** (optional `FAL_KEY`) **AND** a **zero-extra-API hybrid fallback** (VLM layer analysis → code/SVG + Nano Banana per-layer rebuild + optional `rembg` cutout). |
| **Interface** | **CLI pipeline + Global Instructions** | Reproducible job folders (`jobs/<id>/`) where `AGENTS.md` + `SKILL.md` orchestrate Antigravity, Nano Banana, local CLI tools, and Canva MCP handoff consistently. |

> [!IMPORTANT]
> **Why `.pptx` is our primary Canva compiler (with `.psd` as secondary):**
> Canva's Import API (`POST /v1/imports` and Canva MCP `import-design-from-url`) natively imports **`.pptx`**, **`.psd`**, and **`.pdf`** into multi-layer editable designs—but does **not** import raw `.svg` as a multi-layer design via `/v1/imports`.
> - **`.pptx` (`python-pptx`)**: Converts every `text_label` into a **native editable Canva text box**, preserves transparent RGBA PNG layers in exact Z-order, keeps simple shapes/arrows editable, and avoids Photoshop font/mask flattening bugs. (Canva caps: ≤ 1,400 elements, ≤ 300 MB.)
> - **`.psd` (`ag-psd`)**: Available as a secondary export when you want Photoshop-style layer groups and masks.
> - **`canva_bundle/`**: Individual transparent PNGs + SVGs (≤ 3 MB, SVG 1.1 Presentation Attributes) ready to drag into Canva, swap individual components, or feed to Canva MCP `upload-asset-from-url`.

---

## End-to-End Connected Workflow

```mermaid
flowchart TD
    IN["Input: Prompt or Reference Image"] --> INIT["1. scilayer init (Create jobs/<id>/ + load global rules)"]
    INIT --> ROUTE{"Has Reference Image?"}

    ROUTE -->|"No (Prompt)"| PLAN["2a. Antigravity Planner -> manifest.json"]
    ROUTE -->|"Yes (Image)"| DECOMP{"FAL_KEY configured?"}

    DECOMP -->|"Yes (Pixel Split)"| QWL["2b. Cloud Qwen-Image-Layered API -> RGBA layers"]
    QWL --> LIFT["VLM Semantic Naming + OCR Text Lift"]
    LIFT --> PLAN

    DECOMP -->|"No (Zero-Key Hybrid)"| VLM["2c. Antigravity Vision Analysis -> Layer Spec"]
    VLM --> PLAN

    PLAN --> GUIDE["scilayer guide -> layout_guide.png (Z-order + bboxes)"]
    GUIDE --> GEN{"3. Per-Layer Generation (Routed by Layer Kind)"}

    GEN -->|"code_plot"| PLOT["Python Script (matplotlib/seaborn) -> Transparent PNG + SVG"]
    GEN -->|"vector_svg / callout_leader"| SVG["Antigravity SVG 1.1 Authoring + cairosvg -> SVG + PNG"]
    GEN -->|"raster_object"| NB["Nano Banana (image-generator) OR Canva generate-image"]
    GEN -->|"text_label"| TXT["Structured Text Metadata ONLY (Never Rasterized)"]

    NB --> CLEAN["4. scilayer clean-alpha (rembg + halo decontamination + trim)"]
    PLOT --> CLEAN
    SVG --> QA
    CLEAN --> QA
    TXT --> QA

    QA["5. scilayer qa (Composite Preview + Automated Checks + Visual Inspection)"]
    QA -->|"Fix bad layer(s)"| GEN
    QA -->|"Pass"| BUILD["6. scilayer export"]

    BUILD --> PPTX["exports/design.pptx (Primary -> Canva Import)"]
    BUILD --> PSD["exports/design.psd (Secondary -> Canva Import)"]
    BUILD --> BUNDLE["exports/canva_bundle/ (Per-layer PNGs + SVGs <=3MB)"]

    PPTX --> CANVA["7. Canva Handoff (Canva MCP import-design-from-url OR Manual Upload)"]
    CANVA --> POLISH["Final Polish in Canva (Magic AI, Fonts, Fine Tweaks)"]
```

---

## User Review Required

> [!NOTE]
> **Optional zero-code prerequisites:**
> - **To run with zero extra API keys:** You only need Python 3.11+ (and Node 20+ if you want the `.psd` exporter). Antigravity itself acts as the VLM planner, code-plot/SVG author, QA inspector, and Nano Banana caller.
> - **For direct automated import into Canva from chat:** Install the **Canva plugin** (`antigravity-plugins-partners/plugin/canva`) from the Marketplace so Antigravity can invoke `import-design-from-url`, `upload-asset-from-url`, `generate-image`, and `start-editing-transaction`. Without the plugin, the CLI outputs ready-to-upload `design.pptx`, `design.psd`, and `canva_bundle/` files you drag straight into Canva.
> - **For exact pixel-preserving decomposition of existing images:** Add an optional `FAL_KEY` environment variable to `.env` to enable cloud `Qwen-Image-Layered` (`fal.ai`, ~15–30 s per run). Without `FAL_KEY`, image breakdown automatically uses the zero-key VLM analysis + per-layer regeneration path (plus `rembg` cutout when isolating a focal subject).

> [!WARNING]
> **Light local dependencies for 6 GB VRAM:** We will install `onnxruntime` (CPU fallback works fast enough for single layers, avoiding CUDA version headaches unless you explicitly want GPU acceleration) with `rembg` for background removal. No PyTorch or `diffusers` multi-GB downloads required!

---

## Open Questions

Just two tiny details before I start building:
1. **`.psd` secondary export:** Should I include the Node `ag-psd` secondary `.psd` exporter right now alongside `.pptx` + `canva_bundle/`, or keep v1 pure Python (`.pptx` + `canva_bundle/` first, add `.psd` later)?
2. **Global rule scope:** Should I place `AGENTS.md` and `.agents/skills/scilayer/SKILL.md` only inside the new project workspace (`.../scratch/scilayer/`), which is clean and portable, or also register it globally in `~/.gemini/config/`?

---

## Proposed Project Structure

Target directory: `/home/k_pushpesh/.gemini/antigravity/scratch/scilayer/` (recommended to set as your active workspace after creation).

```text
scilayer/
├── AGENTS.md                         # Global instructions enforced automatically in every session
├── .agents/
│   └── skills/
│       └── scilayer/
│           └── SKILL.md              # Step-by-step Antigravity workflow skill connecting CLI + Nano Banana + Canva
├── .env.example                      # Optional FAL_KEY (cloud Qwen-Image-Layered) & CANVA notes
├── pyproject.toml                    # Python 3.11+ deps (pydantic, pillow, numpy, matplotlib, seaborn, cairosvg, python-pptx, vtracer, rembg, onnxruntime, typer, httpx)
├── package.json                      # Optional Node deps for secondary PSD compiler (ag-psd, canvas, sharp)
├── src/scilayer/
│   ├── __init__.py
│   ├── schema.py                     # Canonical manifest.json schema (Pydantic v2)
│   ├── job.py                        # Job folder creation, loading, status tracking, asset staging
│   ├── guide.py                      # Renders layout_guide.png (bboxes + Z-order + anchor dots)
│   ├── decompose.py                  # Optional cloud Qwen-Image-Layered client (fal.ai) + layer registration
│   ├── image_ops.py                  # Alpha cleanup: rembg, chroma-key removal, bleed decontamination, trim, resize
│   ├── renderers.py                  # Code-plot runner (matplotlib/seaborn -> PNG+SVG), SVG 1.1 sanitizer, cairosvg, vtracer wrapper
│   ├── compositor.py                 # Composites manifest layers -> preview/composite.png + debug_boxes.png
│   ├── qa.py                         # Automated QA checks (alpha %, halo borders, SVG <=3MB, PPTX <=1400, text overlaps)
│   ├── exporters/
│   │   ├── pptx_export.py            # Primary: Canva-friendly layered .pptx (native text boxes, shapes, transparent PNGs)
│   │   ├── bundle_export.py          # canva_bundle/: numbered transparent PNGs + SVG 1.1 vectors + Canva checklist
│   │   └── psd_bridge.py             # Secondary (optional): invokes scripts/build_psd.mjs
│   └── cli.py                        # Typer CLI: init, validate, guide, decompose, render-svg, render-plot, clean-alpha, qa, export, status
├── scripts/
│   └── build_psd.mjs                 # Optional ag-psd writer (groups, RGBA pixel layers, editable text layers)
├── templates/
│   └── style_presets.json            # Ready-made scientific palettes & typography (Nature, Cell, BioRender-clean, Dark Slide)
└── tests/
    ├── test_schema.py
    ├── test_image_ops.py
    ├── test_renderers.py
    ├── test_qa.py
    └── test_pptx_export.py
```

---

## Detailed Component Specifications

### 1. Global Instructions & Connected Workflow (`AGENTS.md` & `SKILL.md`)

#### [NEW] `AGENTS.md`
Always-on global instructions automatically loaded by Antigravity whenever working in `scilayer/`:
- **No baked-in text:** Every `raster_object` prompt sent to Nano Banana (`image-generator`) or Canva MUST explicitly forbid text, letters, numbers, labels, arrows, legends, and watermarks.
- **Strict layer routing:**
  - Data, axes, plots, curves, heatmaps → `code_plot` (Python `matplotlib`/`seaborn`).
  - Arrows, callout lines, membranes, geometric icons, flow boxes, brackets, scale bars → `vector_svg` (SVG 1.1 Presentation Attributes, expanded strokes/text).
  - Shaded/organic/anatomical/cellular/molecular focal art → `raster_object` (**Nano Banana `image-generator`** subagent, staged and cleaned locally via `scilayer clean-alpha`).
  - All labels, titles, units, gene/protein names, figure legends → `text_label` (strictly live editable text in PPTX/PSD).
- **Single source of truth:** All state lives in `jobs/<job-id>/manifest.json`. Never generate loose orphan assets outside the job folder.
- **Shared style contract:** Every layer inherits `manifest.style.palette_hex`, `stroke_color_hex`, `aesthetic`, and `lighting`.
- **Verify before export:** Always run `scilayer qa <job-id>` and visually inspect `preview/composite.png` with `read_file` before compiling final Canva exports. Retry **only** failing layers.
- **Canva caps:** Enforce SVG `≤ 3 MB`, PPTX `≤ 1,400 elements` and `≤ 300 MB`, standard Canva-friendly fonts (`Arial`, `Helvetica`, `Montserrat`, `Inter`, `Open Sans`, `Lato`, `Roboto`).

#### [NEW] `.agents/skills/scilayer/SKILL.md`
Defines the exact repeatable 7-step runbook (with copy-paste CLI commands and Nano Banana prompt templates) for:
1. **Prompt → Layered Canva Design**
2. **Reference Image → Layered Canva Design** (cloud `Qwen-Image-Layered` when `FAL_KEY` is set, or zero-key VLM layer breakdown + rebuild)
3. **Single-Layer Regeneration** (`scilayer status`, regenerate one asset, re-run `clean-alpha`, `qa`, `export`)
4. **Canva MCP Handoff** (when the Canva plugin is installed) vs. manual drag-and-drop import.

---

### 2. Canonical Manifest Schema (`src/scilayer/schema.py`)

#### [NEW] `src/scilayer/schema.py`
Normalized `[0.0, 1.0]` bounding boxes decouple layout from output slide size/DPI (e.g., 16:9 presentation, A4 poster, Nature single/double-column figure):

```python
from typing import Literal, Optional
from pydantic import BaseModel, Field, model_validator

LayerKind = Literal[
    "background",
    "raster_object",
    "vector_svg",
    "code_plot",
    "callout_leader",
    "text_label",
]

class BBox(BaseModel):
    x: float = Field(ge=0.0, le=1.0)
    y: float = Field(ge=0.0, le=1.0)
    w: float = Field(gt=0.0, le=1.0)
    h: float = Field(gt=0.0, le=1.0)

class TextStyle(BaseModel):
    font_family: str = "Arial"
    font_size_pt: float = Field(default=14.0, gt=0.0)
    bold: bool = False
    italic: bool = False
    color_hex: str = "#111827"
    align: Literal["left", "center", "right"] = "left"
    bg_pill_hex: Optional[str] = None     # Optional subtle rounded pill behind label for legibility

class LayerSpec(BaseModel):
    id: str
    name: str
    group: str = "Structures"             # Background | Structures | Plots | Pathways | Annotations
    z_index: int
    kind: LayerKind
    bbox: BBox
    opacity: float = Field(default=1.0, ge=0.0, le=1.0)
    visible: bool = True
    generator: Literal["code", "antigravity_svg", "nano_banana", "canva_ai", "qwen_cloud", "manual", "native_text"] = "code"
    prompt: Optional[str] = None          # For nano_banana / canva_ai
    script_path: Optional[str] = None     # For code_plot
    svg_path: Optional[str] = None        # For vector_svg
    text: Optional[str] = None            # For text_label
    text_style: Optional[TextStyle] = None
    leader_from: Optional[tuple[float, float]] = None
    leader_to: Optional[tuple[float, float]] = None
    leader_color_hex: str = "#1F2937"
    leader_width_pt: float = 1.5
    leader_arrow: Literal["none", "end", "start", "both"] = "end"
    asset_path: Optional[str] = None      # Final cleaned RGBA PNG (or raster preview)
    status: Literal["pending", "generated", "cleaned", "approved", "failed"] = "pending"
    notes: Optional[str] = None

class StyleGuide(BaseModel):
    preset: str = "biorender_clean"
    aesthetic: str = "Clean modern scientific editorial illustration, soft subtle shading, crisp silhouettes"
    palette_hex: list[str] = Field(default_factory=lambda: ["#FFFFFF", "#0F4C81", "#2A9D8F", "#E9C46A", "#E76F51", "#1F2937"])
    stroke_color_hex: str = "#1F2937"
    lighting: str = "soft uniform top-left"
    default_font: str = "Arial"
    bg_color_hex: str = "#FFFFFF"

class IllustrationManifest(BaseModel):
    job_id: str
    title: str
    width_in: float = 13.333              # Default Canva 16:9 widescreen
    height_in: float = 7.5
    dpi: int = 300
    mode: Literal["from_prompt", "decompose_cloud", "decompose_hybrid"]
    source_prompt: Optional[str] = None
    source_image: Optional[str] = None
    style: StyleGuide = Field(default_factory=StyleGuide)
    layers: list[LayerSpec] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_layer_ids(self) -> "IllustrationManifest":
        ids = [layer.id for layer in self.layers]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate layer IDs found in manifest.")
        return self
```

---

### 3. CLI Pipeline Commands (`src/scilayer/cli.py`)

| Command | Purpose |
| :--- | :--- |
| `scilayer init <job_id> [--prompt ...] [--image ...] [--preset biorender_clean]` | Creates `jobs/<job_id>/` (`raw/`, `layers/`, `scripts/`, `preview/`, `exports/`), copies source image if provided, initializes `manifest.json`. |
| `scilayer validate <job_id>` | Validates `manifest.json` against Pydantic schema, checks unique IDs, bounds, required fields per `kind`, and font compatibility. |
| `scilayer guide <job_id>` | Renders `preview/layout_guide.png` showing bounding boxes, layer IDs, Z-order badges, and leader-line vectors for spatial grounding. |
| `scilayer decompose <job_id> [--layers 6]` | Calls cloud `Qwen-Image-Layered` (`FAL_KEY`) to split `source_image` into ordered RGBA layers in `raw/` and populates draft layer entries in `manifest.json`. Prints clean instructions for hybrid zero-key fallback if `FAL_KEY` is absent. |
| `scilayer render-plot <job_id> <layer_id>` | Executes `scripts/<layer_id>.py` in an isolated helper setting `transparent=True`, `dpi=300`, saving both `.png` and `.svg`. |
| `scilayer render-svg <job_id> <layer_id> [--vectorize-from <png>]` | Sanitizes SVG to **SVG 1.1 Presentation Attributes** (checks ≤ 3 MB), or traces flat PNG via `vtracer` (`mode="polygon"|"spline"`, `hierarchical="cutout"`), then rasterizes crisp RGBA PNG via `cairosvg`. |
| `scilayer clean-alpha <job_id> <layer_id> [--mode rembg\|chroma\|white] [--chroma #00FF00]` | Runs lightweight local background removal (`rembg` ONNX or chroma/white unmatte) + **alpha-bleed edge decontamination** + transparent padding trim → saves clean RGBA PNG and updates `manifest.json`. |
| `scilayer qa <job_id>` | Builds `preview/composite.png` & `preview/debug_boxes.png`; runs automated checks (RGBA presence, alpha %, border halo score, SVG size ≤ 3 MB, PPTX element count ≤ 1,400, text-box overlaps, clipped margins). Exits non-zero on hard failures. |
| `scilayer export <job_id> [--targets pptx,bundle,psd]` | Compiles `exports/design.pptx` (primary), `exports/canva_bundle/` (PNG + SVG assets + `README_CANVA.md`), and optionally `exports/design.psd`. |
| `scilayer status <job_id>` | Prints concise table of every layer's `z_index`, `kind`, `generator`, `status`, and asset path. |

---

### 4. Local Alpha Cleanup (`src/scilayer/image_ops.py`)

Critical for Nano Banana outputs so stacked layers have **zero white or colored halos** in Canva:
- **`chroma` mode** (recommended for complex art with white highlights, e.g., membranes/glare): Ask Nano Banana for `"isolated on a flat solid #00FF00 bright green background, no drop shadow, no floor, no text"`, then run HSV/color-distance unmatting + green-spill suppression.
- **`white` mode** (fast for crisp editorial art on `#FFFFFF`): Flood-fill background from corners with tolerance + anti-aliased edge alpha calculation + foreground RGB decontamination.
- **`rembg` mode** (general photos/complex backgrounds): Runs `rembg` ONNX model (lightweight CPU/ONNX, zero VRAM pressure) with optional `alpha_matting=True`.
- **Auto-trim + proportional fit:** Crops transparent border padding cleanly so Canva bounding boxes hug the actual object (makes dragging, resizing, and aligning inside Canva feel natural!).

---

### 5. Canva-First Exporters (`src/scilayer/exporters/`)

#### [NEW] `src/scilayer/exporters/pptx_export.py` (Primary)
- Matches exact slide size (`width_in` × `height_in`, default `13.333 × 7.5 in` = Canva 16:9).
- Places solid/gradient background color or background PNG.
- Inserts every `raster_object`, `code_plot`, and rasterized `vector_svg` in strict `z_index` order with exact aspect-ratio preserving placement (never stretches objects!).
- Renders `callout_leader` layers as native PowerPoint straight connector lines (with XML `a:tailEnd` / `a:headEnd` arrowheads) so they stay crisp & adjustable inside Canva.
- Renders every `text_label` as a **native editable PowerPoint text box** (optional rounded pill fill behind text for readability on dark structures) → converts directly to a native Canva text element!
- Asserts total element count `<= 1400` and file size `<= 300 MB` before returning success.

#### [NEW] `src/scilayer/exporters/bundle_export.py`
- Copies numbered transparent PNGs (`01_bg.png`, `02_mitochondria.png`, ...) and sanitized SVG 1.1 files (`≤ 3 MB`) into `exports/canva_bundle/`.
- Emits `README_CANVA.md` listing exact layer names, Z-order, font specs, hex palette, and recommended Canva AI follow-up tips (e.g., Magic Layers for tweaking imported groups, matching brand fonts).

#### [NEW] `scripts/build_psd.mjs` + `src/scilayer/exporters/psd_bridge.py` (Optional Secondary)
- Uses `ag-psd` to emit grouped 8-bit RGBA `.psd` with editable text layers (`TySh`). Skips cleanly with a helpful message if Node modules aren't installed.

---

## Verification Plan

### Automated Tests
Run from `/home/k_pushpesh/.gemini/antigravity/scratch/scilayer`:
```bash
pytest tests/ -v
```
Tests cover:
1. **`test_schema.py`**: Validates `IllustrationManifest`, rejects duplicate IDs, out-of-range bboxes, and missing required fields (`text` for `text_label`, etc.).
2. **`test_image_ops.py`**: Synthesizes a test illustration on solid `#00FF00` and `#FFFFFF` backgrounds, runs `clean-alpha` (`chroma` and `white`), and asserts transparent background, preserved interior pixels, trimmed bounding box, and zero border halo spill.
3. **`test_renderers.py`**: Executes a sample `matplotlib` transparent plot script, sanitizes an SVG with `<style>` classes into SVG 1.1 Presentation Attributes, verifies `vtracer` traces a test PNG into valid XML SVG under 3 MB, and rasterizes via `cairosvg`.
4. **`test_qa.py`**: Triggers overlap detection on colliding `text_label` boxes, checks opaque-box warning on a fake non-transparent `raster_object`, and confirms clean pass on a valid fixture.
5. **`test_pptx_export.py`**: Builds `exports/design.pptx`, re-opens it via `python-pptx`, verifies slide dimensions, exact Z-order layering, presence of transparent PNG pictures, native connector arrowheads, editable text frames, and element count `< 1400`.

### End-to-End Dry Run (Post-Build)
1. **Prompt-to-Canva demo**: Create a real scientific illustration job (e.g., *mitochondrial electron transport chain diagram* combining a Nano Banana organic mitochondrion backdrop, SVG vector lipid bilayer + ATP synthase arrows, a small `matplotlib` proton-gradient mini-chart, and live editable labels).
2. Run `scilayer qa` and visually inspect `preview/composite.png` with `read_file`.
3. Run `scilayer export --targets pptx,bundle` and verify all artifacts load cleanly for Canva import (either via Canva MCP if you add the plugin, or direct drag-and-drop into Canva).
