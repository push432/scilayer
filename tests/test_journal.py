"""Tests for target journal profile lookup, canvas presets, and QA enforcement."""

from scilayer.job import init_job, load_manifest
from scilayer.journal import lookup_journal_profile
from scilayer.qa import run_qa
from scilayer.schema import BBox, IllustrationManifest, LayerSpec, TextStyle


def test_cached_and_uncached_journal_profiles(tmp_path, monkeypatch):
    monkeypatch.setenv("SCILAYER_JOBS_DIR", str(tmp_path / "jobs"))
    jp, style, found = lookup_journal_profile("nature_reviews")
    assert found is True
    assert jp.min_font_pt == 6.0
    assert style.default_font == "Helvetica"

    stub_jp, _, found_stub = lookup_journal_profile("Journal of Imaginary Bio")
    assert found_stub is False
    assert stub_jp.researched is False

    job_dir = init_job("j_test", canvas="nature_2col", journal="nature")
    manifest, _ = load_manifest(job_dir)
    assert abs(manifest.width_in - 7.205) < 0.01
    assert manifest.journal_profile is not None
    assert (job_dir / "journal_profile.json").is_file()


def test_qa_enforces_journal_min_font_and_dpi(tmp_path):
    jp, style, _ = lookup_journal_profile("cell")
    manifest = IllustrationManifest(
        job_id="j_qa",
        title="Journal QA",
        dpi=150,
        journal_profile=jp,
        style=style,
        layers=[
            LayerSpec(
                id="tiny_lbl",
                name="Tiny",
                z_index=10,
                kind="text_label",
                bbox=BBox(x=0.1, y=0.1, w=0.3, h=0.08),
                text="Too small",
                text_style=TextStyle(font_family="Arial", font_size_pt=4.0),
            )
        ],
    )
    report = run_qa(manifest, tmp_path)
    assert not report.passed
    assert "JOURNAL_MIN_FONT" in {i.code for i in report.errors}
    assert "JOURNAL_DPI" in {i.code for i in report.warnings}
