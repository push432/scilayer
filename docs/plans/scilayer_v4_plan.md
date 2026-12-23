# `scilayer` v4 — Scientific Accuracy, Asset Harmony, High Contrast & 2-Step Canva Polish

## Goal Description

Upgrade `scilayer` from v3 to **v4** while keeping **v3 locked safely behind a `git` tag (`v3.0-stable`) and untouched job folders**. Directly resolves every gap surfaced during the blind stress test of `jobs/blind_tio2_carbon/`:

1. **Realistic, scientifically accurate representations** — integrate **`rdkit`** (real 2D/3D molecules from SMILES/name), **`ase`** (real crystal lattices, anatase TiO₂ facets, graphene, CNTs), **`biotite` + `gemmi` + `biopython`** (fast NumPy-backed 3D spatial structural biology), and **`scipy`**, alongside existing **`pymol`** (v3.1.0) and **`matplotlib`**.
2. **Reusable open-source, non-copyrighted asset library (`assets_lib/`)** — cache CC0 / Public Domain / CC-BY SVG components locally (BioIcons GitHub, **NIAID NIH BioArt Source**, Servier Medical Art, SciDraw, Reactome, PhyloPic) with SQLite/JSON metadata, search CLI, and automatic **`CREDITS.md`** attribution inside every job.
3. **Visual harmony across mixed sources (`harmonizer.py`)** — normalize fetched SVGs (recolor fills/strokes, unify stroke widths) and pass identical style tokens into `rdkit`, `ase`, `pymol`, `matplotlib`, and Nano Banana so the final design looks **cohesive and bespoke**, never pasted together.
4. **Contrast, depth & readable text scale** — enforce canvas-relative minimum font sizes (`body ≥ 10–11 pt`, `heading ≥ 14–16 pt`, `title ≥ 24–28 pt` on `14 × 7 in`), subtle panel background tints, soft OOXML card drop shadows (`<a:outerShdw>`), richer saturated contrast, and bold gradient/layered beams.
5. **True 2-step iterative Canva workflow** — **Draft 1** built locally with scientific accuracy → **Draft 2** imported into **Canva** (hybrid: **Canva MCP plugin** + **browser subagent** on Canva.com) to inspect/swap library assets, apply Canva shadows/effects/Magic polish, and export the final draft.
6. **Universal, domain-agnostic scientific-communication guardrails (ZERO benchmaxing!)** — no domain-specific hardcoding anywhere in core rules/code/QA:
   - **Scientific Integrity Audit & Pause-on-Error:** Even if the user's input prompt or reference image contains a factual error, wrong formula/stoichiometry, or misleading mechanism, pause & flag it in `scientific_audit.md` and ask before generating.
   - **Locked Soul Targets (`scientific_contract.soul_targets[]`):** Identify and record the core high-impact scientific claims/elements that define the figure — QA blocks deleting/hiding/dropping them across both Draft 1 and Canva Draft 2!
   - **Hard Colorblind-Safety (CVD) Gate:** Simulate **deuteranopia, protanopia, and tritanopia** mathematically on palette & key series; **FAIL `CVD_CONFLICT`** if contrasting colors collapse below perceptual threshold, and require redundant encoding (shape / dash / icon / label — never color alone).
   - **Minimalism & Single-Glance Storytelling:** Require a 1-sentence `story_flow` (`entry → transformation → outcome`) + universal quantitative QA checks (whitespace ratio, text clutter, reading-path clarity).

---

## Safe v3 Fallback Checkpoint (Step 0 — Before Any v4 Edit)

