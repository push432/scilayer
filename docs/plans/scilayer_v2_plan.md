# `scilayer` v2 — Hardening & Upgrade Plan

## Goal Description

Eliminate every real bug, silent mismatch, and untested path discovered during the v1 audit and `/grill-me` review—upgrading `scilayer` from a working prototype to a reliable, publication-grade, **Canva-first** layered scientific illustration pipeline with verified prompt **and** reference-image workflows.

---

## Summary of Decisions Locked In

| Branch | v1 Limitation | v2 Decision |
| :--- | :--- | :--- |
| **Vector editability in Canva** | SVGs rasterized into PNGs in `design.pptx`; no native geometric primitives | Keep `design.pptx` primary + add **`vector_shape` native PPTX shapes** (`rect`, `rounded_rect`, `ellipse`, `diamond`, `hexagon`), keep sanitized SVG 1.1 in `canva_bundle/svg_vectors/`, and add opt-in `--embed-svg` (`<a:svgBlip>`) |
| **Target journal / style tailoring** | Fixed generic presets only (`biorender_clean`, etc.) | Add **optional journal/style research layer**: asks/accepts `--journal "<name>"`, researches official figure specs (palette, font, min pt size, column width, DPI, colorblind safety), saves `journal_profile.json`, applies to `manifest.json`, and enforces in `scilayer qa` |
| **Reusable units & grouping** | Repeating structures (e.g., lipid bilayer, barrel subunits) baked into one flat SVG/image | Add **`unit_group` layer kind** (single reusable unit stamped via `linear` / `curve` / `radial` / `pseudo_3d_ring` / `explicit` with `gap_ranges` + optional multi-angle `unit_variants[]`), exported as **real grouped PPTX `<p:grpSp>` shapes** so individual units stay editable inside Canva! |
| **Image-to-layer breakdown** | `.env` never loaded; `decompose_cloud` used full-canvas `(0,0,1,1)` bboxes; image mode untested | Auto-load `.env` (`python-dotenv`), harden **zero-key hybrid mode** + add **connected-component cutout CLI** (`scilayer cutout`), auto-trim tight bboxes for cloud `Qwen-Image-Layered`, add mocked cloud tests + real end-to-end hybrid test |
| **Alpha & color fidelity** | Global green-spill subtraction shifted teal/green biology colors; no matte check | **Edge-only spill suppression** (strictly fringe pixels), **auto-chroma recommendation** (`#FF00FF` magenta for green/teal subjects, `#00FF00` otherwise, `#FFFFFF` white), and **side-by-side matte QA preview** (light + dark checkerboard) |
| **Typography, pathways & QA** | ASCII hacks (`H+`, `F0`, `->`); straight-only arrows; dropped PPTX opacity; no text overflow QA | Inline rich markup (`H^{+}` / `F_{0}` / `**bold**` / `*italic*`) → **live OOXML subscript/superscript runs**, **curved / elbow / T-bar inhibition** connectors, **native PPTX opacity XML**, **font-metric overflow QA** (with DejaVu→Arial margin), and **journal canvas presets** |
| **CLI ergonomics & PSD stub** | Manual JSON edits needed to tweak layers; no diagnostics | Add `add-layer`, `update-layer`, `nudge`, `remove-layer`, `doctor`; keep optional `build_psd.mjs` cleanly gated with portable `AGENTS.md` + `SKILL.md` |

> [!NOTE]
> **Local font finding:** `fc-list` shows only `DejaVu Sans` installed locally (`Liberation Sans` / `Arial` are not present). `scilayer` v2 will apply an explicit ~8% width tolerance in `TEXT_OVERFLOW` QA when previewing `Arial`/`Helvetica` via `DejaVu Sans`, and `scilayer doctor` will report whether metric-compatible fonts are installed.

---

## User Review Required

> [!IMPORTANT]
> **New dependency (`python-dotenv`):** Adds only one tiny pure-Python dependency (`python-dotenv>=1.0`) to `pyproject.toml`. All other upgrades (`scipy`-free NumPy connected components or lightweight BFS, OOXML `lxml` transforms, matplotlib/Pillow) use packages already installed in `.venv`—no PyTorch, no heavy VRAM usage (stays 100% safe for your 6 GB VRAM GPU).

