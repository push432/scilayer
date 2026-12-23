# `scilayer` Expert Handoff & Decision Log

> **Snapshot Tag:** `v5.0-phase2` (`888a3b0`, plus this handoff commit)  
> **Prior Locked Tags:** `v3.0-stable` (`d99da9b`) → `v4.1-stable` (`bbf868d`) → `v5.0-phase2` (`888a3b0`)  
> **Test Suite:** `71 passed` (`.venv/bin/pytest tests/ -q`)  
> **Preserved Jobs Integrity:** `412/412` SHA-256 checksums `OK` across all 7 jobs in `jobs/`

This document gives an external reviewer or engineer the **complete context, decisions, failures, pivots, and open roadmap** needed to audit and continue `scilayer` without missing anything.

---

## 1. User Goals & Non-Negotiable Constraints

1. **Canva-first (no Adobe CC subscription):** User has a Canva subscription + **NVIDIA RTX 3050 6 GB Laptop GPU** (no heavy local diffusion models; cloud `FAL_KEY` `Qwen-Image-Layered` remains optional via `.env`; no Node.js required).
2. **100% domain-agnostic global rules:** Never benchmax for any specific training figure (biology, chemistry, materials, physics, medicine, engineering).
3. **Untouchable scientific accuracy:**
   - Pause-on-error audit even if the user's input prompt/image contains errors (`scientific_audit.md` + `SCIENTIFIC_AUDIT_OPEN` hard gate).
   - Locked `soul_targets[]` that must survive every polish pass (`SOUL_TARGET_BROKEN` hard gate).
   - **Never** represent a broad chemical class with repeated copies of one named compound (use 2–3 distinct bold RDKit motifs instead).
   - Route exact scientific elements to exact libraries (`rdkit`, `ase`, `gemmi`/`biotite`/`biopython`, `pymol`, `matplotlib`/`scipy`/`seaborn`).
4. **Minimalist single-glance storytelling:** Generous whitespace, bold readable hierarchy, edge-wrapped 3D surfaces (not flat decals), and crisp directional flow arrows that survive Canva import.
5. **Hard colorblind safety (CVD):** Deuteranopia, protanopia, and tritanopia verified unconditionally across palette + actual layer hex colors, plus redundant non-color encoding.
6. **Library-first 3-tier routing:** **(1) Local open-source library (`assets_lib/`) → (2) Exact code libraries → (3) AI generation (last resort, disclosed in `CREDITS.md`).**
7. **Two-step iterative Canva workflow:** Draft 1 locally (`.pptx` + `canva_bundle/` + `CREDITS.md` + PDF/TIFF) → Draft 2 actively upgraded inside Canva using Canva Elements library / Canva AI (`generate-image` + `remove-background`).

---

## 2. Version-by-Version Decision Trajectory

