# `scilayer` — Canva-First Layered Scientific Illustration Pipeline

`scilayer` turns a scientific prompt or reference image into an **accurate, colorblind-safe, editable multi-layer design** (`design.pptx` + `canva_bundle/` + `CREDITS.md` + print `PDF` / `600 DPI TIFF`), then supports an iterative **Stage 2 polish inside Canva** using Canva Elements and Canva AI.

- **Current Version:** `v5.0-phase2` (`71/71` pytest tests passing)
- **Git History / Checkpoints:** `v3.0-stable` → `v4.1-stable` → `v5.0-phase2`
- **Local Open-Source Library:** `126` indexed CC0/Public-Domain/CC-BY/MIT assets (`assets_lib/`)

> **New reviewer or collaborator?** Start with **[`docs/HANDOFF.md`](docs/HANDOFF.md)** (complete decision log, live Canva links, known limitations) and **[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)** (module skeleton & dataflow).

---

## Visual Progression (Blind Stress Test: TiO₂ vs. TiO₂–Carbon Hybrid)

| Original Flat JPG | v3 Reconstruction | v4.1 Local Draft 1 (RDKit Class Motifs + Wrapped C) | v4.1 Live Canva Page 2 (Canva AI Rays) |
| :---: | :---: | :---: | :---: |
| ![Original](docs/previews/blind_tio2_original.jpg) | ![v3](docs/previews/blind_tio2_composite.png) | ![v4.1 Local](docs/previews/blind_tio2_v4_1_composite.png) | ![v4.1 Canva Page 2](docs/previews/blind_tio2_v4_1_canva_page2_final.png) |

Also see **[`docs/plans/walkthrough.md`](docs/plans/walkthrough.md)** for **Example 1 (2D continuous bilayer + split F₀/F₁)**, **Example 2 (3D cryo-EM PDB `5T4O` ray-traced via PyMOL)**, matte QA previews, and CVD 4-panel checks.

---

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,vector,plots,sci]"

# Check local tools (libcairo, RDKit, ASE, PyMOL, GPU, fonts, assets_lib)
scilayer doctor

# Run all 71 tests
pytest tests/ -q
```

### Core CLI Workflow

```bash
# 1. Initialize a job with optional journal profile & canvas preset
scilayer init my_fig --prompt "..." --canvas canva_16_9 --journal nature_reviews

# 2. Tier 1: Search / sync local open-source CC0/PD/CC-BY library first
scilayer asset search "beaker"
scilayer asset sync-bioicons --categories "Chemistry,Cell_lines,Nucleic_acids,Lab_apparatus" --max 15
scilayer asset sync-healthicons --categories "body,blood,medications,devices,diagnostics" --max 15
scilayer asset import-dir ./my_bioart_downloads --domain biology --source "NIH BioArt Source" --license "Public Domain"

# 3. Tier 2: Exact scientific generators (RDKit molecules, PyMOL 3D, matplotlib plots)
scilayer render-mol my_fig mol_a --name naphthalene
scilayer inspect-pdb jobs/ex2_3d_atp_synthase/raw/5T4O.cif
scilayer render-3d my_fig

# 4. Harmonize, run hard QA + CVD checks, and export
scilayer harmonize my_fig
scilayer qa my_fig
scilayer cvd-check my_fig
scilayer export my_fig --targets pptx,bundle,pdf,tiff
```

### Non-Destructive Versioning

```bash
scilayer snapshot my_fig --label before_polish
scilayer versions my_fig
scilayer rollback my_fig v01_before_polish   # auto-creates auto_before_rollback backup
```

---

## Documentation & Complete Project History

- **[`docs/HANDOFF.md`](docs/HANDOFF.md)** — Expert handoff, decisions, live Canva `DAHeivJj58Y`, and Phases 3–5 roadmap
- **[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)** — Complete repo skeleton, module guide, and mermaid pipeline diagram
- **[`scilayer_v5_audit_and_plan.md`](scilayer_v5_audit_and_plan.md)** — Multi-role adversarial audit (27 limitations `LIM-01`–`LIM-27`) + v5 Plan + open-source library acquisition table
- **[`docs/plans/`](docs/plans/)** — Every historical plan (`v1` → `v5`) and `walkthrough.md`
- **[`docs/previews/`](docs/previews/)** — Key visual progression, matte QA, and CVD check images
- **[`docs/conversation_export/`](docs/conversation_export/)** — Complete secret-redacted conversation timeline (`conversation_timeline.md`) & JSONL (`transcript_sanitized.jsonl`)
- **[`AGENTS.md`](AGENTS.md)** & **[`.agents/skills/scilayer/SKILL.md`](.agents/skills/scilayer/SKILL.md)** — Universal domain-agnostic agent rules & runbook
