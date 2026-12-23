"""Tests for v2 CLI ergonomics (doctor, journals, add/update/nudge/remove, cutout)."""

import json

from PIL import Image, ImageDraw
from typer.testing import CliRunner

from scilayer.cli import app

runner = CliRunner()


def test_cli_doctor_and_journals():
    res = runner.invoke(app, ["doctor", "--json"])
    assert res.exit_code == 0
    payload = json.loads(res.stdout)
    assert payload["ok"] is True

    res_j = runner.invoke(app, ["journals"])
    assert res_j.exit_code == 0
    assert "nature_reviews" in res_j.stdout
    assert "nature_2col" in res_j.stdout


def test_cli_layer_crud_and_cutout(tmp_path, monkeypatch):
    monkeypatch.setenv("SCILAYER_JOBS_DIR", str(tmp_path / "jobs"))

    # Create synthetic image with 2 separated islands on white bg
    img_path = tmp_path / "sheet.png"
    im = Image.new("RGB", (400, 200), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.ellipse([30, 50, 130, 150], fill=(15, 76, 129))
    d.rectangle([240, 60, 350, 140], fill=(231, 111, 81))
    im.save(img_path)

    r_init = runner.invoke(app, ["init", "cli_job", "--image", str(img_path), "--canvas", "canva_16_9", "--journal", "nature"])
    assert r_init.exit_code == 0, r_init.output

    r_cut = runner.invoke(app, ["cutout", "cli_job", "--bg-hex", "#FFFFFF", "--min-area", "0.02"])
    assert r_cut.exit_code == 0, r_cut.output
    assert "Extracted 2" in r_cut.stdout

    spec = json.dumps({
        "id": "lbl_1",
        "name": "Label 1",
        "z_index": 90,
        "kind": "text_label",
        "bbox": {"x": 0.1, "y": 0.8, "w": 0.3, "h": 0.08},
        "text": "H^{+} ATPase",
    })
    assert runner.invoke(app, ["add-layer", "cli_job", "--json", spec]).exit_code == 0
    assert runner.invoke(app, ["update-layer", "cli_job", "lbl_1", "--opacity", "0.85"]).exit_code == 0
    assert runner.invoke(app, ["nudge", "cli_job", "lbl_1", "--dx", "0.05", "--dy", "-0.02"]).exit_code == 0
    assert runner.invoke(app, ["remove-layer", "cli_job", "lbl_1"]).exit_code == 0
    assert runner.invoke(app, ["validate", "cli_job"]).exit_code == 0