> [!IMPORTANT]
> Nothing from v1, v2, or v3 will be deleted or overwritten:
> 1. Initialize a local `git` repository inside `/home/k_pushpesh/.gemini/antigravity/scratch/scilayer/` with `.gitignore` (excluding `.venv/`, `.env`, `node_modules/`, large caches).
> 2. Commit the current working v3 state (51/51 tests passing) and tag it **`v3.0-stable`**.
> 3. Leave `jobs/demo_etc/`, `jobs/demo_etc_v2_archive/`, `jobs/demo_decompose/`, `jobs/ex1_2d_etc/`, `jobs/ex2_3d_atp_synthase/`, and `jobs/blind_tio2_carbon/` **completely untouched**.
> 4. Verify v4 inside a brand-new job folder: **`jobs/blind_tio2_carbon_v4/`**.

---

## Research Summary: Libraries & Open-Source Repositories

### 1. Scientific Accuracy Python Stack (6 GB VRAM & CPU-Safe)

| Domain | Library | Role in `scilayer` v4 |
| :--- | :--- | :--- |
| **Small Molecules (2D & 3D)** | **`rdkit`** | Exact Kekulé/aromatic 2D SVG & transparent PNG depictions (`rdMolDraw2DSVG`) + 3D ETKDG/MMFF conformers (`.sdf`/`.pdb`) piped directly into PyMOL! Replaces hand-coded hexagon approximations. |
| **Materials & Nanostructures** | **`ase`** | Exact atomic lattices for **anatase TiO₂**, **graphene sheets**, **carbon nanotubes (`ase.build.nanotube`)**, and **faceted Wulff/truncated nanoparticles** exported directly as `.xyz`/`.pdb` for PyMOL 3D ray-tracing! |
| **Structural Biology (3D Spatial)** | **`biotite` + `gemmi` + `biopython`** | Fast NumPy-backed mmCIF/PDB/BinaryCIF parsing (`biotite`), ultra-fast crystallographic assemblies/grids (`gemmi`), and sequence/Entrez/UniProt integration (`biopython`) feeding clean chain selections and spatial contact metrics into PyMOL & `manifest.json`. |
| **Numeric / Physics / Fields** | **`scipy` + `matplotlib`** | Smooth contours, splines, spectroscopy peaks, energy bands, and high-DPI transparent plots. |
| **3D Ray-Tracing** | **`pymol` v3.1.0** *(already installed)* | Locked-camera per-subunit transparent RGBA rendering of PDB/ASE/RDKit 3D structures. |

### 2. Open-Source Non-Copyrighted Asset Repositories

| Repository | License | Access Method | Notes |
| :--- | :--- | :--- | :--- |
| **BioIcons** (`github.com/duerrsimon/bioicons`) | CC0 / CC-BY / MIT *(per icon)* | GitHub repo / REST catalog index | Thousands of clean biology, chemistry, lab, and ML SVGs (includes Servier & TogoTV subsets). |
| **NIAID NIH BioArt Source** (`bioart.niaid.nih.gov`) | Public Domain *(U.S. Gov work; credit appreciated)* | Browser / manual import into `assets_lib/` | No official public REST API or bulk GitHub repo. High-polish biomedical SVGs/AI/EPS/PNG; v4 provides `scilayer asset import` to register downloaded packs cleanly with metadata & credit. |
| **Servier Medical Art (SMART)** | CC BY 3.0 *(credit required)* | Via BioIcons or direct import | Classic cellular/anatomical editorial vectors; auto-logged in `CREDITS.md`. |
| **SciDraw** (`scidraw.io`) | CC-BY *(per drawing)* | Search / import | Peer-reviewed scientific setups, organisms, lab equipment. |
| **Reactome Icon Library** | CC-BY 4.0 | Direct SVG import / cache | Standardized pathway, receptor, and signaling icons. |
| **PhyloPic** (`phylopic.org`) | CC0 / CC-BY *(per silhouette)* | Public API / cache | Organism & species silhouettes. |

*(Note: Proprietary **BioRender** icons are NOT scraped or redistributed; if a user holds an active BioRender export license and drops their own licensed SVG/PNG into `scilayer asset import --license custom`, the library handles it cleanly with proper tagging.)*

---

## User Review Required