> [!WARNING]
> **Opt-in `<a:svgBlip>` (`--embed-svg`):** Canva's PPTX importer handles native PowerPoint shapes, PNGs, and live text reliably, whereas embedded `<a:svgBlip>` behavior can vary across Canva versions. Default export remains safe rasterized SVG + native shapes + `canva_bundle/svg_vectors/`, with `--embed-svg` strictly opt-in until you test it in your Canva account.

---

## Proposed Changes

All edits target `/home/k_pushpesh/.gemini/antigravity/scratch/scilayer/`.

### 1. Environment, Diagnostics & Canvas Presets

#### [MODIFY] `pyproject.toml`
- Add `"python-dotenv>=1.0"` to core `dependencies`.

#### [NEW] `templates/canvas_presets.json`
Preset slide dimensions (inches) + default DPI:
- `canva_16_9` (`13.333 × 7.5 in`, 300 DPI)
- `canva_4_3` (`10.0 × 7.5 in`, 300 DPI)
- `a4_landscape` (`11.693 × 8.268 in`, 300 DPI)
- `a4_portrait` (`8.268 × 11.693 in`, 300 DPI)
- `nature_1col` (`3.5 × 4.5 in`, 300 DPI)
- `nature_2col` (`7.2 × 5.0 in`, 300 DPI)
- `square_1080` (`10.8 × 10.8 in`, 100 DPI — exact 1080×1080 px)

#### [NEW] `src/scilayer/env.py`
- Loads `.env` from project root (`load_dotenv`) on CLI startup without overriding existing shell env vars.
- Exposes `run_doctor()` checking: Python version, `libcairo.so.2`, `vtracer`, `rembg`/`onnxruntime`, `FAL_KEY` presence, `node` + `ag-psd` optional status, metric-compatible font availability (`Liberation Sans` / `Arial` vs `DejaVu Sans`), and writable `jobs/` directory.

---

### 1b. Optional Target Journal / Style Research Layer

#### [NEW] `templates/journal_profiles.json` & `src/scilayer/journal.py`
- Curated starter specs for quick offline use (`nature`, `nature_reviews`, `cell`, `science`, `elife`, `acs_nano`, `pnas`), storing:
  - `width_1col_in`, `width_2col_in`, `min_font_pt`, `recommended_font`, `min_dpi`
  - `aesthetic`, `palette_hex` (colorblind-safe editorial palettes), `stroke_color_hex`, `bg_color_hex`
- For **any journal not in cache** (or when asked to verify latest author guidelines), Antigravity's `SKILL.md` adds an **optional Step 0.5**: ask/check if the user has a target journal or publication style, run `search_web` for that journal's official *Figure Preparation / Artwork Guidelines* + visual conventions, save the researched profile to `jobs/<job_id>/journal_profile.json`, and apply it directly to `manifest.json`!
- **`scilayer init --journal "<name>"`**: Applies cached profile automatically (or creates a `journal_profile.json` stub for Antigravity to populate via research).
- **`scilayer qa`**: Checks figure rules against `journal_profile.json` when present (e.g., flags `JOURNAL_MIN_FONT` if any `text_label` drops below journal min pt, `JOURNAL_DPI` warning if `dpi < min_dpi`, and `JOURNAL_ASPECT_WIDTH` info note).

---

### 1c. Reusable Unit Stamp-and-Group Engine (`unit_group`)

#### [NEW] `src/scilayer/units.py`
Solves the exact BioRender/Illustrator-style workflow of designing **one subunit once**, replicating it cleanly, and exporting it as a **grouped, editable set** inside Canva:

1. **In-Plane / 2D Layouts (Full fidelity in v2):**
   - `linear`: Uniform row/column (e.g., top phospholipid leaflet, bottom leaflet with `flip_y=true`, DNA rungs, actin filaments) with `count` or `spacing`, `offset_xy`, and **`gap_ranges`** (automatically leaves clean openings where transmembrane proteins/channels sit!).
   - `curve`: Places units along a quadratic/cubic Bezier path, auto-computing each unit's **tangent rotation angle** (`rotation_deg`) — ideal for curved membranes, vesicles, cristae folds, and arcs!
   - `radial`: Places units evenly around a circle or arc (e.g., liposomes, viral capsids, pore rings).
   - `explicit`: Custom list of `{x, y, scale_x, scale_y, rotation_deg, flip_x, flip_y, variant_idx, opacity, z_offset}` instances.
