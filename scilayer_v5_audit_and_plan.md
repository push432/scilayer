# `scilayer` Adversarial Multi-Role Audit & v5 Architecture Plan

> **Audit Date:** 2026-12-23  
> **Target Repo:** `/home/k_pushpesh/.gemini/antigravity/scratch/scilayer/` (branch `master`, base tag `v3.0-stable` `d99da9b`, with uncommitted v4/v4.1 changes)  
> **Baseline Test Suite:** `60 passed in 10.13s` (`.venv/bin/pytest tests/ -q`) — proven **insufficient** to catch the 26 concrete failures documented below.  
> **Preservation Guarantee:** All **412 files** across all 7 preserved job folders (`demo_etc`, `demo_etc_v2_archive`, `demo_decompose`, `ex1_2d_etc`, `ex2_3d_atp_synthase`, `blind_tio2_carbon`, `blind_tio2_carbon_v4`) passed SHA-256 verification against `preserved_jobs_baseline.sha256` (`EXIT=0`).  
> **Inspiration Reference (Comparison Only, Not Replicated):** [`push432/aesthetic-science`](https://github.com/push432/aesthetic-science) (strict style-pack isolation, 600 DPI pure-vector PDF/print parity, candidate sheets, editorial prose pass).

---

## Executive Summary

Despite `60/60` passing unit tests and `0` QA errors on `blind_tio2_carbon_v4`, adversarial multi-role testing across **7 expert perspectives** and **live cross-domain probes** (organometallics, radicals, polymers, inorganic ions, physics/acoustics, structural biology, CVD simulation, SVG harmonization, OOXML export, and live Canva `DAHeivJj58Y` inspection) exposed **26 concrete, reproducible limitations** — including **7 Critical (P0)** bugs that silently break scientific accuracy, colorblind safety, typography, print readability, asset attribution, or Canva round-trip fidelity:

1. **Silent scientific/CVD gate bypass (`qa.py`):** Leaving `scientific_contract=None` lets a classic **Red/Green (`#DC2626` vs. `#16A34A`)** figure pass `run_qa` with **`0 errors`**, and **no layer colors or rendered composite pixels** are ever checked for CVD conflicts — only `style.palette_hex`.
2. **Broken scientific notation & identifiers (`rich_text.py`):** `'k_cat = 12 s^-1'` renders as **`k` + sub `c` + `at = 12 s` + super `-` + `1`** (`s⁻1`, NOT `s⁻¹`!), and `'ATP_synthase_F0'` corrupts into **`ATP` + sub `s` + `ynthase` + sub `F` + `0`**.
3. **Hard C++ crash on polymer molecules (`chem.py`):** `generate_molecule_3d_sdf("*OCC*")` (PEG repeat unit) crashes with a **fatal RDKit C++ `Invariant Violation: bad lower bound`**.
4. **Severe print-scale font collapse (Journal Editor audit):** `blind_tio2_carbon_v4` is authored on a `14 × 7 in` slide canvas, and `qa.py` checks `min_font_pt` on the *slide*. Shrinking it to *Nature Reviews*' `7.205 in` 2-column width (`51.5%`) turns a `9 pt` label into **`4.6 pt`** — illegal and unreadable in print.
5. **Broken provenance / incomplete `CREDITS.md` (`assets_lib.py`):** `blind_tio2_carbon_v4/exports/canva_bundle/CREDITS.md` lists **only 1 asset** (`Panel A Bare TiO2 Crystal`), silently omitting RDKit class motifs (because they were stamped via `unit_group`), ASE coordinates, PyMOL renders, `nom_biopolymer_bundle` (dropped by `seen_refs` key collision when `attribution=""`), and Canva AI disclosures.
6. **Benchmaxed keyword leakage (`schema.py`):** `_GREEN_KEYWORDS` literally contains `"f0"` (leaked from ATP synthase `ex1_2d_etc`), forcing any acoustics/physics/RF figure mentioning fundamental frequency `f0` onto `#FF00FF` magenta chroma.
7. **One-way Canva sync & WSL2↔Windows upload gap (`cli.py`, `pptx_export.py`, MCP):** Canva MCP `create-upload-url` rejects `.pptx` (`Unsupported file format PPTX`), the built-in browser resolves `browser_sandbox/uploads` under Windows (`C:\Users\kumar\...`) rather than WSL2 Linux paths, `qa.py` undercounts PPTX shapes (`2` estimated vs `4` actual for curved arrows), and there is **no pull/verify loop** after Stage 2 Canva edits to re-check `soul_targets[]` or CVD on the final Canva export.

> [!IMPORTANT]
> **Note on Teamwork Execution:** The `/teamwork` orchestrator (`6da9771f-4dd1-482d-aecc-ba60e0c07784`) created the SHA-256 baseline and spec before hitting a `RESOURCE_EXHAUSTED (429)` quota cap on parallel subagent fan-out. All live adversarial probes, code audits, SHA-256 preservation verification, and this combined v5 Plan were executed directly in this session using zero unverified claims.

---

## Part 1 — Multi-Role Adversarial Audit Findings

### 1.1 Scientific Domain Experts (Chemistry, Materials, Structural Biology, Physics, Biomedicine)

| ID | Sev | Finding | Concrete Reproducible Evidence |
| :--- | :---: | :--- | :--- |
| **LIM-01** | **P0** | **RDKit 3D conformer C++ crash on polymer/dummy-atom SMILES (`*`)** | Live probe `generate_molecule_3d_sdf("*OCC*", ...)` crashed with `RuntimeError: Invariant Violation — bad lower bound` (`BoundsMatrixBuilder.cpp:204`, `UFFTYPER: Unrecognized atom type: *_`). Same risk for any polymer repeat unit, R-group scaffold, or linker. |
| **LIM-02** | **P1** | **Organometallic / transition-metal geometry distortion in RDKit 3D** | Live probe `generate_molecule_3d_sdf("N.N.Cl[Pt]Cl", ...)` emitted `UFFTYPER: Unrecognized atom type: Pt6+2 (1)` and falls back silently without flagging geometry reliability in `MoleculeSpec` or `scientific_audit.md`. |
| **LIM-03** | **P1** | **No automated chemical-class vs. single-compound detector** | `blind_tio2_carbon_v4` initially stamped 6× `carbamazepine` to represent broad "trace micropollutants". The fix in v4.1 exists only as prose in `AGENTS.md`; `qa.py` cannot warn when a `unit_group` or `molecule` layer duplicates a single named drug/compound inside a generic-class caption. |
| **LIM-04** | **P1** | **Tiny offline SMILES table + no PubChem/ChEBI/OPSIN resolver** | `chem.py:COMMON_SMILES` holds only **16 hardcoded compounds** (mostly environmental pollutants + ATP/glucose). Any immunology, lipidomics, polymer, catalysis, or neuroscience prompt fails with `ValueError: not in offline lookup table`. |
| **LIM-05** | **P1** | **No multi-molecule reaction scheme / mechanism engine** | `chem.py` renders only single isolated molecules (`MolFromSmiles`), not balanced reactions (`MolFromSmarts`/RXN), stoichiometry validation, curved electron-pushing arrows, or formal charges/radical dots (`•OH` vs `[OH]` rendered identically as `HO` in probe!). |
| **LIM-06** | **P2** | **ASE `materials.py` limited to 3 materials (no general crystal/MOF/surface builders)** | Only `build_graphene_patch()`, `build_cnt()`, and `build_anatase_slab()` exist. Missing FCC/BCC/HCP metals, `ase.build.surface` arbitrary Miller-index `(hkl)` slab cutting, supercell/defect builders (oxygen vacancy `V_O`, dopants), perovskites, and CIF/POSCAR importers. (`build_anatase_slab` passed stoichiometry check: `O8Ti4`, `O:Ti=2.00`, `min_dist=1.934 Å`; `graphene_r2` `curve_radius=2.0` had `min_dist=1.403 Å`, 0 clashes.) |
| **LIM-07** | **P1** | **Structural biology inspector ignores nucleic acids, glycans, ligands, NMR ensembles, & missing `_entity.pdbx_description`** | `structbio.py` reads only `model = st[0]`, skips `biotite` despite its docstring mentioning `gemmi & biotite`, has no `.pdb` `COMPND`/`HEADER` fallback when mmCIF `_entity.pdbx_description` is absent, and gives no biological-assembly vs. asymmetric-unit warning (critical for multimeric cryo-EM/X-ray errors). |
| **LIM-08** | **P1** | **No scientific units / dimensional consistency / plot-data verification** | `run_plot_script()` (`renderers.py`) executes arbitrary matplotlib scripts with zero checks for axis labels, units, error-bar definitions (`SD`/`SEM`/`CI`), `n=` sample sizes, zero-baseline bar charts, or log-scale tick sanity. |

---

### 1.2 Design & Visual Communication Experts (Hands-On Element Drawing & Canva `DAHeivJj58Y` Inspection)

| ID | Sev | Finding | Concrete Reproducible Evidence |
| :--- | :---: | :--- | :--- |
| **LIM-09** | **P0** | **`rich_text.py` corrupts underscores, identifiers, and signed superscripts** | Live probe outputs:<br>• `'k_cat = 12 s^-1'` → `k` + sub `c` + `at = 12 s` + super `-` + `1` (`s⁻1` instead of `s⁻¹`!)<br>• `'ATP_synthase_F0'` → `ATP` + sub `s` + `ynthase` + sub `F` + `0`<br>• `'gene_alpha_1'` → `gene` + sub `a` + `lpha` + sub `1`.<br>Root cause: `rich_text.py:67-76` treats any `_x` or `^x` as a 1-char script token without requiring braces or whitespace/delimiter boundaries. |
| **LIM-10** | **P1** | **Composite preview ≠ Canva PPTX fidelity (drop shadows, gradients, fonts, DPI)** | • `compositor.py` renders preview at `scale_dpi = min(dpi, 200)` (`schema.py:445`) while PPTX uses exact `pt` sizes.<br>• `pptx_export.py` emits `<a:outerShdw>` and `<a:gradFill>` only on `vector_shape` (NOT on `text_label` pills or `raster_object`).<br>• Only `DejaVu Sans` is installed locally (no `Arial`/`Liberation Sans`/`Helvetica`), forcing an approximate `+8%` width hack in `qa.py:83` that still diverges from Canva's font metrics. |
| **LIM-11** | **P1** | **3D surface-wrapping & lighting realism relies on manual prompt luck** | In v4.0, the ASE 80-atom graphene ribbon looked like a flat decal floating on Panel B's crystal face until manually replaced with a Nano Banana edge-wrapped shell (`MAHeimMC264`) in v4.1. `scilayer` has no **silhouette/mask-constrained wrapping**, **projection compositing**, or **unified light-direction checker** across mixed PyMOL/Nano Banana/Canva AI assets. |
| **LIM-12** | **P1** | **Canva drops OOXML `<a:tailEnd>` on freeform curved paths + `nudge()` warps Bezier curves** | • Observed live on `DAHeivJj58Y`: Canva stripped arrowheads from curved PPTX freeforms (requiring our v4.1 `_add_arrowhead_poly` fix, which now leaves shaft + triangle as **2 ungrouped shapes** that break when dragged in Canva unless grouped in `<p:grpSp>`!).<br>• In `cli.py:255-265`, `nudge()` shifts `leader_from` and `leader_to` **but forgets `leader_control`**, visibly warping every curved arrow when nudged. |
| **LIM-13** | **P1** | **`harmonizer.py` ignores gradients, `rgb()`/`hsl()`, and clobbers RDKit heteroatom colors** | Live probe on `<linearGradient>` + `stroke="rgb(255,0,0)"` + `fill="#004E89"`:<br>• `stop-color="#FF55AA"` and `#00FF00` **remained unharmonized (`True True`)**.<br>• `stroke="rgb(255,0,0)"` **remained unharmonized (`True`)**.<br>• RDKit accessible heteroatom `#004E89` (N) was **overwritten (`preserved=False`)** because `_CPK_PRESERVE` only lists 11 hardcoded hexes (`harmonizer.py:13-18`). |
| **LIM-14** | **P2** | **Only 5 basic `vector_shape` primitives (`rect`, `rounded_rect`, `ellipse`, `diamond`, `hexagon`)** | No `brace`, `bracket`, `chevron`, `callout_bubble`, `cylinder`, `funnel`, `pathway_ribbon`, or `dashed_divider` — forcing hand-authored SVG workarounds for standard scientific diagrams. |

---

### 1.3 Workflow & Platform Architecture Experts (WSL2 ↔ Windows ↔ Canva MCP)

| ID | Sev | Finding | Concrete Reproducible Evidence |
| :--- | :---: | :--- | :--- |
| **LIM-15** | **P0** | **WSL2 ↔ Windows path mismatch + Canva MCP rejects `.pptx` uploads** | • Canva MCP `create-upload-url` returns **`Unsupported file format PPTX`** (media assets only: PNG/JPG/SVG/PDF).<br>• Built-in browser runs on Windows host (`C:\Users\kumar\...`), so `fileChooser.setFiles(["design.pptx"])` failed when staged at Linux `/home/k_pushpesh/.gemini/antigravity/brain/.../browser_sandbox/uploads/design.pptx`.<br>• Currently requires **manual user drag-and-drop** between Stage 1 and Stage 2. |
| **LIM-16** | **P1** | **No Stage 2 → Local round-trip verification (post-Canva drift blind spot)** | Once `DAHeivJj58Y` is polished inside Canva (Page 2), `scilayer` has **no command** to pull the exported Canva PNG/PDF/PPTX back into the job folder, re-run **pixel CVD checks**, diff **element positions/text**, or automatically tick verified `soul_targets[]` in `CREDITS.md`. |
| **LIM-17** | **P1** | **`versioning.py` drops `scientific_audit.md` and `canva_polish_notes.md` on snapshot/rollback** | Live probe on `snapshot_job()`: `MANAGED_SUBDIRS = ('raw','layers','scripts','svg','preview','exports')` (`versioning.py:13`). Results: **`scientific_audit.md preserved? False`**, **`canva_polish_notes.md preserved? False`**. Rolling back destroys audit rationale! |
| **LIM-18** | **P1** | **Canva AI (`generate-image` + `remove-background`) outputs aren't pulled back into local `layers/`** | On `DAHeivJj58Y`, the 3 luminous Canva AI light beams (`MAHeiilBMHQ`, `MAHeirjSkyw`, `MAHeijDDPW4`) live **only in Canva**. Local `jobs/blind_tio2_carbon_v4/exports/design.pptx` still contains older local SVG approximations — splitting truth between local repo and Canva cloud. |
| **LIM-19** | **P2** | **Hardcoded `PyMOL` script contract & no GPU/memory fallback guard** | `render_3d.py` passes JSON env vars, but there is no shared reusable `scilayer.pymol_helpers` module, forcing every job's `scripts/scene_3d.py` to re-implement studio lighting, XYZ bond cutoffs (`1.0–1.65 Å`), and Python-side CGO rotation. |

---

### 1.4 Code, QA, Accessibility & Reviewer Experts

| ID | Sev | Finding | Concrete Reproducible Evidence |
| :--- | :---: | :--- | :--- |
| **LIM-20** | **P0** | **`scientific_contract=None` silently disables ALL v4 integrity, CVD, whitespace & density gates** | Live probe with classic **Red/Green (`#DC2626` vs `#16A34A`)** palette and a `5.5 pt` `title` passed `run_qa()` with **`QA passed=True, errors=0`**. Six of the 7 preserved jobs (`demo_etc`, `demo_etc_v2_archive`, `demo_decompose`, `ex1_2d_etc`, `ex2_3d_atp_synthase`, `blind_tio2_carbon`) have **`scientific_contract=None`**. |
| **LIM-21** | **P0** | **CVD check tests only `style.palette_hex`, NOT actual layer colors or rendered pixels** | `qa.py:456` calls `check_palette_cvd(manifest.style.palette_hex, ...)`. A job can declare an Okabe-Ito `palette_hex` and still paint `#DC2626` red vs `#16A34A` green directly in `shape_fill_hex`, `leader_color_hex`, `text_style.color_hex`, SVGs, RDKit heteroatoms, or Nano Banana/Canva AI PNGs — zero errors raised! |
| **LIM-22** | **P0** | **Benchmaxed `"f0"` keyword inside `schema.py:_GREEN_KEYWORDS`** | `schema.py:48-66` literally includes `"f0"` (leaked from ATP synthase `ex1_2d_etc`). Any physics, signal-processing, acoustics, or RF figure mentioning fundamental frequency `f0` is silently forced to `#FF00FF` magenta chroma. |
| **LIM-23** | **P1** | **`qa.py` undercounts PPTX elements & misses text-vs-shape/arrow collisions** | • Live probe: `QA estimated_pptx_elements=2` vs **`ACTUAL pptx element_count=4`** for a single curved arrow with `leader_arrow="both"` (risking Canva's 1,400-element cap).<br>• Overlap check (`qa.py:372-383`) checks only `text_label × text_label` — completely blind to text colliding with `vector_shape` badges, arrows, molecules, or crystals (this exact bug occurred with `"UV (<387 nm)"` over the UV rays in Canva!).<br>• `LOW_WHITESPACE` only measures pixels near `bg_color_hex`, miscounting pale translucent panel tints, and `TEXT_TOO_SMALL` / `TEXT_DENSITY_HIGH` / `MISSING_STORY_FLOW` are warnings only. |

---

### 1.5 Journal Editors & Publication Production Experts

| ID | Sev | Finding | Concrete Reproducible Evidence |
| :--- | :---: | :--- | :--- |
| **LIM-24** | **P0** | **No print-scale effective font size calculation (`effective_print_pt`)** | `blind_tio2_carbon_v4` is `14 × 7 in`; *Nature Reviews* 2-column width is **`7.205 in`** (`51.5%` scale). `qa.py` checks raw slide `font_size_pt`, so a `9.0 pt` body label silently shrinks to **`4.6 pt`** in print — below *Nature Reviews*' `6.0 pt` hard floor! |
| **LIM-25** | **P0** | **`CREDITS.md` drops assets, mislabels AI art as `CC0`, & lacks journal AI-disclosure text** | Live inspection of `jobs/blind_tio2_carbon_v4/exports/canva_bundle/CREDITS.md`:<br>• Only lists **1** asset (`Panel A Bare TiO2 Crystal`).<br>• Drops `nom_biopolymer_bundle` (deduped away by `seen_refs` key `source|license|attribution` when `attribution=""`).<br>• Drops all 3 RDKit class motifs (`unit_group` skipped by `if layer.kind == "molecule"` check!).<br>• Drops ASE (`graphene_flat.xyz`, `cnt_6_6.xyz`), PyMOL (`ti_o_c_inset_3d`), and Canva AI (`MAHeiilBMHQ`, `MAHeirjSkyw`, `MAHeijDDPW4`).<br>• Tags Nano Banana images as `CC0` without journal-mandated **generative-AI disclosure text** (required by *Nature*, *Science*, *Cell Press*, *ACS*). |
| **LIM-26** | **P1** | **No pure-vector PDF / 300–600 DPI TIFF / EPS export & no WCAG contrast check** | Journals (*Nature*, *Science*, *Cell*, *ACS*, *PNAS*) require **TIFF/PDF/EPS** with 300–600 DPI rasters, embedded/outlined fonts, and crisp contrast — **not `.pptx`**. `scilayer` has no `pdf`/`tiff`/`eps` exporter, no `WCAG 4.5:1` / `3:1` luminance contrast check for text-on-fill, and only **7 cached journal profiles**. |

---

### 1.6 Inspiration Comparison: `push432/aesthetic-science` (Without Replicating)

From inspecting [`push432/aesthetic-science`](https://github.com/push432/aesthetic-science) (strictly as conceptual inspiration, not code duplication):

| Strength Observed in Reference | How `scilayer` v5 Should Adapt It (General & Domain-Agnostic) |
| :--- | :--- |
| **Strict style-pack isolation** (never mixes Nature airbrush & Science crisp black-badge geometry) | Introduce explicit `StylePack` locks (`aesthetic`, `typography`, `shape_rules`, `surface_rules`, `palette`) in `templates/style_packs/` so mixed sessions never blend conflicting editorial languages. |
| **Pure-vector PDF + 600 DPI print target** alongside Canva `.pptx` | Add pure-vector **PDF / SVG / 600 DPI PNG / TIFF** export target (`exports/figure_print.pdf`) directly from `scilayer` using ReportLab/Cairo/WeasyPrint-free `cairosvg` PDF backend (`cairosvg.svg2pdf` is already installed!). |
| **Chart candidate sheet** (`W3` Python/R statistical charts) | Support optional `render-plot --candidates` preview sheet (2–3 chart encodings side-by-side) before locking statistical panels. |
| **Companion multi-ratio layouts** (e.g., 1-col / 2-col / 4:5 outreach) | Support declarative `layout_variants` reflow presets in `manifest.json` rather than naive shrinking. |
| **Editorial prose pass** | Add a lightweight readability/conciseness linter in Stage 0/QA (flagging jargon walls, passive filler, inconsistent abbreviations/units). |

---

## Part 2 — Comprehensive `scilayer` v5 Architecture & Rectification Plan

All 5 non-negotiable user principles remain strictly enforced:
1. **100% domain-agnostic global rules** (zero chemistry/bio/materials hardcoding in core code or `AGENTS.md`).
2. **Untouchable scientific accuracy** (pause-on-error audit, locked `soul_targets[]`, class-vs-specific fidelity, exact scientific libraries).
3. **Minimalist single-glance storytelling** (generous whitespace, bold hierarchy, edge-wrapped 3D surfaces, explicit directional arrowheads).
4. **Hard CVD safety + redundant encoding** (deuteranopia, protanopia, tritanopia on **both** palette and rendered pixels).
5. **Two-step iterative local ↔ Canva workflow** (Draft 1 locally → Draft 2 actively upgraded with Canva AI/Elements → **Draft 2 pulled back & verified**).

### 2.1 Complete Limitation → Rectification Matrix

| Finding ID | Priority | Target Component(s) | Concrete v5 Engineering Design | Objective Verification Criterion |
| :--- | :---: | :--- | :--- | :--- |
| **LIM-01** | **P0** | `src/scilayer/chem.py` | Guard `generate_molecule_3d_sdf()` against `*` dummy atoms / polymers (return structured warning + clean 2D fallback instead of C++ crash; catch `RuntimeError`). | Unit test: `generate_molecule_3d_sdf("*OCC*")` never raises C++ invariant crash; returns clear diagnostic status. |
| **LIM-02** | **P1** | `src/scilayer/chem.py` | Detect unrecognized UFF atom types / transition metals; tag `geometry_confidence: "approximate"` in output JSON & auto-log an audit flag. | Unit test: `cisplatin` returns `geometry_confidence="approximate"` and warning list. |
| **LIM-03** | **P1** | `src/scilayer/qa.py`, `schema.py` | Add `CLASS_OVER_SPECIFICATION` warning when a `unit_group` has `len(unit_variants) <= 1` and its caption/name uses generic plural class words (`class`, `motifs`, `pollutants`, `ligands`, `species`, `derivatives`, `analogues`). | Test manifest with plural class label + single named compound emits `CLASS_OVER_SPECIFICATION`. |
| **LIM-04** | **P1** | `src/scilayer/chem.py` | Add optional cached **PubChem / OPSIN REST resolver** (`~/.cache/scilayer/smiles_cache.json`) with offline fallback (keeps zero-network unit tests fast). | CLI `scilayer render-mol --name aspirin` resolves online once and hits local cache offline. |
| **LIM-05** | **P1** | `src/scilayer/chem.py` | Add `render_reaction_2d()` (RDKit `ReactionFromSmarts` + arrow + stoichiometry balance check) and radical-dot glyph rendering (`•OH` vs `HO`). | Test: `render_reaction_2d` emits transparent reaction SVG+PNG and validates atom balance. |
| **LIM-06** | **P2** | `src/scilayer/materials.py` | Add general `build_crystal_surface(symbol, crystal_structure, miller, layers)`, `build_supercell_with_defect()`, and `load_cif_or_poscar()` builders wrapping ASE cleanly. | Tests: build FCC `Au(111)`, BCC `Fe(110)`, and doped `TiO2` slab with verified stoichiometry & zero clashes. |
| **LIM-07** | **P1** | `src/scilayer/structbio.py` | Add `.pdb` `COMPND`/`HEADER` parser fallback, `model` selector, nucleic-acid/glycan/ligand summary, biological-assembly warning, and `biotite` chain SASA/interface helper. | Tests cover synthetic PDB (no mmCIF) + multi-model NMR + DNA/RNA chain detection. |
| **LIM-08** | **P1** | `src/scilayer/qa.py`, `renderers.py` | Add `PlotMeta` sidecar JSON check (`axes_labeled`, `units_present`, `n_reported`, `error_bar_type`) for `code_plot` layers. | Missing `units_present` or `error_bar_type` triggers `PLOT_META_INCOMPLETE` warning. |
| **LIM-09** | **P0** | `src/scilayer/rich_text.py` | Require **braces** for multi-char scripts (`_{cat}`, `^{-1}`) and only parse unbraced `_x`/`^x` when preceded by a single chemical symbol or digit/closing paren AND followed by whitespace/punctuation/end-of-line (never inside `ATP_synthase_F0` or `s^-1`!). Add unit handling for `^-1`, `^2+`, `^2-`. | All 6 regression strings pass exact span assertions (`s^-1` → super `−1`, `ATP_synthase_F0` → literal underscores, `k_cat` → literal or `k_{cat}` → sub `cat`). |
| **LIM-10** | **P1** | `compositor.py`, `pptx_export.py`, `env.py` | Extend `<a:outerShdw>`/`<a:gradFill>` parity to text pills; install/recommend `fonts-liberation` (`Liberation Sans` is metric-identical to Arial) and warn in `doctor` when missing; render preview at configurable scale (`--preview-dpi`). | Visual diff between preview and LibreOffice/Canva PPTX render within `≤ 2 px` text-box height. |
| **LIM-11** | **P1** | `src/scilayer/render_3d.py`, `image_ops.py` | Add **mask-constrained projection / edge-wrap helper** (`wrap_surface_overlay(core_alpha, overlay_rgba, coverage=0.5)`) + shared `lighting_vector` metadata check across `render_3d` & AI assets. | Test produces clean ~50% silhouette-hugging overlay with zero floating outer spill. |
| **LIM-12** | **P1** | `src/scilayer/exporters/pptx_export.py`, `cli.py` | • Wrap curved Bezier shaft + explicit filled triangle arrowhead(s) inside a **`<p:grpSp>` group** so Canva drags them as one unit!<br>• Fix `cli.py:nudge()` to translate **`leader_control`** alongside `leader_from`/`leader_to`. | Unit tests verify `<p:grpSp>` contains curved shaft + arrowheads, and `nudge()` preserves Bezier curvature exactly. |
| **LIM-13** | **P1** | `src/scilayer/harmonizer.py` | Parse `stop-color`, `rgb()`, `rgba()`, `hsl()`, and `fill:url(#id)` references; expand `_CPK_PRESERVE` to read actual RDKit palette colors or skip `molecule`-tagged SVGs cleanly via `data-role="cpk"`. | Test: gradient `<stop>` & `rgb()` get harmonized while `data-role="cpk"` heteroatoms stay intact. |
| **LIM-14** | **P2** | `schema.py`, `compositor.py`, `pptx_export.py` | Add native primitives: `brace`, `bracket`, `chevron`, `cylinder`, `callout`, `divider`. | All new shapes render identically in `compositor.py` and `pptx_export.py`. |
| **LIM-15** | **P0** | `cli.py`, `exporters/bundle_export.py`, `AGENTS.md` | **WSL2 ↔ Windows bridge:** Add `scilayer export --stage-canva` generating: (1) Windows UNC path copy helper (`wslpath -w`), (2) optional **Canva-importable layered PDF** (`exports/canva_layered.pdf` via `cairosvg.svg2pdf` / ReportLab, since Canva MCP accepts PDFs or direct PNGs!), and (3) automatic copy to detected Windows `%USERPROFILE%\.gemini\antigravity\brain\<conv>\browser_sandbox\uploads\` when running under WSL2. | `scilayer export --stage-canva` prints verified Windows path + produces valid layered PDF. |
| **LIM-16** | **P1** | `cli.py`, `cvd.py`, `qa.py` | Add **`scilayer verify-canva <job_id> --file <exported_png_or_pdf>`** command: runs pixel-level CVD simulation grid, checks contrast/whitespace, displays side-by-side Draft 1 vs Canva Draft 2 diff, and generates a sign-off checklist updating `CREDITS.md`. | End-to-end test on a synthetic Draft 2 PNG emits `preview/draft1_vs_draft2.png` + `preview/cvd_draft2.png`. |
| **LIM-17** | **P1** | `src/scilayer/versioning.py` | Add `MANAGED_FILES = ("manifest.json", "journal_profile.json", "scientific_audit.md", "canva_polish_notes.md")` to `snapshot_job()` and `rollback_job()`. | Unit test: both `.md` files survive snapshot → edit → rollback intact. |
| **LIM-18** | **P1** | `cli.py`, `assets_lib.py` | Add `scilayer sync-canva-assets <job_id>` recording Canva AI `mediaId` + URLs in `manifest.json` (`asset_ref`) and downloading local archive copies (via Canva export/URL) so the repo stays self-contained. | `CREDITS.md` lists every Canva AI asset ID + license/AI disclosure. |
| **LIM-19** | **P2** | `src/scilayer/pymol_helpers.py` | Extract reusable PyMOL helpers (`setup_studio()`, `render_xyz_cgo()`, `python_rotate_pts()`, `bond_graph_cutoff()`) so job scripts stay concise & consistent. | `ex2` and `blind_tio2_carbon_v4`-style test runs cleanly importing `scilayer.pymol_helpers`. |
| **LIM-20** | **P0** | `src/scilayer/qa.py` | Require `scientific_contract` (or explicit `--legacy-no-contract` flag) in `qa.py`; promote `TEXT_TOO_SMALL` (for `title`/`panel_header`) and `CVD_CONFLICT` to **hard errors**. Run CVD check even when `scientific_contract` is absent. | Test: Red/Green manifest with `scientific_contract=None` **FAILS** `run_qa()` with `CVD_CONFLICT`. |
| **LIM-21** | **P0** | `src/scilayer/qa.py`, `src/scilayer/cvd.py` | Collect **ALL** hex colors used across `shape_fill_hex`, `shape_stroke_hex`, `leader_color_hex`, `text_style.color_hex`, `style.palette_hex`, and **sample dominant chromatic clusters from `preview/composite.png`** (k-means / quantized bins) to catch unharmonized SVG/PNG red-green collisions! | Test: Okabe-Ito `palette_hex` with hidden `#DC2626` vs `#16A34A` shapes **FAILS** `run_qa()`. |
| **LIM-22** | **P0** | `src/scilayer/schema.py` | Remove `"f0"` (and audit all domain-specific keywords) from `_GREEN_KEYWORDS`; keep only genuine color/optical-hue terms. | Test: `is_green_subject("Resonant frequency f0 = 440 Hz")` returns `False`. |
| **LIM-23** | **P1** | `src/scilayer/qa.py` | • Share a single `count_pptx_elements(layer)` helper between `qa.py` and `pptx_export.py` (guaranteed exact match!).<br>• Add `TEXT_ELEMENT_OVERLAP` check comparing `text_label` bboxes against high-alpha regions of underlying `vector_svg`/`raster_object`/`render_3d` layers.<br>• Upgrade `LOW_WHITESPACE` to measure **visual ink density** (edge/chroma/dark-text coverage), not pure `#FFFFFF` distance. | Test: `QA estimated_pptx_elements == export_pptx()["element_count"]` identically across all layer kinds; overlapping label over UV ray triggers warning. |
| **LIM-24** | **P0** | `src/scilayer/qa.py`, `journal.py` | Compute **`effective_print_pt = font_size_pt * (journal.width_2col_in / manifest.width_in)`** (and `1col` check if requested) and raise `JOURNAL_PRINT_FONT_TOO_SMALL` error when below `journal.min_font_pt`. | Test: `9.0 pt` label on `14 in` slide targeting `Nature Reviews` (`7.205 in`) fails with `effective_print_pt=4.6 < 6.0`. |
| **LIM-25** | **P0** | `src/scilayer/assets_lib.py` | Fix `generate_credits_md()` to:<br>1. Deduplicate on `(asset_id, source, license, attribution)` instead of dropping empty attributions.<br>2. Collect provenance from `unit_group` variants, `molecule`, `ase`, `pymol`, `nano_banana`, and `canva_ai` layers.<br>3. Replace `CC0` default on AI-generated art with **`AI-generated (disclosure required)`** + emit a copy-paste **Journal Generative-AI Disclosure Statement**. | Test: `blind_tio2_carbon_v4`-style manifest emits ALL sources (TiO₂, NOM, wrapped carbon, RDKit motifs, ASE, PyMOL, Canva AI) + AI disclosure block. |
| **LIM-26** | **P1** | `src/scilayer/exporters/print_export.py`, `qa.py`, `templates/` | • Add **pure-vector PDF** (`exports/figure_print.pdf`) + **600 DPI TIFF/PNG** exporter using installed `cairosvg` + Pillow (no Node.js/Adobe required!).<br>• Add **WCAG 2.1 contrast ratio check** (`>= 4.5:1` body, `>= 3.0:1` large text/badges) in `qa.py`.<br>• Expand `templates/journal_profiles.json` with `style_pack` isolation tokens (inspired by `aesthetic-science`). | Export produces valid multi-DPI TIFF + vector PDF; low-contrast pale-amber-on-white text fails `WCAG_CONTRAST_LOW`. |
| **LIM-27** | **P1** | `src/scilayer/assets_lib.py`, `src/scilayer/cli.py`, `AGENTS.md`, `SKILL.md` | **Library-First Open-Source Graphics Hub:** Expand `assets_lib/` beyond its current **2 assets** with automated bulk syncers (`BioIcons`, `Health Icons`, `Reactome` SVG archive) + `scilayer asset import-dir <folder>` (for manual downloads from `NIH BioArt Source`, `SciDraw`, `SwissBioPics`, `PaperClaw`, `Servier`, `Togo Picture Gallery`, `PhyloPic`). Enforce strict routing order: **(1) local `assets_lib/` search → (2) exact domain library (`rdkit`/`ase`/`pymol`/`matplotlib`) → (3) AI generation (Nano Banana / Canva AI) only as last resort**. | `scilayer doctor` reports ≥ 150 indexed open-source assets across chem/bio/lab/clinical; `scilayer asset import-dir` bulk-sanitizes & indexes a folder of SVGs with license metadata. |

---

### 2.3 Open-Source Scientific Graphics Library & Library-First Acquisition Plan

Currently `assets_lib/index.sqlite` contains **only 2 locally generated PNGs** (`tio2_anatase_crystal`, `nom_biopolymer_bundle`) — forcing unnecessary AI generation for standard chemistry glassware, cells, organelles, bacteria, clinical symbols, and lab apparatus.

#### Verified Open-Source Collections (Chemistry, Biology, Lab, Clinical, Materials)

| Collection | Primary Scope | Format | License | Access / Bulk Sync Method |
| :--- | :--- | :--- | :--- | :--- |
| **[BioIcons](https://bioicons.com/)** (`duerrsimon/bioicons`) | Chemistry, lab apparatus, cell lines, nucleic acids, microbiology | SVG | Mixed (`CC0` / `MIT` / `CC-BY`) | **Automated:** GitHub `icons.json` + raw SVGs (`scilayer asset sync-bioicons`) |
| **[Health Icons](https://healthicons.org/)** | Clinical, medical, public health, humanitarian symbols | SVG / PNG | **`CC0` (Public Domain)** | **Automated:** Public GitHub SVG repo (`scilayer asset sync-healthicons`) |
| **[Reactome Icon Library](https://reactome.org/)** | Signaling pathways, biochemical reactions, cellular icons | SVG / PNG | `CC BY 4.0` (credit required) | **Bulk Archive:** Downloadable ZIP → `scilayer asset import-dir` |
| **[NIH NIAID BioArt Source](https://bioart.niaid.nih.gov/)** | 2,000+ biomedical, molecular, virus, immune, lab vectors | SVG / AI / EPS / PNG | **Public Domain** (U.S. Gov; cite appreciated) | **Manual/Curated:** No public API or bulk ZIP → `scilayer asset import-dir` |
| **[PaperClaw](https://paperclaw.org/)** | Biology, chemistry, AI/ML architecture icons | SVG / PNG | **`CC0` (Public Domain)** | **Curated:** Download SVGs → `scilayer asset import-dir` |
| **[SciDraw](https://scidraw.io/)** | Cells, model organisms, lab equipment, molecular sketches | SVG | `CC-BY 4.0` / `CC0` (Zenodo DOI) | **Curated:** Download SVGs with DOI → `scilayer asset import-dir --doi` |
| **[SwissBioPics](https://www.swissbiopics.org/)** | Subcellular & organelle maps across all kingdoms of life | SVG | `CC BY 4.0` (credit required) | **Curated:** Download SVGs → `scilayer asset import-dir` |
| **[Servier Medical Art (SMART)](https://smart.servier.com/)** | Medical, cellular, pharmacology illustrations | PPT / Image / SVG | `CC BY 3.0` (credit required) | **Curated / Via BioIcons:** Partially mirrored in BioIcons; PPT/SVG pack via `import-dir` |
| **[DBCLS Togo Picture Gallery](https://togotv.dbcls.jp/)** | Anatomy, botany, organisms, lab workflows | Vector / Raster | `CC BY 4.0` (`© DBCLS TogoTV`) | **Curated:** Download → `scilayer asset import-dir` |
| **[PhyloPic](https://www.phylopic.org/)** | Organism & phylogenetic tree silhouettes | SVG | `CC0` / `CC-BY` | **Curated / API:** Download SVGs → `scilayer asset import-dir` |

#### Strict 3-Tier Library-First Asset Routing Rule (Enforced in `AGENTS.md` & `SKILL.md`)
1. **Tier 1 — Local Open-Source Library (`assets_lib/`):** Always run `scilayer asset search "<concept>"` first. Reuse existing CC0/PD/CC-BY SVGs, harmonize fills/strokes to the job's `StylePack`, and auto-record exact attribution/DOI in `CREDITS.md`.
2. **Tier 2 — Exact Scientific Code Libraries:** If an asset requires quantitative/structural truth (molecules, reactions, crystal lattices, proteins, spectra, plots), generate programmatically via `rdkit`, `ase`, `gemmi`/`biotite`/`pymol`, or `matplotlib`/`scipy`/`seaborn`.
3. **Tier 3 — AI Generation (Last Resort Only):** Invoke **Nano Banana** or **Canva AI (`generate-image` + `remove-background`)** **only** when neither `assets_lib/` nor exact domain libraries cover the bespoke editorial visual — and auto-flag it as **`AI-generated (disclosure required)`** in `CREDITS.md`.

*(Note: Never scrape copyrighted BioRender icons or circumvent site rate limits/terms.)*

---

### 2.2 Phased Implementation Roadmap (Non-Destructive)

1. **Phase 1 — P0 Correctness & Safety Hardening (Highest ROI, ~1–2 sessions)**
   - Fix `rich_text.py` (`LIM-09`), remove `"f0"` from `schema.py` (`LIM-22`), guard RDKit 3D dummy atoms (`LIM-01`), fix `nudge()` + `<p:grpSp>` curved arrowheads (`LIM-12`), fix `versioning.py` audit/notes preservation (`LIM-17`), and unify `count_pptx_elements()` (`LIM-23`).
2. **Phase 2 — Universal QA, Pixel-CVD & Journal-Editor Gates**
   - Enforce CVD on **actual layer colors + composite pixels** even without `scientific_contract` (`LIM-20`, `LIM-21`), add `effective_print_pt` (`LIM-24`), `WCAG` contrast check (`LIM-26`), `TEXT_ELEMENT_OVERLAP`, `CLASS_OVER_SPECIFICATION` (`LIM-03`), and complete `CREDITS.md` + AI disclosure (`LIM-25`).
3. **Phase 3 — Scientific-Accuracy & Harmonizer Expansion (Cross-Domain)**
   - Expand `chem.py` (PubChem/OPSIN cache, reactions, metal warning — `LIM-02`, `LIM-04`, `LIM-05`), `materials.py` (general `hkl` surfaces, defects, CIF loader — `LIM-06`), `structbio.py` (PDB fallback, NMR/NA/bio-assembly — `LIM-07`), `harmonizer.py` (gradients, `rgb()`, CPK protection — `LIM-13`), and `pymol_helpers.py` (`LIM-19`).
4. **Phase 4 — Print-Grade Vector Export & Style-Pack Isolation (Inspired by `aesthetic-science`)**
   - Add pure-vector **PDF + 600 DPI TIFF** export (`LIM-26`), isolated `StylePack` configs (no mixed visual languages), native diagram primitives (`LIM-14`), and `wrap_surface_overlay()` (`LIM-11`).
5. **Phase 5 — Seamless WSL2 ↔ Canva Round-Trip & Cross-Domain Benchmark Suite**
   - Add `scilayer export --stage-canva` (WSL→Windows bridge + Canva-safe layered PDF — `LIM-15`), `scilayer verify-canva` (`LIM-16`), and `scilayer sync-canva-assets` (`LIM-18`).
   - Run **4 brand-new blind cross-domain validation jobs** (never touching the 7 preserved jobs):
     1. *Neuroscience:* Voltage-gated ion channel patch-clamp figure + electrophysiology trace (`code_plot` + `unit_group` + `biotite`/`pymol`).
     2. *Physics/Acoustics:* Resonant frequency `f0 = 440 Hz` interferometer + wave diagram (proving zero `"f0"` chroma bug!).
     3. *Organometallic / Polymer Chemistry:* Cisplatin / PEG reaction mechanism (`chem.py` metal warning + dummy-atom safe fallback + balanced reaction).
     4. *Clinical / Epidemiology:* Multi-arm survival/efficacy chart + editorial abstract (testing `effective_print_pt`, WCAG contrast, AI disclosure, and pure-vector PDF).

---

## Preservation Checksum Proof

Verified immediately before publishing this document against `/home/k_pushpesh/.gemini/antigravity/scratch/teamwork/6da9771f-4dd1-482d-aecc-ba60e0c07784/.agents/teamwork/orchestrator/preserved_jobs_baseline.sha256`:

- **Total files checked:** `412` across `demo_etc`, `demo_etc_v2_archive`, `demo_decompose`, `ex1_2d_etc`, `ex2_3d_atp_synthase`, `blind_tio2_carbon`, `blind_tio2_carbon_v4`
- **Result:** `412/412 OK` (`EXIT=0`, zero modifications, zero deletions)
