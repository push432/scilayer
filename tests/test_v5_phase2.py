"""Tests for scilayer v5 Phase 2 (harmonizer gradients/rgb, WCAG, class check, import-dir, PDF/TIFF)."""

from __future__ import annotations

from pathlib import Path

from scilayer.assets_lib import import_directory_assets, search_assets
from scilayer.exporters.print_export import export_print_pdf, export_print_tiff
from scilayer.harmonizer import harmonize_svg
from scilayer.qa import run_qa
from scilayer.schema import BBox, IllustrationManifest, LayerSpec, StyleGuide, TextStyle, UnitGroupSpec


def test_lim13_harmonizer_gradients_rgb_and_cpk_role() -> None:
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
        '<defs><linearGradient id="g"><stop offset="0%" stop-color="#FF55AA"/></linearGradient></defs>'
        '<rect x="0" y="0" width="50" height="50" fill="url(#g)" stroke="rgb(200,100,220)" stroke-width="2"/>'
        '<circle cx="70" cy="70" r="10" fill="#004E89"/>'
        '<circle cx="20" cy="70" r="5" fill="#123456" data-role="cpk"/>'
        "</svg>"
    )
    out, _ = harmonize_svg(svg, StyleGuide(palette_hex=["#0072B2", "#E69F00", "#009E73"]), preserve_cpk=True)
    assert "#FF55AA" not in out
    assert "rgb(200,100,220)" not in out
    assert "#004E89" in out  # Expanded CPK preserved
    assert "#123456" in out  # Explicit data-role="cpk" preserved


def test_lim03_lim26_class_overspec_and_wcag_contrast(tmp_path: Path) -> None:
    (tmp_path / "layers").mkdir()
    (tmp_path / "layers" / "one.png").write_bytes(b"fake")
    m = IllustrationManifest(
        job_id="p2_qa",
        title="Phase 2 QA",
        layers=[
            LayerSpec(
                id="mols",
                name="Micropollutant class motifs",
                z_index=1,
                kind="unit_group",
                generator="rdkit",
                bbox=BBox(x=0.1, y=0.1, w=0.3, h=0.2),
                unit_spec=UnitGroupSpec(mode="linear", unit_asset_path="layers/one.png", count=3),
            ),
            LayerSpec(
                id="pale_txt",
                name="Pale text",
                z_index=2,
                kind="text_label",
                text="Hard to read",
                bbox=BBox(x=0.5, y=0.5, w=0.2, h=0.1),
                text_style=TextStyle(color_hex="#E5E7EB", font_size_pt=10.0),
            ),
        ],
    )
    rep = run_qa(m, tmp_path)
    codes = {i.code for i in rep.warnings}
    assert "CLASS_OVER_SPECIFICATION" in codes
    assert "WCAG_CONTRAST_LOW" in codes


def test_lim27_import_directory_assets(tmp_path: Path) -> None:
    src = tmp_path / "incoming"
    src.mkdir()
    (src / "flask.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8" fill="#0072B2"/></svg>')
    (src / "beaker.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" fill="#E69F00"/></svg>')

    fake_root = tmp_path / "repo"
    (fake_root / "templates").mkdir(parents=True)
    res = import_directory_assets(src, domain="chemistry", source="TestLib", license_name="CC0", root=fake_root)
    assert res["imported"] == 2
    hits = search_assets(query="flask", domain="chemistry", root=fake_root)
    assert len(hits) == 1
    assert hits[0]["license"] == "CC0"


def test_lim26_print_pdf_and_tiff_export(tmp_path: Path) -> None:
    m = IllustrationManifest(
        job_id="print_demo",
        title="Print Export Demo",
        width_in=4.0,
        height_in=2.0,
        dpi=150,
        layers=[
            LayerSpec(
                id="box", name="Box", z_index=1, kind="vector_shape", shape_type="rounded_rect",
                shape_fill_hex="#004E89", bbox=BBox(x=0.1, y=0.2, w=0.8, h=0.6),
            )
        ],
    )
    pdf_info = export_print_pdf(m, tmp_path, tmp_path / "figure.pdf", dpi=150)
    tiff_info = export_print_tiff(m, tmp_path, tmp_path / "figure.tiff", target_dpi=300)
    assert Path(str(pdf_info["output_path"])).stat().st_size > 1000
    assert Path(str(tiff_info["output_path"])).stat().st_size > 1000
    assert tiff_info["width_px"] == 1200
