"""Tests for v3 schema extensions, split-arc unit groups, alternating variants, and v3 QA checks."""

from __future__ import annotations

import pytest
from PIL import Image, ImageDraw
from pydantic import ValidationError

from scilayer.qa import run_qa
from scilayer.schema import (
    BBox,
    IllustrationManifest,
    LayerSpec,
    Render3DSpec,
    UnitGroupSpec,
    UnitInstance,
    UnitVariant,
)
from scilayer.units import resolve_unit_instances


def _ring_layer(
    *,
    arc_filter: str = "all",
    alternate_variants: bool = False,
    count: int = 12,
    start_deg: float = 0.0,
    end_deg: float = 360.0,
    flip_x: bool = False,
) -> LayerSpec:
    return LayerSpec(
        id=f"ring_{arc_filter}",
        name="Ring",
        z_index=10,
        kind="unit_group",
        bbox=BBox(x=0.3, y=0.3, w=0.4, h=0.3),
        unit_spec=UnitGroupSpec(
            mode="pseudo_3d_ring",
            unit_variants=[
                UnitVariant(angle_label="front", asset_path="layers/alpha.png", min_abs_cos=0.0),
                UnitVariant(angle_label="side", asset_path="layers/beta.png", min_abs_cos=0.6),
            ],
            count=count,
            start_deg=start_deg,
            end_deg=end_deg,
            center=(0.5, 0.45),
            radius_x=0.12,
            radius_y=0.03,
            arc_filter=arc_filter,  # type: ignore[arg-type]
            alternate_variants=alternate_variants,
            flip_x=flip_x,
        ),
    )


def test_render3d_spec_validation_and_defaults():
    spec = Render3DSpec(color_hex="#abc", view_matrix=[float(i) for i in range(18)])
    assert spec.engine == "pymol"
    assert spec.ray_width == 1920
    assert spec.ray_height is None
    assert spec.trim_to_bbox is True
    assert spec.color_hex == "#AABBCC"

    with pytest.raises(ValidationError):
        Render3DSpec(color_hex="not_hex")

    with pytest.raises(ValidationError):
        Render3DSpec(view_matrix=[1.0] * 17)

    with pytest.raises(ValidationError):
        Render3DSpec(ray_height=64)

    with pytest.raises(ValidationError):
        Render3DSpec(ray_height=9000)

    # LayerSpec accepts render_3d kind with optional render_3d spec and pymol generator
    layer_no_spec = LayerSpec(
        id="sub1",
        name="Subunit 1",
        z_index=20,
        kind="render_3d",
        generator="pymol",
        bbox=BBox(x=0.2, y=0.2, w=0.3, h=0.3),
    )
    assert layer_no_spec.render_3d is None


def test_arc_filter_exact_partition_pseudo_3d_ring():
    all_insts = resolve_unit_instances(_ring_layer(arc_filter="all", count=12))
    back_insts = resolve_unit_instances(_ring_layer(arc_filter="back", count=12))
    front_insts = resolve_unit_instances(_ring_layer(arc_filter="front", count=12))

    assert len(all_insts) == 12
    assert len(back_insts) > 0 and len(front_insts) > 0
    assert len(back_insts) + len(front_insts) == len(all_insts)
    assert all(inst.z_offset < 0.0 for inst in back_insts)
    assert all(inst.z_offset >= 0.0 for inst in front_insts)

    # Verify exact partition (no duplicates, no dropped items)
    key = lambda u: (u.x, u.y, u.z_offset, u.variant_idx)
    assert {key(u) for u in back_insts}.isdisjoint({key(u) for u in front_insts})
    assert sorted([key(u) for u in back_insts + front_insts]) == sorted([key(u) for u in all_insts])


def test_arc_filter_exact_partition_explicit_mode_with_zero_and_neg_zero():
    instances = [
        UnitInstance(x=0.2, y=0.5, z_offset=-0.5),
        UnitInstance(x=0.3, y=0.5, z_offset=-0.0),
        UnitInstance(x=0.4, y=0.5, z_offset=0.0),
        UnitInstance(x=0.5, y=0.5, z_offset=0.4),
    ]
    make_layer = lambda af: LayerSpec(
        id="exp",
        name="Explicit",
        z_index=10,
        kind="unit_group",
        bbox=BBox(x=0.1, y=0.1, w=0.8, h=0.8),
        unit_spec=UnitGroupSpec(mode="explicit", arc_filter=af, instances=instances),
    )
    all_i = resolve_unit_instances(make_layer("all"))
    back_i = resolve_unit_instances(make_layer("back"))
    front_i = resolve_unit_instances(make_layer("front"))
    assert len(back_i) == 1 and back_i[0].z_offset == -0.5
    assert len(front_i) == 3  # both -0.0 and +0.0 belong to front (>= 0.0)
    assert len(back_i) + len(front_i) == len(all_i)


