"""Tests for cloud Qwen-Image-Layered mocking, .env loading, and tight-bbox registration."""

import io

from PIL import Image, ImageDraw

from scilayer.decompose import decompose_via_fal, register_decomposed_layers
from scilayer.schema import IllustrationManifest


def _rgba_bytes(rect, size=(200, 100), color=(231, 111, 81, 255)) -> bytes:
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    if rect is not None:
        ImageDraw.Draw(im).rectangle(rect, fill=color)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def test_register_decomposed_layers_computes_tight_bboxes_and_skips_empty(tmp_path):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    bg_p = raw_dir / "qwen_layer_00.png"
    fg_p = raw_dir / "qwen_layer_01.png"
    empty_p = raw_dir / "qwen_layer_02.png"

    Image.new("RGBA", (200, 100), (255, 255, 255, 255)).save(bg_p)
    fg_p.write_bytes(_rgba_bytes((50, 25, 110, 75)))
    empty_p.write_bytes(_rgba_bytes(None))

    manifest = IllustrationManifest(job_id="dec_test", title="Decompose Test")
    register_decomposed_layers(manifest, tmp_path, [bg_p, fg_p, empty_p])

    assert manifest.mode == "decompose_cloud"
    assert len(manifest.layers) == 2  # Empty layer skipped!
    bg, fg = manifest.layers
    assert bg.kind == "background"
    assert bg.bbox.w == 1.0
    assert fg.kind == "raster_object"
    assert 0.2 <= fg.bbox.x <= 0.28
    assert 0.2 <= fg.bbox.w <= 0.36


def test_decompose_via_fal_mocked(tmp_path, monkeypatch):
    monkeypatch.setenv("FAL_KEY", "test-fake-key")
    src = tmp_path / "source.png"
    src.write_bytes(_rgba_bytes((10, 10, 40, 40)))

    class FakeResp:
        def __init__(self, json_data=None, content=b""):
            self._json = json_data
            self.content = content
            self.text = str(json_data)

        def raise_for_status(self):
            return None

        def json(self):
            return self._json

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, headers=None, json=None):
            assert headers["Authorization"] == "Key test-fake-key"
            return FakeResp({"status_url": "https://fake/status", "response_url": "https://fake/res"})

        def get(self, url, headers=None):
            if url == "https://fake/status":
                return FakeResp({"status": "COMPLETED"})
            if url == "https://fake/res":
                return FakeResp({"images": [{"url": "https://fake/l0.png"}, {"url": "https://fake/l1.png"}]})
            return FakeResp(content=_rgba_bytes((20, 20, 80, 80)))

    monkeypatch.setattr("scilayer.decompose.httpx.Client", FakeClient)
    saved = decompose_via_fal(src, tmp_path / "raw", num_layers=2)
    assert len(saved) == 2
    assert all(p.is_file() for p in saved)
