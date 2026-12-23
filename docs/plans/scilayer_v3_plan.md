# `scilayer` v3 — Versioning, Split-Subunit Fidelity & 3D Track Plan

## Goal Description

Fix every regression introduced in `demo_etc` v2 while keeping **all previous versions safely preserved and rollback-ready**, properly implement **multi-subunit split F₀/F₁ assemblies** (never merging repeating 3D subunits into one flat blob), add a **real 3D scientific illustration track** (leveraging already-installed headless **`/usr/bin/pymol`** + locked 3D camera matrices), and verify everything with **two dedicated examples**:
1. **`jobs/ex1_2d_etc/`** — Clean, **plane 2D** mitochondrial ETC schematic (matching/exceeding v1's visual density, with **56+ continuous grouped phospholipid units** and **no awkward gaps behind proteins**, plus **split editable F₀/F₁ subunit groups**).
2. **`jobs/ex2_3d_atp_synthase/`** — Complex **3D ray-traced** multi-subunit F₀–F₁ ATP synthase graphic (separate aligned transparent RGBA PNGs per 3D subunit/chain from a single locked camera, plus lipid disc, live arrows, and `Nature Reviews` labels — **every 3D subunit independently toggleable/movable inside Canva!**).

---

## Root-Cause Diagnosis of What Got Worse in v2

| Problem in v2 | Root Cause | v3 Fix |
| :--- | :--- | :--- |
| **Previous version overwritten** | Edited `jobs/demo_etc/` in place instead of creating a new versioned job or snapshot | Built-in **non-destructive versioning**: `scilayer snapshot`, `scilayer rollback`, `scilayer list-versions`, and automatic `exports/history/` backups on every `export`. **Never overwrite existing demo jobs.** |
| **Empty white gaps in the lipid bilayer** | Used aggressive `gap_ranges` + lowered `count` (resulting in fewer lipids than v1's 27×2 = 54 continuous pairs!) | **Default `gap_ranges = []` (continuous bilayer behind carrier proteins!)** with ≥28–30 pairs (56–60 grouped lipids) + subtle translucent hydrophobic tail band behind them. Moving a protein in Canva never exposes a giant empty hole! |
| **F₀/F₁ ATP synthase stayed one merged image** | Reused v1's single Nano Banana `atp_synthase.png` instead of actually demonstrating `unit_group` + `pseudo_3d_ring` split subunits | Build **real separated editable subunit groups**: `f0_c_ring` (back/front depth-split arcs!), `gamma_stalk` (central rotor sandwiched *between* back and front arcs!), `f1_hexamer` (alternating α/β lobes with depth shading!), and `stator_arm`. |
| **No real 3D illustration pipeline** | v2 only covered 2D schematics + pseudo-3D rings; didn't leverage local 3D engine | Add **`render_3d` layer kind** + headless **PyMOL (`pymol -cq`) locked-camera per-subunit renderer** (already installed at `/usr/bin/pymol`!) + optional Nano Banana multi-angle `unit_variants[]` for non-PDB editorial 3D art. |

> [!IMPORTANT]
> **Preserved v1 & v2 assets (zero deletion):**
> - Your existing `jobs/demo_etc/` folder (including v1's original `svg/lipid_bilayer.svg` and `layers/lipid_bilayer.png`) will **NOT** be deleted or overwritten.
> - First execution step will snapshot current `jobs/demo_etc/` into `jobs/demo_etc_v2_archive/` and leave `jobs/demo_etc/` untouched for reference.
> - Both new v3 demos live in brand-new folders: **`jobs/ex1_2d_etc/`** and **`jobs/ex2_3d_atp_synthase/`**.

---

## Local 3D Environment Findings

Verified read-only on this machine:
- **`/usr/bin/pymol`** is **installed** (headless ray-tracing via `pymol -cq script.py` supported — zero extra heavy installs, zero Blender needed!).
- **GPU:** `NVIDIA GeForce RTX 3050 6GB Laptop GPU` (`6144 MiB`).
- **Strategy for 3D → Editable Canva Layers:**
  When rendering a multi-subunit 3D scene in PyMOL, we apply **one single locked camera matrix (`set_view(...)`)** and export **one transparent high-DPI RGBA PNG per subunit/selection** (`ray_opaque_background=0`), keeping exact canvas dimensions `(W × H)` so every layer stacks **pixel-perfectly** inside `design.pptx` and Canva without manual nudging!

---

## User Review Required

> [!NOTE]
> **Choice for `ex2_3d_atp_synthase` 3D geometry:**
> PyMOL can render:
> 1. **Real PDB macromolecular ATP synthase** (if downloading a PDB structure is okay with you — e.g., classic yeast/bovine/bacterial F₀–F₁ ATP synthase — Note: requires one-time network fetch from RCSB PDB), **OR**
> 2. **Procedural high-detail ray-traced 3D CGO geometry** (smooth alpha-helical c-ring barrel, twisted central γ rotor, alternating sculpted α/β F₁ lobes, curved peripheral stator arm, and 3D double-leaflet phospholipid membrane disc — works 100% offline with clean BioRender-like stylized polish!).
>
> **Recommendation:** Support **both** in `render_3d` (`pdb_path` mode AND `cgo_script` mode). For `ex2_3d_atp_synthase`, **ask/confirm** in Open Questions below whether you prefer real PDB coordinates or clean stylized 3D CGO (or both side-by-side).

---

## Plan Audit Fixes & Resolved Decisions

Auditing the draft v3 plan surfaced several concrete edge cases that are fixed in the implementation:
1. **Recursive snapshot bloat & export history loss:** `snapshot_job()` excludes `versions/`, `exports/history/`, and `preview/_unit_shaded/` so snapshots never nest exponentially. `rollback_job()` preserves `exports/history/` while restoring `exports/`, and creates `auto_before_rollback` only after validating the target snapshot exists.
2. **Rollback path-traversal safety & collision-free archives:** `rollback_job()` rejects empty tags, `.`, `..`, slashes, and escaping paths. `archive_export_file()` and `archive_export_dir()` add `_NN` suffixes on same-second collisions (and also archive `canva_bundle/` directories, not just `design.pptx`).
3. **Exact `arc_filter` & `alternate_variants` partitioning:** `back` keeps `z_offset < 0.0` and `front` keeps `z_offset >= 0.0` (exact disjoint partition covering `all`). When `alternate_variants=True`, variants cycle strictly by ring index `i % len(unit_variants)` and disable angle-based `flip_x` mirroring so α/β lobes alternate evenly.
4. **Shared 3D scene validation & tight registered bboxes:** `run_pymol_scene()` enforces identical `(ray_width, ray_height)` and non-conflicting 18-float `view_matrix` across all layers sharing a scene script, applies `deconvolve_transparent_edges()`, saves `preview/<id>_matte.png`, and supports both `trim_to_bbox=True` (tight Canva drag box with exact normalized coordinates) and `False` (full locked frame). `qa.py` checks `RENDER_3D_ASPECT_MISMATCH`, script existence, and alpha transparency.
5. **Bilayer hole QA math:** `BILAYER_HOLE_RISK` merges overlapping `gap_ranges` and clips them to the actual layer span before computing the missing fraction (>15% triggers warning).
6. **Resolved decisions (from user interview):**
   - `ex1_2d_etc`: **Continuous dense phospholipid units behind all carrier proteins** (`gap_ranges: []`, 30 pairs = 60 grouped individual lipids).
   - `ex2_3d_atp_synthase`: **Try fetching experimental PDB coordinates first**, falling back cleanly to procedural 3D CGO geometry in PyMOL if unavailable.

## Open Questions *(Resolved)*

Both questions above are resolved per user interview answers — see **Plan Audit Fixes & Resolved Decisions**.

---

## Proposed Changes

### 1. Non-Destructive Versioning & Export History (`src/scilayer/versioning.py`)

#### [NEW] `src/scilayer/versioning.py`
- `snapshot_job(job_dir, label=None)` → copies `manifest.json`, `svg/`, `scripts/`, `layers/`, `preview/`, `exports/` into `jobs/<job_id>/versions/v01_<label>/` (auto-incrementing `v01`, `v02`, ...; never overwrites!).
- `list_versions(job_dir)` → lists version tags, timestamps, layer counts, and descriptions.
- `rollback_job(job_dir, version_tag)` → automatically takes a safety snapshot of current state (`auto_before_rollback`) **before** restoring the selected version!
- `archive_export_file(export_path)` → before `scilayer export` writes a new `design.pptx`, copies the previous file to `exports/history/design_<YYYYMMDD_HHMMSS>.pptx` so no export is ever lost.

#### [MODIFY] `src/scilayer/cli.py`
Add 3 versioning commands:
- `scilayer snapshot <job_id> [--label "before-subunit-split"]`
- `scilayer versions <job_id>`
- `scilayer rollback <job_id> <version_tag>`
Also wire automatic `archive_export_file()` into `scilayer export`.

---

### 2. Split-Arc `unit_group` Support (True Front/Back 3D Occlusion!)

#### [MODIFY] `src/scilayer/schema.py`
Add **`arc_filter: Literal["all", "back", "front"] = "all"`** on `UnitGroupSpec`:
- Lets you declare **two linked layers** from the **exact same single subunit SVG/PNG**:
  - `f0_c_ring_back` (`z_index: 25`, `arc_filter: "back"`) → renders the back half of the elliptical barrel (`sin(θ) < 0`), slightly darker!
  - `gamma_rotor_stalk` (`z_index: 30`) → sits **right inside the middle** of the barrel!
  - `f0_c_ring_front` (`z_index: 35`, `arc_filter: "front"`) → renders the front half (`sin(θ) >= 0`), bright crisp highlights!
- Add **`layer_kind: "render_3d"`** and `Render3DSpec` (`engine: "pymol"`, `script_path`, `pdb_id`, `selection`, `view_matrix`, `ray_width`, `ray_height`, `color_hex`, `representation: "surface"|"cartoon"|"cgo"`).

#### [MODIFY] `src/scilayer/units.py`
- Honor `arc_filter` (`"back"` keeps `z_offset < 0`, `"front"` keeps `z_offset >= 0`, `"all"` keeps all).
- Add optional **`alternate_variants: bool = False`** so `f1_hexamer` can alternate **α (coral `#E76F51`)** and **β (amber `#E9C46A`)** lobes smoothly around the 3D crown using `unit_variants[i % len(unit_variants)]`!

#### [MODIFY] `src/scilayer/qa.py`
- Add **`BILAYER_HOLE_RISK` info/warning**: if a `unit_group` with `dual_leaflet=True` has `gap_ranges` covering >15% of its span, remind the user that gaps leave empty white voids behind movable proteins.
- Support validating `render_3d` layers (checks `asset_path` + `script_path` exists and `transparent_pct > 5%`).

---

### 3. True 3D Rendering Track (`src/scilayer/render_3d.py`)

#### [NEW] `src/scilayer/render_3d.py`
Clean headless PyMOL runner (`pymol -cq`) that builds **per-subunit locked-camera transparent RGBA layers**:
- Invokes `/usr/bin/pymol -cq <script.py>` passing environment variables:
  - `SCILAYER_OUT_DIR` (writes `<selection_id>.png` for every subunit!)
  - `SCILAYER_WIDTH`, `SCILAYER_HEIGHT`, `SCILAYER_DPI`
  - `SCILAYER_VIEW_JSON` (optional shared `set_view(...)` matrix so ALL subunits register pixel-for-pixel!)
- Enforces `set ray_opaque_background, 0`, `set antialias, 2`, `set ray_shadow, 0` (clean flat compositing without double-darkened shadows across stacked PNGs!), `set specular, 0.25`, `set ambient, 0.45`.
- Automatically checks transparency and registers every rendered subunit PNG with full-frame locked `bbox` (or optional tight bbox + exact offset!) so moving a subunit works cleanly in Canva **and** initial placement is 100% mathematically aligned!

#### [MODIFY] `src/scilayer/cli.py`
- Add **`scilayer render-3d <job_id> [--script scripts/scene_3d.py]`** executing headless PyMOL and auto-registering/updating all `render_3d` layers in `manifest.json`.
- Update `scilayer doctor` to detect `/usr/bin/pymol` (and report version / GPU info!).

---

### 4. Two Dedicated Verification Examples (Never Touching v1/v2!)

#### [NEW] `jobs/ex1_2d_etc/` — Example 1: Plane 2D Schematic
Fixes EVERY visual regression from v2 and proves the split-subunit concept in clean 2D:
- **Continuous dense bilayer (`unit_group`, `linear`, `dual_leaflet=True`, `count=30` → 60 grouped individual lipids, `gap_ranges=[]`)** + soft translucent hydrophobic band behind tails → **fuller than v1 (54 lipids)** and zero white holes even if you drag Complex I around in Canva!
- **Split-subunit editable ATP Synthase (4 distinct editable layers/groups, NO merged single blob!):**
  1. `f0_c_ring_back` (6 back-arc teal c-subunit helices, foreshortened + depth-shaded)
  2. `gamma_stalk` (central slate-blue rotor shaft sitting **inside** the barrel & crown!)
  3. `f0_c_ring_front` (6 front-arc bright teal c-subunit helices wrapping over the rotor!)
  4. `f1_hexamer_back` & `f1_hexamer_front` (alternating coral α & amber β sculpted lobes with `alternate_variants=True`!)
  5. `stator_arm` (peripheral `b₂δ` stator linking `a`-subunit on the right to the top of F₁!)
- Clean **ETC Complexes I, III, IV**, **curved dashed e⁻ arrows**, **H⁺ vertical pumps**, transparent **`matplotlib` H⁺ flux chart**, live **`H⁺` / `F₀–F₁` / `Cyt bc₁` / `Pᵢ → ATP`** OOXML markup, and **`Nature Reviews`** journal profile QA!

#### [NEW] `jobs/ex2_3d_atp_synthase/` — Example 2: Complex 3D Illustration
Proves the **3D track** end-to-end with headless **PyMOL ray-tracing** into aligned, editable Canva layers:
- Single locked 3D camera matrix rendering **5+ separate transparent ray-traced RGBA layers**:
  1. `lipid_disc_3d` (curved 3D phospholipid bilayer slab / ring disc)
  2. `f0_c_ring_3d` (10-subunit 3D helical c-ring barrel in teal `#2A9D8F`)
  3. `f0_a_stator_3d` (membrane `a`-subunit + curved peripheral `b₂δ` stator arm in deep slate `#0F4C81`)
  4. `gamma_rotor_3d` (central asymmetric curved γ/ε axle shaft in muted violet `#6D597A`)
  5. `f1_alpha_subunits_3d` (3 sculpted α lobes in coral `#E76F51`)
  6. `f1_beta_subunits_3d` (3 sculpted catalytic β lobes in warm amber `#E9C46A`)
- Plus live **curved H⁺ pathway & rotation arrows**, **callout leader lines**, **live `F₀` / `F₁` / `α₃β₃` / `γ/ε` / `H⁺` / `ADP + Pᵢ → ATP` editable text boxes**, and `Cell Press` or `Nature Reviews` journal QA!
- Compiles into **`jobs/ex2_3d_atp_synthase/exports/design.pptx`** + `canva_bundle/`.

---

### 5. Updated Global Instructions & Skill

#### [MODIFY] `AGENTS.md` & `.agents/skills/scilayer/SKILL.md`
- **Never overwrite prior versions** rule: always use `scilayer snapshot` or create a new `<job_id>` when iterating major designs.
- **No bilayer gaps behind opaque proteins** rule: default `gap_ranges=[]` with dense continuous unit counts (≥28–30 pairs across wide membranes) + hydrophobic backing band.
- **Real subunit decomposition rule**: never claim a single merged Nano Banana PNG is a split subunit assembly — use `arc_filter: "back"/"front"` + `alternate_variants` for 2D/2.5D, or **`render_3d` (PyMOL locked-camera per-subunit RGBA)** for complex 3D!

---

## Verification Plan

### Automated Tests
```bash
.venv/bin/pytest tests/ -v
```
New v3 test files:
1. **`tests/test_versioning.py`**: `snapshot_job`, `list_versions`, `rollback_job` (verifies safety snapshot created before rollback), and `archive_export_file` (never overwrites prior `design.pptx`).
2. **`tests/test_units_v3.py`**: Verifies `arc_filter="back"` vs `"front"` exact partition (`len(back) + len(front) == len(all)`), `alternate_variants=True` cycling alternating α/β lobes, and `BILAYER_HOLE_RISK` warning in `qa.py`.
3. **`tests/test_render_3d.py`**: Verifies `render_3d` schema validation, mocked + real headless `/usr/bin/pymol -cq` smoke test emitting a transparent RGBA PNG with locked dimensions and `border_opaque_pct < 5%`.

### Side-by-Side Visual & Regression Comparison
1. **Preserve check:** Confirm `jobs/demo_etc/` and `jobs/demo_etc_v2_archive/` are untouched.
2. **2D Comparison (`v1` vs `ex1_2d_etc`):** Read `demo_etc_composite.png` (v1) and `ex1_2d_etc/preview/composite.png` (v3) side-by-side via `read_file` — verify:
   - Lipid density ≥ v1 (60 continuous grouped units vs v1's 54), **zero awkward empty gaps**!
   - ATP synthase visibly built from **separate editable F₀ c-ring (back+front), γ stalk, F₁ α/β crown (back+front), and stator arm**!
   - Crisp arrows, live `H⁺` / `F₀–F₁` typography, zero text collisions!
3. **3D Example (`ex2_3d_atp_synthase`):** Inspect `preview/composite.png` AND individual subunit PNGs (`f0_c_ring_3d.png`, `f1_alpha_subunits_3d.png`, `f1_beta_subunits_3d.png`, `gamma_rotor_3d.png`, `f0_a_stator_3d.png`) confirming pixel-perfect 3D registration, glossy ray-traced lighting, zero halos, and independent Canva layer control.
