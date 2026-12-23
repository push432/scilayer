"""Tests for scilayer manifest schema and job persistence."""

import pytest
from pydantic import ValidationError

from scilayer.job import init_job, load_manifest
from scilayer.schema import BBox, IllustrationManifest, LayerSpec


def test_bbox_rejects_out_of_bounds():
    with pytest.raises(ValidationError):
        BBox(x=0.8, y=0.1, w=0.3, h=0.2)


def test_duplicate_layer_ids_rejected():
    with pytest.raises(ValidationError, match="Duplicate layer IDs"):
        IllustrationManifest(
            job_id="dup_test",
            title="Dup",
            layers=[
                LayerSpec(id="a", name="A", z_index=10, kind="raster_object", bbox=BBox(x=0, y=0, w=0.5, h=0.5)),
                LayerSpec(id="a", name="A2", z_index=20, kind="raster_object", bbox=BBox(x=0.1, y=0.1, w=0.5, h=0.5)),
            ],
        )


def test_text_label_requires_text():
    with pytest.raises(ValidationError, match="requires non-empty 'text'"):
        LayerSpec(id="lbl", name="Label", z_index=10, kind="text_label", bbox=BBox(x=0.1, y=0.1, w=0.2, h=0.1))


def test_callout_leader_requires_endpoints():
    with pytest.raises(ValidationError, match="leader_from"):
        LayerSpec(id="arr", name="Arrow", z_index=10, kind="callout_leader", bbox=BBox(x=0.1, y=0.1, w=0.2, h=0.1))


def test_init_and_load_manifest(tmp_path, monkeypatch):
    monkeypatch.setenv("SCILAYER_JOBS_DIR", str(tmp_path / "jobs"))
    job_dir = init_job("sample_01", prompt="Test mitochondrion", preset="nature_reviews")
    manifest, loaded_dir = load_manifest("sample_01")
    assert loaded_dir == job_dir
    assert manifest.style.preset == "nature_reviews"
    assert manifest.mode == "from_prompt"
    assert manifest.source_prompt == "Test mitochondrion"