def test_alternate_variants_uses_ring_index_and_disables_angle_mirroring():
    # Start at 30 deg across 6 subunits: angles 30, 90, 150 (front: i=0,1,2) and 210, 270, 330 (back: i=3,4,5)
    back = resolve_unit_instances(
        _ring_layer(arc_filter="back", alternate_variants=True, count=6, start_deg=30.0, end_deg=390.0)
    )
    front = resolve_unit_instances(
        _ring_layer(arc_filter="front", alternate_variants=True, count=6, start_deg=30.0, end_deg=390.0)
    )
    assert len(back) == 3
    assert len(front) == 3

    # Map x-order to confirm i % 2 pattern preserved across pre-filter ring indices
    # Front: i=0 (30° -> idx 0), i=1 (90° -> idx 1), i=2 (150° -> idx 0)
    front_by_x = sorted(front, key=lambda u: u.x, reverse=True)
    assert [u.variant_idx for u in front_by_x] == [0, 1, 0]
    # Back: i=3 (210° -> idx 1), i=4 (270° -> idx 0), i=5 (330° -> idx 1)
    back_by_x = sorted(back, key=lambda u: u.x)
    assert [u.variant_idx for u in back_by_x] == [1, 0, 1]

    # Angle-based flip_x mirroring is disabled when alternate_variants=True
    assert all(u.flip_x is False for u in back + front)

    # Respects spec.flip_x=True uniformly when alternate_variants=True
    flipped = resolve_unit_instances(
        _ring_layer(arc_filter="all", alternate_variants=True, count=6, start_deg=30.0, end_deg=390.0, flip_x=True)
    )
    assert all(u.flip_x is True for u in flipped)


def test_qa_bilayer_hole_risk_merges_and_clips_gaps(tmp_path):
    (tmp_path / "layers").mkdir()
    Image.new("RGBA", (32, 64), (233, 196, 106, 255)).save(tmp_path / "layers" / "lipid.png")

    def _run(gap_ranges, mode="linear", dual_leaflet=True):
        manifest = IllustrationManifest(
            job_id="qa_bilayer",
            title="QA Bilayer",
            layers=[
                LayerSpec(
                    id="bilayer",
                    name="Bilayer",
                    z_index=10,
                    kind="unit_group",
                    bbox=BBox(x=0.05, y=0.4, w=0.9, h=0.2),
                    unit_spec=UnitGroupSpec(
                        mode=mode,
                        unit_asset_path="layers/lipid.png",
                        unit_width=0.02,
                        unit_height=0.06,
                        count=20,
                        dual_leaflet=dual_leaflet,
                        gap_ranges=gap_ranges,
                    ),
                )
            ],
        )
        return {i.code for i in run_qa(manifest, tmp_path).warnings}

    # Overlapping gaps > 15% trigger warning
    assert "BILAYER_HOLE_RISK" in _run([(0.20, 0.35), (0.30, 0.42)])
    # Overlapping gaps whose merged span is <= 15% (10% total, would be 18% if unmerged!) do NOT trigger warning
    assert "BILAYER_HOLE_RISK" not in _run([(0.20, 0.28), (0.21, 0.28)])
    # Empty gap_ranges or single leaflet do NOT trigger warning
    assert "BILAYER_HOLE_RISK" not in _run([])
    assert "BILAYER_HOLE_RISK" not in _run([(0.1, 0.8)], dual_leaflet=False)
    # Curve mode uses [0.0, 1.0] domain and clips out-of-domain intervals
    assert "BILAYER_HOLE_RISK" in _run([(-0.5, 0.20)])
    assert "BILAYER_HOLE_RISK" not in _run([(-0.5, 0.10)], mode="curve")


def test_qa_render3d_checks_script_aspect_and_alpha(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "layers").mkdir()
    script_file = tmp_path / "scripts" / "scene.py"
    script_file.write_text("# pymol script\n", encoding="utf-8")

    # 1) Mostly opaque image (3% transparent, 100% opaque border) + missing script + aspect mismatch
    bad_img = Image.new("RGBA", (100, 100), (30, 60, 120, 255))
    draw = ImageDraw.Draw(bad_img)
    draw.rectangle([40, 40, 56, 56], fill=(0, 0, 0, 0))  # ~2.89% transparent (<5%, >=1%)
    bad_img.save(tmp_path / "layers" / "bad_3d.png")

    bad_manifest = IllustrationManifest(
        job_id="qa_3d_bad",
        title="QA 3D Bad",
        layers=[
            LayerSpec(
                id="sub_bad",
                name="Bad 3D",
                z_index=10,
                kind="render_3d",
                generator="pymol",
                bbox=BBox(x=0.1, y=0.1, w=0.5, h=0.5),
                asset_path="layers/bad_3d.png",
                render_3d=Render3DSpec(
                    script_path="scripts/missing.py",
                    ray_width=1920,
                    ray_height=1920,  # 1.0 != 1.778
                    trim_to_bbox=True,
                ),
            )
        ],
    )
    bad_report = run_qa(bad_manifest, tmp_path)
    assert "MISSING_SCRIPT" in {i.code for i in bad_report.errors}
    bad_warns = {i.code for i in bad_report.warnings}
    assert "ASPECT_RATIO_MISMATCH" in bad_warns
    assert "LOW_TRANSPARENCY" in bad_warns
    assert "BORDER_OPAQUE" in bad_warns

    # 2) Clean render_3d asset with valid script and matching aspect ratio -> 0 errors, 0 warnings
    good_img = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
    ImageDraw.Draw(good_img).ellipse([25, 25, 75, 75], fill=(42, 157, 143, 255))
    good_img.save(tmp_path / "layers" / "good_3d.png")

    good_manifest = IllustrationManifest(
        job_id="qa_3d_good",
        title="QA 3D Good",
        layers=[
            LayerSpec(
                id="sub_good",
                name="Good 3D",
                z_index=10,
                kind="render_3d",
                generator="pymol",
                bbox=BBox(x=0.2, y=0.2, w=0.4, h=0.4),
                asset_path="layers/good_3d.png",
                render_3d=Render3DSpec(
                    script_path="scripts/scene.py",
                    ray_width=1920,
                    ray_height=None,
                    trim_to_bbox=True,
                ),
            )
        ],
    )
    good_report = run_qa(good_manifest, tmp_path)
    assert good_report.errors == []
    assert good_report.warnings == []
