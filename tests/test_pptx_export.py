"""Tests for Canva-compatible PPTX v2 (shapes, curve/inhibit, opacity, live subscripts, svgBlip)."""

import zipfile

from PIL import Image, ImageDraw
from pptx import Presentation

from scilayer.exporters.bundle_export import export_canva_bundle
from scilayer.exporters.pptx_export import export_pptx
from scilayer.job import save_manifest
from scilayer.schema import BBox, IllustrationManifest, LayerSpec, TextStyle


def test_pptx_and_bundle_v2_features(tmp_path):
    layers_dir = tmp_path / "layers"
    svg_dir = tmp_path / "svg"
    layers_dir.mkdir()
    svg_dir.mkdir()

    im = Image.new("RGBA", (300, 200), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle([20, 20, 280, 180], radius=30, fill=(42, 157, 143, 255))
    im.save(layers_dir / "cell.png")

    (svg_dir / "cell.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" version="1.1" viewBox="0 0 100 20">'
        '<rect x="0" y="6" width="80" height="8" fill="#0F4C81"/></svg>',
        encoding="utf-8",
    )

    manifest = IllustrationManifest(
        job_id="export_demo",
        title="Export Demo v2",
        layers=[
            LayerSpec(
                id="bg_box",
                name="Compartment Box",
                z_index=5,
                kind="vector_shape",
                shape_type="rounded_rect",
                shape_fill_hex="#E0F2FE",
                shape_stroke_hex="#0F4C81",
                opacity=0.6,
                bbox=BBox(x=0.05, y=0.1, w=0.5, h=0.7),
            ),
            LayerSpec(
                id="cell",
                name="Cell Body",
                z_index=10,
                kind="raster_object",
                opacity=0.85,
                bbox=BBox(x=0.1, y=0.2, w=0.45, h=0.5),
                asset_path="layers/cell.png",
                svg_path="svg/cell.svg",
            ),
            LayerSpec(
                id="curve_arrow",
                name="Curved Pathway",
                z_index=20,
                kind="callout_leader",
                leader_style="curve",
                leader_from=(0.55, 0.36),
                leader_to=(0.68, 0.28),
                leader_arrow="end",
                bbox=BBox(x=0.55, y=0.25, w=0.15, h=0.15),
            ),
            LayerSpec(
                id="inhibit_arrow",
                name="Inhibition",
                z_index=25,
                kind="callout_leader",
                leader_style="elbow",
                leader_from=(0.55, 0.55),
                leader_to=(0.68, 0.62),
                leader_arrow="inhibit",
                bbox=BBox(x=0.55, y=0.52, w=0.15, h=0.12),
            ),
            LayerSpec(
                id="label_main",
                name="Main Label",
                z_index=30,
                kind="text_label",
                bbox=BBox(x=0.65, y=0.3, w=0.25, h=0.12),
                text="H^{+} & F_{0}–F_{1}",
                text_style=TextStyle(font_family="Arial", font_size_pt=18, bold=True, bg_pill_hex="#F1F5F9", bg_pill_opacity=0.7),
            ),
        ],
    )
    save_manifest(manifest, tmp_path)

    out_pptx = tmp_path / "exports" / "design.pptx"
    info = export_pptx(manifest, tmp_path, out_pptx, embed_svg=True)
    assert out_pptx.is_file()
    assert info["embedded_svgs"] == 1
    assert info["element_count"] == 8  # bg_box + cell + curve + head_end + elbow + inhibit_cap + pill + textbox

    prs = Presentation(str(out_pptx))
    names = [s.name for s in prs.slides[0].shapes]
    assert "bg_box" in names
    assert "inhibit_arrow_inhibit_cap" in names

    # Verify OOXML contains alpha, alphaModFix, subscript/superscript baseline, and embedded svg!
    with zipfile.ZipFile(out_pptx) as zf:
        slide_xml = zf.read("ppt/slides/slide1.xml").decode("utf-8")
        assert 'alpha val="60000"' in slide_xml
        assert 'alphaModFix amt="85000"' in slide_xml
        assert 'baseline="30000"' in slide_xml
        assert 'baseline="-25000"' in slide_xml
        assert any(name.endswith(".svg") for name in zf.namelist())

    bundle_info = export_canva_bundle(manifest, tmp_path, tmp_path / "exports" / "canva_bundle")
    assert bundle_info["png_layers"] == 1
    assert bundle_info["svg_vectors"] == 1