> [!IMPORTANT]
> **Optional dependency installs:**
> We will add new optional extras to `pyproject.toml`:
> - `chem = ["rdkit>=2024.3"]`
> - `materials = ["ase>=3.23", "scipy>=1.13"]`
> - `structbio = ["biotite>=1.0", "gemmi>=0.6.7", "biopython>=1.84"]`
> - `sci = ["rdkit>=2024.3", "ase>=3.23", "scipy>=1.13", "biotite>=1.0", "gemmi>=0.6.7", "biopython>=1.84"]`
>
> All are pure CPU wheel installs — safe for your **6 GB VRAM GPU** with zero PyTorch bloat!

> [!NOTE]
> **Canva Stage 2 Hybrid Setup:**
> To enable structured Canva MCP imports/edits alongside browser UI polishing on `canva.com`, install the **Canva plugin** (`antigravity-plugins-partners/plugin/canva`) from the Marketplace card provided in chat. If you choose not to install it yet, Stage 2 still runs seamlessly via the **browser subagent** uploading `exports/design.pptx` into Canva directly!

---

## Proposed Changes

### 1. Local Scientific Asset Library & Attribution (`src/scilayer/assets_lib.py`)

#### [NEW] `src/scilayer/assets_lib.py`
Stores reusable open-source components at `/home/k_pushpesh/.gemini/antigravity/scratch/scilayer/assets_lib/` backed by a tiny zero-server SQLite index (`assets_lib/index.sqlite`):
- Schema columns: `id`, `name`, `domain` (`biology | chemistry | materials | lab | anatomy | icons`), `tags`, `source`, `license` (`CC0 | Public Domain | CC-BY-3.0 | CC-BY-4.0 | MIT`), `attribution`, `source_url`, `file_path`, `format` (`svg | png | pdb | sdf`), `added_at`.
- **`search_assets(query, domain=None, license_filter=None)`** — fast local tag/keyword/token search (no external vector DB server needed!).
- **`import_local_asset(src_path, meta)`** — registers NIH BioArt Source downloads, SciDraw SVGs, Reactome icons, etc., sanitizes SVGs to SVG 1.1, and indexes them permanently for reuse across *all* future jobs.
- **`sync_bioicons_subset(categories, max_per_category=30)`** — optionally fetches a curated, license-verified subset from the open BioIcons GitHub repo into `assets_lib/bioicons/` (offline-safe: skips cleanly if network unavailable, caches forever once fetched).
- **`generate_credits_md(manifest, job_dir)`** — emits `exports/canva_bundle/CREDITS.md` documenting every non-CC0/public-domain library icon, PDB ID, and chemical source automatically!

---

### 2. Design Harmony / Style-Token Harmonizer (`src/scilayer/harmonizer.py`)

#### [NEW] `src/scilayer/harmonizer.py`
Solves the "pasted-from-everywhere" problem so every component (library SVG, RDKit molecule, ASE crystal, PyMOL 3D protein, matplotlib chart, Nano Banana art) shares ONE unified editorial voice:
- **`harmonize_svg(svg_text, style_guide, stroke_scale=1.0)`**:
  - Maps arbitrary fills into the nearest tonal hue of `manifest.style.palette_hex` (optionally preserving chemical CPK semantics for O/N/Cl/S when `preserve_cpk=True`).
  - Normalizes `stroke` color to `style_guide.stroke_color_hex` and normalizes `stroke-width` into a tight visual band so thin/fat icon outlines match!
- **`build_rdkit_draw_options(style_guide)`**: configures RDKit bond line width, dark slate stroke color, transparent background, aromatic ring clarity, and custom atom palette.
- **`build_pymol_style_header(style_guide)`**: shared ambient/direct/specular/shininess + palette hex definitions so every 3D crystal, molecule, and protein renders under identical studio lighting!
- **`build_nano_banana_style_block(style_guide)`**: standardized aesthetic, lighting, outline thickness, and palette prompt suffix.

