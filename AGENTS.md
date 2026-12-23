# scilayer v4 — Global Scientific Illustration Rules (Domain-Agnostic, Always On)

These universal rules govern **every** scientific illustration job regardless of discipline (biology, chemistry, materials, physics, medicine, engineering). **Never hardcode rules for a specific figure type** — reason fresh from first principles for every input.

## 1. Non-Destructive Preservation
- **Never delete or overwrite existing job directories or past exports.**
- Before major revisions, run `scilayer snapshot <job_id> --label <name>` (or start a new `<job_id>`).
- `scilayer export` auto-archives prior `design.pptx`, `canva_bundle/`, and `design.psd` into `exports/history/`.
- Use `scilayer versions` and `scilayer rollback` (auto-creates `auto_before_rollback`) to revert safely.

## 2. Scientific Integrity First (Pause-on-Error) & Locked Soul Targets
- **Even if the user's prompt or reference image contains a mistake**, do NOT draw wrong science silently.
- **Class vs. specific molecule fidelity:** Never represent a broad chemical class using repeated copies of one named compound unless the claim specifies an exact molecule/mechanism. Use **2–3 distinct bold RDKit representative motifs** (or a generic R-group scaffold) and label it clearly as a class.
- **3D surface-wrapping fidelity:** When a coating, shell, membrane, or lattice covers a 3D core, wrap it visibly around the outer silhouette/edges (not as a flat decal floating inside one face).
- Before generating any asset, perform a **Scientific Integrity Audit** and record `manifest.scientific_contract`:
  - `story_flow`: 1 crisp sentence explaining `entry → transformation → outcome` (single-glance comprehension).
  - `reading_path`: `left_to_right | top_to_bottom | radial | dual_panel_compare | cycle`.
  - `soul_targets[]`: the 2–5 **high-impact scientific invariants** (key bonds, stoichiometries, directions, compartments, causal relationships) that define the soul of the figure and **must survive every polish pass**.
  - `audit_flags[]`: record any factual error, wrong formula/stoichiometry, impossible geometry, or ambiguity in `jobs/<job_id>/scientific_audit.md` and **PAUSE to ask the user** whether to correct, mark as hypothesis, or override. QA blocks export while any flag remains `open` (`SCIENTIFIC_AUDIT_OPEN`).

## 3. Minimalism, Visual Hierarchy & Universal Colorblind Safety
- **Single-glance storytelling:** Favor fewer, bolder, cleaner elements with generous open whitespace (`≥ 25%`) and one unmistakable reading path. Trim redundant prose.
- **High-contrast readable scale:** Assign `TextStyle.role` (`title`, `panel_header`, `heading`, `body`, `caption`, `micro`) so `qa.py` enforces readable canvas-scaled sizes (on a `14 in` wide slide: title `≥ 20 pt`, panel header `≥ 12.5 pt`, heading `≥ 10 pt`, body `≥ 8.8 pt`, caption `≥ 7.5 pt`). Use subtle panel tint gradients and soft drop shadows (`shadow: true`) for depth without clutter.
- **Hard CVD Gate (ZERO color-only encoding):** Always verify deuteranopia, protanopia, and tritanopia via `scilayer cvd-check` / `qa`. Never encode meaning by color alone — pair color with shape, dash pattern, icon, or label.

## 4. Scientific-Accuracy Routing & Asset Reuse (Zero Reinventing the Wheel)
Always prefer **exact domain libraries and open-source reusable assets** over approximate hand-drawn placeholders:
1. **Check `assets_lib/` first** (`scilayer asset search`): reuse cached CC0 / Public Domain / CC-BY vectors (BioIcons, NIAID NIH BioArt Source, Servier Medical Art, SciDraw, Reactome, PhyloPic) to keep figures homogeneous across designs, and auto-credit them in `CREDITS.md`.
2. **Harmonize every component** (`scilayer harmonize` + shared style tokens): unify fills, strokes, line weights, and studio lighting across mixed sources so nothing looks pasted together.
3. **Small molecules (2D & 3D)** → **`rdkit`** (`scilayer render-mol` — accurate bond geometry, double bonds, stereochemistry, aromaticity, CPK heteroatoms, optional ETKDGv3 3D conformer SDF for PyMOL).
4. **Crystals, slabs, lattices, nanomaterials** → **`ase`** (`scilayer.materials` → PyMOL 3D ray-tracing).
5. **Macromolecules & 3D spatial biology** → **`gemmi` / `biotite` / `biopython`** (`scilayer inspect-pdb`) + headless **`/usr/bin/pymol -cq`** (`render_3d`, single locked camera, `ray_opaque_background=0`, `ray_shadow=0`, tight registered RGBA PNGs).
6. **Data plots, spectra, curves, heatmaps** → `code_plot` (`matplotlib` / `scipy` / `seaborn`, `transparent=True`).
7. **Repeating symmetric units** → `unit_group` (continuous dense units behind opaque overlays; `arc_filter: "back"|"front"` + `alternate_variants` for real split assemblies; exported as real grouped `<p:grpSp>` shapes in Canva).
8. **Simple containers, badges, banners, compartments** → `vector_shape` (native editable Canva shapes with optional gradient & drop shadow).
9. **Unique organic/editorial focal art** → `raster_object` (**Nano Banana** `image-generator` with auto-chroma: **`#FF00FF`** magenta for green/teal/cyan/plant/GFP subjects, **`#00FF00`** otherwise; NO baked-in text/shadows/frames; edge-only alpha cleanup + `*_matte.png` check).
10. **ALL text** → `text_label` with live markup (`H^{+}`, `F_{0}–F_{1}`, `CO_{2}`, `**bold**`, `*italic*`).

## 5. Two-Step Iterative Canva Workflow
- **Hardware constraint:** User GPU has **6 GB VRAM**. Keep heavy diffusion models cloud-optional (`FAL_KEY` in `.env`); run `rdkit`, `ase`, `biotite`, `gemmi`, `scipy`, `matplotlib`, and `pymol` locally on CPU.
- **Draft 1 (Local):** Build, harmonize, run `scilayer qa` + `scilayer cvd-check`, inspect `preview/composite.png`, `preview/cvd_check.png`, and any `*_matte.png`, then `scilayer export --targets pptx,bundle`.
- **Draft 2 (Canva Polish):** Import `exports/design.pptx` into **Canva** using the installed **Canva MCP plugin** and/or **browser subagent** on `canva.com`. **Actively upgrade weak visual elements** using Canva's **Elements library** or **Canva AI (`generate-image` + `remove-background`)** — not just repositioning text — while **re-verifying every `soul_target` in `CREDITS.md`**, and record changes in `canva_polish_notes.md`.
