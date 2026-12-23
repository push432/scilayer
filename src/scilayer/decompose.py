"""Optional cloud Qwen-Image-Layered image decomposition client (fal.ai)."""

from __future__ import annotations

import base64
import mimetypes
import os
import time
from pathlib import Path
from typing import Optional

import httpx
from PIL import Image

from scilayer.env import load_env
from scilayer.image_ops import analyze_alpha, trim_transparent_with_bbox
from scilayer.schema import BBox, IllustrationManifest, LayerSpec

DEFAULT_FAL_ENDPOINT = "https://queue.fal.run/fal-ai/qwen-image-layered"


def _file_to_data_url(path: Path) -> str:
    mime, _ = mimetypes.guess_type(str(path))
    mime = mime or "image/png"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def has_cloud_decomposer() -> bool:
    load_env()
    return bool(os.environ.get("FAL_KEY", "").strip())


def decompose_via_fal(
    image_path: Path,
    raw_dir: Path,
    num_layers: int = 5,
    prompt: Optional[str] = None,
    timeout_s: int = 180,
) -> list[Path]:
    """Call fal.ai Qwen-Image-Layered queue endpoint and save extracted RGBA PNG layers."""
    load_env()
    api_key = os.environ.get("FAL_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "FAL_KEY is not set. Add FAL_KEY to .env for cloud Qwen-Image-Layered pixel splitting, "
            "or use the zero-key hybrid mode (`scilayer cutout` + Antigravity vision breakdown)."
        )

    endpoint = os.environ.get("QWEN_LAYERED_ENDPOINT", DEFAULT_FAL_ENDPOINT).strip()
    headers = {
        "Authorization": f"Key {api_key}",
        "Content-Type": "application/json",
    }
    payload: dict[str, object] = {
        "image_url": _file_to_data_url(image_path),
        "num_layers": max(2, min(10, int(num_layers))),
    }
    if prompt:
        payload["prompt"] = prompt

    raw_dir.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=60.0) as client:
        submit = client.post(endpoint, headers=headers, json=payload)
        submit.raise_for_status()
        meta = submit.json()

        status_url = meta.get("status_url")
        response_url = meta.get("response_url")
        if status_url and response_url:
            deadline = time.monotonic() + timeout_s
            while time.monotonic() < deadline:
                st = client.get(status_url, headers=headers)
                st.raise_for_status()
                state = st.json().get("status")
                if state == "COMPLETED":
                    break
                if state in ("FAILED", "CANCELLED"):
                    raise RuntimeError(f"fal.ai Qwen-Image-Layered job {state}: {st.text}")
                time.sleep(2.5)
            else:
                raise TimeoutError(f"Timed out after {timeout_s}s waiting for Qwen-Image-Layered.")
            res = client.get(response_url, headers=headers)
            res.raise_for_status()
            data = res.json()
        else:
            data = meta

        images = data.get("images") or data.get("layers") or []
        if not images:
            raise RuntimeError(f"No layers returned by Qwen-Image-Layered: {data}")

        saved: list[Path] = []
        for idx, item in enumerate(images):
            url = item.get("url") if isinstance(item, dict) else item
            if not url:
                continue
            dl = client.get(str(url))
            dl.raise_for_status()
            out_path = raw_dir / f"qwen_layer_{idx:02d}.png"
            out_path.write_bytes(dl.content)
            saved.append(out_path)
        return saved


def register_decomposed_layers(
    manifest: IllustrationManifest,
    job_dir: Path,
    layer_paths: list[Path],
    trim_non_bg: bool = True,
) -> IllustrationManifest:
    """Append extracted RGBA layers into manifest.json with tight trimmed normalized bboxes."""
    layers_dir = job_dir / "layers"
    layers_dir.mkdir(parents=True, exist_ok=True)
    start_z = max((l.z_index for l in manifest.layers), default=0) + 10

    added = 0
    for idx, path in enumerate(layer_paths):
        im = Image.open(path).convert("RGBA")
        alpha_info = analyze_alpha(im)
        # Skip completely empty/transparent layers returned by cloud splitters
        if idx > 0 and alpha_info["transparent_pct"] >= 99.8:
            continue

        raw_rel = path.resolve().relative_to(job_dir.resolve()).as_posix()
        is_bg = idx == 0
        if is_bg or not trim_non_bg:
            asset_rel = raw_rel
            bbox = BBox(x=0.0, y=0.0, w=1.0, h=1.0)
        else:
            cropped, (bx, by, bw, bh) = trim_transparent_with_bbox(im, padding_px=4)
            out_clean = layers_dir / f"decomposed_{added:02d}.png"
            cropped.save(out_clean, format="PNG")
            asset_rel = out_clean.resolve().relative_to(job_dir.resolve()).as_posix()
            bbox = BBox(
                x=round(bx, 4),
                y=round(by, 4),
                w=max(0.005, round(bw, 4)),
                h=max(0.005, round(bh, 4)),
            )

        manifest.layers.append(
            LayerSpec(
                id=f"decomposed_{added:02d}",
                name="Decomposed Background" if is_bg else f"Decomposed Layer {added}",
                group="Background" if is_bg else "Decomposed",
                z_index=start_z + added * 10,
                kind="background" if is_bg else "raster_object",
                bbox=bbox,
                generator="qwen_cloud",
                raw_asset_path=raw_rel,
                asset_path=asset_rel,
                status="cleaned" if (not is_bg and trim_non_bg) else "generated",
                notes="Rename semantically and lift any embedded text into text_label layers.",
            )
        )
        added += 1

    manifest.mode = "decompose_cloud"
    return manifest
