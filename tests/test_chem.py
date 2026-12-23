"""Tests for RDKit 2D/3D accurate molecular depictions."""

from PIL import Image

from scilayer.chem import generate_molecule_3d_sdf, render_molecule_2d
from scilayer.image_ops import analyze_alpha
from scilayer.schema import StyleGuide


def test_rdkit_2d_molecule_transparent_svg_and_png(tmp_path):
    svg = tmp_path / "ibuprofen.svg"
    png = tmp_path / "ibuprofen.png"
    info = render_molecule_2d("ibuprofen", svg, png, style=StyleGuide(), width_px=480, height_px=320)
    assert info["formula"] == "C13H18O2"
    assert svg.is_file()
    assert png.is_file()
    assert "<svg" in svg.read_text(encoding="utf-8")
    im = Image.open(png).convert("RGBA")
    assert analyze_alpha(im)["transparent_pct"] > 50.0


def test_rdkit_3d_etkdg_sdf(tmp_path):
    sdf = tmp_path / "caffeine.sdf"
    info = generate_molecule_3d_sdf("caffeine", sdf)
    assert sdf.is_file()
    assert info["num_atoms"] > 10
    assert "V2000" in sdf.read_text(encoding="utf-8")
