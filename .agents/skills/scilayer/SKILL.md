---
name: scilayer
description: >-
  General domain-agnostic scientific illustration workflow (v4). Takes any scientific
  prompt or reference image, audits accuracy (pause-on-error) and locks soul targets,
  reuses & harmonizes open-source CC0/CC-BY assets alongside exact domain libraries
  (RDKit, ASE, Biotite/Gemmi/Biopython, PyMOL 3D, Matplotlib/SciPy, Nano Banana),
  enforces hard colorblind-safety (CVD), minimalism & readable contrast, builds
  Draft 1 locally (.pptx + canva_bundle + CREDITS.md), then polishes Draft 2 in Canva.
---

# scilayer v4 Workflow Runbook (Domain-Agnostic)

Honor all universal rules in `AGENTS.md`. Never assume a specific domain — adapt cleanly to any scientific subject. Run CLI via `.venv/bin/scilayer`.

## Stage 0 — Scientific Audit, Soul Targets & Journal Profile
1. Preserve prior work (`scilayer snapshot <job_id>` or fresh `<job_id>`).
2. Ask/check for target journal (`scilayer journals`; use `search_web` for uncached journals → `journal_profile.json`).
3. Critically analyze the input prompt or image:
   - Write a 1-sentence `story_flow` (`entry → transformation → outcome`) + `reading_path`.
   - Record 2–5 `soul_targets[]` (high-impact invariants that cannot be dropped or distorted).
   - Check scientific accuracy! If any formula, mechanism, stoichiometry, label, or arrow is wrong/ambiguous (including over-specifying a single compound for a broad chemical class, or depicting a 3D coating as a flat decal instead of wrapping edges), log it in `audit_flags[]` + `scientific_audit.md` and **PAUSE & ASK the user** before generating.

## Stage 1 — Local Draft 1 (Accurate, Harmonized, Accessible)
1. Initialize: `.venv/bin/scilayer init <job_id> [--prompt ... | --image ...] [--canvas ...] [--journal ...]`.
2. Reuse before creating: search `.venv/bin/scilayer asset search "<topic>"` (import NIH BioArt Source / SciDraw / SMART / Reactome downloads via `scilayer asset import`; optional `scilayer asset sync-bioicons`).
3. Route every component to its exact generator:
   - Molecules → `.venv/bin/scilayer render-mol <job_id> <id> --smiles "..."` (or `--dim 3d` for PyMOL).
   - Crystals/lattices/nanomaterials → `scilayer.materials` (ASE) → PyMOL `render-3d`.
   - Proteins/assemblies → `.venv/bin/scilayer inspect-pdb <file>` (`gemmi`/`biotite`) → `.venv/bin/scilayer render-3d`.
   - Plots/data → `.venv/bin/scilayer render-plot`.
   - Repeating units → `unit_group` (dense continuous layers + `arc_filter` / `alternate_variants`).
   - Containers/cards/badges → `vector_shape` (subtle gradients + `shadow: true`).
   - Unique organic art → Nano Banana (`image-generator`, auto-chroma `#FF00FF`/`#00FF00`, zero text) → `.venv/bin/scilayer clean-alpha --mode chroma --matte-preview`.
   - Text → live `text_label` with `role` set + OOXML markup (`H^{+}`, `F_{0}–F_{1}`, `**bold**`, `*italic*`).
4. Harmonize SVGs: `.venv/bin/scilayer harmonize <job_id>`.
5. Verify hard gates & visuals:
   ```bash
   .venv/bin/scilayer qa <job_id>
   .venv/bin/scilayer cvd-check <job_id>
   ```
   Inspect `preview/composite.png`, `preview/cvd_check.png`, and `*_matte.png` via `read_file`. Fix all errors (`SCIENTIFIC_AUDIT_OPEN`, `SOUL_TARGET_BROKEN`, `CVD_CONFLICT`, `TEXT_OVERFLOW`, etc.) before exporting.
6. Export Draft 1: `.venv/bin/scilayer export <job_id> --targets pptx,bundle` (emits `design.pptx`, `canva_bundle/`, and `CREDITS.md` with licenses + Soul Targets checklist).

## Stage 2 — Canva Polish (Draft 2)
1. Upload/import `jobs/<job_id>/exports/design.pptx` into **Canva** using the **Canva MCP plugin** and/or **browser subagent** on `canva.com`.
2. Inspect Draft 1 in Canva; **actively upgrade weak visual elements** using Canva's **Elements library** or **Canva AI (`generate-image` + `remove-background`)**, refine spacing/arrowheads/layering, and ensure **every `soul_target`** remains clear and intact.
3. Re-verify single-glance clarity & CVD accessibility visually, export/save Draft 2, and record changes in `jobs/<job_id>/canva_polish_notes.md`.
