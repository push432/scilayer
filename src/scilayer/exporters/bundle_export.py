"""Export per-layer transparent PNGs, SVG 1.1 vectors, and a Canva handoff checklist."""

from __future__ import annotations

import shutil
from pathlib import Path

from scilayer.job import resolve_job_path
from scilayer.schema import IllustrationManifest


def export_canva_bundle(manifest: IllustrationManifest, job_dir: Path, bundle_dir: Path) -> dict[str, object]:
    """Package ordered individual PNG/SVG assets + README_CANVA.md for Canva drag-in or MCP."""
    if bundle_dir.exists():
        shutil.rmtree(bundle_dir)
    png_dir = bundle_dir / "png_layers"
    svg_dir = bundle_dir / "svg_vectors"
    png_dir.mkdir(parents=True, exist_ok=True)
    svg_dir.mkdir(parents=True, exist_ok=True)

    rows: list[str] = []
    copied_pngs = 0
    copied_svgs = 0

    for idx, layer in enumerate(manifest.ordered_layers, start=1):
        png_name = "-"
        svg_name = "-"
        if layer.asset_path:
            src_png = resolve_job_path(job_dir, layer.asset_path)
            if src_png.is_file():
                dst_png = png_dir / f"{idx:02d}_{layer.id}.png"
                shutil.copy2(src_png, dst_png)
                png_name = f"png_layers/{dst_png.name}"
                copied_pngs += 1
        if layer.svg_path:
            src_svg = resolve_job_path(job_dir, layer.svg_path)
            if src_svg.is_file():
                dst_svg = svg_dir / f"{idx:02d}_{layer.id}.svg"
                shutil.copy2(src_svg, dst_svg)
                svg_name = f"svg_vectors/{dst_svg.name}"
                copied_svgs += 1
        rows.append(
            f"| {idx:02d} | `z{layer.z_index}` | `{layer.id}` | {layer.kind} | {layer.group} | {png_name} | {svg_name} |"
        )

    palette_str = " ".join(f"`{c}`" for c in manifest.style.palette_hex)
    readme = f"""# Canva Handoff — {manifest.title}

- **Job ID:** `{manifest.job_id}`
- **Canvas Size:** `{manifest.width_in:.3f} × {manifest.height_in:.3f} in`
- **Style Preset:** `{manifest.style.preset}`
- **Palette:** {palette_str}
- **Default Font:** `{manifest.style.default_font}`
- **Background:** `{manifest.style.bg_color_hex}`

## Fast Import (Recommended)

1. Upload **`../design.pptx`** into Canva (**Home → Upload** or drag-and-drop), *or* use the Canva MCP plugin (`import-design-from-url`).
2. Every `text_label` arrives as a **native editable Canva text box**; every `callout_leader` arrives as an editable connector line; every plot/vector/illustration arrives as a separate movable transparent PNG.
3. Optional polish inside Canva:
   - Use **Canva Magic Edit / Expand / Generate Image** on individual raster assets if you want extra variations.
   - Swap any vector icon/diagram with its editable SVG from `svg_vectors/` (already sanitized to SVG 1.1 Presentation Attributes, ≤ 3 MB) to recolor paths directly in Canva.

## Layer Stack (Bottom → Top)

| # | Z | ID | Kind | Group | PNG Layer | SVG Vector |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
""" + "\n".join(rows) + "\n"

    (bundle_dir / "README_CANVA.md").write_text(readme, encoding="utf-8")
    shutil.copy2(job_dir / "manifest.json", bundle_dir / "manifest.json")

    from scilayer.assets_lib import generate_credits_md

    credits_path = generate_credits_md(manifest, bundle_dir / "CREDITS.md")

    return {
        "bundle_dir": str(bundle_dir),
        "png_layers": copied_pngs,
        "svg_vectors": copied_svgs,
        "credits_md": str(credits_path),
    }
