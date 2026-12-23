# Stage 2 — Canva AI Polish Notes (`blind_tio2_carbon_v4` → v4.1)

- **Canva Design ID:** `DAHeivJj58Y`
- **Edit URL:** https://www.canva.com/d/igBJ_C-82oh9DD2
- **View URL:** https://www.canva.com/d/NJFgTxmle7k6Zft
- **Active Editing Transaction:** `7727577221072554198` (`committed` — permanently saved!)
- **Previous Transaction:** `7825530511839606339` (`cancelled`)

## Real Canva AI (`generate-image` + `remove-background`) Component Replacements
1. **Panel A UV Rays:** `MAHeigWISHE` → background removed `MAHeiilBMHQ` (luminous parallel violet shafts, positioned clear of `"UV (<387 nm)"`)
2. **Panel A Reflected Visible Beam:** `MAHeiqPM7Ms` → background removed `MAHeirjSkyw` (volumetric golden-amber bounce beam)
3. **Panel B Combined UV+Vis Beam:** `MAHeii1_aPs` → background removed `MAHeijDDPW4` (volumetric amber ribbon fused with violet UV streak)

## Uploaded High-Contrast Scientific Assets (`create-upload-url` → live `DAHeivJj58Y`)
1. **~50% Edge-Wrapped 3D Carbon Shell:** `MAHeimMC264` (`layers/graphene_wrapped_b.png`), layered neatly behind the white `Carbon (ASE/3D)` card
2. **Bold RDKit Naphthalene (PAH motif):** `MAHeimnBLow` (`layers/mol_pah.png`, `bond_line_width=6.8`, `#0F172A` carbon)
3. **Bold RDKit Benzophenone (Ketone motif):** `MAHeisp4MFM` (`layers/mol_ketone.png`, `bond_line_width=6.8`)
4. **Bold RDKit 4-Chlorophenol (Phenolic motif):** `MAHeioa90bM` (`layers/mol_phenol.png`, `bond_line_width=6.8`)

## Directional Flow & Label Fixes Applied in Canva
- Relabeled Panel A class label to `"Micropollutants\n(Class motifs, <1 µg/L)"` (fixed accidental over-specification of one compound).
- Preserved `"UV (<387 nm)\nEg ≈ 3.2 eV"` clear of the UV ray graphic.
- Added explicit filled `#D55E00` triangle arrowheads on Panel A's recombination curve and both quenching branches, plus a crisp `"•OH"` rounded origin pill.
- Aligned enriched Panel B RDKit motifs cleanly between the wrapped carbon shell and Badges `2`/`3`.
- Permanent core fix also landed in `src/scilayer/exporters/pptx_export.py` (`_add_arrowhead_poly`) so Canva never strips arrowheads from curved freeform arrows on future PPTX imports.

## Locked `soul_targets` Verification
- [x] `st_solar_gap` — Luminous reflected Vis beam in A vs. combined UV+Vis beam in B intact.
- [x] `st_tio_c_bond` — Covalent `Ti–O–C` bridge inside zoom circle intact.
- [x] `st_e_extraction` — Dashed loss arrow with arrowhead in A vs. bold solid navy `e⁻` arrow into wrapped carbon in B intact.
- [x] `st_selective_enrichment` — 3 distinct bold RDKit class motifs (PAH, ketone, phenolic) + excluded bulky NOM in B intact.

## Page 2 — Clean Editable Final Draft (`PBkJJGRbGhhGQlJy`)
- Added as a dedicated **1344 × 672 px** second page inside `DAHeivJj58Y` (`"Final Draft — v4.1 (Canva AI + RDKit Class Motifs)"`) so Page 1 remains available for comparison.
- Built entirely from **native editable Canva elements + Canva AI transparent media** (zero flattened screenshot):
  - Panel tint cards (`#FFF6F2` / `#F0F7FF`), bold rounded footer banners (`#C2410C` / `#004E89`)
  - 3 Canva AI transparent luminous light beams (`MAHeiilBMHQ`, `MAHeirjSkyw`, `MAHeijDDPW4`) aligned to crystal facets
  - Both TiO₂ crystals (`MAHeirUbfTE`), CB/VB bands (`MAHeivFBqbw`), ~50% edge-wrapped 3D carbon shell (`MAHeimMC264`) tucked cleanly behind the white `Carbon (ASE/3D)` card + all 4 exact ASE/PyMOL 3D icons (`MAHeiiEJfOw`, `MAHeigiCH2g`, `MAHeimZin10`, `MAHeiqTXtJA`)
  - All 6 stamps of the 3 bold RDKit micropollutant class motifs (`MAHeimnBLow` naphthalene, `MAHeisp4MFM` benzophenone, `MAHeioa90bM` 4-chlorophenol) + both NOM bundles (`MAHeitRwLCo`) + `Ti–O–C` zoom cone (`MAHeijIpqNM`) & 3D bond (`MAHeivqSALA`)
  - Explicit filled directional arrowheads & solid shafts: curved `e⁻ → h⁺` recombination arrow, `•OH` pill + 2 solid quenching arrows, `"Target Missed"` arrow + bold T-bar stop cap, solid navy downward `e⁻` arrow, curved navy `Ti–O–C → wrapped carbon` extraction arrow, and teal enrichment arrow
  - Styled bold publication typography hierarchy (title `30 px`, panel headers `18 px`, white badges & footers `15 px`, color-coded callouts)
- Status: **transaction `7727577221072554198` (`committed` — permanently saved in Canva!)**
