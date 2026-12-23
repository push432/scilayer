# `scilayer` v3 Walkthrough

`scilayer` v3 is complete, tested (**51/51 passing**), and verified across **both** a plane 2D schematic (`jobs/ex1_2d_etc/`) and a real experimental 3D ray-traced graphic (`jobs/ex2_3d_atp_synthase/`) — with **all previous job folders preserved untouched**.

---

## Preserved Job Folders (Zero Deletion / Overwrite)

- [jobs/demo_etc/](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/jobs/demo_etc) — untouched (retains original v1 `svg/lipid_bilayer.svg` & `layers/lipid_bilayer.png`)
- [jobs/demo_decompose/](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/jobs/demo_decompose) — untouched
- [jobs/demo_etc_v2_archive/](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/jobs/demo_etc_v2_archive) — preserved archive snapshot of `demo_etc`
- [jobs/ex1_2d_etc/](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/jobs/ex1_2d_etc) — **Example 1: Plane 2D** (continuous bilayer + split F₀/F₁ subunits)
- [jobs/ex2_3d_atp_synthase/](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/jobs/ex2_3d_atp_synthase) — **Example 2: Complex 3D** (experimental cryo-EM PDB `5T4O` via headless PyMOL)

---

## v3 Upgrades & Plan Audit Fixes

