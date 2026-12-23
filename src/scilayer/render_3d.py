"""Local headless PyMOL 3D scene runner and RGBA layer post-processor."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Optional

from PIL import Image

from scilayer.image_ops import (
    analyze_alpha,
    deconvolve_transparent_edges,
    render_matte_preview,
    trim_transparent_with_bbox,
)
from scilayer.job import resolve_job_path, save_manifest
from scilayer.schema import BBox, IllustrationManifest, LayerSpec, Render3DSpec

_SAFE_SELECTION_RE = re.compile(r"^[a-zA-Z0-9_-]+$")
_VERSION_RE = re.compile(r"(\d+\.\d+(?:\.\d+)*)")


def find_pymol_binary() -> Optional[Path]:
    """Locate a local PyMOL executable from env, PATH, or /usr/bin/pymol."""
    env_bin = os.environ.get("SCILAYER_PYMOL_BIN", "").strip()
    if env_bin:
        candidate = Path(env_bin)
        if candidate.is_file():
            return candidate
        resolved = shutil.which(env_bin)
        if resolved:
            return Path(resolved)

    which_pymol = shutil.which("pymol")
    if which_pymol:
        return Path(which_pymol)

    system_pymol = Path("/usr/bin/pymol")
    if system_pymol.is_file():
        return system_pymol
    return None


def get_pymol_version(pymol_bin: Optional[Path] = None) -> Optional[str]:
    """Query headless PyMOL for its version string (e.g. '3.1.0')."""
    binary = pymol_bin or find_pymol_binary()
    if binary is None:
        return None
    try:
        proc = subprocess.run(
            [str(binary), "-cq", "-d", "print(cmd.get_version()[0])"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except Exception:
        return None
    if proc.returncode != 0:
        return None

    output = f"{proc.stdout}\n{proc.stderr}"
    for line in reversed(output.splitlines()):
        cleaned = line.strip()
        if not cleaned or cleaned.startswith("PyMOL>"):
            continue
        match = _VERSION_RE.search(cleaned)
        if match:
            return match.group(1)
    return None


def _resolve_scene_dimensions(
    layers: list[LayerSpec],
    manifest: IllustrationManifest,
) -> tuple[int, int]:
    """Derive and validate shared (ray_width, ray_height) across all layers in a scene."""
    expected: Optional[tuple[int, int]] = None
    for layer in layers:
        spec = layer.render_3d or Render3DSpec()
        w = spec.ray_width
        h = (
            spec.ray_height
            if spec.ray_height is not None
            else max(128, int(round(w * manifest.height_in / manifest.width_in)))
        )
        if expected is None:
            expected = (w, h)
        elif (w, h) != expected:
            raise ValueError(
                f"Conflicting ray dimensions in shared 3D scene: layer '{layer.id}' specifies "
                f"{w}x{h}, expected {expected[0]}x{expected[1]}."
            )
    assert expected is not None
    return expected


def _resolve_scene_view_matrix(layers: list[LayerSpec]) -> Optional[list[float]]:
    """Return shared non-conflicting view_matrix across layers in a scene."""
    resolved: Optional[list[float]] = None
    for layer in layers:
        spec = layer.render_3d or Render3DSpec()
        if spec.view_matrix is None:
            continue
        if resolved is None:
            resolved = list(spec.view_matrix)
        elif list(spec.view_matrix) != resolved:
            raise ValueError(
                f"Conflicting view_matrix in shared 3D scene for layer '{layer.id}'."
            )
    return resolved


def run_pymol_scene(
    script_path: Path,
    layers: list[LayerSpec],
    job_dir: Path,
    manifest: IllustrationManifest,
    pymol_bin: Optional[Path] = None,
    timeout_s: int = 180,
) -> list[dict[str, object]]:
    """Execute a headless PyMOL scene script and post-process per-layer RGBA PNGs."""
    if not layers:
        return []

    script_path = Path(script_path)
    if not script_path.is_file():
        raise FileNotFoundError(f"3D scene script not found: {script_path}")

    binary = pymol_bin or find_pymol_binary()
    if binary is None:
        raise RuntimeError(
            "PyMOL binary not found. Install PyMOL (e.g. /usr/bin/pymol) or set SCILAYER_PYMOL_BIN."
        )

    raw_out_dir = job_dir / "raw" / "render_3d"
    layers_dir = job_dir / "layers"
    raw_out_dir.mkdir(parents=True, exist_ok=True)
    layers_dir.mkdir(parents=True, exist_ok=True)

    ray_width, ray_height = _resolve_scene_dimensions(layers, manifest)
    view_matrix = _resolve_scene_view_matrix(layers)

    layers_payload = []
    for layer in layers:
        spec = layer.render_3d or Render3DSpec()
        layers_payload.append(
            {
                "id": layer.id,
                "selection": spec.selection,
                "color_hex": spec.color_hex,
                "representation": spec.representation,
                "pdb_id": spec.pdb_id,
                "pdb_path": spec.pdb_path,
                "ray_width": ray_width,
                "ray_height": ray_height,
            }
        )

    env = dict(os.environ)
    env["SCILAYER_OUT_DIR"] = str(raw_out_dir.resolve())
    env["SCILAYER_JOB_DIR"] = str(job_dir.resolve())
    env["SCILAYER_WIDTH"] = str(ray_width)
    env["SCILAYER_HEIGHT"] = str(ray_height)
    env["SCILAYER_DPI"] = str(manifest.dpi)
    env["SCILAYER_VIEW_JSON"] = json.dumps(view_matrix) if view_matrix is not None else ""
    env["SCILAYER_LAYERS_JSON"] = json.dumps(layers_payload)

    proc = subprocess.run(
        [str(binary), "-cq", str(script_path.resolve())],
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout_s,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"PyMOL scene failed ({script_path.name}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )

    try:
        script_rel = script_path.resolve().relative_to(job_dir.resolve()).as_posix()
    except ValueError:
        script_rel = str(script_path)

    results: list[dict[str, object]] = []
    for layer in layers:
        spec = layer.render_3d or Render3DSpec()
        raw_png = raw_out_dir / f"{layer.id}.png"
        if not raw_png.is_file():
            if _SAFE_SELECTION_RE.fullmatch(spec.selection):
                fallback = raw_out_dir / f"{spec.selection}.png"
                if fallback.is_file():
                    raw_png = fallback
        if not raw_png.is_file():
            diag = (proc.stdout + "\n" + proc.stderr).strip()[-1200:]
            raise FileNotFoundError(
                f"PyMOL scene did not emit expected PNG for layer '{layer.id}' at {raw_png}"
                + (f"\nPyMOL output:\n{diag}" if diag else "")
            )

        with Image.open(raw_png) as src_img:
            cleaned = deconvolve_transparent_edges(src_img.convert("RGBA"))

        if spec.trim_to_bbox:
            cleaned, (bx, by, bw, bh) = trim_transparent_with_bbox(cleaned, padding_px=4)
            nx = min(0.9999, max(0.0, round(bx, 6)))
            ny = min(0.9999, max(0.0, round(by, 6)))
            nw = min(1.0 - nx, max(1e-4, round(bw, 6)))
            nh = min(1.0 - ny, max(1e-4, round(bh, 6)))
            layer.bbox = BBox(x=nx, y=ny, w=nw, h=nh)
        else:
            layer.bbox = BBox(x=0.0, y=0.0, w=1.0, h=1.0)

        out_png = layers_dir / f"{layer.id}.png"
        cleaned.save(out_png, format="PNG")
        matte_path = job_dir / "preview" / f"{layer.id}_matte.png"
        render_matte_preview(cleaned, matte_path)

        layer.raw_asset_path = raw_png.resolve().relative_to(job_dir.resolve()).as_posix()
        layer.asset_path = out_png.resolve().relative_to(job_dir.resolve()).as_posix()
        layer.script_path = script_rel
        layer.status = "cleaned"

        alpha_stats = analyze_alpha(cleaned)
        results.append(
            {
                "id": layer.id,
                "asset_path": layer.asset_path,
                "bbox": layer.bbox.model_dump(),
                "transparent_pct": alpha_stats["transparent_pct"],
                "border_opaque_pct": alpha_stats["border_opaque_pct"],
            }
        )

    return results


def _resolve_override_script(job_dir: Path, script_override: Path) -> Path:
    if script_override.is_absolute():
        return script_override
    if script_override.is_file():
        return script_override
    return job_dir / script_override


def render_3d_layers(
    manifest: IllustrationManifest,
    job_dir: Path,
    script_override: Optional[Path] = None,
    layer_id: Optional[str] = None,
    pymol_bin: Optional[Path] = None,
) -> list[dict[str, object]]:
    """Render all (or one) render_3d layers grouped by scene script and persist manifest."""
    targets = [layer for layer in manifest.ordered_layers if layer.kind == "render_3d"]
    if layer_id is not None:
        targets = [layer for layer in targets if layer.id == layer_id]
        if not targets:
            raise ValueError(f"3D render layer '{layer_id}' not found in manifest.")

    if not targets:
        return []

    grouped: dict[Path, list[LayerSpec]] = {}
    for layer in targets:
        if script_override is not None:
            resolved_script = _resolve_override_script(job_dir, Path(script_override))
        else:
            script_rel = (
                (layer.render_3d.script_path if layer.render_3d else None)
                or layer.script_path
                or "scripts/scene_3d.py"
            )
            resolved_script = resolve_job_path(job_dir, script_rel)
        key = resolved_script.resolve()
        grouped.setdefault(key, []).append(layer)

    all_results: list[dict[str, object]] = []
    for script_path, group_layers in grouped.items():
        all_results.extend(
            run_pymol_scene(
                script_path=script_path,
                layers=group_layers,
                job_dir=job_dir,
                manifest=manifest,
                pymol_bin=pymol_bin,
            )
        )

    save_manifest(manifest, job_dir)
    return all_results