| Version | Git Tag | What Was Built | Key User Critique / Pivot |
| :--- | :--- | :--- | :--- |
| **v1** | *(in `jobs/demo_etc/`)* | First Canva-first CLI pipeline (`.pptx`, `canva_bundle/`, SVG sanitizer, Nano Banana chroma keying). | Worked well visually; wanted journal profiles + reusable grouped units (`lipid` / `ATPase`). |
| **v2** | *(in `jobs/demo_decompose/`, `demo_etc_v2_archive/`)* | Journal profiles, `unit_group` (`<p:grpSp>`), zero-key `cutout` mode, `rich_text.py`, `qa.py`. | Regression: gaps cut holes in the bilayer behind proteins; F₀/F₁ ATP synthase wasn't actually split into rotating subunits; lacked a real 3D track. |
| **v3** | `v3.0-stable` (`d99da9b`) | Non-destructive versioning (`snapshot`/`rollback`/`exports/history/`), continuous 60-lipid bilayer (`gap_ranges: []`), split F₀/F₁ (`arc_filter`, `alternate_variants`), headless PyMOL `render_3d` (real cryo-EM **PDB `5T4O`**). | Passed blind stress test (`jobs/blind_tio2_carbon/`), but user spotted: pale/flat contrast, small text, artificial generic hexagon molecules, and Canva not used at all. |
| **v4 / v4.1** | `v4.1-stable` (`bbf868d`) | Scientific stack (`rdkit`, `ase`, `gemmi`, `biotite`, `biopython`), hard `cvd.py` gate, `assets_lib/`, `harmonizer.py`, gradients/drop shadows, `CREDITS.md`, global `AGENTS.md`/`SKILL.md`. **Live Canva Stage 2 (`DAHeivJj58Y`, 2 pages):** Page 1 = imported PPTX upgraded with Canva AI rays; Page 2 = clean native editable Final Draft v4.1. | Initial v4 over-specified 1 molecule (`carbamazepine`), flattened graphene into a decal, and had thin strokes + Canva dropping curved arrowheads. Fixed in v4.1: 3 bold RDKit class motifs, ~50% edge-wrapped carbon shell, Canva AI luminous beams, explicit filled triangle arrowhead polygons (`_add_arrowhead_poly`). |
| **v5 Audit + Phase 1 & 2** | `v5.0-phase2` (`888a3b0`) | Multi-role adversarial audit (26 limitations + `LIM-27` library coverage) inspired conceptually by [`push432/aesthetic-science`](https://github.com/push432/aesthetic-science). Fixed P0 bugs (`rich_text` snake_case/exponents, RDKit dummy-atom crash & metal flag, removed `"f0"` chroma bug, `nudge()` Bezier control shift, `versioning` audit/notes preservation, unconditional CVD + layer colors, `JOURNAL_PRINT_FONT_TOO_SMALL`, `count_pptx_elements()` parity, complete `CREDITS.md` + AI disclosure, `harmonizer` gradients/`rgb()`/`data-role="cpk"`, WCAG 2.1 contrast, `CLASS_OVER_SPECIFICATION`, PDF/600 DPI TIFF export). **Synced 124 real open-source SVGs** (`53` BioIcons + `71` CC0 Health Icons → **`126` indexed assets**). | Ready for external expert review and Phases 3–5. |

---

## 3. Live Canva Artifact (v4.1)

- **Design ID:** `DAHeivJj58Y` — *"Figure 1: Bare TiO2 vs. TiO2-Carbon Hybrid (v4.1 Canva AI Polish)"* (`1344 × 672 px`, 2 pages, committed)
- **Edit link:** https://www.canva.com/d/DpdRyuN-xdnpgVG
- **View link:** https://www.canva.com/d/NY1316j5OsvcoKl
- **Page 1:** Imported v4 `design.pptx` upgraded with Canva AI light rays & bold RDKit motifs
- **Page 2:** Clean native editable **Final Draft v4.1**
- **Canva AI Media IDs:** UV rays `MAHeiilBMHQ`, reflected visible `MAHeirjSkyw`, combined UV+Vis `MAHeijDDPW4` (all background-removed RGBA PNGs)

---

## 4. Known Remaining Limitations (Phases 3–5 Roadmap)

Full evidence & objective verification criteria are in [`scilayer_v5_audit_and_plan.md`](../scilayer_v5_audit_and_plan.md). Remaining items for the next engineer:

1. **WSL2 ↔ Windows browser upload bridge (`LIM-15`):** Canva MCP `create-upload-url` rejects `.pptx` (`Unsupported file format PPTX`), and the built-in browser resolves `browser_sandbox/uploads` on Windows rather than WSL2 Linux. Planned: `scilayer export --stage-canva` (Windows UNC path helper + Canva-importable layered PDF).
2. **Stage 2 → Local round-trip verification (`LIM-16`, `LIM-18`):** No `verify-canva` or `sync-canva-assets` CLI yet to pull Canva exports/AI media back into local `layers/` and re-run pixel CVD checks.
3. **Pixel-level CVD & text-over-raster overlap (`LIM-21` partial, `LIM-23` partial):** `qa.py` now checks all manifest hex colors, but does not yet sample dominant chromatic clusters from `preview/composite.png` or check `text_label` against high-alpha raster regions.
4. **Curved arrowhead `<p:grpSp>` grouping (`LIM-12` partial):** `_add_arrowhead_poly` emits explicit triangle arrowheads (so Canva keeps them), but shaft + arrowhead should be wrapped inside `<p:grpSp>` so dragging moves them together.
5. **Scientific library depth (`LIM-04`, `LIM-05`, `LIM-06`, `LIM-07`, `LIM-08`):** Optional cached PubChem/OPSIN SMILES lookup, RDKit multi-molecule reaction schemes, general ASE `(hkl)` surface/defect builders, `structbio.py` `.pdb` `COMPND`/`HEADER` fallback + NMR/NA support, and `PlotMeta` sidecar checks.
6. **True pure-vector PDF (`LIM-26` partial):** `print_export.py` currently rasterizes PDF at `manifest.dpi` and TIFF at `600 DPI`; upgrade PDF path to preserve vector SVG/text natively where possible.
7. **4 blind cross-domain validation jobs:** Neuroscience (ion channel + trace), physics/acoustics (`f0 = 440 Hz`), organometallic/polymer chemistry (`cisplatin`/`PEG`), and clinical survival/efficacy chart.
8. **More open-source libraries:** Bulk-import curated packs from **NIH NIAID BioArt Source**, **SciDraw**, **SwissBioPics**, **PaperClaw**, **Reactome**, **Servier SMART**, **TogoTV**, and **PhyloPic** using `scilayer asset import-dir`.

---

## 5. Where to Read Everything in This Repo

- **All historical plans & walkthrough:** [`docs/plans/`](plans/) (`scientific_illustration_workflow_plan.md`, `scilayer_v2_plan.md`, `scilayer_v3_plan.md`, `scilayer_v4_plan.md`, `scilayer_v5_audit_and_plan.md`, `walkthrough.md`)
- **Visual progression gallery:** [`docs/previews/`](previews/)
- **Readable conversation timeline (secret-redacted):** [`docs/conversation_export/conversation_timeline.md`](conversation_export/conversation_timeline.md)
- **Full sanitized transcript JSONL:** [`docs/conversation_export/transcript_sanitized.jsonl`](conversation_export/transcript_sanitized.jsonl)
- **Architecture skeleton & module guide:** [`docs/ARCHITECTURE.md`](ARCHITECTURE.md)
- **Global domain-agnostic agent rules:** [`AGENTS.md`](../AGENTS.md) and [`.agents/skills/scilayer/SKILL.md`](../.agents/skills/scilayer/SKILL.md)
