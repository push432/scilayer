"""Tests for non-destructive job versioning and export history archiving."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scilayer.job import init_job, load_manifest, save_manifest
from scilayer.schema import BBox, LayerSpec
from scilayer.versioning import (
    archive_export_dir,
    archive_export_file,
    list_versions,
    rollback_job,
    snapshot_job,
)


def _create_sample_job(tmp_path: Path, monkeypatch) -> Path:
    monkeypatch.setenv("SCILAYER_JOBS_DIR", str(tmp_path / "jobs"))
    job_dir = init_job("ver_demo", title="Version Demo", journal="nature_reviews")
    (job_dir / "layers" / "obj.txt").write_text("layer-v1", encoding="utf-8")
    (job_dir / "preview" / "_unit_shaded").mkdir(parents=True, exist_ok=True)
    (job_dir / "preview" / "_unit_shaded" / "cache.png").write_text("cache", encoding="utf-8")
    (job_dir / "exports" / "history").mkdir(parents=True, exist_ok=True)
    (job_dir / "exports" / "history" / "old_export.pptx").write_text("hist", encoding="utf-8")
    (job_dir / "exports" / "design.pptx").write_text("pptx-v1", encoding="utf-8")
    return job_dir


def test_snapshot_excludes_internal_dirs_and_lists_chronologically(tmp_path, monkeypatch):
    job_dir = _create_sample_job(tmp_path, monkeypatch)

    s1 = snapshot_job(job_dir, label="Initial Build!")
    assert s1["version_tag"] == "v01_Initial_Build"
    v1_dir = Path(str(s1["version_dir"]))
    assert (v1_dir / "manifest.json").is_file()
    assert (v1_dir / "journal_profile.json").is_file()
    assert (v1_dir / "layers" / "obj.txt").read_text(encoding="utf-8") == "layer-v1"
    assert (v1_dir / "exports" / "design.pptx").is_file()
    # Excluded directories
    assert not (v1_dir / "versions").exists()
    assert not (v1_dir / "exports" / "history").exists()
    assert not (v1_dir / "preview" / "_unit_shaded").exists()

    # Empty/punctuation-only label omits suffix
    s2 = snapshot_job(job_dir, label="!!!")
    assert s2["version_tag"] == "v02"

    # Pre-existing v03 directory is never overwritten
    (job_dir / "versions" / "v03_manual").mkdir(parents=True)
    s4 = snapshot_job(job_dir, label="later")
    assert s4["version_tag"] == "v04_later"

    # Check chronological ordering even past v10
    (job_dir / "versions" / "v10_tenth").mkdir(parents=True)
    (job_dir / "versions" / "v10_tenth" / "manifest.json").write_text('{"title": "Tenth", "layers": []}', encoding="utf-8")

    listed = list_versions(job_dir)
    tags = [v["version_tag"] for v in listed]
    assert tags == ["v01_Initial_Build", "v02", "v03_manual", "v04_later", "v10_tenth"]
    # Fallback metadata works when version_meta.json is absent
    assert listed[-1]["title"] == "Tenth"
    assert listed[-1]["layer_count"] == 0


def test_snapshot_missing_manifest_and_malformed_manifest_fallback(tmp_path):
    empty_dir = tmp_path / "no_manifest"
    empty_dir.mkdir()
    with pytest.raises(FileNotFoundError):
        snapshot_job(empty_dir)

    corrupt_dir = tmp_path / "corrupt_job"
    corrupt_dir.mkdir()
    (corrupt_dir / "manifest.json").write_text("{not valid json", encoding="utf-8")
    snap = snapshot_job(corrupt_dir, label="damaged")
    assert snap["version_tag"] == "v01_damaged"
    assert snap["job_id"] == "corrupt_job"
    assert snap["title"] == "corrupt_job"
    assert snap["layer_count"] == 0


def test_rollback_restores_state_preserves_export_history_and_handles_corrupt_manifest(tmp_path, monkeypatch):
    job_dir = _create_sample_job(tmp_path, monkeypatch)
    s1 = snapshot_job(job_dir, label="good")

    # Mutate job: add a layer, remove journal_profile, change exports, corrupt manifest
    manifest, _ = load_manifest(job_dir)
    manifest.layers.append(
        LayerSpec(id="extra", name="Extra", z_index=10, kind="vector_shape", shape_type="rect", bbox=BBox(x=0.1, y=0.1, w=0.2, h=0.2))
    )
    save_manifest(manifest, job_dir)
    (job_dir / "layers" / "obj.txt").write_text("layer-v2", encoding="utf-8")
    (job_dir / "layers" / "new_only.txt").write_text("stale", encoding="utf-8")
    (job_dir / "exports" / "design.pptx").write_text("pptx-v2", encoding="utf-8")
    (job_dir / "exports" / "history" / "keep_me.pptx").write_text("keep", encoding="utf-8")
    (job_dir / "manifest.json").write_text("{BROKEN", encoding="utf-8")

    res = rollback_job(job_dir, str(s1["version_tag"]))
    assert res["restored_version"] == "v01_good"
    assert str(res["safety_snapshot"]).startswith("v02_auto_before_rollback")

    # Restored state matches v01
    restored_manifest, _ = load_manifest(job_dir)
    assert len(restored_manifest.layers) == 0
    assert (job_dir / "layers" / "obj.txt").read_text(encoding="utf-8") == "layer-v1"
    assert not (job_dir / "layers" / "new_only.txt").exists()
    assert (job_dir / "exports" / "design.pptx").read_text(encoding="utf-8") == "pptx-v1"
    # exports/history preserved
    assert (job_dir / "exports" / "history" / "old_export.pptx").read_text(encoding="utf-8") == "hist"
    assert (job_dir / "exports" / "history" / "keep_me.pptx").read_text(encoding="utf-8") == "keep"

    # Safety snapshot captured the broken manifest before rollback
    safety_dir = job_dir / "versions" / str(res["safety_snapshot"])
    assert (safety_dir / "manifest.json").read_text(encoding="utf-8") == "{BROKEN"


def test_rollback_removes_stale_journal_profile_when_absent_in_snapshot(tmp_path, monkeypatch):
    monkeypatch.setenv("SCILAYER_JOBS_DIR", str(tmp_path / "jobs"))
    job_dir = init_job("no_journal", title="No Journal")
    s1 = snapshot_job(job_dir, label="clean")
    (job_dir / "journal_profile.json").write_text('{"name": "Cell"}', encoding="utf-8")

    rollback_job(job_dir, str(s1["version_tag"]))
    assert not (job_dir / "journal_profile.json").exists()


@pytest.mark.parametrize("bad_tag", ["", "   ", ".", "..", "../secret", "v01/../../etc", "v01\\sub", "foo..bar"])
def test_rollback_rejects_path_traversal(tmp_path, monkeypatch, bad_tag):
    job_dir = _create_sample_job(tmp_path, monkeypatch)
    with pytest.raises(ValueError):
        rollback_job(job_dir, bad_tag)


def test_rollback_missing_version_raises_without_creating_safety_snapshot(tmp_path, monkeypatch):
    job_dir = _create_sample_job(tmp_path, monkeypatch)
    with pytest.raises(FileNotFoundError):
        rollback_job(job_dir, "v99_missing")
    assert list_versions(job_dir) == []


def test_archive_export_file_and_dir_with_subsecond_collision(tmp_path):
    exports = tmp_path / "exports"
    exports.mkdir()
    pptx = exports / "design.pptx"
    bundle = exports / "canva_bundle"

    # Missing file / empty dir return None
    assert archive_export_file(pptx) is None
    bundle.mkdir()
    assert archive_export_dir(bundle) is None

    pptx.write_text("run1", encoding="utf-8")
    p1 = archive_export_file(pptx)
    pptx.write_text("run2", encoding="utf-8")
    p2 = archive_export_file(pptx)
    pptx.write_text("run3", encoding="utf-8")
    p3 = archive_export_file(pptx)

    assert p1 is not None and p2 is not None and p3 is not None
    assert len({p1, p2, p3}) == 3
    assert p1.read_text(encoding="utf-8") == "run1"
    assert p2.read_text(encoding="utf-8") == "run2"
    assert p3.read_text(encoding="utf-8") == "run3"
    assert p2.stem.endswith("_01") or p2.stem != p1.stem
    assert p3.stem != p2.stem

    (bundle / "layer_01.png").write_text("b1", encoding="utf-8")
    d1 = archive_export_dir(bundle)
    (bundle / "layer_01.png").write_text("b2", encoding="utf-8")
    d2 = archive_export_dir(bundle)
    assert d1 is not None and d2 is not None
    assert d1 != d2
    assert (d1 / "layer_01.png").read_text(encoding="utf-8") == "b1"
    assert (d2 / "layer_01.png").read_text(encoding="utf-8") == "b2"
