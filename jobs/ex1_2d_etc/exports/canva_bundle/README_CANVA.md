# Canva Handoff — Mitochondrial Electron Transport & Split F0–F1 ATP Synthase (2D)

- **Job ID:** `ex1_2d_etc`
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
| 02 | `z8` | `bilayer_core_band` | vector_shape | Background | - | - |
| 03 | `z10` | `lipid_bilayer_grp` | unit_group | Background | - | - |
| 04 | `z20` | `etc_complexes` | vector_svg | Structures | png_layers/04_etc_complexes.png | svg_vectors/04_etc_complexes.svg |
| 05 | `z25` | `f0_c_ring_back` | unit_group | ATP Synthase | - | - |
| 06 | `z26` | `f1_hexamer_back` | unit_group | ATP Synthase | - | - |
| 07 | `z30` | `gamma_stalk` | vector_svg | ATP Synthase | png_layers/07_gamma_stalk.png | svg_vectors/07_gamma_stalk.svg |
| 08 | `z35` | `f0_c_ring_front` | unit_group | ATP Synthase | - | - |
| 09 | `z36` | `f1_hexamer_front` | unit_group | ATP Synthase | - | - |
| 10 | `z38` | `stator_arm` | vector_svg | ATP Synthase | png_layers/10_stator_arm.png | svg_vectors/10_stator_arm.svg |
| 11 | `z39` | `proton_plot` | code_plot | Plots | png_layers/11_proton_plot.png | svg_vectors/11_proton_plot.svg |
| 12 | `z40` | `arrow_et_1` | callout_leader | Pathways | - | - |
| 13 | `z41` | `arrow_et_2` | callout_leader | Pathways | - | - |
| 14 | `z42` | `arrow_h_i` | callout_leader | Pathways | - | - |
| 15 | `z43` | `arrow_h_iii` | callout_leader | Pathways | - | - |
| 16 | `z44` | `arrow_h_iv` | callout_leader | Pathways | - | - |
| 17 | `z45` | `arrow_h_atp` | callout_leader | Pathways | - | - |
| 18 | `z50` | `title_main` | text_label | Annotations | - | - |
| 19 | `z51` | `subtitle` | text_label | Annotations | - | - |
| 20 | `z52` | `lbl_ims` | text_label | Annotations | - | - |
| 21 | `z53` | `lbl_matrix` | text_label | Annotations | - | - |
| 22 | `z54` | `lbl_c1` | text_label | Annotations | - | - |
| 23 | `z55` | `lbl_c3` | text_label | Annotations | - | - |
| 24 | `z56` | `lbl_c4` | text_label | Annotations | - | - |
| 25 | `z57` | `lbl_atp_title` | text_label | Annotations | - | - |
| 26 | `z58` | `lbl_footer` | text_label | Annotations | - | - |