| Area | Files | What Changed |
| :--- | :--- | :--- |
| **Non-Destructive Versioning** | [versioning.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/versioning.py), [cli.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/cli.py) | Added `scilayer snapshot`, `versions`, and `rollback` (auto-creates `auto_before_rollback` safety snapshot, validates target before snapshotting, rejects path traversal, excludes `versions/`/`exports/history/`/`_unit_shaded/`). `scilayer export` now automatically archives previous `design.pptx`, `canva_bundle/`, and `design.psd` into `exports/history/` with collision-safe timestamps. |
| **Split-Arc & Alternating Subunit Groups** | [schema.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/schema.py), [units.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/units.py) | Added `arc_filter` (`"all" \| "back" \| "front"`, exact disjoint partition `z_offset < 0` vs `>= 0`) and `alternate_variants: true` (cycles ring index `i % len(variants)` without angle mirroring so α/β lobes alternate evenly). |
| **Local 3D Track (`render_3d`)** | [render_3d.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/render_3d.py), [env.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/env.py) | Headless `/usr/bin/pymol -cq` locked-camera runner emitting aligned transparent RGBA PNGs per subunit (`ray_opaque_background=0`, `ray_shadow=0`, edge deconvolution, `*_matte.png` QA preview, optional tight `trim_to_bbox`). Added PyMOL diagnostic tail on missing PNG errors and PyMOL/GPU detection in `scilayer doctor`. |
| **QA & Preview Fixes** | [qa.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/qa.py), [compositor.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/compositor.py) | Added `BILAYER_HOLE_RISK` (merges/clips `gap_ranges` and warns above 15%), `RENDER_3D_ASPECT_MISMATCH` / alpha / script checks, and **fixed rich-text word-wrapping in `compositor.py`** so `composite.png` matches PPTX `word_wrap=True`! |
| **Rules & Workflow Docs** | [AGENTS.md](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/AGENTS.md), [SKILL.md](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/.agents/skills/scilayer/SKILL.md), [scilayer_v3_plan.md](file:///home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/scilayer_v3_plan.md) | Encoded non-destructive versioning, continuous bilayer default (`gap_ranges: []`), split-subunit rules, and the PyMOL 3D track. |

---

## Side-by-Side Visual Verification

### Example 1 — Plane 2D (`ex1_2d_etc`) vs. v1 & v2

- **Lipid density:** v1 had 54 static lipids; v2 regressed with aggressive gaps; **v3 (`ex1_2d_etc`) has 60 continuous grouped phospholipid units** (`30 × 2`, `gap_ranges: []`) + translucent hydrophobic tail core band — **zero empty background holes** even when dragging Complexes I, III, or IV around in Canva!
- **Real split F₀/F₁ ATP synthase (6 separate editable layers/groups, NO merged single blob):**
  1. `f0_c_ring_back` (6 back-arc teal c-subunit helices, foreshortened + depth-shaded)
  2. `f1_hexamer_back` (3 back-arc alternating coral α / amber β lobes)
  3. `gamma_stalk` (central violet γ/ε rotor shaft sandwiched *inside* the ring & crown!)
  4. `f0_c_ring_front` (6 front-arc bright teal c-subunit helices wrapping over the rotor)
  5. `f1_hexamer_front` (3 front-arc alternating coral α / amber β lobes)
  6. `stator_arm` (peripheral `a/b₂δ` stator linking the membrane to F₁)
- **QA:** `0 errors, 0 warnings` | **Export:** [design.pptx](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/jobs/ex1_2d_etc/exports/design.pptx) (102 editable Canva elements, 363 KB) + [README_CANVA.md](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/jobs/ex1_2d_etc/exports/canva_bundle/README_CANVA.md).

````carousel
![v3 Example 1 (2D): 60 continuous grouped lipids + split F0/F1 subunits](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/ex1_2d_etc_composite.png)
<!-- slide -->
![Preserved v1 baseline for comparison](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/demo_etc_composite.png)
<!-- slide -->
![Preserved v2 (with gaps that v3 fixed)](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/demo_etc_v2_composite.png)
````

---

### Example 2 — Complex 3D (`ex2_3d_atp_synthase`, Experimental Cryo-EM `PDB: 5T4O`)

- Fetched real experimental cryo-EM coordinates **`5T4O.cif.gz`** (*E. coli* intact F₀–F₁ ATP synthase, chains `A–V`, with clean procedural 3D CGO fallback built directly into [scene_3d.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/jobs/ex2_3d_atp_synthase/scripts/scene_3d.py) if run offline without the CIF).
- Headless **`/usr/bin/pymol` (v3.1.0)** ray-traced **6 pixel-aligned transparent RGBA layers** from one locked camera matrix in ~15 seconds (`border_opaque=0.0%` on every layer!):
  - `lipid_disc_3d` (3D CGO double-leaflet bilayer disc, `transparent=21.76%`)
  - `f0_c_ring_3d` (chains M–V, teal `#2A9D8F`, `transparent=47.98%`)
  - `gamma_rotor_3d` (chains G–H, violet `#6D597A`, `transparent=72.3%`)
  - `f1_alpha_subunits_3d` (chains A–C, coral `#E76F51`, `transparent=74.55%`)
  - `f1_beta_subunits_3d` (chains D–F, amber `#E9C46A`, `transparent=68.54%`)
  - `f0_a_stator_3d` (chains I–L, deep slate `#0F4C81`, `transparent=86.28%`)
- **QA:** `0 errors, 0 warnings` | **Export:** [design.pptx](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/jobs/ex2_3d_atp_synthase/exports/design.pptx) (22 editable elements, 471 KB) + [README_CANVA.md](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/jobs/ex2_3d_atp_synthase/exports/canva_bundle/README_CANVA.md).
- Verified automatic export archiving: re-running `scilayer export` preserved `exports/history/design_20261222_230348.pptx` and `exports/history/canva_bundle_20261222_230348/`.

````carousel
![v3 Example 2 (3D): Ray-traced PDB 5T4O composite with wrapped Canva Editing Tip card](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/ex2_3d_atp_synthase_composite.png)
<!-- slide -->
![F0 c10 Rotor Ring (Chains M–V) light & dark matte QA](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/ex2_f0_c_ring_matte.png)
<!-- slide -->
![Stator Assembly a/b2/delta (Chains I–L) light & dark matte QA](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/ex2_stator_matte.png)
<!-- slide -->
![F1 alpha3 Subunits (Chains A–C) light & dark matte QA](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/ex2_f1_alpha_matte.png)
<!-- slide -->
![Central Rotor gamma/epsilon (Chains G–H) light & dark matte QA](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/ex2_gamma_matte.png)
````

---

## Automated Verification Summary

- `.venv/bin/pytest tests/ -q` → **`51 passed in 9.07s`** (covers versioning/rollback/path-traversal, sub-second export archiving, `arc_filter` exact partition, `alternate_variants`, `BILAYER_HOLE_RISK`, `render_3d` mocking + real headless PyMOL CGO smoke test, edge-only alpha spill preservation, rich-text OOXML baselines, journal QA, and CLI ergonomics).
- `.venv/bin/scilayer doctor` → all checks `[OK]`, including **`/usr/bin/pymol (v3.1.0) | GPU: NVIDIA GeForce RTX 3050 6GB Laptop GPU, 6144 MiB`**.

---

## Blind Stress Test (`jobs/blind_tio2_carbon`)

Executed the full `scilayer` v3 workflow end-to-end on a completely unseen, dense, pseudo-3D uploaded figure (**"Figure 1: Conventional Bare TiO₂ vs. Interface-Engineered TiO₂–Carbon Hybrid"**, `2000×1000`, `2:1` aspect ratio):

### Layers Built (77 layers → 83 editable Canva elements, `0` QA errors)
- **3 Nano Banana isolated RGBA assets** (zero text, zero halo on light & dark matte checks!):
  - `tio2_crystal.png` — 3D faceted truncated-bipyramid TiO₂ crystal (`#FF00FF` magenta key, reused cleanly in Panels A & B!)
  - `nom_bundle.png` — tangled organic brown NOM filaments (`#00FF00` green key, every interior gap transparent!, reused in Panels A & B!)
  - `graphene_patch_b.png` — curved 3D hexagonal sp² carbon lattice (`#00FF00` green key, every hexagon hole transparent!, wrapping Panel B's right crystal face!)
- **5 headless PyMOL ray-traced 3D assets** (`scripts/scene_3d.py`):
  - `ti_o_c_inset_3d.png` — covalent `Ti–O–C` bond inside the magnified zoom circle
  - `scaffold_cqd_3d.png`, `scaffold_cnt_3d.png`, `scaffold_rgo_3d.png`, `scaffold_biochar_3d.png` — CREST Carbon Scaffolds library icons (`0D` / `1D` / `2D` / `3D`)
- **6 sanitized SVG 1.1 layers** (`band_arcs`, `uv_rays`, `vis_ray_reflect`, `vis_ray_panel_b`, `zoom_cone`, plus reusable `pollutant_mol` stamped as a **`unit_group` `<p:grpSp>`** 6 times across both panels!)
- **Native PPTX shapes & curved/dashed connectors:** divider, red/navy footer banners, CREST card, zoom circle, numbered badges, curved dashed red recombination arc, branching `•OH` quenching arrows, blue `e⁻` extraction arrow
- **40 live editable OOXML text boxes** with real subscripts/superscripts (`TiO₂`, `E_g`, `e⁻`, `h⁺`, `HCO₃⁻`, `Cl⁻`, `sp²`, `V_O`, `¹O₂`, `•O₂⁻`, `CO₂ + H₂O`, `k_{scav}`, `k_{target}`)
- **Deliverables:** [design.pptx](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/jobs/blind_tio2_carbon/exports/design.pptx) (83 elements, 2.34 MB) + [README_CANVA.md](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/jobs/blind_tio2_carbon/exports/canva_bundle/README_CANVA.md) (15 PNGs, 5 SVGs). Previous pass auto-archived in `exports/history/`.

````carousel
![Original uploaded blind input (flat raster JPG)](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/blind_tio2_original.jpg)
<!-- slide -->
![scilayer v3 blind reconstruction (77 editable layers / 83 Canva elements)](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/blind_tio2_composite.png)
<!-- slide -->
![Nano Banana TiO2 crystal (#FF00FF magenta key matte QA)](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/blind_tio2_crystal_matte.png)
<!-- slide -->
![Nano Banana NOM bundle (#00FF00 green key matte QA)](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/blind_nom_bundle_matte.png)
<!-- slide -->
![Nano Banana curved sp2 graphene patch (#00FF00 green key matte QA)](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/blind_graphene_matte.png)
````

### Honest Blind-Test Findings (What Worked vs. Small Future Improvements)
- **What excelled:** Zero-halo chroma cleanup across **both** `#FF00FF` magenta (translucent blue-white glass crystal!) and `#00FF00` green (hundreds of interior lattice/fiber holes!), asset reuse (`tio2_crystal` ×2, `nom_bundle` ×2, `pollutant_mol` ×6), real 3D PyMOL icons for the zoom inset & scaffold library, and zero-error `QA PASSED` with clean single-pass visual polish (auto-archiving pass 1 to `exports/history/`).
- **Honest minor gaps spotted:**
  1. `QA` emitted 1 benign warning (`ASPECT_RATIO_MISMATCH`) because `ti_o_c_inset_3d` was intentionally rendered as a square `700×700` inset inside a `2:1` slide canvas — future tweak: skip that warning when the inset layer is placed inside a sub-canvas bbox (`render_3d` standalone inset vs full-frame locked scene).
  2. The `graphene_patch_b` image-gen subagent hit a transient HTTP 503 on an optional 3rd polish attempt, though pass 1 was already crisp and completely usable.
  3. On ultra-dense figures, a few sub-labels (like the CB/VB tiny labels & `•OH` circle dot) were simplified rather than duplicating every micro-annotation — easily added in Canva or via one more `add-layer` call.
  4. Zero-key mode rebuilt the figure cleanly *from vision analysis*; if you ever want pixel-exact splitting of photographic blended artwork without rebuilding, add `FAL_KEY` to `.env` for cloud `Qwen-Image-Layered`.

---

## `scilayer` v4 Upgrade & 2-Stage Canva Polish (`jobs/blind_tio2_carbon_v4`)

Baseline v3 state is locked at git tag **`v3.0-stable`** (`d99da9b`) with **all prior job folders untouched**. `scilayer` v4 adds universal, **domain-agnostic** scientific-accuracy, CVD-safety, minimalism, reusable open-source asset library, and 2-stage Canva polish capabilities — verified by **60/60 passing tests**.

### New v4 Capabilities (100% Domain-Agnostic)
| Area | Files | What Changed |
| :--- | :--- | :--- |
| **Scientific Integrity & Soul Targets** | [schema.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/schema.py), [qa.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/qa.py), [AGENTS.md](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/AGENTS.md) | Added `ScientificContract`, pause-on-error `audit_flags[]` (`SCIENTIFIC_AUDIT_OPEN` hard gate), locked `soul_targets[]` (`SOUL_TARGET_BROKEN` hard gate), `story_flow` check, and role-scaled `TEXT_TOO_SMALL` / `LOW_WHITESPACE` / `TEXT_DENSITY_HIGH` checks. |
| **Hard CVD Gate** | [cvd.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/cvd.py) | Machado 2009 severity `1.0` deuteranopia/protanopia/tritanopia simulator + OKLab ΔE conflict checker (`min_orig_de=0.14`, `min_sim_de=0.060`) + 4-panel `preview/cvd_check.png` (`CVD_CONFLICT` hard gate). |
| **Scientific-Accuracy Stack** | [chem.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/chem.py), [materials.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/materials.py), [structbio.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/structbio.py) | **RDKit** transparent 2D SVG+PNG molecules (`bond_line_width=4.0` default for crisp single-glance readability) + ETKDGv3/MMFF94 3D SDFs; **ASE** graphene/CNT/anatase builders (with fixed XZ-plane cylindrical curvature detection!); **gemmi** mmCIF metadata inspector. |
| **Depth, Gradients & Asset Library** | [compositor.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/compositor.py), [pptx_export.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/exporters/pptx_export.py), [assets_lib.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/assets_lib.py), [harmonizer.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/harmonizer.py) | Gaussian drop shadows + OOXML `<a:outerShdw>`, NumPy linear gradients + OOXML `<a:gradFill>`, SQLite-indexed `assets_lib/` with auto-emitted [CREDITS.md](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/jobs/blind_tio2_carbon_v4/exports/canva_bundle/CREDITS.md), and SVG/PyMOL/Nano Banana style harmonization. |

### 3-Way Blind Comparison & v4.1 Overhaul (Addressing Every Critique)
Following review of the initial v4 draft, v4.1 fixed every scientific and visual gap — both **locally** and **live inside Canva** using **Canva AI (`generate-image` + `remove-background`)**:
- **Class vs. specific molecule (no over-specification):** Replaced 6× `carbamazepine` with **3 distinct bold RDKit representative class motifs** — `naphthalene` (PAH, `C₁₀H₈`), `benzophenone` (aromatic ketone, `C₁₃H₁₀O`), and `4-chlorophenol` (halogenated phenolic, `C₆H₅ClO`) — at **`bond_line_width=6.8`** with deep `#0F172A` carbon lines, labeled `"Micropollutants (Class motifs, <1 µg/L)"`.
- **~50% edge-wrapped 3D carbon shell:** Replaced the flat floating ribbon on Panel B with the preserved zero-halo 3D edge-wrapped carbon shell hugging the crystal's top ridge, right facet, and bottom-right edge (layered cleanly behind the white `Carbon (ASE/3D)` card carrying the exact ASE/PyMOL 3D `CQD`, `CNT`, `rGO`, and `Biochar` icons).
- **Realistic luminous light rays via Canva AI (`generate-image` + `remove-background`):** Generated 3 transparent RGBA assets directly in Canva (`MAHeiilBMHQ` UV rays, `MAHeirjSkyw` reflected visible beam, `MAHeijDDPW4` combined UV+Vis beam) and swapped them live into `DAHeivJj58Y`; local SVG rays also upgraded to feathered linear gradients.
- **Root-cause directional arrow fix:** Canva strips OOXML `<a:tailEnd>` from freeform curved paths; updated [pptx_export.py](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/src/scilayer/exporters/pptx_export.py) (`_add_arrowhead_poly`) to emit explicit filled triangle arrowheads on every curved arrow, added a crisp `"•OH"` origin pill + solid quenching arrows in Panel A, plus a curved `Ti–O–C → carbon` `e⁻` transfer arrow and teal enrichment arrow in local v4.1 `design.pptx`.
- **Universal rules codified:** Added class-vs-specific molecule fidelity, 3D surface-wrapping fidelity, and active Canva AI/Elements Stage 2 upgrades to [AGENTS.md](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/AGENTS.md) and [SKILL.md](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/.agents/skills/scilayer/SKILL.md) (100% domain-agnostic).
- **Deliverables:** Local [design.pptx](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/jobs/blind_tio2_carbon_v4/exports/design.pptx) (`85` elements, `2.5 MB`, `0 errors, 0 warnings`, `CVD CHECK PASSED`), [CREDITS.md](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/jobs/blind_tio2_carbon_v4/exports/canva_bundle/CREDITS.md), [canva_polish_notes.md](file:///home/k_pushpesh/.gemini/antigravity/scratch/scilayer/jobs/blind_tio2_carbon_v4/canva_polish_notes.md).
- **Live Canva Draft 2 (`DAHeivJj58Y`):** [Edit in Canva](https://www.canva.com/d/igBJ_C-82oh9DD2) | [View](https://www.canva.com/d/NJFgTxmle7k6Zft) (transaction `7727577221072554198`, `keep_open` awaiting approval to commit).

````carousel
![Original uploaded blind input (flat raster JPG)](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/blind_tio2_original.jpg)
<!-- slide -->
![v3 baseline reconstruction](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/blind_tio2_composite.png)
<!-- slide -->
![v4.1 Final Draft — Dedicated Canva Page 2 (100% editable native layout + Canva AI luminous rays + 3 bold RDKit class motifs + ~50% wrapped carbon + explicit directional flow arrows)](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/blind_tio2_v4_1_canva_page2_final.png)
<!-- slide -->
![v4.1 Local Draft 1 (3 bold RDKit class motifs, ~50% wrapped carbon, gradient rays, explicit arrowheads, 0 QA errors)](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/blind_tio2_v4_1_composite.png)
<!-- slide -->
![v4.1 Live Canva AI Draft 2 (Canva AI luminous rays, wrapped carbon behind card, 3 bold RDKit motifs, explicit arrowheads + •OH pill)](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/blind_tio2_v4_1_canva_ai_draft2.png)
<!-- slide -->
![v4.1 CVD 4-panel verification (Original, Deuteranopia, Protanopia, Tritanopia)](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/blind_tio2_v4_1_cvd_check.png)
<!-- slide -->
![Earlier v4.0 draft (before critique fixes, for progression history)](/home/k_pushpesh/.gemini/antigravity/brain/6435e26e-9677-4476-bcd7-2addcf76adcb/blind_tio2_v4_composite.png)
````

### Automated Verification
- `.venv/bin/pytest tests/ -q` → **`60 passed in 13.71s`**
- `scilayer qa blind_tio2_carbon_v4` → **`QA PASSED` (`0 errors, 0 warnings`)**
- `scilayer cvd-check blind_tio2_carbon_v4` → **`CVD CHECK PASSED`**
- All prior job folders (`demo_etc`, `demo_etc_v2_archive`, `demo_decompose`, `ex1_2d_etc`, `ex2_3d_atp_synthase`, `blind_tio2_carbon`) preserved untouched.

