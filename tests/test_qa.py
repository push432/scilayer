"""Tests for automated QA validation rules v2."""

from PIL import Image

from scilayer.qa import run_qa
from scilayer.schema import BBox, IllustrationManifest, LayerSpec, TextStyle


def test_qa_detects_text_overlap_and_missing_asset(tmp_path):
    manifest = IllustrationManifest(
        job_id="qa_fail",
        title="QA Fail Test",
        layers=[
            LayerSpec(
                id="missing_obj",
                name="Missing",
                z_index=10,
                kind="raster_object",
                bbox=BBox(x=0.1, y=0.1, w=0.3, h=0.3),
            ),
            LayerSpec(
                id="lbl_a",
                name="A",
                z_index=20,
                kind="text_label",
                bbox=BBox(x=0.2, y=0.2, w=0.2, h=0.1),
                text="Alpha",
                text_style=TextStyle(font_family="Arial"),
            ),
            LayerSpec(
                id="lbl_b",
                name="B",
                z_index=30,
                kind="text_label",
                bbox=BBox(x=0.22, y=0.21, w=0.2, h=0.1),
                text="Beta",
                text_style=TextStyle(font_family="Arial"),
            ),
        ],
    )
    report = run_qa(manifest, tmp_path)
    codes = {i.code for i in report.errors}
    assert not report.passed
    assert "MISSING_ASSET" in codes
    assert "TEXT_OVERLAP" in codes


def test_qa_warns_on_opaque_raster_chroma_mismatch_and_overflow(tmp_path):
    opaque_path = tmp_path / "opaque.png"
    Image.new("RGBA", (100, 100), (15, 76, 129, 255)).save(opaque_path)
    manifest = IllustrationManifest(
        job_id="qa_warn",
        title="QA Warn",
        layers=[
            LayerSpec(
                id="obj",
                name="Green Chloroplast",
                z_index=10,
                kind="raster_object",
                bbox=BBox(x=0.1, y=0.1, w=0.4, h=0.4),
                asset_path="opaque.png",
                chroma_hex="#00FF00",
                prompt="Teal chloroplast with label 'ATP'",
            ),
            LayerSpec(
                id="lbl_overflow",
                name="Overflow",
                z_index=20,
                kind="text_label",
                bbox=BBox(x=0.6, y=0.2, w=0.12, h=0.04),
                text="This is a very long label that overflows its tiny box badly",
                text_style=TextStyle(font_family="Arial", font_size_pt=18),
            ),
        ],
    )
    report = run_qa(manifest, tmp_path)
    warn_codes = {i.code for i in report.warnings}
    err_codes = {i.code for i in report.errors}
    assert "LOW_TRANSPARENCY" in warn_codes
    assert "BORDER_OPAQUE" in warn_codes
    assert "PROMPT_TEXT_RISK" in warn_codes
    assert "CHROMA_MISMATCH" in warn_codes
    assert "TEXT_OVERFLOW" in err_codes
