"""Tests for the local headless PyMOL render_3d track (mocked + real smoke test)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from PIL import Image, ImageDraw

from scilayer.image_ops import analyze_alpha
from scilayer.render_3d import find_pymol_binary, render_3d_layers, run_pymol_scene
from scilayer.schema import BBox, IllustrationManifest, LayerSpec, Render3DSpec


def test_render_3d_mocked_locked_scene_and_trim(tmp_path, monkeypatch):
    script = tmp_path / "scripts" / "scene_3d.py"
    script.parent.mkdir(parents=True)
    script.write_text("# mock pymol script\n", encoding="utf-8")

    def fake_run(cmd, env=None, capture_output=True, text=True, timeout=180):
        out_dir = Path(env["SCILAYER_OUT_DIR"])
        w, h = int(env["SCILAYER_WIDTH"]), int(env["SCILAYER_HEIGHT"])
        assert (w, h) == (400, 225)
        # Emit two aligned transparent PNGs
        for name, box, col in (
            ("sub_a.png", (60, 40, 180, 160), (42, 157, 143, 255)),
            ("sub_b.png", (190, 60, 320, 175), (233, 196, 106, 255)),
        ):
            im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ImageDraw.Draw(im).ellipse(box, fill=col)
            im.save(out_dir / name)
        m = MagicMock()
        m.returncode = 0
        m.stdout = ""
        m.stderr = ""
        return m

    monkeypatch.setattr("scilayer.render_3d.subprocess.run", fake_run)

    manifest = IllustrationManifest(
        job_id="mock_3d",
        title="Mock 3D",
        width_in=13.333,
        height_in=7.5,
        layers=[
            LayerSpec(
                id="sub_a",
                name="Subunit A",
                z_index=10,
                kind="render_3d",
                bbox=BBox(x=0.0, y=0.0, w=1.0, h=1.0),
                render_3d=Render3DSpec(
                    script_path="scripts/scene_3d.py",
                    selection="chain A",
                    ray_width=400,
                    ray_height=225,
                    trim_to_bbox=True,
                ),
            ),
            LayerSpec(
                id="sub_b",
                name="Subunit B",
                z_index=20,
                kind="render_3d",
                bbox=BBox(x=0.0, y=0.0, w=1.0, h=1.0),
                render_3d=Render3DSpec(
                    script_path="scripts/scene_3d.py",
                    selection="chain B",
                    ray_width=400,
                    ray_height=225,
                    trim_to_bbox=False,
                ),
            ),
        ],
    )
    results = render_3d_layers(manifest, tmp_path, pymol_bin=Path("/usr/bin/pymol"))
    assert len(results) == 2
    sub_a = manifest.get_layer("sub_a")
    sub_b = manifest.get_layer("sub_b")
    assert sub_a.bbox.w < 0.5  # trimmed tightly
    assert sub_b.bbox.w == 1.0  # full locked frame
    assert (tmp_path / "preview" / "sub_a_matte.png").is_file()
    assert (tmp_path / "layers" / "sub_a.png").is_file()


def test_render_3d_rejects_conflicting_dimensions(tmp_path):
    script = tmp_path / "scene.py"
    script.write_text("# noop\n", encoding="utf-8")
    manifest = IllustrationManifest(
        job_id="bad_3d",
        title="Bad 3D",
        layers=[
            LayerSpec(
                id="a",
                name="A",
                z_index=10,
                kind="render_3d",
                bbox=BBox(x=0, y=0, w=1, h=1),
                render_3d=Render3DSpec(script_path="scene.py", ray_width=400, ray_height=300),
            ),
            LayerSpec(
                id="b",
                name="B",
                z_index=20,
                kind="render_3d",
                bbox=BBox(x=0, y=0, w=1, h=1),
                render_3d=Render3DSpec(script_path="scene.py", ray_width=800, ray_height=600),
            ),
        ],
    )
    with pytest.raises(ValueError, match="Conflicting ray dimensions"):
        run_pymol_scene(script, manifest.layers, tmp_path, manifest, pymol_bin=Path("/usr/bin/pymol"))


@pytest.mark.skipif(find_pymol_binary() is None, reason="PyMOL not installed")
def test_real_headless_pymol_cgo_smoke(tmp_path):
    script = tmp_path / "scripts" / "smoke_cgo.py"
    script.parent.mkdir(parents=True)
    script.write_text(
        "import os\n"
        "from pymol import cmd\n"
        "from pymol.cgo import COLOR, SPHERE\n"
        "out_dir = os.environ['SCILAYER_OUT_DIR']\n"
        "w, h = int(os.environ['SCILAYER_WIDTH']), int(os.environ['SCILAYER_HEIGHT'])\n"
        "cmd.reinitialize()\n"
        "cmd.set('ray_opaque_background', 0)\n"
        "cmd.set('ray_shadow', 0)\n"
        "cmd.set('antialias', 1)\n"
        "obj = [COLOR, 0.165, 0.616, 0.561, SPHERE, 0.0, 0.0, 0.0, 2.0]\n"
        "cmd.load_cgo(obj, 'ball')\n"
        "cmd.zoom('all', 2.0)\n"
        "cmd.png(os.path.join(out_dir, 'smoke_ball.png'), width=w, height=h, ray=1)\n",
        encoding="utf-8",
    )
    manifest = IllustrationManifest(
        job_id="smoke_3d",
        title="Smoke 3D",
        width_in=10.0,
        height_in=7.5,
        layers=[
            LayerSpec(
                id="smoke_ball",
                name="Ball",
                z_index=10,
                kind="render_3d",
                bbox=BBox(x=0.0, y=0.0, w=1.0, h=1.0),
                render_3d=Render3DSpec(
                    script_path="scripts/smoke_cgo.py",
                    selection="ball",
                    representation="cgo",
                    ray_width=320,
                    ray_height=240,
                    trim_to_bbox=False,
                ),
            )
        ],
    )
    results = render_3d_layers(manifest, tmp_path)
    assert len(results) == 1
    out = tmp_path / "layers" / "smoke_ball.png"
    assert out.is_file()
    im = Image.open(out).convert("RGBA")
    assert im.size == (320, 240)
    stats = analyze_alpha(im)
    assert stats["transparent_pct"] > 10.0
    assert stats["border_opaque_pct"] < 5.0
