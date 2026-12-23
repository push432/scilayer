# `scilayer` Architecture & Repository Skeleton

Canva-first, domain-agnostic, scientifically accurate layered scientific illustration pipeline (`v5.0-phase2`).

## End-to-End Pipeline Flow

```mermaid
flowchart TD
    A["Input: Prompt or Reference Image"] --> B["Stage 0: Scientific Integrity Audit & Soul Targets"]
    B -->|"audit_flags open"| P["PAUSE & Ask User"]
    B --> C["Journal Profile & StyleGuide"]
    C --> D{"3-Tier Asset Routing"}
    D -->|"Tier 1 (First)"| E["Local Open-Source Library (assets_lib/: 126 SVGs)"]
    D -->|"Tier 2 (Exact)"| F["Exact Code Libs: RDKit / ASE / gemmi+PyMOL / Matplotlib"]
    D -->|"Tier 3 (Last Resort)"| G["AI Generation: Nano Banana / Canva AI (with Disclosure)"]
    E --> H["harmonizer.py + clean-alpha + matte QA"]
    F --> H
    G --> H
    H --> I["manifest.json (Layers, Z-Order, Unit Groups, Rich Text)"]
    I --> J["qa.py + cvd.py (CVD, Print-Scale Pt, WCAG, Overlap)"]
    J --> K["Exports: design.pptx + canva_bundle/ + CREDITS.md + PDF + 600 DPI TIFF"]
    K --> L["Stage 2: Canva Import & Active Canva AI/Elements Polish (Draft 2)"]
```

## Directory Skeleton

```text
scilayer/
├── AGENTS.md                        # Always-on global domain-agnostic rules
├── README.md                        # Entry point, quick start, version history
├── pyproject.toml                   # Python package & optional extras (dev, vector, plots, sci)
├── package.json                     # Optional Node.js PSD bridge manifest (not required)
├── .env.example                     # Optional cloud FAL_KEY (Qwen-Image-Layered)
├── .agents/skills/scilayer/SKILL.md # Project-level Antigravity workflow runbook
│
├── src/scilayer/
│   ├── __init__.py
│   ├── schema.py          # Pydantic v2 IllustrationManifest, LayerSpec, ScientificContract, BBox
│   ├── cli.py             # Typer CLI entry point (doctor, init, render-*, asset *, qa, cvd-check, export, snapshot, rollback)
│   ├── job.py             # Job folder creation, manifest I/O, path safety
│   ├── env.py             # .env loader & `scilayer doctor` diagnostics (fonts, PyMOL, GPU, libs)
│   ├── journal.py         # Target journal figure profiles & canvas preset lookup
│   ├── assets_lib.py      # SQLite asset library, BioIcons/Health Icons sync, bulk import-dir, CREDITS.md
│   ├── harmonizer.py      # SVG harmonization (fills, strokes, linearGradient stops, rgb(), CPK preserve)
│   ├── cvd.py             # Machado 2009 CVD simulator + OKLab ΔE checker + 4-panel cvd_check.png
│   ├── chem.py            # RDKit 2D SVG/PNG molecules + guarded 3D ETKDGv3/MMFF94 conformers
│   ├── materials.py       # ASE builders (curved/flat graphene, CNT, anatase TiO2 slab)
│   ├── structbio.py       # gemmi mmCIF/PDB structure inspector (entity descriptions, COM, ligands)
│   ├── render_3d.py       # Headless /usr/bin/pymol -cq runner with locked camera & tight RGBA trim
│   ├── renderers.py       # SVG 1.1 sanitizer, cairosvg rasterizer, vtracer, matplotlib plot runner
│   ├── image_ops.py       # Edge-only chroma spill suppression, flood-fill white removal, matte QA
│   ├── units.py           # Repeating unit stamp-and-group engine (linear, curve, radial, pseudo_3d_ring, arc_filter)
│   ├── rich_text.py       # Scientific inline markup parser (bold, italic, braced/trailing sub/super, snake_case safe)
│   ├── compositor.py      # Local PIL/NumPy preview renderer (linear gradients, Gaussian shadows, wrapped rich text)
│   ├── guide.py           # Bounding-box / Z-order / anchor layout guide renderer
│   ├── qa.py              # Hard QA gates (CVD, print-scale pt, WCAG AA, overlap, class over-spec, alpha)
│   ├── versioning.py      # Immutable snapshots, version listing, safe rollback, export history archiving
│   ├── decompose.py       # Optional cloud Qwen-Image-Layered client (requires FAL_KEY)
│   └── exporters/
│       ├── pptx_export.py   # Canva-compatible OOXML PPTX (<p:grpSp>, outerShdw, gradFill, explicit arrowheads)
│       ├── bundle_export.py # canva_bundle/ (PNGs, SVGs, README_CANVA.md, CREDITS.md)
│       ├── print_export.py  # Pure-print PDF & 600 DPI LZW-compressed TIFF exporter
│       └── psd_bridge.py    # Optional Node ag-psd bridge (disabled when Node.js absent)
│
├── templates/
│   ├── canvas_presets.json   # Slide, A4, Nature 1/2-col, Cell 2-col, square presets
│   └── journal_profiles.json # 7 cached journal profiles (Okabe-Ito CVD-safe palettes)
│
├── assets_lib/               # 126 indexed CC0/PD/CC-BY/MIT open-source SVGs & PNGs
│   ├── index.sqlite
│   ├── chemistry/            # BioIcons chemistry glassware + NOM bundle
│   ├── cell_lines/           # BioIcons cell lines
│   ├── nucleic_acids/        # BioIcons DNA/RNA motifs
│   ├── lab_apparatus/        # BioIcons lab equipment
│   ├── clinical/             # 71 CC0 Health Icons (body, blood, medications, devices, diagnostics)
│   └── materials/            # Cached materials assets
│
├── jobs/                     # Preserved chronological benchmark & test jobs (all SHA-256 intact)
│   ├── demo_etc/             # v1 baseline (54 static lipids)
│   ├── demo_etc_v2_archive/  # v2 archive snapshot
│   ├── demo_decompose/       # v2 zero-key cutout demo (Cell Press profile)
│   ├── ex1_2d_etc/           # v3 plane 2D ETC (60 continuous grouped lipids + split F0/F1)
│   ├── ex2_3d_atp_synthase/  # v3 complex 3D cryo-EM PDB 5T4O ray-traced via PyMOL
│   ├── blind_tio2_carbon/    # v3 blind test reconstruction of uploaded TiO2 JPG
│   └── blind_tio2_carbon_v4/ # v4/v4.1 blind test (RDKit class motifs, wrapped carbon, CVD check, Canva AI notes)
│
├── tests/                    # 71 pytest tests covering schema, QA, CVD, RDKit, ASE, gemmi, PyMOL, v5 Phase 1/2
├── scilayer_v5_audit_and_plan.md
└── docs/
    ├── HANDOFF.md            # Complete expert handoff & decision log
    ├── ARCHITECTURE.md       # This file
    ├── plans/                # All historical plans (v1–v5), walkthrough, and teamwork prompts
    ├── previews/             # Visual progression PNGs/JPGs (v1 → v3 → v4 → v4.1 Canva Page 2)
    └── conversation_export/  # Readable timeline + secret-redacted transcript JSONL
```
