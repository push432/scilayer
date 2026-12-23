# Canva Handoff — Figure 1: Conventional Bare TiO2 vs. Interface-Engineered TiO2–Carbon Hybrid

- **Job ID:** `blind_tio2_carbon`
- **Canvas Size:** `14.000 × 7.000 in`
- **Style Preset:** `nature_reviews`
- **Palette:** `#FFFFFF` `#1E3A5F` `#2A9D8F` `#B91C1C` `#7C3AED` `#F59E0B` `#374151`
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
| 01 | `z5` | `panel_divider` | vector_shape | Layout | - | - |
| 02 | `z6` | `footer_a_bar` | vector_shape | Layout | - | - |
| 03 | `z6` | `footer_b_bar` | vector_shape | Layout | - | - |
| 04 | `z12` | `uv_rays_a` | vector_svg | Solar Rays | png_layers/04_uv_rays_a.png | svg_vectors/04_uv_rays_a.svg |
| 05 | `z12` | `vis_ray_a` | vector_svg | Solar Rays | png_layers/05_vis_ray_a.png | svg_vectors/05_vis_ray_a.svg |
| 06 | `z12` | `vis_ray_b` | vector_svg | Solar Rays | png_layers/06_vis_ray_b.png | svg_vectors/06_vis_ray_b.svg |
| 07 | `z15` | `tio2_panel_a` | raster_object | Crystals | png_layers/07_tio2_panel_a.png | - |
| 08 | `z15` | `tio2_panel_b` | raster_object | Crystals | png_layers/08_tio2_panel_b.png | - |
| 09 | `z18` | `band_arcs_a` | vector_svg | Crystals | png_layers/09_band_arcs_a.png | svg_vectors/09_band_arcs_a.svg |
| 10 | `z20` | `nom_panel_a` | raster_object | Matrix | png_layers/10_nom_panel_a.png | - |
| 11 | `z20` | `nom_panel_b` | raster_object | Matrix | png_layers/11_nom_panel_b.png | - |
| 12 | `z22` | `graphene_patch_b` | raster_object | Crystals | png_layers/12_graphene_patch_b.png | - |
| 13 | `z24` | `crest_card` | vector_shape | Layout | - | - |
| 14 | `z25` | `pollutants_grp` | unit_group | Molecules | - | - |
| 15 | `z28` | `dot_e_a` | vector_shape | Crystals | - | - |
| 16 | `z28` | `dot_h_a` | vector_shape | Crystals | - | - |
| 17 | `z28` | `scaffold_biochar_3d` | raster_object | Carbon Scaffolds | png_layers/17_scaffold_biochar_3d.png | - |
| 18 | `z28` | `scaffold_cnt_3d` | raster_object | Carbon Scaffolds | png_layers/18_scaffold_cnt_3d.png | - |
| 19 | `z28` | `scaffold_cqd_3d` | raster_object | Carbon Scaffolds | png_layers/19_scaffold_cqd_3d.png | - |
| 20 | `z28` | `scaffold_rgo_3d` | raster_object | Carbon Scaffolds | png_layers/20_scaffold_rgo_3d.png | - |
| 21 | `z30` | `arrow_missed_target` | callout_leader | Pathways | - | - |
| 22 | `z30` | `arrow_quench_cl` | callout_leader | Pathways | - | - |
| 23 | `z30` | `arrow_quench_hco3` | callout_leader | Pathways | - | - |
| 24 | `z30` | `arrow_quench_nom` | callout_leader | Pathways | - | - |
| 25 | `z30` | `arrow_recomb` | callout_leader | Pathways | - | - |
| 26 | `z31` | `arrow_boundary_call` | callout_leader | Pathways | - | - |
| 27 | `z31` | `arrow_e_extract` | callout_leader | Pathways | - | - |
| 28 | `z32` | `zoom_cone` | vector_svg | Zoom Inset | png_layers/28_zoom_cone.png | svg_vectors/28_zoom_cone.svg |
| 29 | `z36` | `zoom_circle_bg` | vector_shape | Zoom Inset | - | - |
| 30 | `z38` | `ti_o_c_inset_3d` | render_3d | Zoom Inset | png_layers/30_ti_o_c_inset_3d.png | - |
| 31 | `z45` | `badge_1a` | vector_shape | Annotations | - | - |
| 32 | `z45` | `badge_1b` | vector_shape | Annotations | - | - |
| 33 | `z45` | `badge_2a` | vector_shape | Annotations | - | - |
| 34 | `z45` | `badge_2b` | vector_shape | Annotations | - | - |
| 35 | `z45` | `badge_3a` | vector_shape | Annotations | - | - |
| 36 | `z45` | `badge_3b` | vector_shape | Annotations | - | - |
| 37 | `z45` | `badge_4b` | vector_shape | Annotations | - | - |
| 38 | `z50` | `title_fig` | text_label | Annotations | - | - |
| 39 | `z51` | `hdr_panel_a` | text_label | Annotations | - | - |
| 40 | `z51` | `hdr_panel_b` | text_label | Annotations | - | - |
| 41 | `z52` | `num_1a` | text_label | Annotations | - | - |
| 42 | `z52` | `num_1b` | text_label | Annotations | - | - |
| 43 | `z52` | `num_2a` | text_label | Annotations | - | - |
| 44 | `z52` | `num_2b` | text_label | Annotations | - | - |
| 45 | `z52` | `num_3a` | text_label | Annotations | - | - |
| 46 | `z52` | `num_3b` | text_label | Annotations | - | - |
| 47 | `z52` | `num_4b` | text_label | Annotations | - | - |
| 48 | `z52` | `txt_1a` | text_label | Annotations | - | - |
| 49 | `z52` | `txt_1b` | text_label | Annotations | - | - |
| 50 | `z52` | `txt_2a` | text_label | Annotations | - | - |
| 51 | `z52` | `txt_2b` | text_label | Annotations | - | - |
| 52 | `z52` | `txt_3a` | text_label | Annotations | - | - |
| 53 | `z52` | `txt_3b` | text_label | Annotations | - | - |
| 54 | `z52` | `txt_4b` | text_label | Annotations | - | - |
| 55 | `z52` | `txt_e_a` | text_label | Annotations | - | - |
| 56 | `z52` | `txt_h_a` | text_label | Annotations | - | - |
| 57 | `z52` | `txt_ions_a` | text_label | Annotations | - | - |
| 58 | `z52` | `txt_missed` | text_label | Annotations | - | - |
| 59 | `z52` | `txt_nom_excl` | text_label | Annotations | - | - |
| 60 | `z52` | `txt_q_list` | text_label | Annotations | - | - |
| 61 | `z52` | `txt_recomb_in` | text_label | Annotations | - | - |
| 62 | `z52` | `txt_reflect_a` | text_label | Annotations | - | - |
| 63 | `z52` | `txt_target_a1` | text_label | Annotations | - | - |
| 64 | `z52` | `txt_target_a2` | text_label | Annotations | - | - |
| 65 | `z52` | `txt_tio2_a` | text_label | Annotations | - | - |
| 66 | `z52` | `txt_tio2_b` | text_label | Annotations | - | - |
| 67 | `z52` | `txt_uv_a` | text_label | Annotations | - | - |
| 68 | `z52` | `txt_vis_a` | text_label | Annotations | - | - |
| 69 | `z53` | `txt_crest_hdr` | text_label | Carbon Scaffolds | - | - |
| 70 | `z53` | `txt_scaf_0d` | text_label | Carbon Scaffolds | - | - |
| 71 | `z53` | `txt_scaf_1d` | text_label | Carbon Scaffolds | - | - |
| 72 | `z53` | `txt_scaf_2d` | text_label | Carbon Scaffolds | - | - |
| 73 | `z53` | `txt_scaf_3d` | text_label | Carbon Scaffolds | - | - |
| 74 | `z54` | `txt_zoom_legend` | text_label | Annotations | - | - |
| 75 | `z54` | `txt_zoom_title` | text_label | Annotations | - | - |
| 76 | `z55` | `txt_footer_a` | text_label | Annotations | - | - |
| 77 | `z55` | `txt_footer_b` | text_label | Annotations | - | - |
