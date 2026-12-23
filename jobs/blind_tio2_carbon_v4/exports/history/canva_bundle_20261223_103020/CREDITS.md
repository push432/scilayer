# Credits, Licenses & Scientific Contract — Figure 1: Bare TiO2 vs. TiO2–Carbon Hybrid (v4)

- **Job ID:** `blind_tio2_carbon_v4`
- **Target Journal:** Nature Reviews (`min_font_pt=6.0`, `min_dpi=300`)

## Single-Glance Story Contract
- **Story Flow:** Bare TiO2 loses visible light to rapid e-/h+ recombination and matrix quenching, while a covalent Ti-O-C hybrid extends solar harvesting, extracts electrons into sp2 carbon, and pre-concentrates pollutants for selective oxidation.
- **Reading Path:** `dual_panel_compare`
- **Redundant Encoding (CVD):** `verified`

## Locked Soul Targets (Verify After Canva Stage 2 Polish)

- [ ] **st_solar_gap:** Bare TiO2 reflects visible light (lambda > 400 nm) whereas hybrid harvests UV + visible *(layers: `uv_rays_a`, `vis_ray_a`, `vis_ray_b`, `txt_1a`, `txt_1b`; preserve: Reflected visible beam in Panel A; Combined UV+Vis beam in Panel B)*
- [ ] **st_tio_c_bond:** Covalent Ti-O-C interfacial bridge links anatase TiO2 to sp2 carbon via bridging O *(layers: `zoom_circle_bg`, `ti_o_c_inset_3d`, `txt_zoom_title`; preserve: Cyan Ti, vermilion bridging O, charcoal C spheres clearly connected)*
- [ ] **st_e_extraction:** Dashed recombination loss in Panel A vs directed e- transfer into sp2 carbon in Panel B *(layers: `arrow_recomb`, `arrow_e_extract`, `graphene_patch_b`; preserve: Dashed loss arrow in A; Solid navy extraction arrow + Ti-O-C -> wrapped carbon arrow in B)*
- [ ] **st_selective_enrichment:** Distinct RDKit micropollutant class motifs enriched at the wrapped carbon-TiO2 interface while bulky NOM is excluded *(layers: `pollutants_grp`, `nom_panel_a`, `nom_panel_b`; preserve: 3 distinct bold RDKit class motifs (PAH, ketone, phenolic); NOM sterically separated in B)*

## Scientific Audit Log

- **`af_mol_accuracy` [CORRECTED]:** Original flat JPG used generic fused/substituted hexagons for a class of micropollutants; earlier v4 over-specified a single drug (carbamazepine). → *Replaced with 3 distinct bold RDKit representative scaffold classes (naphthalene PAH, benzophenone ketone, 4-chlorophenol phenolic) labeled as class motifs.*
- **`af_cvd_contrast` [CORRECTED]:** Original red-vs-green semantics and pale flat canvas reduce CVD safety and contrast. → *Switched to CVD-safe Okabe-Ito-derived vermilion (#D55E00), deep navy (#004E89), teal (#008B74), and amber (#E69F00) with dashed/solid redundant encoding.*

## Asset Sources & Licenses

- **scilayer assets_lib (Nano Banana)** — `CC0` — Panel A Bare TiO2 Crystal
