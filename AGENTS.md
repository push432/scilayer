# scilayer v3 — Global Instructions (Always On)

These rules govern every scientific illustration job in this project.

## Non-Destructive Versioning (CRITICAL)
- **Never delete or overwrite existing job folders or past exports.**
- Before major revisions to an existing job, run `scilayer snapshot <job_id> --label <name>` (or create a fresh `<job_id>`).
- `scilayer export` automatically archives prior `design.pptx`, `canva_bundle/`, and `design.psd` into `exports/history/`.
- Use `scilayer versions <job_id>` and `scilayer rollback <job_id> <tag>` (auto-takes `auto_before_rollback` safety backup) to revert safely.

## Core Architecture
- **Target editor:** **Canva** (no Adobe CC dependency). Primary pure-Python deliverables:
  1. `exports/design.pptx` (**Primary Canva import** — native editable shapes, grouped `<p:grpSp>` repeating units, curved/elbow/T-bar arrows, live subscript/superscript text boxes, opacity XML, pixel-aligned 3D subunit PNGs)
  2. `exports/canva_bundle/` (individual numbered transparent PNGs + SVG 1.1 vectors ≤ 3 MB + `README_CANVA.md`)
  3. `exports/design.psd` (optional secondary target only when Node.js 20+ and `ag-psd` are installed)
- **Hardware constraint:** User GPU has **6 GB VRAM**. Never load heavy local diffusion models (such as `Qwen-Image-Layered`) locally. Use lightweight CPU/ONNX tools + local headless **`/usr/bin/pymol`** for crisp ray-traced 3D subunit rendering. Keep `FAL_KEY` cloud decomposition optional (auto-loaded from `.env`).
- **Single source of truth:** All job state lives in `jobs/<job_id>/manifest.json`. Prefer CLI commands (`add-layer`, `update-layer`, `nudge`, `remove-layer`) over raw JSON editing.

## Target Journal / Style Tailoring (Optional)
- Ask (or check) whether the user targets a specific journal (*Nature*, *Nature Reviews*, *Cell*, *Science*, *eLife*, *ACS Nano*, *PNAS*, or a custom journal).
- Cached journals load via `scilayer init --journal <key>`. Custom journals save a stub `journal_profile.json` populated via `search_web`.

## Strict Layer Routing Rules
1. **Graphs, data plots, curves, heatmaps, error bars** → `kind: "code_plot"`, `generator: "code"` (`transparent=True`).
2. **Simple geometric boxes, compartments, ellipses, diamonds, hexagons** → `kind: "vector_shape"` (native Canva shapes).
3. **Repeating symmetric units (lipid bilayers, vesicles, pore rings, F0 c-rings, F1 α/β crowns)** → `kind: "unit_group"`
   - **Continuous Bilayer Rule:** NEVER punch big empty white gaps (`gap_ranges`) behind opaque transmembrane proteins! Keep `gap_ranges: []` with dense continuous units (≥28–30 pairs for wide membranes) plus a soft translucent hydrophobic backing band behind tails so moving proteins never reveals a hole.
   - **Real Subunit Splitting Rule:** Never claim a single merged image is a split subunit assembly! Use `arc_filter: "back"` / `"front"` around central stalks (e.g. `f0_c_ring_back` → `gamma_stalk` → `f0_c_ring_front`) and `alternate_variants: true` for alternating lobes (`α`/`β`).
   - Exported as real grouped `<p:grpSp>` shapes in Canva.
4. **Complex 3D multi-subunit macromolecules & scenes** → `kind: "render_3d"`, `engine: "pymol"`
   - Render via headless **`/usr/bin/pymol -cq`** with **one shared locked camera (`set_view(...)`)** and `ray_opaque_background=0`, `ray_shadow=0` (clean compositing without double-darkened shadows!).
   - Attempt real experimental PDB coordinates when available; fall back cleanly to procedural 3D CGO geometry offline.
   - Produce **separate aligned transparent RGBA PNGs per subunit/chain** + side-by-side matte QA previews (`*_matte.png`).
5. **Custom flat vectors, icons, brackets, optics** → `kind: "vector_svg"`, `generator: "antigravity_svg"` (SVG 1.1 Presentation Attributes only).
6. **Organic asymmetric 2D/2.5D focal illustrations** → `kind: "raster_object"`, `generator: "nano_banana"`
   - Auto-chroma rule: **`#FF00FF` magenta** for green/teal/emerald/plant/GFP/chloroplast subjects; **`#00FF00` bright green** otherwise (or `#FFFFFF` when safe). Never bake text into raster images.
7. **Connectors & pathway arrows** → `kind: "callout_leader"` (`straight` | `elbow` | `curve`; `none` | `end` | `start` | `both` | `inhibit`).
8. **ALL text** → `kind: "text_label"` using live markup (`H^{+}`, `F_{0}–F_{1}`, `CO_{2}`, `**bold**`, `*italic*`).

## Verify Before Export
1. Run `scilayer doctor` if anything seems missing.
2. Run `scilayer qa <job_id>` (checks assets, alpha/halos, `BILAYER_HOLE_RISK`, `CHROMA_MISMATCH`, `TEXT_OVERFLOW`, `render_3d` script/aspect/alpha, journal min font/DPI, SVG ≤ 3 MB, PPTX ≤ 1,400 elements).
3. Visually inspect `preview/composite.png` AND any `*_matte.png` using `read_file`. Fix **only** failing layers.