---

### 3. Accurate Chemistry, Materials & Structural Biology Generators

#### [NEW] `src/scilayer/chem.py` (`rdkit`)
- `render_molecule_2d(smiles_or_name, out_svg, out_png, style_guide, width_px=900, height_px=600, preserve_cpk=True)`:
  - Resolves SMILES directly (plus a small offline common-pollutant lookup table: e.g., `naphthalene`, `bisphenol_a`, `caffeine`, `ibuprofen`, `tetracycline`, `phenol`, `carbamazepine`, `pfoa`, `atrazine`, `glucose`, `atp`, `adp`).
  - Uses `rdMolDraw2DSVG` for **publication-accurate 2D skeletal structures** with transparent backgrounds, crisp aromaticity, and harmonized stroke color/thickness — then rasterizes high-DPI PNG via `cairosvg`.
- `generate_molecule_3d_sdf(smiles, out_sdf)`:
  - Uses RDKit **ETKDGv3** + **MMFF94** force-field optimization to produce accurate 3D conformers ready for PyMOL ray-tracing!

#### [NEW] `src/scilayer/materials.py` (`ase`)
- Helpers generating real atomic coordinates (`.xyz` / `.pdb`) for headless PyMOL 3D ray-tracing:
  - `build_graphene_patch(nx, ny, curve_radius=None)` — real hexagonal sp² carbon lattice (flat OR curved cylindrical wrap!)
  - `build_cnt(n, m, length_repeat)` — real single-walled carbon nanotube (`ase.build.nanotube`)
  - `build_anatase_slab()` / `build_porous_carbon_cube()` — real crystal unit-cell / porous lattice structures!

#### [NEW] `src/scilayer/structbio.py` (`biotite` + `gemmi` + `biopython`)
- Fast unified macromolecular inspector (`inspect_structure(cif_or_pdb_path)`):
  - Uses `gemmi` (ultra-fast C++ parser) or `biotite` (NumPy `AtomArray`) to extract chains, polymer types, entity names, atom counts, ligand HETATMs, centers of mass, and principal axes.
  - Feeds **accurate automated subunit splitting** (`chain_map.json`) directly into PyMOL `render_3d` scripts — eliminating fragile regex mmCIF parsing like we had to do manually in v3!

---

### 4. High-Contrast Visual Hierarchy, Dynamic Font Scaling & OOXML Shadows

#### [MODIFY] `src/scilayer/schema.py`
- Add `visual_mode: Literal["high_contrast_abstract", "flat_print"] = "high_contrast_abstract"` on `StyleGuide`
- Add `shadow: bool = False`, `shadow_opacity: float = 0.22`, `shadow_blur_pt: float = 6.0`, `shadow_offset_pt: float = 2.5` on `LayerSpec` (cards, crystals, badges, callout circles!)
- Add `role: Optional[Literal["title", "panel_header", "heading", "body", "caption", "micro"]] = None` on `TextStyle` for dynamic font-size QA!
- Add `molecule` layer kind (`MoleculeSpec`: `smiles`, `name`, `dim: "2d"|"3d"`, `preserve_cpk`) and `asset_ref` field on `LayerSpec` (tracks license/source for `CREDITS.md`).
- Add `shape_gradient_end_hex: Optional[str] = None` + `shape_gradient_angle: float = 90.0` on `LayerSpec` for rich subtle panel tints and glowing solar beams!

