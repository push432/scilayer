"""RDKit scientifically accurate 2D/3D molecular depiction generator."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from scilayer.renderers import rasterize_svg, sanitize_svg_for_canva
from scilayer.schema import StyleGuide

# Built-in offline SMILES reference library for common scientific/environmental molecules
COMMON_SMILES: dict[str, str] = {
    "naphthalene": "c1ccc2ccccc2c1",
    "phenol": "Oc1ccccc1",
    "4_chlorophenol": "Oc1ccc(Cl)cc1",
    "benzophenone": "O=C(c1ccccc1)c1ccccc1",
    "bisphenol_a": "CC(C)(c1ccc(O)cc1)c1ccc(O)cc1",
    "ibuprofen": "CC(C)Cc1ccc(C(C)C(=O)O)cc1",
    "carbamazepine": "NC(=O)N1c2ccccc2C=Cc2ccccc21",
    "caffeine": "Cn1c(=O)c2c(ncn2C)n(C)c1=O",
    "atrazine": "CCNc1nc(Cl)nc(NC(C)C)n1",
    "tetracycline": "CN(C)C1C(=O)C(C(N)=O)=C(O)C2(O)C(=O)C3=C(O)c4c(O)cccc4C(C)(O)C3CC12",
    "pfoa": "O=C(O)C(F)(F)C(F)(F)C(F)(F)C(F)(F)C(F)(F)C(F)(F)C(F)(F)F",
    "bicarbonate": "O=C(O)[O-]",
    "glucose": "OC[C@H]1OC(O)[C@H](O)[C@@H](O)[C@@H]1O",
    "atp": "Nc1ncnc2c1ncn2[C@@H]1O[C@H](COP(=O)(O)OP(=O)(O)OP(=O)(O)O)[C@@H](O)[C@H]1O",
    "adp": "Nc1ncnc2c1ncn2[C@@H]1O[C@H](COP(=O)(O)OP(=O)(O)O)[C@@H](O)[C@H]1O",
    "nadh": "NC(=O)C1=CN([C@@H]2O[C@H](COP(=O)(O)OP(=O)(O)OC[C@H]3O[C@@H](n4cnc5c(N)ncnc54)[C@H](O)[C@@H]3O)[C@@H](O)[C@H]2O)C=CC1",
}


def resolve_smiles(smiles: Optional[str] = None, name: Optional[str] = None) -> str:
    if smiles and smiles.strip():
        return smiles.strip()
    if name:
        key = name.strip().lower().replace("-", "_").replace(" ", "_")
        if key in COMMON_SMILES:
            return COMMON_SMILES[key]
        raise ValueError(
            f"Molecule name '{name}' not in offline lookup table. Pass explicit --smiles. "
            f"Known offline names: {', '.join(sorted(COMMON_SMILES))}"
        )
    raise ValueError("Provide either 'smiles' or a known 'name'.")


def _hex_to_rgb_tuple(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def render_molecule_2d(
    smiles_or_name: str,
    out_svg: Path,
    out_png: Path,
    style: Optional[StyleGuide] = None,
    width_px: int = 900,
    height_px: int = 600,
    bond_line_width: float = 5.5,
    preserve_cpk: bool = True,
) -> dict[str, object]:
    """Generate a publication-accurate transparent 2D SVG + PNG chemical structure via RDKit."""
    from rdkit import Chem
    from rdkit.Chem import rdDepictor, rdMolDescriptors
    from rdkit.Chem.Draw import rdMolDraw2D

    # Allow passing either SMILES or a known name directly
    key = smiles_or_name.strip().lower().replace("-", "_").replace(" ", "_")
    smiles = COMMON_SMILES.get(key, smiles_or_name.strip())
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"RDKit could not parse SMILES: '{smiles}'")

    rdDepictor.SetPreferCoordGen(True)
    rdDepictor.Compute2DCoords(mol)

    drawer = rdMolDraw2D.MolDraw2DSVG(width_px, height_px)
    opts = drawer.drawOptions()
    opts.clearBackground = False  # True transparent background!
    opts.bondLineWidth = float(bond_line_width)
    opts.padding = 0.08
    opts.addStereoAnnotation = True
    opts.minFontSize = 22
    opts.maxFontSize = 48
    if not preserve_cpk and style is not None:
        opts.useBWAtomPalette()

    if style is not None:
        c_rgb = _hex_to_rgb_tuple("#0F172A" if bond_line_width >= 4.5 else style.stroke_color_hex)
        opts.updateAtomPalette({6: c_rgb})
        # High-contrast accessible heteroatom hues when preserve_cpk is True
        if preserve_cpk:
            opts.updateAtomPalette(
                {
                    6: c_rgb,
                    7: (0.0, 0.306, 0.537),   # Deep Navy for N
                    8: (0.725, 0.110, 0.110), # Deep Crimson for O
                    17: (0.0, 0.420, 0.329),  # Deep Teal for Cl
                    9: (0.0, 0.420, 0.329),   # Deep Teal for F
                    15: (0.72, 0.33, 0.0),    # Deep Amber-Rust for P
                    16: (0.68, 0.46, 0.0),    # Deep Ochre for S
                }
            )

    drawer.DrawMolecule(mol)
    drawer.FinishDrawing()
    raw_svg = drawer.GetDrawingText()
    cleaned_svg, warnings = sanitize_svg_for_canva(raw_svg)

    out_svg.parent.mkdir(parents=True, exist_ok=True)
    out_svg.write_text(cleaned_svg, encoding="utf-8")
    rasterize_svg(out_svg, out_png, output_width=width_px)

    return {
        "smiles": smiles,
        "formula": rdMolDescriptors.CalcMolFormula(mol),
        "svg_path": str(out_svg),
        "png_path": str(out_png),
        "warnings": warnings,
    }


_TRANSITION_METALS = {
    21, 22, 23, 24, 25, 26, 27, 28, 29, 30,
    39, 40, 41, 42, 43, 44, 45, 46, 47, 48,
    72, 73, 74, 75, 76, 77, 78, 79, 80,
}


def generate_molecule_3d_sdf(smiles_or_name: str, out_sdf: Path, seed: int = 42) -> dict[str, object]:
    """Generate an ETKDGv3 + MMFF94 optimized 3D conformer SDF file ready for PyMOL."""
    from rdkit import Chem
    from rdkit.Chem import AllChem

    key = smiles_or_name.strip().lower().replace("-", "_").replace(" ", "_")
    smiles = COMMON_SMILES.get(key, smiles_or_name.strip())
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"RDKit could not parse SMILES: '{smiles}'")

    warnings: list[str] = []
    if any(atom.GetAtomicNum() == 0 for atom in mol.GetAtoms()):
        return {
            "smiles": smiles,
            "num_atoms": mol.GetNumAtoms(),
            "sdf_path": None,
            "geometry_confidence": "unsupported_2d_only",
            "warnings": [
                "SMILES contains dummy/polymer attachment atoms ('*'); 3D ETKDG embedding skipped. Use render_molecule_2d() instead."
            ],
        }

    has_metal = any(atom.GetAtomicNum() in _TRANSITION_METALS for atom in mol.GetAtoms())
    geometry_confidence = "high"
    if has_metal:
        geometry_confidence = "approximate"
        warnings.append(
            "Molecule contains transition-metal/organometallic center(s); RDKit UFF/MMFF 3D geometry is approximate. Prefer crystal/DFT coordinates for publication."
        )

    mol = Chem.AddHs(mol)
    params = AllChem.ETKDGv3()
    params.randomSeed = seed
    try:
        status = AllChem.EmbedMolecule(mol, params)
    except RuntimeError as exc:
        return {
            "smiles": smiles,
            "num_atoms": mol.GetNumAtoms(),
            "sdf_path": None,
            "geometry_confidence": "failed_embedding",
            "warnings": warnings + [f"RDKit 3D embedding failed: {exc}"],
        }
    if status != 0:
        return {
            "smiles": smiles,
            "num_atoms": mol.GetNumAtoms(),
            "sdf_path": None,
            "geometry_confidence": "failed_embedding",
            "warnings": warnings + [f"RDKit ETKDGv3 conformer embedding returned status {status}."],
        }
    try:
        if has_metal:
            AllChem.UFFOptimizeMolecule(mol)
        else:
            res = AllChem.MMFFOptimizeMolecule(mol)
            if res != 0:
                AllChem.UFFOptimizeMolecule(mol)
                geometry_confidence = "approximate"
    except Exception:
        try:
            AllChem.UFFOptimizeMolecule(mol)
            geometry_confidence = "approximate"
        except Exception as exc:
            warnings.append(f"Force-field optimization skipped: {exc}")
            geometry_confidence = "approximate"

    out_sdf.parent.mkdir(parents=True, exist_ok=True)
    writer = Chem.SDWriter(str(out_sdf))
    writer.write(mol)
    writer.close()
    return {
        "smiles": smiles,
        "num_atoms": mol.GetNumAtoms(),
        "sdf_path": str(out_sdf),
        "geometry_confidence": geometry_confidence,
        "warnings": warnings,
    }