2. **3D / Curved Cylindrical Subunits (Pragmatic Two-Tier Approach):**
   - **Tier A — `pseudo_3d_ring` mode (zero extra image gen!):** Places copies of a single subunit along an elliptical front-view arc using `θ ∈ [0, 2π)` (or front/back half-arcs), automatically applying:
     - Horizontal foreshortening: `scale_x = max(0.35, |cos(θ)|)`
     - Depth-based brightness modulation (subtle shading so side/back subunits recede cleanly)
     - Automatic depth sorting (`back` arc behind `front` arc via `z_offset = sin(θ)`)!
     - Works cleanly for BioRender-style 2.5D F₀ rotor barrels, ion-channel rings, crowns, and membrane pores!
   - **Tier B — Optional multi-angle `unit_variants[]`:** When true 3D perspective is desired (e.g., curved pump lobes viewed from front, three-quarter, and side angles), `unit_group` accepts 2–4 cleaned RGBA variant images (`front`, `3q`, `side`) and maps each angle across `|cos(θ)|` bins with automatic horizontal mirroring (`flip_x`) — so **3 generated angles seamlessly cover a full 360° barrel!**

> [!NOTE]
> **Honest 3D caveat:** For organic asymmetric 3D complexes (like an irregular multi-subunit enzyme with distinct active sites), a single cohesive Nano Banana illustration still looks more natural than tiled 2D clones. Use `unit_group` for **symmetric/repeating units** (lipids, F₀ c-rings, capsid subunits, nucleosomes, beads-on-a-string, receptor arrays) and `raster_object` for unique asymmetric focal complexes.

**Canva / PPTX Group Export (`<p:grpSp>`):**
- Each `unit_group` exports into **`design.pptx` as a genuine PowerPoint Group (`slide.shapes.add_group_shape()`)** containing each individual stamped unit picture (with its exact position, scale, rotation, and flip!).
- In Canva, the bilayer arrives as **one neat draggable group** — and you can **ungroup or double-click inside** to nudge, delete, recolor, or duplicate a single lipid!
- Also respects Canva's `1,400` PPTX element cap (`qa.py` counts every stamped instance in `estimated_pptx_elements` so huge unit counts are caught before export!).

---

### 2. Schema Upgrades (`src/scilayer/schema.py`)

#### [MODIFY] `src/scilayer/schema.py`
Add backward-compatible v2 fields (existing v1 manifests still validate cleanly!):
- Extend `LayerKind` with **`"vector_shape"`** and **`"unit_group"`**:
  - `shape_type: Optional[Literal["rect", "rounded_rect", "ellipse", "diamond", "hexagon"]] = None`
  - `shape_fill_hex: Optional[str] = None`
  - `shape_stroke_hex: Optional[str] = None`
  - `shape_stroke_pt: float = 1.5`
  - `shape_radius: float = 0.15` (corner adjustment for `rounded_rect`)
  - `unit_spec: Optional[UnitGroupSpec] = None` (layout mode: `linear` | `curve` | `radial` | `pseudo_3d_ring` | `explicit`, `unit_asset_path` / `unit_svg_path`, optional `unit_variants: list[UnitVariant]`, `count`, `spacing`, `flip_x`/`flip_y`, `gap_ranges`, `bezier_points`, `radius_xy`, `shade_depth`, `rotation_offset_deg`)
- Optional `journal_profile: Optional[JournalProfile] = None` on `IllustrationManifest` (stores target journal name, URL/source notes, `min_font_pt`, `min_dpi`, colorblind-safe flag, and column preset).
- Extend `LayerSpec` connector fields:
  - `leader_style: Literal["straight", "elbow", "curve"] = "straight"`
  - `leader_arrow: Literal["none", "end", "start", "both", "inhibit"] = "end"` (`inhibit` renders an explicit perpendicular T-bar cap so it survives Canva, PowerPoint, Keynote, and Google Slides identically!)
  - `leader_control: Optional[tuple[float, float]] = None` (optional Bezier bend handle for `curve`)
