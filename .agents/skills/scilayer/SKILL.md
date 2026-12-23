---
name: scilayer
description: >-
  End-to-end Canva-first layered scientific illustration workflow (v3). Supports
  non-destructive versioning (snapshot/rollback), optional target journal styling,
  plane 2D schematics with continuous grouped unit_group bilayers and split F0/F1
  subunits, AND local headless PyMOL 3D locked-camera per-subunit rendering
  (render_3d), exporting editable design.pptx and canva_bundle/ for Canva.
---

# scilayer v3 Workflow Runbook

Honor all global rules in `AGENTS.md`. Run commands via `.venv/bin/scilayer` (or `uv run scilayer`).

## Step 0 — Preservation & Optional Target Journal
- **Before modifying an existing job:** `.venv/bin/scilayer snapshot <job_id> --label "<reason>"` (or start a fresh `<job_id>`).
- Check if the user specifies a target journal. Run `.venv/bin/scilayer journals`. For uncached journals, research official figure guidelines via `search_web` and save `jobs/<job_id>/journal_profile.json`.

## Step 1 — Initialize Job
- Prompt job: `.venv/bin/scilayer init <job_id> --prompt "<idea>" --canvas canva_16_9 [--journal nature_reviews]`
- Image job: `.venv/bin/scilayer init <job_id> --image "<path>" [--canvas ...] [--journal ...]`

## Step 2 — Choose Track & Plan `manifest.json`
- **Plane 2D / Editorial Track:**
  - Use `unit_group` (`linear` + `dual_leaflet: true`, `gap_ranges: []`, dense ≥28–30 pairs!) for continuous membranes behind carrier proteins + translucent tail backing band.
  - Split stacked cylindrical assemblies using `arc_filter: "back"` → central stalk/rotor → `arc_filter: "front"`, and `alternate_variants: true` for alternating lobes (e.g., α₃β₃).
- **Complex 3D Track (`render_3d`):**
  - Author `scripts/scene_3d.py` for headless `/usr/bin/pymol -cq` with a **single locked camera matrix (`set_view(...)`)**, `ray_opaque_background=0`, `ray_shadow=0`, exporting one transparent RGBA PNG per subunit/chain.
  - Try real PDB coordinates first when network/PDB ID is available; fall back cleanly to procedural 3D CGO geometry offline.
- **Image-Input Breakdown:**
  - Run `.venv/bin/scilayer decompose <job_id>`. If `FAL_KEY` is absent, use zero-key hybrid mode (`scilayer cutout` for separated islands, or vision planning + per-layer rebuild).
- Validate & generate guide: `.venv/bin/scilayer validate <job_id> && .venv/bin/scilayer guide <job_id>`.

## Step 3 — Generate Layers Individually
- **`code_plot`:** `.venv/bin/scilayer render-plot <job_id> <layer_id>`
- **`vector_svg` / `unit_group`:** `.venv/bin/scilayer render-svg <job_id> <layer_id>` (supports multi-angle unit PNGs directly in `unit_variants[]` too).
- **`render_3d`:** `.venv/bin/scilayer render-3d <job_id>` (runs PyMOL once per shared scene script, deconvolves edges, updates tight/locked bboxes, and writes `preview/<id>_matte.png`).
- **`raster_object` (Nano Banana):** invoke `image-generator` with auto-chroma (`#FF00FF` for green/teal/plant/GFP, `#00FF00` otherwise), strictly no text/shadows/frames → `.venv/bin/scilayer clean-alpha <job_id> <layer_id> --source "<path>" --mode chroma`.

## Step 4 — QA & Visual Inspection
```bash
.venv/bin/scilayer qa <job_id>
```
1. Inspect `preview/composite.png` AND individual subunit/matte PNGs with `read_file`.
2. Fix any errors (`TEXT_OVERFLOW`, `MISSING_ASSET`, `JOURNAL_MIN_FONT`, etc.) and check warnings (`BILAYER_HOLE_RISK`, `CHROMA_MISMATCH`, `RENDER_3D_ASPECT_MISMATCH`).

## Step 5 — Export & Archive Automatically
```bash
.venv/bin/scilayer export <job_id> --targets pptx,bundle
```
(Previous `design.pptx` and `canva_bundle/` are automatically backed up to `exports/history/`.)
Use `.venv/bin/scilayer versions <job_id>` and `.venv/bin/scilayer rollback <job_id> <tag>` whenever you want to restore an earlier state.
