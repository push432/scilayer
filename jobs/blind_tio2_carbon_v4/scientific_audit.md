# Scientific Integrity Audit — `blind_tio2_carbon_v4`

## Single-Glance Story Flow
> Bare TiO₂ wastes visible sunlight through rapid e⁻/h⁺ recombination and non-selective matrix quenching, whereas a covalent Ti–O–C hybrid extends solar harvesting, extracts electrons into sp² carbon, and pre-concentrates target pollutants at the interface for selective oxidation.

## Audit Findings (Resolved Prior to Draft 1)

| ID | Severity | Finding | Resolution |
| :--- | :--- | :--- | :--- |
| `af_mol_accuracy` | Warning | Original flat JPG drew generic fused hexagons for the trace micropollutant without defined functional groups or stereochemistry. | Replaced with chemically valid **carbamazepine** (`C₁₅H₁₂N₂O`, classic trace water micropollutant) depicted programmatically via **RDKit** with accurate aromaticity, bond lengths, and accessible CPK heteroatoms. |
| `af_carbon_geometry` | Info | Original carbon scaffolds (CNT, rGO, graphene patch) were stylized 2D/pseudo-3D sketches. | Replaced with real atomic coordinates built by **ASE** (`graphene_nanoribbon` 80-atom curved & 64-atom rippled sheets, `(6,6)` SWCNT 96 atoms) ray-traced via **PyMOL**. |
| `af_cvd_contrast` | Warning | Original red (`#B91C1C`) vs green/teal distinctions and pale flat canvas reduced legibility for colorblind readers and low-contrast displays. | Switched to **CVD-safe vermilion (`#D55E00`) vs deep navy (`#004E89`) vs teal (`#008B74`) vs amber (`#E69F00`)** with redundant encoding (dashed arcs, solid arrows, panel headings, numeric badges) + subtle panel tint gradients and drop shadows. |

## Locked Soul Targets
1. **`st_solar_gap`**: Bare TiO₂ reflects visible light (`λ > 400 nm`); hybrid harvests UV + visible (`E_g ≈ 2.2–2.7 eV`).
2. **`st_tio_c_bond`**: Covalent **`Ti–O–C`** interfacial bridge (cyan Ti, crimson O, charcoal C) clearly visible in magnified zoom inset.
3. **`st_e_extraction`**: Panel A shows dashed recombination loss; Panel B shows directed `e⁻` transfer into sp² carbon.
4. **`st_selective_enrichment`**: Real RDKit micropollutants enriched at the carbon–TiO₂ boundary (`<5 nm`); bulky NOM excluded sterically.
5. **`st_cvd_dual_encoding`**: All contrasting outcomes distinguishable under deuteranopia, protanopia, and tritanopia without relying on color alone.