- Extend `LayerSpec` alpha-cleanup helper metadata:
  - `chroma_hex: Optional[str] = None` (overrides auto-chroma when explicitly pinned)
- Helper `select_chroma_hex(subject_hint: str) -> str`: recommends `#FF00FF` magenta when prompt/name mentions green/teal/emerald/chloroplast/plant/GFP/leaf/cyan, otherwise `#00FF00` green.

---

### 3. Alpha Accuracy & Matte QA (`src/scilayer/image_ops.py`)

#### [MODIFY] `src/scilayer/image_ops.py`
1. **Fix global green-spill bug:** Restrict green/magenta spill suppression strictly to **edge/fringe pixels** (within a 4-px dilated border of semi-transparent/transparent boundary, plus `alpha < 248`) — opaque interior pixels of teal/emerald/GFP structures remain **100% color-accurate**.
2. **Support magenta (`#FF00FF`) & arbitrary chroma keys:** Add magenta spill suppression (`g` vs `min(r, b)`) alongside green spill suppression.
3. **Side-by-side matte QA preview (`render_matte_preview`)**: Generates `preview/<layer_id>_matte.png` showing the cleaned cutout side-by-side over:
   - Light checkerboard (catches dark fringes/opacity holes)
   - Dark slate `#0F172A` backing (catches white/green/magenta halos immediately!)
4. **Connected-component cutout helper (`extract_components`)**: Zero-key pure-NumPy/Pillow island extractor that splits a clean diagram with separated objects/icons on a uniform background into individual trimmed transparent RGBA PNGs + normalized tight bounding boxes in `manifest.json`. (Perfect for diagram sheets, icon grids, or white-background figures!)

---

### 4. Scientific Rich Text Markup (`src/scilayer/rich_text.py`)

#### [NEW] `src/scilayer/rich_text.py`
Lightweight, dependency-free parser turning readable scientific markup into structured `TextSpan` runs (`text`, `bold`, `italic`, `script: "normal" | "sub" | "super"`):
- `H^{+}` or `H^+` → `H` + superscript `+`
- `F_{0}–F_{1}` or `CO_2` → `F` + subscript `0`, `–F` + subscript `1`
- `**bold**` and `*italic*`
- Unicode conveniences preserved cleanly (`→`, `ΔG`, `μM`, `±`).

Used identically by **both**:
- `compositor.py` (draws shifted/scaled sub/super runs in `composite.png` so previews match Canva!)
- `pptx_export.py` (emits native OOXML `baseline="-25000"` for subscript, `"30000"` for superscript, `b="1"`, `i="1"` — **100% live editable inside Canva!**).

---

### 5. Cloud Decomposition Tight-BBox Registration (`src/scilayer/decompose.py`)

#### [MODIFY] `src/scilayer/decompose.py`
- Call `load_env()` before checking `FAL_KEY`.
- Upgrade `register_decomposed_layers()` to **inspect each returned RGBA layer's non-transparent bounding box**, trim empty transparent margins, and store the exact normalized `BBox(x, y, w, h)` instead of `(0, 0, 1, 1)` — so layers drag/resize tightly in Canva!
- Handle empty/fully-transparent layers safely (skip with logged warning rather than breaking manifest).

---

### 6. Compositor, Native PPTX Exporter & SVG-Blip Option

#### [MODIFY] `src/scilayer/compositor.py`
- Render `vector_shape` primitives (`rect`, `rounded_rect`, `ellipse`, `diamond`, `hexagon`) with fill, stroke, and exact `layer.opacity`.
- Render `callout_leader` curves (quadratic Bezier via `leader_control` or auto-arc), elbows (3-segment orthogonal route), and **T-bar inhibition caps** (`inhibit`).
- Render `rich_text` runs (live sub/super/bold/italic) identically to PPTX.

