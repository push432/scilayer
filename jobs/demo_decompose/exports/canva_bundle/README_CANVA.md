# Canva Handoff — Decomposed Signaling Cascade (Zero-Key Hybrid)

- **Job ID:** `demo_decompose`
- **Canvas Size:** `13.333 × 7.500 in`
- **Style Preset:** `journal:cell`
- **Palette:** `#FFFFFF` `#005F73` `#0A9396` `#94D2BD` `#EE9B00` `#CA6702` `#AE2012` `#1F2937`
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
| 01 | `z10` | `cutout_00` | raster_object | Extracted Objects | png_layers/01_cutout_00.png | - |
| 02 | `z20` | `cutout_02` | raster_object | Extracted Objects | png_layers/02_cutout_02.png | - |
| 03 | `z30` | `cutout_01` | raster_object | Extracted Objects | png_layers/03_cutout_01.png | - |
| 04 | `z80` | `arr_1_2` | callout_leader | Pathways | - | - |
| 05 | `z81` | `arr_2_3` | callout_leader | Pathways | - | - |
| 06 | `z100` | `title_dec` | text_label | Annotations | - | - |
| 07 | `z101` | `lbl_1` | text_label | Annotations | - | - |
| 08 | `z102` | `lbl_2` | text_label | Annotations | - | - |
| 09 | `z103` | `lbl_3` | text_label | Annotations | - | - |
