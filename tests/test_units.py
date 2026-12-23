"""Tests for reusable unit_group stamp-and-group layouts and PPTX <p:grpSp> output."""

from PIL import Image, ImageDraw
from pptx import Presentation

from scilayer.compositor import render_composite
from scilayer.exporters.pptx_export import export_pptx
from scilayer.schema import BBox, IllustrationManifest, LayerSpec, UnitGroupSpec, UnitVariant
from scilayer.units import resolve_unit_instances


def _make_unit_png(path, color=(233, 196, 106, 255)):
    im = Image.new("RGBA", (60, 100), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([10, 5, 50, 45], fill=color, outline=(31, 41, 55, 255), width=3)
    d.line([(24, 45), (22, 95)], fill=(100, 116, 139, 255), width=4)
    d.line([(36, 45), (38, 95)], fill=(100, 116, 139, 255), width=4)
    im.save(path)


def test_linear_dual_leaflet_with_gaps():
    layer = LayerSpec(
        id="bilayer",
        name="Bilayer",
        z_index=10,
        kind="unit_group",
        bbox=BBox(x=0.1, y=0.4, w=0.8, h=0.15),
        unit_spec=UnitGroupSpec(
            mode="linear",
            unit_asset_path="layers/lipid.png",
            unit_width=0.03,
            unit_height=0.06,
            count=20,
            dual_leaflet=True,
            gap_ranges=[(0.4, 0.55)],
        ),
    )
    insts = resolve_unit_instances(layer)
    assert len(insts) > 0 and len(insts) < 40
    assert all(not (0.4 <= i.x <= 0.55) for i in insts)
    assert any(i.flip_y for i in insts)
    assert any(not i.flip_y for i in insts)


def test_curve_tangent_rotation_and_radial():
    curve_layer = LayerSpec(
        id="curved",
        name="Curved",
        z_index=10,
        kind="unit_group",
        bbox=BBox(x=0.1, y=0.2, w=0.8, h=0.5),
        unit_spec=UnitGroupSpec(
            mode="curve",
            unit_asset_path="layers/lipid.png",
            count=7,
            bezier_points=[(0.1, 0.5), (0.5, 0.15), (0.9, 0.5)],
        ),
    )
    pts = resolve_unit_instances(curve_layer)
    assert len(pts) == 7
    assert pts[0].rotation_deg != pts[-1].rotation_deg


def test_pseudo_3d_ring_foreshortening_shading_and_variants():
    ring = LayerSpec(
        id="c_ring",
        name="F0 c-ring",
        z_index=10,
        kind="unit_group",
        bbox=BBox(x=0.3, y=0.3, w=0.4, h=0.3),
        unit_spec=UnitGroupSpec(
            mode="pseudo_3d_ring",
            unit_variants=[
                UnitVariant(angle_label="side", asset_path="layers/side.png", min_abs_cos=0.0),
                UnitVariant(angle_label="front", asset_path="layers/front.png", min_abs_cos=0.7),
            ],
            count=12,
            center=(0.5, 0.45),
            radius_x=0.12,
            radius_y=0.03,
            shade_depth=0.3,
            min_scale_x=0.35,
        ),
    )
    insts = resolve_unit_instances(ring)
    assert len(insts) == 12
    # Sorted back-to-front by z_offset
    assert insts[0].z_offset <= insts[-1].z_offset
    assert insts[0].brightness < insts[-1].brightness
    assert {i.variant_idx for i in insts} == {0, 1}
    assert min(i.scale_x for i in insts) >= 0.35


def test_unit_group_exports_real_pptx_group_shape(tmp_path):
    layers_dir = tmp_path / "layers"
    layers_dir.mkdir()
    _make_unit_png(layers_dir / "lipid.png")

    manifest = IllustrationManifest(
        job_id="unit_demo",
        title="Unit Demo",
        layers=[
            LayerSpec(
                id="bilayer_grp",
                name="Bilayer Group",
                z_index=10,
                kind="unit_group",
                bbox=BBox(x=0.1, y=0.4, w=0.8, h=0.16),
                unit_spec=UnitGroupSpec(
                    mode="linear",
                    unit_asset_path="layers/lipid.png",
                    unit_width=0.04,
                    unit_height=0.07,
                    count=8,
                    dual_leaflet=True,
                ),
            )
        ],
    )
    comp = render_composite(manifest, tmp_path, tmp_path / "preview" / "comp.png")
    assert comp.is_file()

    out_pptx = tmp_path / "exports" / "design.pptx"
    info = export_pptx(manifest, tmp_path, out_pptx)
    assert info["element_count"] == 16

    prs = Presentation(str(out_pptx))
    assert len(prs.slides[0].shapes) == 1  # ONE grouped shape!
    grp = prs.slides[0].shapes[0]
    assert grp.name == "bilayer_grp"
    assert len(grp.shapes) == 16  # 16 individually editable stamped units inside!