#### [MODIFY] `src/scilayer/compositor.py` & `src/scilayer/exporters/pptx_export.py`
- **OOXML Drop Shadows (`<a:effectLst><a:outerShdw>`)**: soft modern shadows on cards, badges, zoom circles, and panel banners (matching `composite.png` via Pillow Gaussian drop-shadow pass!).
- **OOXML Linear Gradients (`<a:gradFill>`)**: subtle vertical/diagonal panel tints & bold glowing light beams inside both `composite.png` and `design.pptx`!
- **Dynamic Aspect-Aware QA (`src/scilayer/qa.py`)**:
  - **`TEXT_TOO_SMALL` warning/error:** Scaled relative to canvas width (reference `14 in` wide: `title ≥ 22 pt`, `panel_header ≥ 13 pt`, `heading ≥ 10.5 pt`, `body ≥ 9.0 pt`, `caption ≥ 8.0 pt`) — fixes the "tiny text" blind-test critique automatically!
  - Fix benign v3 warning: skip `RENDER_3D_ASPECT_MISMATCH` when `trim_to_bbox=True` and layer sits inside a custom sub-canvas `bbox` (e.g., circular zoom inset!).
  - **`HARMONY_CHECK` info/warning:** flags SVG layers with un-harmonized default black/neon strokes when `visual_mode == "high_contrast_abstract"`.

---

### 4b. Universal Scientific Integrity, Soul Targets, CVD Gate & Minimalism (`src/scilayer/cvd.py` & `schema.py`)

#### [NEW] `src/scilayer/cvd.py` *(Pure-NumPy Machado 2009 / Viénot CVD Simulation)*
- Simulates **deuteranopia**, **protanopia**, and **tritanopia** directly on `manifest.style.palette_hex` (excluding neutral background/text tones) **and** emits a side-by-side **`preview/cvd_check.png`** (Original | Deuteranopia | Protanopia | Tritanopia) so both the agent and human can verify accessibility in one glance!
- Computes pairwise perceptual **ΔE (OKLab/CIELAB approximation)** across distinct semantic palette hues under all 3 CVD conditions; triggers hard error **`CVD_CONFLICT`** if any key contrasting pair drops below perceptual separation threshold (e.g., red `#B91C1C` vs green `#15803D`!).
- Supports explicit neutral/non-semantic hex exclusion (`neutral_palette_hex`) so white/grey card borders don't trigger false positives.

#### [MODIFY] `src/scilayer/schema.py` — `ScientificContract`
All new fields remain optional/backward-compatible with v1–v3 manifests, yet required for new v4 jobs via `AGENTS.md` + QA:
```python
class SoulTarget(BaseModel):
    id: str
    claim: str                     # High-impact scientific invariant (e.g. "Bond links Ti to C via bridging O")
    layer_ids: list[str]           # Layers carrying this invariant
    must_preserve: list[str]       # Concrete visual/textual checks (e.g. ["Ti–O–C visible", "red bridging O"])
    verification_note: str = ""

class ScientificAuditFlag(BaseModel):
    id: str
    severity: Literal["error", "warning", "ambiguity"]
    description: str               # What looked wrong/misleading in user input
    proposed_correction: str
    status: Literal["open", "corrected", "kept_as_hypothesis", "overridden"] = "open"

class ScientificContract(BaseModel):
    story_flow: str                # 1-sentence single-glance story: entry -> transformation -> outcome
    reading_path: Literal["left_to_right", "top_to_bottom", "radial", "dual_panel_compare", "cycle"] = "left_to_right"
    soul_targets: list[SoulTarget] = Field(default_factory=list)
    audit_flags: list[ScientificAuditFlag] = Field(default_factory=list)
    redundant_encoding_verified: bool = False
```

#### [MODIFY] `src/scilayer/qa.py` — Universal Domain-Agnostic Gates
- **`SCIENTIFIC_AUDIT_OPEN` (error):** Blocks export if any `audit_flags` item still has `status == "open"` (forces pause & user decision before exporting wrong science!).
- **`SOUL_TARGET_BROKEN` (error):** Blocks export if any `soul_targets` entry references a missing or `visible: false` layer (or empty `layer_ids`).
- **`CVD_CONFLICT` (error):** Hard gate from `cvd.py` when semantic palette hues collapse under deuteranopia, protanopia, or tritanopia (also writes `preview/cvd_check.png`).
- **`LOW_WHITESPACE` (warning):** Measures actual blank background fraction of `composite.png` (<25% warns for visual crowding).
- **`TEXT_DENSITY_HIGH` (warning):** Flags overly wordy labels/figures so the agent trims toward single-glance minimalism.
- **`MISSING_STORY_FLOW` (warning):** Reminds if `scientific_contract.story_flow` is blank on a v4 job.