#### [MODIFY] `src/scilayer/exporters/pptx_export.py`
- **Native PPTX opacity XML** (`_apply_shape_alpha` / `_apply_picture_alpha` / `_apply_line_alpha`): injects OOXML `a:alpha` and `a:alphaModFix` so `layer.opacity` and `bg_pill_opacity` match `composite.png`!
- **Native `vector_shape` export:** Emits real `MSO_SHAPE` rectangles, rounded rectangles, ellipses, diamonds, and hexagons — recolorable/resizable right inside Canva!
- **Curved, elbow & T-bar connectors:**
  - `straight` → `MSO_CONNECTOR.STRAIGHT`
  - `elbow` → `MSO_CONNECTOR.ELBOW`
  - `curve` → custom DrawingML Bezier (`a:custGeom` / `a:quadBezTo` or `a:cubicBezTo`) for guaranteed exact match with `composite.png`!
  - `inhibit` → adds a matching perpendicular line cap at `leader_to` (reliable across Canva, PowerPoint, LibreOffice, and Keynote).
- **Live rich-text runs:** Emits OOXML `baseline` attributes for subscript/superscript plus per-run bold/italic.
- **Opt-in `--embed-svg`:** Adds `<a:svgBlip>` inside `a:blipFill` referencing the sanitized SVG part alongside the high-DPI PNG fallback (default `False` for safety).

---

### 7. Upgraded QA (`src/scilayer/qa.py`)

#### [MODIFY] `src/scilayer/qa.py`
- Add **`TEXT_OVERFLOW` check**: Renders wrapped rich-text lines at actual `font_size_pt` (applying a `+8%` width margin when previewing `Arial`/`Helvetica` via `DejaVu Sans`) and flags boxes where text overflows height or width (warning at >95%, error at >115%).
- Add **`CHROMA_MISMATCH` warning**: If a `raster_object` prompt mentions green/teal/chloroplast/GFP/plant and `chroma_hex` is `#00FF00`, warn to use `#FF00FF` magenta instead.
- Check `vector_shape` required fields and include `vector_shape` / `inhibit` cap shapes accurately in `estimated_pptx_elements`.
- Validate `leader_control` bounds and `bg_pill_opacity` cleanly.

---

### 8. CLI Layer Editing & Diagnostics (`src/scilayer/cli.py`)

#### [MODIFY] `src/scilayer/cli.py`
Load `.env` on startup, support `--canvas <preset>` and `--journal <name>` on `init`, `--embed-svg` on `export`, `--matte-preview` on `clean-alpha`, and add 7 ergonomic commands:
- `scilayer doctor` — environment, font, optional extras, `FAL_KEY`, and Node diagnostics.
- `scilayer journals` — list built-in cached journal profiles and print target specs.
- `scilayer add-layer <job_id> --json '<spec>'` (or `--from-file layer.json`) — appends a validated layer.
- `scilayer update-layer <job_id> <layer_id> [--name ...] [--z ...] [--opacity ...] [--text ...] [--bbox x,y,w,h] [--visible true|false] [--leader-from x,y] [--leader-to x,y]`
- `scilayer nudge <job_id> <layer_id> --dx 0.01 --dy -0.02 [--dw ...] [--dh ...]` — quick alignment nudges without hand-editing JSON!
- `scilayer remove-layer <job_id> <layer_id>` — safely removes a layer.
- `scilayer cutout <job_id> [--min-area 0.005] [--bg-hex #FFFFFF]` — zero-key connected-component splitter turning separated diagram islands into individual trimmed RGBA layers + tight manifest bboxes.

---

### 9. Updated Global Instructions & Demo Jobs

#### [MODIFY] `AGENTS.md` & `.agents/skills/scilayer/SKILL.md`
- Document auto-chroma rule (`#FF00FF` magenta for green/teal biology art vs `#00FF00` otherwise).
- Document inline rich-text markup (`H^{+}`, `F_{0}`, `**bold**`, `*italic*`), `vector_shape`, `elbow`/`curve`/`inhibit` connectors, `scilayer cutout`, `scilayer nudge`, `scilayer doctor`, and `--canvas` presets.
- Add concise note on how to optionally symlink the skill globally into `~/.gemini/config/skills/scilayer`.

