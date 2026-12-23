# Canva Handoff — Example 2 (3D): Ray-Traced Multi-Subunit F0–F1 ATP Synthase

- **Job ID:** `ex2_3d_atp_synthase`
- **Canvas Size:** `13.333 × 7.500 in`
- **Style Preset:** `nature_reviews`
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
| 01 | `z5` | `legend_card` | vector_shape | Annotations | - | - |
| 02 | `z10` | `lipid_disc_3d` | render_3d | 3D Membrane | png_layers/02_lipid_disc_3d.png | - |
| 03 | `z20` | `f0_c_ring_3d` | render_3d | 3D Subunits | png_layers/03_f0_c_ring_3d.png | - |
| 04 | `z25` | `gamma_rotor_3d` | render_3d | 3D Subunits | png_layers/04_gamma_rotor_3d.png | - |
| 05 | `z30` | `f1_alpha_subunits_3d` | render_3d | 3D Subunits | png_layers/05_f1_alpha_subunits_3d.png | - |
| 06 | `z32` | `f1_beta_subunits_3d` | render_3d | 3D Subunits | png_layers/06_f1_beta_subunits_3d.png | - |
| 07 | `z35` | `f0_a_stator_3d` | render_3d | 3D Subunits | png_layers/07_f0_a_stator_3d.png | - |
| 08 | `z50` | `swatch_alpha` | vector_shape | Annotations | - | - |
| 09 | `z50` | `swatch_beta` | vector_shape | Annotations | - | - |
| 10 | `z50` | `swatch_c` | vector_shape | Annotations | - | - |
| 11 | `z50` | `swatch_gamma` | vector_shape | Annotations | - | - |
| 12 | `z50` | `swatch_stator` | vector_shape | Annotations | - | - |
| 13 | `z60` | `title_3d` | text_label | Annotations | - | - |
| 14 | `z61` | `subtitle_3d` | text_label | Annotations | - | - |
| 15 | `z62` | `legend_heading` | text_label | Annotations | - | - |
| 16 | `z63` | `leg_c` | text_label | Annotations | - | - |
| 17 | `z64` | `leg_stator` | text_label | Annotations | - | - |
| 18 | `z65` | `leg_gamma` | text_label | Annotations | - | - |
| 19 | `z66` | `leg_alpha` | text_label | Annotations | - | - |
| 20 | `z67` | `leg_beta` | text_label | Annotations | - | - |
| 21 | `z68` | `leg_note` | text_label | Annotations | - | - |
| 22 | `z69` | `lbl_footer_3d` | text_label | Annotations | - | - |
