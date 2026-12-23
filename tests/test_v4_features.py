"""Tests for CVD hard gate, ScientificContract QA, OOXML shadows/gradients, and role sizing."""

import zipfile

from PIL import Image

from scilayer.cvd import check_palette_cvd, render_cvd_check_grid
from scilayer.exporters.pptx_export import export_pptx
from scilayer.qa import run_qa
from scilayer.schema import (
    BBox,
    IllustrationManifest,
    LayerSpec,
    Render3DSpec,
    ScientificAuditFlag,
    ScientificContract,
    SoulTarget,
    StyleGuide,
    TextStyle,
)


def test_cvd_fails_red_green_and_passes_okabe_ito(tmp_path):
    bad = check_palette_cvd(["#FFFFFF", "#DC2626", "#16A34A", "#1F2937"])
    assert not bad.passed
    assert any(c.condition in ("deuteranopia", "protanopia") for c in bad.conflicts)

    good = check_palette_cvd(["#FFFFFF", "#0072B2", "#E69F00", "#009E73", "#CC79A7", "#1F2937"])
    assert good.passed

    comp = tmp_path / "comp.png"
    Image.new("RGB", (300, 150), (255, 255, 255)).save(comp)
    grid = render_cvd_check_grid(comp, tmp_path / "cvd_check.png", palette_hex=["#0072B2", "#E69F00"])
    assert grid.is_file()


def test_qa_blocks_open_audit_broken_soul_and_cvd(tmp_path):
    manifest = IllustrationManifest(
        job_id="contract_qa",
        title="Contract QA",
        style=StyleGuide(palette_hex=["#FFFFFF", "#DC2626", "#16A34A"]),
        scientific_contract=ScientificContract(
            story_flow="",
            soul_targets=[SoulTarget(id="st1", claim="Must keep", layer_ids=["gone_layer"])],
            audit_flags=[ScientificAuditFlag(id="af1", severity="error", description="Wrong formula")],
        ),
        layers=[
            LayerSpec(
                id="tiny_body",
                name="Tiny",
                z_index=10,
                kind="text_label",
                bbox=BBox(x=0.1, y=0.1, w=0.4, h=0.08),
                text="Small text",
                text_style=TextStyle(font_family="Arial", font_size_pt=6.0, role="body"),
            ),
            LayerSpec(
                id="inset_3d",
                name="Inset",
                z_index=20,
                kind="render_3d",
                bbox=BBox(x=0.6, y=0.1, w=0.2, h=0.2),
                asset_path="missing.png",
                render_3d=Render3DSpec(ray_width=400, ray_height=400, trim_to_bbox=True),
            ),
        ],
    )
    rep = run_qa(manifest, tmp_path)
    err_codes = {i.code for i in rep.errors}
    warn_codes = {i.code for i in rep.warnings}
    assert "SCIENTIFIC_AUDIT_OPEN" in err_codes
    assert "SOUL_TARGET_BROKEN" in err_codes
    assert "CVD_CONFLICT" in err_codes
    assert "MISSING_STORY_FLOW" in warn_codes
    assert "TEXT_TOO_SMALL" in warn_codes
    # Sub-canvas trimmed 3D inset must NOT raise benign ASPECT_RATIO_MISMATCH warning!
    assert "ASPECT_RATIO_MISMATCH" not in warn_codes


def test_pptx_emits_outer_shadow_and_gradient_xml(tmp_path):
    manifest = IllustrationManifest(
        job_id="fx_demo",
        title="FX Demo",
        layers=[
            LayerSpec(
                id="card",
                name="Gradient Card",
                z_index=10,
                kind="vector_shape",
                shape_type="rounded_rect",
                shape_fill_hex="#EFF6FF",
                shape_gradient_end_hex="#DBEAFE",
                shape_gradient_angle=90.0,
                shadow=True,
                bbox=BBox(x=0.1, y=0.1, w=0.4, h=0.5),
            )
        ],
    )
    out = tmp_path / "fx.pptx"
    export_pptx(manifest, tmp_path, out)
    with zipfile.ZipFile(out) as zf:
        xml = zf.read("ppt/slides/slide1.xml").decode("utf-8")
        assert "outerShdw" in xml
        assert "gradFill" in xml
