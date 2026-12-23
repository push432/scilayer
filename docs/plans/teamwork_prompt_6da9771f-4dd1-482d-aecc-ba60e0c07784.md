Use a team of agents with various roles—scientific domain experts bringing scientific expertise, design experts who draw elements and see where things go wrong, workflow experts, coders, reviewers, journal editors, and any other specialists required—to try to break the `scilayer` workflow using all methods, find all limitations in it, and write a comprehensive v5 Plan rectifying every discovered limitation.

Working directory: /home/k_pushpesh/.gemini/antigravity/scratch/scilayer/
Integrity mode: development

Reference context (provided by user; team cannot see prior conversation):
- Codebase & tests: `src/scilayer/` (`schema.py`, `cli.py`, `compositor.py`, `qa.py`, `cvd.py`, `chem.py`, `materials.py`, `structbio.py`, `assets_lib.py`, `harmonizer.py`, `render_3d.py`, `renderers.py`, `units.py`, `versioning.py`, `env.py`, `exporters/pptx_export.py`, `exporters/bundle_export.py`), `tests/` (60/60 pytest tests passing via `.venv/bin/python`), git branch `master` (base commit `d99da9b` tagged `v3.0-stable` with uncommitted v4/v4.1 changes on top).
- Docs & artifacts: `AGENTS.md`, `.agents/skills/scilayer/SKILL.md`, `/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/walkthrough.md`, `/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/scilayer_v4_plan.md`, `jobs/blind_tio2_carbon_v4/` (`manifest.json`, `scientific_audit.md`, `canva_polish_notes.md`, `scripts/scene_3d.py`, `exports/design.pptx`, `exports/canva_bundle/CREDITS.md`).
- Environment & Canva state: Linux (WSL2 remote host) with `NVIDIA GeForce RTX 3050 6GB Laptop GPU (6144 MiB)`, no Node.js, no Adobe CC (Canva-first workflow; `canva_canva` MCP plugin installed and authenticated). Built-in browser UI runs on Windows host (`C:\Users\kumar\...`), causing a WSL↔Windows path mismatch for automated `fileChooser.setFiles` on `.pptx` uploads; Canva MCP `create-upload-url` rejects `.pptx` (`Unsupported file format PPTX`; media assets PNG/JPG/SVG/PDF only). Live Canva design `DAHeivJj58Y` (`Figure 1: Bare TiO2 vs. TiO2-Carbon Hybrid (v4.1 Canva AI Polish)`, 2 pages).
- Preserved job folders (DO NOT delete or overwrite): `jobs/demo_etc/`, `jobs/demo_etc_v2_archive/`, `jobs/demo_decompose/`, `jobs/ex1_2d_etc/`, `jobs/ex2_3d_atp_synthase/`, `jobs/blind_tio2_carbon/`, `jobs/blind_tio2_carbon_v4/`.
- Reference project for inspiration/comparison only (no need to replicate; just for ideas from similar work): `https://github.com/push432/aesthetic-science` ("push432/aesthetic-science: Nature News & Views and Nature Graphics editorial design system, AI Agent Skill (illustrations, 600 DPI Canva .pptx, Python/R charts, 4:5 outreach carousels), interactive ColorBrewer, and pure-vector PDF.").

## Requirements

### R1. Adversarial Multi-Role Audit & Element Testing
Assemble and run a multi-role expert team (scientific domain experts, design experts drawing and testing elements to see where rendering/composition fails, workflow experts, coders, QA/reviewers, journal editors, and other required specialists) to break `scilayer` using all methods and expose all technical, scientific, visual/design, workflow, and publication limitations. Execution scope (which live CLI/render stress tests, element-drawing probes, Canva checks, or static inspections to run) and any additional reference rubrics/guidelines to apply are left to the team to decide.

### R2. Core Philosophy & Preservation Constraints
Audit against and uphold all non-negotiable requirements:
1. 100% general, domain-agnostic global rules—do not benchmax for any specific input domain (biology, chemistry, materials, physics, medicine, engineering).
2. Untouchable scientific accuracy: pause-on-error audit even if user input is wrong, locked `soul_targets[]`, never over-specifying a single compound for a broad chemical class, and exact scientific libraries (`rdkit`, `ase`, `gemmi`, `biotite`, `biopython`, `pymol`, `matplotlib`/`scipy`/`seaborn`).
3. Minimalist single-glance storytelling with generous whitespace, bold hierarchy, realistic lighting/depth/surface-wrapping (not flat decals), and crisp directional flow arrows that survive Canva import.
4. Hard colorblind safety (CVD: deuteranopia, protanopia, tritanopia) plus redundant non-color encoding.
5. Two-step iterative workflow: Draft 1 locally (`.pptx` + `canva_bundle/` + `CREDITS.md`) → Draft 2 actively upgraded inside Canva using Canva Elements library / Canva AI (`generate-image` + `remove-background`).
Do NOT delete or modify any of the preserved job folders listed above.

### R3. Comprehensive Combined Deliverable (Audit + v5 Plan)
Produce one combined markdown document containing both the full adversarial audit findings and a concrete, comprehensive **v5 Plan** rectifying every discovered limitation across all audited dimensions. Save the markdown document inside `/home/k_pushpesh/.gemini/antigravity/scratch/scilayer/` and surface it as an artifact.

## Acceptance Criteria

### Adversarial Audit Coverage & Evidence
- [ ] Dedicated audit findings are present from every required expert perspective: scientific domain experts, design experts (including hands-on element drawing/inspection findings), workflow experts, coders, QA/reviewers, and journal editors.
- [ ] Audit probes explicitly stress-test multiple distinct scientific domains beyond the existing preserved jobs to detect domain overfitting/benchmaxing, scientific inaccuracies, and library/rendering failures.
- [ ] Every reported limitation cites concrete, reproducible evidence (exact file paths/symbols, command/test outputs, generated element/render inspections, Canva design `DAHeivJj58Y`/import observations, or workflow failure steps).

### Preservation & Philosophy Alignment
- [ ] All 7 preserved job folders (`jobs/demo_etc/`, `jobs/demo_etc_v2_archive/`, `jobs/demo_decompose/`, `jobs/ex1_2d_etc/`, `jobs/ex2_3d_atp_synthase/`, `jobs/blind_tio2_carbon/`, `jobs/blind_tio2_carbon_v4/`) remain completely intact and unmodified.
- [ ] The v5 Plan preserves and enforces all 5 non-negotiable user requirements, including domain-agnosticism, pause-on-error scientific integrity, minimalist single-glance visual storytelling, hard CVD + redundant encoding, and the two-step local-to-Canva workflow (addressing WSL2/Windows/MCP constraints).

### v5 Plan Completeness & Packaging
- [ ] Every limitation uncovered in the audit maps to a concrete rectification design item in the v5 Plan with specific component targets and objective verification criteria.
- [ ] One combined markdown document containing both the full adversarial audit findings and the rectified v5 Plan is saved inside `/home/k_pushpesh/.gemini/antigravity/scratch/scilayer/` and surfaced as an artifact.