---

### 5. CLI v4 Commands (`src/scilayer/cli.py`)

New commands wired cleanly into existing CLI:
- `scilayer render-mol <job_id> <layer_id> [--smiles ...] [--name ...] [--dim 2d|3d]` — generates harmonized RDKit 2D SVG/PNG (or 3D SDF → PyMOL)
- `scilayer asset search <query> [--domain ...]` — searches local `assets_lib/`
- `scilayer asset import <file> --id ... --name ... --domain ... --source ... --license ...` — registers NIH BioArt Source / SciDraw / SMART / Reactome / custom SVGs
- `scilayer asset sync-bioicons [--categories chemistry,biology]` — populates curated open-source SVGs from BioIcons GitHub
- `scilayer inspect-pdb <path>` — uses `gemmi`/`biotite` to print exact chain→entity mapping & principal axes
- `scilayer harmonize <job_id>` — harmonizes palette/stroke weight across SVG assets inside a job
- `scilayer cvd-check <job_id>` — runs Machado/Viénot deuteranopia, protanopia & tritanopia check and saves `preview/cvd_check.png`
- `scilayer doctor` — also reports `rdkit`, `ase`, `biotite`, `gemmi`, `biopython`, `scipy`, and `assets_lib` icon count!
- `scilayer export` — also generates `exports/canva_bundle/CREDITS.md` (with license attribution **and** the **Soul Targets & Canva Stage 2 Checklist**)!

---

### 6. Two-Step Iterative Canva Polish Workflow (`SKILL.md` & `AGENTS.md`)

#### [MODIFY] `AGENTS.md` & `.agents/skills/scilayer/SKILL.md`
Keep ALL global rules **100% general and domain-agnostic** (no TiO₂/ATP-synthase/domain-specific hardcoding — the model reasons fresh for every figure!):
- **Stage 0 — Scientific Audit & Soul Targets:** Analyze the prompt or reference image critically *before* generating anything. Record:
  1. `story_flow` (`entry → transformation → outcome`) + reading path
  2. `soul_targets[]` (the 2–5 high-impact scientific invariants that define the soul of the figure and cannot be dropped or distorted)
  3. `audit_flags[]` → write `jobs/<job_id>/scientific_audit.md` and **PAUSE & ASK the user** if any scientific inaccuracy, impossible stoichiometry, wrong formula, or misleading mechanism is detected!
- **Minimalism & Single-Glance Clarity:** Prefer fewer, bolder, cleaner elements with generous whitespace (≥25%), clear focal hierarchy, and redundant encoding (shape/dash/icon/label — never color alone).
- **Stage 1 — Local Draft 1 (`scilayer`):** Build scientifically accurate, harmonized, CVD-safe, high-contrast Draft 1 (`rdkit`/`ase`/`biotite`/`gemmi`/`pymol`/`assets_lib`/Nano Banana + `qa` + `cvd-check` + `export`).
- **Stage 2 — Canva Polish (Draft 2):**
  1. Upload/import `exports/design.pptx` into **Canva** (via the **installed Canva MCP plugin** `import-design-from-url` and/or **browser subagent** on `canva.com`).
  2. Inspect Draft 1 visually inside Canva; swap better library elements/effects/shadows/fonts while preserving **every single `soul_target`**.
  3. Re-verify `soul_targets[]` + CVD clarity visually on Draft 2, save/export polished Draft 2, and log swaps in `jobs/<job_id>/canva_polish_notes.md`.

---

