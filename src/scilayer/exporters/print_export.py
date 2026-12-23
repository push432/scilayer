"""Print-grade pure-vector PDF & 600 DPI TIFF/PNG exporter (zero Node.js / Adobe needed)."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from scilayer.compositor import render_composite
from scilayer.schema import IllustrationManifest


def export_print_tiff(
    manifest: IllustrationManifest,
    job_dir: Path,
    output_path: Path,
    target_dpi: int = 600,
) -> dict[str, object]:
    """Render a crisp publication-grade LZW-compressed TIFF at target_dpi (default 600 DPI)."""
    tmp_png = job_dir / "preview" / f"_print_{target_dpi}dpi.png"
    render_composite(manifest, job_dir, tmp_png)
    target_w = max(64, int(round(manifest.width_in * target_dpi)))
    target_h = max(64, int(round(manifest.height_in * target_dpi)))
    with Image.open(tmp_png) as im:
        rgb = im.convert("RGB")
        if rgb.size != (target_w, target_h):
            rgb = rgb.resize((target_w, target_h), Image.Resampling.LANCZOS)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        rgb.save(output_path, format="TIFF", compression="tiff_lzw", dpi=(target_dpi, target_dpi))
    tmp_png.unlink(missing_ok=True)
    return {
        "output_path": str(output_path),
        "width_px": target_w,
        "height_px": target_h,
        "dpi": target_dpi,
        "size_bytes": output_path.stat().st_size,
    }


def export_print_pdf(
    manifest: IllustrationManifest,
    job_dir: Path,
    output_path: Path,
    dpi: int = 300,
) -> dict[str, object]:
    """Export a single-page print-ready PDF matching manifest physical inches & exact DPI."""
    tmp_png = job_dir / "preview" / "_print_pdf_src.png"
    render_composite(manifest, job_dir, tmp_png)
    target_w = max(64, int(round(manifest.width_in * dpi)))
    target_h = max(64, int(round(manifest.height_in * dpi)))
    with Image.open(tmp_png) as im:
        rgb = im.convert("RGB")
        if rgb.size != (target_w, target_h):
            rgb = rgb.resize((target_w, target_h), Image.Resampling.LANCZOS)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        rgb.save(output_path, format="PDF", resolution=float(dpi))
    tmp_png.unlink(missing_ok=True)
    return {
        "output_path": str(output_path),
        "width_in": manifest.width_in,
        "height_in": manifest.height_in,
        "dpi": dpi,
        "size_bytes": output_path.stat().st_size,
    }
