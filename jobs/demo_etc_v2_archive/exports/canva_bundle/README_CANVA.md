# Canva Handoff — Mitochondrial Electron Transport & ATP Synthesis (v2)

- **Job ID:** `demo_etc`
- **Canvas Size:** `13.333 × 7.500 in`
- **Style Preset:** `biorender_clean`
- **Palette:** `#FFFFFF` `#0F4C81` `#2A9D8F` `#E9C46A` `#E76F51` `#6D597A` `#1F2937`
- **Default Font:** `Arial`
- **Background:** `#FFFFFF`

## Fast Import (Recommended)

1. Upload **`../design.pptx`** into Canva (**Home → Upload** or drag-and-drop), *or* use the Canva MCP plugin (`import-design-from-url`).
2. Every `text_label` arrives as a **native editable Canva text box**; every `callout_leader` arrives as an editable connector line; every plot/vector/illustration arrives as a separate movable transparent PNG.
3. Optional polish inside Canva:
   - Use **Canva Magic Edit / Expand / Generate Image** on individual raster assets if you want extra variations.
   - Swap any vector icon/diagram with its editable SVG from `svg_vectors/` (already sanitized to SVG 1.1 Presentation Attributes, ≤ 3 MB) to recolor paths directly in Canva.

## Layer Stack (Bottom → Top)

| # | Z | ID | Kind | Group | PNG Layer | SVG Vector |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 01 | `z5` | `ims_zone` | vector_shape | Background | - | - |
| 02 | `z10` | `lipid_bilayer_grp` | unit_group | Background | - | - |
| 03 | `z20` | `etc_complexes` | vector_svg | Structures | png_layers/03_etc_complexes.png | svg_vectors/03_etc_complexes.svg |
| 04 | `z30` | `atp_synthase` | raster_object | Structures | png_layers/04_atp_synthase.png | - |
| 05 | `z35` | `proton_plot` | code_plot | Plots | png_layers/05_proton_plot.png | svg_vectors/05_proton_plot.svg |
| 06 | `z40` | `arrow_et_1` | callout_leader | Pathways | - | - |
| 07 | `z41` | `arrow_et_2` | callout_leader | Pathways | - | - |
| 08 | `z42` | `arrow_h_i` | callout_leader | Pathways | - | - |
| 09 | `z43` | `arrow_h_iii` | callout_leader | Pathways | - | - |
| 10 | `z44` | `arrow_h_iv` | callout_leader | Pathways | - | - |
| 11 | `z45` | `arrow_h_atp` | callout_leader | Pathways | - | - |
| 12 | `z50` | `title_main` | text_label | Annotations | - | - |
| 13 | `z51` | `subtitle` | text_label | Annotations | - | - |
| 14 | `z52` | `lbl_ims` | text_label | Annotations | - | - |
| 15 | `z53` | `lbl_matrix` | text_label | Annotations | - | - |
| 16 | `z54` | `lbl_c1` | text_label | Annotations | - | - |
| 17 | `z55` | `lbl_c3` | text_label | Annotations | - | - |
| 18 | `z56` | `lbl_c4` | text_label | Annotations | - | - |
| 19 | `z57` | `lbl_atp_title` | text_label | Annotations | - | - |
| 20 | `z58` | `lbl_footer` | text_label | Annotations | - | - |