### 7. Verification Example: `jobs/blind_tio2_carbon_v4/`

Rebuild the exact blind figure side-by-side against **both** the user's original JPG AND v3 `blind_tio2_composite.png` to prove every single v4 improvement:
- **Real RDKit micropollutant molecules** (e.g., realistic *ibuprofen* / *naphthalene* / *carbamazepine* aromatic pollutant depictions with accurate double bonds & heteroatoms — zero fake hand-drawn hexagons!) stamped as a reusable `unit_group` `<p:grpSp>`
- **Real ASE-generated curved sp² graphene sheet (`ase.build.graphene`) + 1D CNT + 2D rGO + 3D porous carbon** ray-traced via PyMOL!
- **Real PyMOL 3D `Ti–O–C` covalent bond zoom inset** (harmonized studio lighting, crisp circle shadow, zero `ASPECT_RATIO_MISMATCH` warning!)
- **High-contrast editorial hierarchy**: subtle tinted Panel A (soft warm-grey/rose tint) vs Panel B (soft ice-blue tint) cards, soft OOXML drop shadows on the CREST card / zoom circle / badges, **bold glowing solar beams**, crisp **larger readable typography** (`title ~26 pt`, `panel headers ~14 pt`, `headings ~11 pt`, `body ~9.5–10 pt` on `14 × 7 in`!)
- **Full `CREDITS.md` attribution** + **Stage 2 Canva import/polish handoff**!

---

## Verification Plan

### Automated Tests
```bash
.venv/bin/pytest tests/ -v
```
New v4 test suites:
1. **`tests/test_chem.py`**: RDKit 2D SVG/PNG generation from SMILES & common name, transparent alpha verification, harmonization color mapping, 3D ETKDG SDF conformer output.
2. **`tests/test_materials.py`**: ASE `build_graphene_patch` (flat + curved), `build_cnt` nanotube atom count & coordinates.
3. **`tests/test_structbio.py`**: `gemmi`/`biotite` chain & entity inspection on existing `jobs/ex2_3d_atp_synthase/raw/5T4O.cif` (replaces fragile regex!).
4. **`tests/test_assets_lib.py`**: SQLite asset import, search, SVG sanitization, and automatic `CREDITS.md` generation.
5. **`tests/test_harmonizer.py`**: SVG fill/stroke recoloring to target palette while preserving CPK heteroatom colors when requested.
6. **`tests/test_v4_visual_qa.py`**: `TEXT_TOO_SMALL` warning/error scaling by canvas width, OOXML `<a:outerShdw>` & `<a:gradFill>` presence in exported PPTX XML, and suppression of benign `ASPECT_RATIO_MISMATCH` on trimmed sub-canvas 3D insets.
7. **`tests/test_cvd_and_contract.py`**: Pure-NumPy CVD simulation **FAILS `CVD_CONFLICT`** on classic red/green `#DC2626` vs `#16A34A` and **PASSES** Okabe-Ito palette; emits `preview/cvd_check.png`; tests `SCIENTIFIC_AUDIT_OPEN` blocking export, `SOUL_TARGET_BROKEN` blocking hidden/deleted invariant layers, and `LOW_WHITESPACE` / `TEXT_DENSITY_HIGH` / `MISSING_STORY_FLOW` warnings.

### Visual & Canva Verification
1. Confirm `git tag` lists **`v3.0-stable`** and all pre-v4 jobs are untouched.
2. Compare 3-way carousel: **Original JPG** vs **v3 `blind_tio2_composite.png`** vs **v4 `blind_tio2_carbon_v4/preview/composite.png`** — verifying contrast/depth, larger readable text, realistic RDKit molecules, ASE+PyMOL real 3D carbon nanostructures, and cohesive harmonized palette.
3. Run **Stage 2 Canva handoff** (upload/import Draft 1 into Canva via MCP plugin if added and/or browser subagent) and record polished Draft 2 outcome!
