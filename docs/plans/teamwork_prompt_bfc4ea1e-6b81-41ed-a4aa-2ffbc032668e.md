Audit `/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/scilayer_v3_plan.md` for shortcomings, fix the plan, and implement `scilayer` v3 with non-destructive job versioning, editable multi-subunit decomposition, and a local PyMOL 3D illustration track verified across a 2D ETC schematic (`jobs/ex1_2d_etc/`) and a 3D ATP synthase graphic (`jobs/ex2_3d_atp_synthase/`).

Working directory: /home/k_pushpesh/.gemini/antigravity/scratch/scilayer
Integrity mode: development

Reference material:
- V3 Plan: `/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/scilayer_v3_plan.md`
- Previous walkthrough: `/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/walkthrough.md`
- Preserved previews: `/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/demo_etc_composite.png` (v1), `/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/demo_etc_v2_composite.png` (v2), `/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/atp_synthase_matte.png`, and `/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/demo_decompose_composite.png`

## Requirements

### R1. V3 Plan Audit, Fixes, and Walkthrough Update
Review `/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/scilayer_v3_plan.md` for technical, alignment, QA, or versioning shortcomings, update the plan with the fixes and resolved decisions before implementing, and update `/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/walkthrough.md` with the v3 results and visual comparisons.

### R2. Non-Destructive Preservation and Versioning
Never delete or overwrite existing job directories (`jobs/demo_etc/`, `jobs/demo_decompose/`). Snapshot `jobs/demo_etc/` into `jobs/demo_etc_v2_archive/` first while leaving `jobs/demo_etc/` untouched, and implement `scilayer` versioning (`snapshot`, `versions`, `rollback`, plus automatic export history backups on `export`).

### R3. 2D Subunit Splitting, Bilayer Continuity, and `jobs/ex1_2d_etc/`
Implement split-arc front/back and alternating-variant `unit_group` support plus bilayer hole QA checks, and build `jobs/ex1_2d_etc/` as a plane 2D mitochondrial ETC schematic with continuous dense phospholipid units behind all carrier proteins (zero empty background holes) and separated editable F₀/F₁ subunit groups. Primary deliverables remain editable `design.pptx` and `canva_bundle/` (pure Python; keep `build_psd.mjs` gated since Node.js is not installed, and keep cloud `FAL_KEY` decomposition optional).

### R4. Local 3D Illustration Track and `jobs/ex2_3d_atp_synthase/`
Implement the `render_3d` layer track using headless `/usr/bin/pymol` with a single locked camera producing pixel-aligned per-subunit transparent RGBA PNGs, and build `jobs/ex2_3d_atp_synthase/` exporting editable `design.pptx` and `canva_bundle/`. Attempt fetching an experimental PDB structure for ATP synthase first, falling back cleanly to procedural 3D CGO geometry in PyMOL if unavailable.

## Acceptance Criteria

### Preservation & Automated Tests
- [ ] `jobs/demo_etc/` and `jobs/demo_decompose/` are unmodified, and `jobs/demo_etc_v2_archive/` holds the preserved snapshot.
- [ ] `.venv/bin/pytest tests/ -v` passes all existing (28+) and new v3 tests covering versioning, unit splitting/bilayer QA, and `render_3d`.

### Dual-Example Exports & Visual Inspection
- [ ] `jobs/ex1_2d_etc/` produces `exports/design.pptx` and `canva_bundle/`, and visual comparison of `jobs/ex1_2d_etc/preview/composite.png` against `demo_etc_composite.png` (v1) confirms lipid density >= v1 with no empty gaps behind carrier proteins, visibly split F₀/F₁ subunits, crisp arrows/labels, and zero text collisions.
- [ ] `jobs/ex2_3d_atp_synthase/` produces `exports/design.pptx` and `canva_bundle/`, and visual inspection of `jobs/ex2_3d_atp_synthase/preview/composite.png` and each individual 3D subunit PNG confirms pixel-aligned registration, clean alpha transparency without halos, and independent per-subunit layers.