#### [MODIFY] `jobs/demo_etc/manifest.json`
- Upgrade `demo_etc` to showcase v2 features together:
  - Target journal profile (`nature_reviews`-compatible palette & font checks)
  - **Grouped phospholipid bilayer** (`unit_group`, top + bottom `linear` leaflets built from ONE `svg/phospholipid_unit.svg` stamp with `gap_ranges` around Complexes I, III, IV, and ATP Synthase, exported as a real PPTX `<p:grpSp>` group!)
  - Optional **`pseudo_3d_ring` showcase** (e.g., F₀ c-ring subunit preview or standalone test fixture)
  - Live subscripts/superscripts (`H^{+}`, `F_{0}–F_{1}`, `→`), translucent pill opacity, edge-only chroma cleanup on `atp_synthase` (preserving true teal `#2A9D8F`!), and matte QA preview.

#### [NEW] `jobs/demo_decompose/` (End-to-End Hybrid Image-Breakdown Verification)
- Create a realistic flat flattened test diagram PNG (containing multiple separated structures + simulated labels), run `scilayer init --image`, `scilayer decompose` (zero-key fallback verification), `scilayer cutout`, lift text into live `text_label` layers, run `scilayer qa`, and export `design.pptx` + `canva_bundle/`.

---

## Verification Plan

### Automated Tests
Run from `/home/k_pushpesh/.gemini/antigravity/scratch/scilayer`:
```bash
.venv/bin/pytest tests/ -v
```
New & updated tests:
1. **`test_image_ops.py`**: Assert **opaque interior teal pixels (`#2A9D8F`) suffer 0 channel shift** under edge-only chroma spill suppression; test magenta `#FF00FF` cleanup; test `render_matte_preview` output dimensions; test `extract_components` separates 3 synthetic islands into 3 trimmed PNGs with accurate tight bboxes.
2. **`test_rich_text.py`**: Parse nested/adjacent `H^{+}`, `F_{0}–F_{1}`, `**bold**`, `*italic*`, escaped literals; verify OOXML `baseline` attributes inside generated PPTX.
3. **`test_decompose.py`**: Mock `fal.ai` HTTP queue submit/poll/download (with `.env` loading test) and assert `register_decomposed_layers` produces **tight trimmed normalized bboxes** (not `(0,0,1,1)`).
4. **`test_pptx_export.py`**: Verify native `vector_shape`, `curve`/`elbow`/`inhibit` T-bar connectors, OOXML `a:alpha` / `a:alphaModFix` opacity elements, live subscript/superscript `baseline` runs, and opt-in `--embed-svg` part presence.
5. **`test_qa.py`**: Verify `TEXT_OVERFLOW` catches an undersized text box, `CHROMA_MISMATCH` warns on a green-subject `#00FF00` prompt, and valid fixtures pass cleanly.
6. **`test_cli_v2.py`**: Verify `doctor`, `journals`, `init --canvas nature_2col --journal nature_reviews`, `add-layer`, `update-layer`, `nudge`, `remove-layer`, and `cutout` end-to-end.
7. **`test_units.py`**: Verify `unit_group` placement math for `linear` (with `gap_ranges` + `flip_y`), `curve` (tangent rotation along Bezier), `radial`, `pseudo_3d_ring` (foreshortened `scale_x`, depth shading, back-before-front z-order), multi-angle `unit_variants[]` mapping with `flip_x`, compositor rendering, and real PPTX `<p:grpSp>` group output + element count accounting.
8. **`test_journal.py`**: Verify cached journal lookup, `init --journal` applying dimensions/DPI/style, and `qa.py` catching `JOURNAL_MIN_FONT` and `JOURNAL_DPI` violations.

### Visual & Manual Verification
1. Run `scilayer doctor` and inspect clean output.
2. Visually inspect updated `demo_etc/preview/composite.png` and `demo_etc/preview/atp_synthase_matte.png` via `read_file` — confirm zero halo on both light and dark backing, true teal color, crisp `H⁺` / `F₀–F₁` typography, and crisp pill opacity.
3. Visually inspect `demo_decompose/preview/composite.png` proving the **reference-image → layered editable design** path works cleanly end-to-end.
4. Provide both updated `design.pptx` files for quick upload check in Canva.
