"""Unified Typer CLI v2 for the Canva-first scilayer workflow."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Optional

import typer

from scilayer.assets_lib import (
    import_directory_assets,
    import_local_asset,
    search_assets,
    sync_bioicons_subset,
    sync_healthicons_subset,
)
from scilayer.chem import generate_molecule_3d_sdf, render_molecule_2d, resolve_smiles
from scilayer.compositor import render_composite
from scilayer.cvd import check_palette_cvd, render_cvd_check_grid
from scilayer.decompose import decompose_via_fal, has_cloud_decomposer, register_decomposed_layers
from scilayer.env import load_env, run_doctor
from scilayer.exporters.bundle_export import export_canva_bundle
from scilayer.exporters.pptx_export import export_pptx
from scilayer.exporters.psd_bridge import export_psd
from scilayer.guide import render_layout_guide
from scilayer.harmonizer import harmonize_svg
from scilayer.image_ops import CleanMode, clean_alpha_file, extract_components
from scilayer.job import init_job, load_manifest, resolve_job_path, save_manifest
from scilayer.journal import load_canvas_presets, load_journal_profiles
from scilayer.qa import run_qa
from scilayer.render_3d import render_3d_layers
from scilayer.renderers import (
    rasterize_svg,
    run_plot_script,
    sanitize_svg_for_canva,
    vectorize_png_to_svg,
)
from scilayer.schema import BBox, LayerSpec, MoleculeSpec, select_chroma_hex
from scilayer.structbio import inspect_structure
from scilayer.versioning import archive_export_dir, archive_export_file, list_versions, rollback_job, snapshot_job

asset_app = typer.Typer(help="Manage reusable local open-source scientific asset library (CC0/PD/CC-BY).")

app = typer.Typer(
    name="scilayer",
    help="Canva-first layered scientific illustration CLI pipeline (v4).",
    no_args_is_help=True,
)
app.add_typer(asset_app, name="asset")


def _parse_floats(raw: str, expected: int, label: str) -> tuple[float, ...]:
    parts = [p.strip() for p in raw.split(",")]
    if len(parts) != expected:
        raise typer.BadParameter(f"{label} expects {expected} comma-separated numbers, got '{raw}'.")
    return tuple(float(p) for p in parts)


@app.callback()
def _startup() -> None:
    """Auto-load .env for every CLI command."""
    load_env()


@app.command()
def doctor(json_out: bool = typer.Option(False, "--json", help="Print diagnostics as JSON.")) -> None:
    """Check Python environment, libcairo, optional deps, FAL_KEY, fonts, and Node bridge."""
    info = run_doctor()
    if json_out:
        typer.echo(json.dumps(info, indent=2))
        return
    typer.echo("scilayer doctor")
    typer.echo("-" * 72)
    for chk in info["checks"]:  # type: ignore[union-attr]
        mark = "OK  " if chk["ok"] else "FAIL"
        typer.echo(f"[{mark}] {chk['name']:<20} {chk['value']}")


@app.command()
def journals() -> None:
    """List cached target journal figure profiles and canvas presets."""
    typer.echo("Cached Journal Profiles (--journal):")
    typer.echo("-" * 78)
    for key, data in sorted(load_journal_profiles().items()):
        typer.echo(
            f"  {key:<16} 1-col={data['width_1col_in']}in  2-col={data['width_2col_in']}in  "
            f"min_pt={data['min_font_pt']}  font={data['recommended_font']}  dpi={data['min_dpi']}"
        )
    typer.echo("\nCanvas Presets (--canvas):")
    typer.echo("-" * 78)
    for key, data in sorted(load_canvas_presets().items()):
        typer.echo(
            f"  {key:<16} {data['width_in']} x {data['height_in']} in @ {data['dpi']} dpi  — {data['description']}"
        )


@app.command()
def init(
    job_id: str = typer.Argument(..., help="Unique job identifier (alphanumeric, -, _)."),
    prompt: Optional[str] = typer.Option(None, "--prompt", "-p", help="Scientific illustration prompt."),
    image: Optional[Path] = typer.Option(None, "--image", "-i", help="Optional reference image to break into layers."),
    title: Optional[str] = typer.Option(None, "--title", help="Display title for the figure."),
    preset: str = typer.Option("biorender_clean", "--preset", help="Style preset from templates/style_presets.json."),
    canvas: Optional[str] = typer.Option(None, "--canvas", help="Canvas preset (e.g. canva_16_9, nature_2col, a4_landscape)."),
    journal: Optional[str] = typer.Option(None, "--journal", "-j", help="Target journal profile name (cached or stub for web research)."),
    width_in: float = typer.Option(13.333, "--width-in", help="Canvas width in inches (ignored if --canvas is set)."),
    height_in: float = typer.Option(7.5, "--height-in", help="Canvas height in inches (ignored if --canvas is set)."),
    dpi: int = typer.Option(300, "--dpi", help="Target export DPI for plots/rasters."),
    overwrite: bool = typer.Option(False, "--overwrite", help="Overwrite an existing job directory."),
) -> None:
    """Create a new scilayer job folder and initialize manifest.json."""
    job_dir = init_job(
        job_id=job_id,
        title=title,
        prompt=prompt,
        image_path=image,
        preset=preset,
        canvas=canvas,
        journal=journal,
        width_in=width_in,
        height_in=height_in,
        dpi=dpi,
        overwrite=overwrite,
    )
    manifest, _ = load_manifest(job_dir)
    typer.echo(f"Initialized job: {job_dir}")
    typer.echo(f"Manifest: {job_dir / 'manifest.json'} (mode={manifest.mode}, {manifest.width_in}x{manifest.height_in}in @ {manifest.dpi}dpi)")
    if manifest.journal_profile:
        if manifest.journal_profile.researched:
            typer.echo(f"Applied cached journal profile: {manifest.journal_profile.name} (font={manifest.style.default_font}, min={manifest.journal_profile.min_font_pt}pt)")
        else:
            typer.echo(
                f"Created custom journal stub at {job_dir / 'journal_profile.json'}.\n"
                "Ask Antigravity to research official figure guidelines and update journal_profile.json."
            )


@app.command()
def validate(job_id: str = typer.Argument(..., help="Job ID or path to job directory.")) -> None:
    """Validate manifest.json against the Pydantic schema."""
    manifest, job_dir = load_manifest(job_id)
    typer.echo(f"VALID: {manifest.job_id} ({len(manifest.layers)} layers, mode={manifest.mode}, dir={job_dir})")


@app.command()
def status(job_id: str = typer.Argument(..., help="Job ID or path to job directory.")) -> None:
    """Display layer stack table and current generation status."""
    manifest, job_dir = load_manifest(job_id)
    j_str = f" | Journal: {manifest.journal_profile.name}" if manifest.journal_profile else ""
    typer.echo(f"Job: {manifest.job_id} | {manifest.title} | Mode: {manifest.mode}{j_str}")
    typer.echo(f"Dir: {job_dir}")
    typer.echo("-" * 98)
    typer.echo(f"{'Z':>4}  {'ID':<22} {'KIND':<15} {'GENERATOR':<16} {'STATUS':<10} ASSET / SUMMARY")
    typer.echo("-" * 98)
    for layer in manifest.ordered_layers:
        if layer.kind == "unit_group" and layer.unit_spec:
            arc = f"/{layer.unit_spec.arc_filter}" if layer.unit_spec.arc_filter != "all" else ""
            asset = f"[units:{layer.unit_spec.mode}{arc} n={layer.unit_spec.count}] {layer.unit_spec.unit_asset_path or 'variants'}"
        elif layer.kind == "render_3d" and layer.render_3d:
            asset = layer.asset_path or f"[pymol:{layer.render_3d.representation}] {layer.render_3d.selection}"
        elif layer.kind == "vector_shape":
            asset = f"[shape:{layer.shape_type}] fill={layer.shape_fill_hex or 'none'}"
        elif layer.asset_path:
            asset = layer.asset_path
        elif layer.text:
            asset = f"[text] {layer.text.replace(chr(10), ' ')[:28]}"
        else:
            asset = "-"
        typer.echo(
            f"{layer.z_index:>4}  {layer.id:<22} {layer.kind:<15} {layer.generator:<16} {layer.status:<10} {asset}"
        )


@app.command("add-layer")
def add_layer(
    job_id: str = typer.Argument(..., help="Job ID or path to job directory."),
    spec_json: Optional[str] = typer.Option(None, "--json", help="LayerSpec JSON string."),
    from_file: Optional[Path] = typer.Option(None, "--from-file", "-f", help="Path to JSON file containing a LayerSpec."),
) -> None:
    """Validate and append a new layer to manifest.json."""
    if not spec_json and not from_file:
        typer.echo("Error: pass either --json or --from-file.", err=True)
        raise typer.Exit(code=1)
    raw = from_file.read_text(encoding="utf-8") if from_file else (spec_json or "")
    new_layer = LayerSpec.model_validate(json.loads(raw))
    manifest, job_dir = load_manifest(job_id)
    if any(l.id == new_layer.id for l in manifest.layers):
        typer.echo(f"Error: layer ID '{new_layer.id}' already exists.", err=True)
        raise typer.Exit(code=1)
    manifest.layers.append(new_layer)
    save_manifest(manifest, job_dir)
    typer.echo(f"Added layer '{new_layer.id}' ({new_layer.kind}, z={new_layer.z_index}) to {manifest.job_id}.")


@app.command("update-layer")
def update_layer(
    job_id: str = typer.Argument(..., help="Job ID or path to job directory."),
    layer_id: str = typer.Argument(..., help="Target layer ID."),
    name: Optional[str] = typer.Option(None, "--name"),
    z_index: Optional[int] = typer.Option(None, "--z"),
    opacity: Optional[float] = typer.Option(None, "--opacity"),
    visible: Optional[bool] = typer.Option(None, "--visible"),
    text: Optional[str] = typer.Option(None, "--text"),
    bbox: Optional[str] = typer.Option(None, "--bbox", help="x,y,w,h in [0,1]."),
    leader_from: Optional[str] = typer.Option(None, "--leader-from", help="x,y in [0,1]."),
    leader_to: Optional[str] = typer.Option(None, "--leader-to", help="x,y in [0,1]."),
    leader_style: Optional[str] = typer.Option(None, "--leader-style", help="straight|elbow|curve"),
    leader_arrow: Optional[str] = typer.Option(None, "--leader-arrow", help="none|end|start|both|inhibit"),
    chroma_hex: Optional[str] = typer.Option(None, "--chroma", help="Pin chroma_hex."),
) -> None:
    """Update fields on an existing layer without hand-editing manifest.json."""
    manifest, job_dir = load_manifest(job_id)
    layer = manifest.get_layer(layer_id)
    if name is not None:
        layer.name = name
    if z_index is not None:
        layer.z_index = z_index
    if opacity is not None:
        layer.opacity = opacity
    if visible is not None:
        layer.visible = visible
    if text is not None:
        layer.text = text
    if bbox is not None:
        x, y, w, h = _parse_floats(bbox, 4, "--bbox")
        layer.bbox = BBox(x=x, y=y, w=w, h=h)
    if leader_from is not None:
        fx, fy = _parse_floats(leader_from, 2, "--leader-from")
        layer.leader_from = (fx, fy)
    if leader_to is not None:
        tx, ty = _parse_floats(leader_to, 2, "--leader-to")
        layer.leader_to = (tx, ty)
    if leader_style is not None:
        layer.leader_style = leader_style  # type: ignore[assignment]
    if leader_arrow is not None:
        layer.leader_arrow = leader_arrow  # type: ignore[assignment]
    if chroma_hex is not None:
        layer.chroma_hex = chroma_hex
    # Re-validate full manifest
    from scilayer.schema import IllustrationManifest

    validated = IllustrationManifest.model_validate(manifest.model_dump())
    save_manifest(validated, job_dir)
    typer.echo(f"Updated layer '{layer_id}' in {manifest.job_id}.")


@app.command()
def nudge(
    job_id: str = typer.Argument(..., help="Job ID or path to job directory."),
    layer_id: str = typer.Argument(..., help="Target layer ID."),
    dx: float = typer.Option(0.0, "--dx", help="Horizontal shift (normalized)."),
    dy: float = typer.Option(0.0, "--dy", help="Vertical shift (normalized)."),
    dw: float = typer.Option(0.0, "--dw", help="Width delta (normalized)."),
    dh: float = typer.Option(0.0, "--dh", help="Height delta (normalized)."),
) -> None:
    """Nudge a layer's bbox (and leader endpoints for callout_leader) cleanly."""
    manifest, job_dir = load_manifest(job_id)
    layer = manifest.get_layer(layer_id)
    if layer.kind == "callout_leader" and layer.leader_from and layer.leader_to:
        layer.leader_from = (
            min(1.0, max(0.0, round(layer.leader_from[0] + dx, 4))),
            min(1.0, max(0.0, round(layer.leader_from[1] + dy, 4))),
        )
        layer.leader_to = (
            min(1.0, max(0.0, round(layer.leader_to[0] + dx, 4))),
            min(1.0, max(0.0, round(layer.leader_to[1] + dy, 4))),
        )
        if layer.leader_control is not None:
            layer.leader_control = (
                min(1.0, max(0.0, round(layer.leader_control[0] + dx, 4))),
                min(1.0, max(0.0, round(layer.leader_control[1] + dy, 4))),
            )
    nx = min(1.0 - 0.001, max(0.0, round(layer.bbox.x + dx, 4)))
    ny = min(1.0 - 0.001, max(0.0, round(layer.bbox.y + dy, 4)))
    nw = min(1.0 - nx, max(0.005, round(layer.bbox.w + dw, 4)))
    nh = min(1.0 - ny, max(0.005, round(layer.bbox.h + dh, 4)))
    layer.bbox = BBox(x=nx, y=ny, w=nw, h=nh)
    save_manifest(manifest, job_dir)
    typer.echo(f"Nudged '{layer_id}' -> bbox=({nx}, {ny}, {nw}, {nh})")


@app.command("remove-layer")
def remove_layer(
    job_id: str = typer.Argument(..., help="Job ID or path to job directory."),
    layer_id: str = typer.Argument(..., help="Target layer ID."),
) -> None:
    """Remove a layer entry from manifest.json."""
    manifest, job_dir = load_manifest(job_id)
    before = len(manifest.layers)
    manifest.layers = [l for l in manifest.layers if l.id != layer_id]
    if len(manifest.layers) == before:
        typer.echo(f"Error: layer '{layer_id}' not found.", err=True)
        raise typer.Exit(code=1)
    save_manifest(manifest, job_dir)
    typer.echo(f"Removed layer '{layer_id}' from {manifest.job_id}.")


@app.command()
def guide(job_id: str = typer.Argument(..., help="Job ID or path to job directory.")) -> None:
    """Render preview/layout_guide.png showing bounding boxes, Z-order, and anchors."""
    manifest, job_dir = load_manifest(job_id)
    out = render_layout_guide(manifest, job_dir / "preview" / "layout_guide.png")
    typer.echo(f"Layout guide saved: {out}")


@app.command()
def decompose(
    job_id: str = typer.Argument(..., help="Job ID or path to job directory."),
    layers: int = typer.Option(5, "--layers", "-n", help="Target RGBA layer count (2-10)."),
) -> None:
    """Decompose source_image via cloud Qwen-Image-Layered (requires FAL_KEY) with tight bboxes."""
    manifest, job_dir = load_manifest(job_id)
    if not manifest.source_image:
        typer.echo("Error: manifest.source_image is not set. Initialize with --image.", err=True)
        raise typer.Exit(code=1)

    if not has_cloud_decomposer():
        typer.echo(
            "FAL_KEY is not set — staying in zero-key HYBRID decomposition mode.\n"
            "Options:\n"
            "  1. If the image has separated icons/structures on a clean background, run:\n"
            f"     scilayer cutout {manifest.job_id}\n"
            "  2. Otherwise, inspect raw/source.* in Antigravity, break it into semantic layers\n"
            "     in manifest.json, and rebuild each layer cleanly via SVG / matplotlib / Nano Banana."
        )
        manifest.mode = "decompose_hybrid"
        save_manifest(manifest, job_dir)
        return

    src = resolve_job_path(job_dir, manifest.source_image)
    extracted = decompose_via_fal(src, job_dir / "raw", num_layers=layers, prompt=manifest.source_prompt)
    register_decomposed_layers(manifest, job_dir, extracted)
    save_manifest(manifest, job_dir)
    typer.echo(f"Extracted {len(extracted)} RGBA layers into {job_dir / 'raw'} with tight trimmed bboxes.")


@app.command()
def cutout(
    job_id: str = typer.Argument(..., help="Job ID or path to job directory."),
    bg_hex: str = typer.Option("#FFFFFF", "--bg-hex", help="Uniform background color to strip."),
    tolerance: float = typer.Option(30.0, "--tolerance", help="Background color distance tolerance."),
    min_area: float = typer.Option(0.005, "--min-area", help="Minimum component area fraction of image."),
    group: str = typer.Option("Cutouts", "--group", help="Layer group name for extracted islands."),
) -> None:
    """Zero-key connected-component splitter turning separated diagram islands into RGBA layers."""
    manifest, job_dir = load_manifest(job_id)
    if not manifest.source_image:
        typer.echo("Error: manifest.source_image is not set. Initialize with --image.", err=True)
        raise typer.Exit(code=1)

    src = resolve_job_path(job_dir, manifest.source_image)
    items = extract_components(
        src,
        job_dir / "layers",
        bg_hex=bg_hex,
        tolerance=tolerance,
        min_area_frac=min_area,
    )
    if not items:
        typer.echo("No separated islands matched --min-area. Try lowering --min-area or adjusting --tolerance.")
        return

    start_z = max((l.z_index for l in manifest.layers), default=0) + 10
    existing_ids = {l.id for l in manifest.layers}
    added = 0
    for idx, item in enumerate(items):
        lid = str(item["id"])
        while lid in existing_ids:
            lid = f"{lid}_n"
        existing_ids.add(lid)
        bx, by, bw, bh = item["bbox"]  # type: ignore[misc]
        rel = Path(str(item["path"])).resolve().relative_to(job_dir.resolve()).as_posix()
        manifest.layers.append(
            LayerSpec(
                id=lid,
                name=f"Cutout {idx + 1}",
                group=group,
                z_index=start_z + idx * 10,
                kind="raster_object",
                bbox=BBox(x=float(bx), y=float(by), w=max(0.005, float(bw)), h=max(0.005, float(bh))),
                generator="manual",
                raw_asset_path=manifest.source_image,
                asset_path=rel,
                status="cleaned",
                notes="Rename semantically; lift any embedded text into live text_label layers.",
            )
        )
        added += 1

    save_manifest(manifest, job_dir)
    typer.echo(f"Extracted {added} separated RGBA component layers into {job_dir / 'layers'} and registered tight bboxes.")


@app.command("render-plot")
def render_plot(
    job_id: str = typer.Argument(..., help="Job ID or path to job directory."),
    layer_id: str = typer.Argument(..., help="Target code_plot layer ID."),
) -> None:
    """Execute scripts/<layer_id>.py to render crisp transparent PNG + SVG."""
    manifest, job_dir = load_manifest(job_id)
    layer = manifest.get_layer(layer_id)
    script = resolve_job_path(job_dir, layer.script_path or f"scripts/{layer_id}.py")
    if not script.is_file():
        typer.echo(f"Error: plot script not found at {script}", err=True)
        raise typer.Exit(code=1)

    out_png = job_dir / "layers" / f"{layer_id}.png"
    out_svg = job_dir / "svg" / f"{layer_id}.svg"
    png_path, svg_path = run_plot_script(script, out_png, out_svg, dpi=manifest.dpi)
    layer.script_path = script.resolve().relative_to(job_dir.resolve()).as_posix()
    layer.asset_path = png_path.resolve().relative_to(job_dir.resolve()).as_posix()
    if svg_path is not None:
        layer.svg_path = svg_path.resolve().relative_to(job_dir.resolve()).as_posix()
    layer.status = "cleaned"
    save_manifest(manifest, job_dir)
    typer.echo(f"Rendered plot '{layer_id}': {layer.asset_path}" + (f" (+ {layer.svg_path})" if layer.svg_path else ""))


@app.command("render-svg")
def render_svg(
    job_id: str = typer.Argument(..., help="Job ID or path to job directory."),
    layer_id: str = typer.Argument(..., help="Target vector_svg or unit_group layer ID."),
    vectorize_from: Optional[Path] = typer.Option(
        None, "--vectorize-from", help="Optional flat PNG to trace into SVG using vtracer first."
    ),
    trace_mode: str = typer.Option("polygon", "--trace-mode", help="vtracer mode: polygon or spline."),
    width_px: Optional[int] = typer.Option(None, "--width-px", help="Optional PNG raster width override."),
) -> None:
    """Sanitize SVG to SVG 1.1 Presentation Attributes and rasterize to RGBA PNG."""
    manifest, job_dir = load_manifest(job_id)
    layer = manifest.get_layer(layer_id)

    if layer.kind == "unit_group" and layer.unit_spec:
        svg_rel = layer.unit_spec.unit_svg_path or f"svg/{layer_id}_unit.svg"
    else:
        svg_rel = layer.svg_path or f"svg/{layer_id}.svg"
    svg_path = resolve_job_path(job_dir, svg_rel)

    if vectorize_from is not None:
        mode_val = "spline" if trace_mode == "spline" else "polygon"
        vectorize_png_to_svg(vectorize_from, svg_path, mode=mode_val)  # type: ignore[arg-type]

    if not svg_path.is_file():
        typer.echo(f"Error: SVG file not found at {svg_path}", err=True)
        raise typer.Exit(code=1)

    cleaned_svg, warnings = sanitize_svg_for_canva(svg_path.read_text(encoding="utf-8"))
    svg_path.write_text(cleaned_svg, encoding="utf-8")
    for w in warnings:
        typer.echo(f"WARNING [{layer_id}]: {w}", err=True)

    cw, ch = manifest.canvas_px
    if layer.kind == "unit_group" and layer.unit_spec:
        uw = max(120, int(round(layer.unit_spec.unit_width * cw * 4)))
        target_w = width_px or uw
        out_png = job_dir / "layers" / f"{layer_id}_unit.png"
        rasterize_svg(svg_path, out_png, output_width=target_w)
        layer.unit_spec.unit_svg_path = svg_path.resolve().relative_to(job_dir.resolve()).as_posix()
        layer.unit_spec.unit_asset_path = out_png.resolve().relative_to(job_dir.resolve()).as_posix()
        layer.status = "cleaned"
        save_manifest(manifest, job_dir)
        typer.echo(f"Rendered unit SVG '{layer_id}': {layer.unit_spec.unit_svg_path} -> {layer.unit_spec.unit_asset_path}")
        return

    _, _, bw, _ = layer.bbox.to_px(cw, ch)
    target_w = width_px or max(600, bw * 2)
    out_png = job_dir / "layers" / f"{layer_id}.png"
    rasterize_svg(svg_path, out_png, output_width=target_w)

    layer.svg_path = svg_path.resolve().relative_to(job_dir.resolve()).as_posix()
    layer.asset_path = out_png.resolve().relative_to(job_dir.resolve()).as_posix()
    layer.status = "cleaned"
    save_manifest(manifest, job_dir)
    typer.echo(f"Rendered SVG '{layer_id}': {layer.svg_path} -> {layer.asset_path}")


@app.command("clean-alpha")
def clean_alpha(
    job_id: str = typer.Argument(..., help="Job ID or path to job directory."),
    layer_id: str = typer.Argument(..., help="Target layer ID."),
    source: Optional[Path] = typer.Option(None, "--source", "-s", help="Optional raw image path to ingest into raw/."),
    mode: str = typer.Option("white", "--mode", "-m", help="Removal mode: white | chroma | rembg | none."),
    chroma_hex: Optional[str] = typer.Option(None, "--chroma", help="Chroma key hex (auto-selected if omitted)."),
    no_trim: bool = typer.Option(False, "--no-trim", help="Do not crop transparent border padding."),
    matte_preview: bool = typer.Option(True, "--matte-preview/--no-matte-preview", help="Save light+dark matte QA preview."),
) -> None:
    """Remove background with edge-only spill suppression, trim, and save matte QA preview."""
    manifest, job_dir = load_manifest(job_id)
    layer = manifest.get_layer(layer_id)

    if source is not None:
        src = Path(source).resolve()
        if not src.is_file():
            typer.echo(f"Error: source image not found: {src}", err=True)
            raise typer.Exit(code=1)
        dest_raw = job_dir / "raw" / f"{layer_id}{src.suffix.lower() or '.png'}"
        shutil.copy2(src, dest_raw)
        layer.raw_asset_path = dest_raw.resolve().relative_to(job_dir.resolve()).as_posix()

    raw_rel = layer.raw_asset_path or layer.asset_path
    if not raw_rel:
        typer.echo(f"Error: layer '{layer_id}' has no --source, raw_asset_path, or asset_path.", err=True)
        raise typer.Exit(code=1)

    use_chroma = chroma_hex or layer.chroma_hex or select_chroma_hex(f"{layer.name} {layer.prompt or ''}")
    if mode == "chroma":
        layer.chroma_hex = use_chroma

    in_path = resolve_job_path(job_dir, raw_rel)
    out_path = job_dir / "layers" / f"{layer_id}.png"
    matte_path = (job_dir / "preview" / f"{layer_id}_matte.png") if matte_preview else None
    clean_mode: CleanMode = mode  # type: ignore[assignment]
    stats = clean_alpha_file(
        in_path,
        out_path,
        mode=clean_mode,
        chroma_hex=use_chroma,
        trim=not no_trim,
        matte_preview_path=matte_path,
    )
    layer.asset_path = out_path.resolve().relative_to(job_dir.resolve()).as_posix()
    layer.status = "cleaned"
    save_manifest(manifest, job_dir)
    typer.echo(f"Cleaned '{layer_id}' (mode={mode}, chroma={use_chroma}): {json.dumps(stats)}")


@app.command()
def qa(
    job_id: str = typer.Argument(..., help="Job ID or path to job directory."),
    json_out: bool = typer.Option(False, "--json", help="Print QA report as JSON."),
) -> None:
    """Render composite preview + debug boxes and run automated QA checks."""
    manifest, job_dir = load_manifest(job_id)
    comp = render_composite(manifest, job_dir, job_dir / "preview" / "composite.png", debug_boxes=False)
    dbg = render_composite(manifest, job_dir, job_dir / "preview" / "debug_boxes.png", debug_boxes=True)
    report = run_qa(manifest, job_dir)

    if json_out:
        payload = {
            "passed": report.passed,
            "stats": report.stats,
            "composite": str(comp),
            "debug_boxes": str(dbg),
            "issues": [i.__dict__ for i in report.issues],
        }
        typer.echo(json.dumps(payload, indent=2))
    else:
        typer.echo(f"Composite:   {comp}")
        typer.echo(f"Debug boxes: {dbg}")
        typer.echo(f"Stats:       {report.stats}")
        for issue in report.issues:
            typer.echo(f"  [{issue.severity.upper()}] ({issue.layer_id}) {issue.code}: {issue.message}")
        typer.echo("QA PASSED" if report.passed else "QA FAILED")

    if not report.passed:
        raise typer.Exit(code=1)


@app.command("render-mol")
def render_mol(
    job_id: str = typer.Argument(..., help="Job ID or path to job directory."),
    layer_id: str = typer.Argument(..., help="Target molecule layer ID (or unit_group id)."),
    smiles: Optional[str] = typer.Option(None, "--smiles", help="Explicit SMILES string."),
    name: Optional[str] = typer.Option(None, "--name", help="Offline known molecule name (e.g. ibuprofen, naphthalene)."),
    dim: str = typer.Option("2d", "--dim", help="2d (SVG+PNG) or 3d (ETKDGv3 SDF for PyMOL)."),
    width_px: int = typer.Option(900, "--width-px"),
    height_px: int = typer.Option(600, "--height-px"),
) -> None:
    """Render a scientifically accurate RDKit 2D SVG+PNG (or 3D SDF) chemical structure."""
    manifest, job_dir = load_manifest(job_id)
    layer = manifest.get_layer(layer_id)
    spec = layer.molecule
    smi = resolve_smiles(
        smiles=smiles or (spec.smiles if spec else None),
        name=name or (spec.name if spec else None),
    )
    if dim.lower() == "3d":
        out_sdf = job_dir / "raw" / f"{layer_id}.sdf"
        info = generate_molecule_3d_sdf(smi, out_sdf)
        layer.raw_asset_path = out_sdf.resolve().relative_to(job_dir.resolve()).as_posix()
        layer.status = "generated"
        save_manifest(manifest, job_dir)
        typer.echo(f"Generated 3D SDF '{layer_id}': {info['sdf_path']} ({info['num_atoms']} atoms)")
        return

    out_svg = job_dir / "svg" / f"{layer_id}.svg"
    out_png = job_dir / "layers" / f"{layer_id}.png"
    preserve_cpk = spec.preserve_cpk if spec else True
    blw = spec.bond_line_width if spec else 2.6
    info = render_molecule_2d(
        smi, out_svg, out_png, style=manifest.style, width_px=width_px, height_px=height_px,
        bond_line_width=blw, preserve_cpk=preserve_cpk,
    )
    if layer.kind == "unit_group" and layer.unit_spec:
        layer.unit_spec.unit_svg_path = out_svg.resolve().relative_to(job_dir.resolve()).as_posix()
        layer.unit_spec.unit_asset_path = out_png.resolve().relative_to(job_dir.resolve()).as_posix()
    else:
        layer.svg_path = out_svg.resolve().relative_to(job_dir.resolve()).as_posix()
        layer.asset_path = out_png.resolve().relative_to(job_dir.resolve()).as_posix()
        if layer.molecule is None:
            layer.molecule = MoleculeSpec(smiles=smi, name=name, dim="2d", preserve_cpk=preserve_cpk, bond_line_width=blw)
    layer.status = "cleaned"
    save_manifest(manifest, job_dir)
    typer.echo(f"Rendered RDKit molecule '{layer_id}' ({info['formula']}): {out_svg.name} + {out_png.name}")


@app.command("inspect-pdb")
def inspect_pdb(
    path: Path = typer.Argument(..., help="Path to .cif or .pdb structure file."),
    json_out: bool = typer.Option(False, "--json"),
) -> None:
    """Inspect chains, entities, residues, and centers of mass via gemmi."""
    info = inspect_structure(path)
    if json_out:
        typer.echo(json.dumps(info, indent=2))
        return
    typer.echo(f"Structure: {info['title']} ({info['num_chains']} chains)")
    typer.echo("-" * 90)
    for ch in info["chains"]:  # type: ignore[union-attr]
        typer.echo(
            f"  Chain {ch['chain_id']:<3}  atoms={ch['atom_count']:>5}  poly={ch['polymer_residues']:>4}  "
            f"lig={ch['ligand_residues']:>2}  COM={ch['center_of_mass']}  {ch['entity_name']}"
        )


@app.command("harmonize")
def harmonize_job(
    job_id: str = typer.Argument(..., help="Job ID or path to job directory."),
    stroke_width: Optional[float] = typer.Option(None, "--stroke-width", help="Target normalized stroke width."),
) -> None:
    """Harmonize SVG fills & strokes across a job to match manifest.style."""
    manifest, job_dir = load_manifest(job_id)
    count = 0
    for layer in manifest.ordered_layers:
        if layer.svg_path:
            sp = resolve_job_path(job_dir, layer.svg_path)
            if sp.is_file():
                out_svg, _ = harmonize_svg(
                    sp.read_text(encoding="utf-8"),
                    manifest.style,
                    target_stroke_width=stroke_width,
                )
                sp.write_text(out_svg, encoding="utf-8")
                count += 1
    typer.echo(f"Harmonized {count} SVG file(s) in '{manifest.job_id}' to palette {manifest.style.palette_hex}.")


@app.command("cvd-check")
def cvd_check(
    job_id: str = typer.Argument(..., help="Job ID or path to job directory."),
    json_out: bool = typer.Option(False, "--json"),
) -> None:
    """Simulate deuteranopia, protanopia & tritanopia and save preview/cvd_check.png."""
    manifest, job_dir = load_manifest(job_id)
    comp = job_dir / "preview" / "composite.png"
    if not comp.is_file():
        render_composite(manifest, job_dir, comp, debug_boxes=False)
    grid_path = render_cvd_check_grid(comp, job_dir / "preview" / "cvd_check.png", palette_hex=manifest.style.palette_hex)
    rep = check_palette_cvd(manifest.style.palette_hex, exclude_hex=manifest.style.neutral_palette_hex)
    if json_out:
        typer.echo(json.dumps({
            "passed": rep.passed,
            "semantic_palette": rep.semantic_palette,
            "conflicts": [c.__dict__ for c in rep.conflicts],
            "grid_path": str(grid_path),
        }, indent=2))
    else:
        typer.echo(f"CVD grid saved: {grid_path}")
        typer.echo(f"Semantic colors checked: {rep.semantic_palette}")
        for c in rep.conflicts:
            typer.echo(f"  [CONFLICT] {c.condition}: {c.color_a} vs {c.color_b} (ΔE {c.original_de} -> {c.simulated_de})")
        typer.echo("CVD CHECK PASSED" if rep.passed else "CVD CHECK FAILED")
    if not rep.passed:
        raise typer.Exit(code=1)


@asset_app.command("search")
def asset_search(
    query: str = typer.Argument("", help="Keyword search."),
    domain: Optional[str] = typer.Option(None, "--domain"),
    license_filter: Optional[str] = typer.Option(None, "--license"),
) -> None:
    """Search the local reusable open-source scientific asset library."""
    rows = search_assets(query=query, domain=domain, license_filter=license_filter)
    if not rows:
        typer.echo("No matching assets found in assets_lib/. Use `scilayer asset import` or `sync-bioicons`.")
        return
    for r in rows:
        typer.echo(f"  {r['id']:<28} [{r['domain']}] {r['license']:<12} {r['source']} — {r['name']}")


@asset_app.command("import")
def asset_import(
    file: Path = typer.Argument(..., help="Path to local SVG/PNG asset (e.g. from NIH BioArt Source)."),
    asset_id: str = typer.Option(..., "--id", help="Unique asset ID."),
    name: str = typer.Option(..., "--name", help="Human-readable name."),
    domain: str = typer.Option("biology", "--domain"),
    tags: str = typer.Option("", "--tags"),
    source: str = typer.Option("NIH BioArt Source", "--source"),
    license_name: str = typer.Option("Public Domain", "--license"),
    attribution: str = typer.Option("", "--attribution"),
    source_url: str = typer.Option("", "--url"),
) -> None:
    """Import and sanitize an open-source asset into assets_lib/ for reuse across all jobs."""
    info = import_local_asset(
        file, asset_id=asset_id, name=name, domain=domain, tags=tags,
        source=source, license_name=license_name, attribution=attribution, source_url=source_url,
    )
    typer.echo(f"Indexed asset '{info['id']}' ({info['license']}) -> {info['file_path']}")


@asset_app.command("sync-bioicons")
def asset_sync_bioicons(
    categories: str = typer.Option("Chemistry,Cell_lines,Nucleic_acids", "--categories"),
    max_per_category: int = typer.Option(10, "--max"),
) -> None:
    """Download a curated CC0/CC-BY subset from BioIcons GitHub into assets_lib/."""
    cats = [c.strip() for c in categories.split(",") if c.strip()]
    info = sync_bioicons_subset(categories=cats, max_per_category=max_per_category)
    typer.echo(json.dumps(info, indent=2))


@asset_app.command("sync-healthicons")
def asset_sync_healthicons(
    categories: str = typer.Option("body,blood,medications,devices,diagnostics", "--categories"),
    style: str = typer.Option("filled", "--style", help="filled|outline"),
    max_per_category: int = typer.Option(12, "--max"),
) -> None:
    """Download a curated CC0 (Public Domain) subset from Health Icons GitHub into assets_lib/."""
    cats = [c.strip() for c in categories.split(",") if c.strip()]
    info = sync_healthicons_subset(categories=cats, style=style, max_per_category=max_per_category)
    typer.echo(json.dumps(info, indent=2))


@asset_app.command("import-dir")
def asset_import_dir(
    folder: Path = typer.Argument(..., help="Directory of downloaded SVG/PNG icons (BioArt Source, SciDraw, SwissBioPics, Reactome, etc.)."),
    domain: str = typer.Option("biology", "--domain"),
    source: str = typer.Option("NIH BioArt Source", "--source"),
    license_name: str = typer.Option("Public Domain", "--license"),
    attribution: str = typer.Option("", "--attribution"),
    source_url: str = typer.Option("", "--url"),
) -> None:
    """Bulk-sanitize and index a local folder of open-source SVG/PNG assets into assets_lib/."""
    info = import_directory_assets(
        folder, domain=domain, source=source, license_name=license_name,
        attribution=attribution, source_url=source_url,
    )
    typer.echo(json.dumps(info, indent=2))


@app.command("render-3d")
def render_3d(
    job_id: str = typer.Argument(..., help="Job ID or path to job directory."),
    script: Optional[Path] = typer.Option(None, "--script", "-s", help="Optional PyMOL scene script override."),
    layer_id: Optional[str] = typer.Option(None, "--layer", "-l", help="Optional single render_3d layer ID."),
) -> None:
    """Execute headless PyMOL to render pixel-aligned per-subunit transparent RGBA layers."""
    manifest, job_dir = load_manifest(job_id)
    results = render_3d_layers(manifest, job_dir, script_override=script, layer_id=layer_id)
    if not results:
        typer.echo("No render_3d layers found in manifest.")
        return
    for info in results:
        typer.echo(
            f"Rendered 3D '{info['id']}': {info['asset_path']} "
            f"(transparent={info['transparent_pct']}%, border_opaque={info['border_opaque_pct']}%)"
        )


@app.command()
def snapshot(
    job_id: str = typer.Argument(..., help="Job ID or path to job directory."),
    label: Optional[str] = typer.Option(None, "--label", "-l", help="Optional descriptive tag for the snapshot."),
) -> None:
    """Save an immutable versioned snapshot under jobs/<job_id>/versions/."""
    _, job_dir = load_manifest(job_id)
    info = snapshot_job(job_dir, label=label)
    typer.echo(f"Snapshot saved: {info['version_tag']} ({info['layer_count']} layers) -> {info['version_dir']}")


@app.command()
def versions(job_id: str = typer.Argument(..., help="Job ID or path to job directory.")) -> None:
    """List saved snapshots for a job."""
    _, job_dir = load_manifest(job_id)
    items = list_versions(job_dir)
    if not items:
        typer.echo(f"No snapshots yet for '{job_id}'. Use `scilayer snapshot {job_id} --label <name>`.")
        return
    typer.echo(f"Versions for {job_dir}:")
    typer.echo("-" * 80)
    for item in items:
        typer.echo(
            f"  {item['version_tag']:<26} {item['layer_count']:>3} layers  {item['created_at']}  {item['title']}"
        )


@app.command()
def rollback(
    job_id: str = typer.Argument(..., help="Job ID or path to job directory."),
    version_tag: str = typer.Argument(..., help="Snapshot version tag to restore."),
) -> None:
    """Restore a saved snapshot (automatically creates an auto_before_rollback backup first)."""
    from scilayer.job import get_job_dir

    job_dir = get_job_dir(job_id)
    info = rollback_job(job_dir, version_tag)
    typer.echo(
        f"Rolled back '{job_id}' to {info['restored_version']} "
        f"(safety snapshot saved as {info['safety_snapshot']})."
    )


@app.command()
def export(
    job_id: str = typer.Argument(..., help="Job ID or path to job directory."),
    targets: str = typer.Option("pptx,bundle", "--targets", "-t", help="Comma-separated: pptx,bundle,psd,pdf,tiff."),
    embed_svg: bool = typer.Option(False, "--embed-svg", help="Opt-in OOXML <a:svgBlip> embedding inside PPTX."),
    print_dpi: int = typer.Option(600, "--print-dpi", help="DPI for TIFF export (default 600)."),
) -> None:
    """Compile editable Canva deliverables from manifest.json (auto-archives previous exports)."""
    from scilayer.exporters.print_export import export_print_pdf, export_print_tiff

    manifest, job_dir = load_manifest(job_id)
    exports_dir = job_dir / "exports"
    exports_dir.mkdir(parents=True, exist_ok=True)
    target_list = [t.strip().lower() for t in targets.split(",") if t.strip()]

    for target in target_list:
        if target == "pptx":
            out_file = exports_dir / "design.pptx"
            archived = archive_export_file(out_file)
            if archived:
                typer.echo(f"Archived previous PPTX: {archived.name}")
            info = export_pptx(manifest, job_dir, out_file, embed_svg=embed_svg)
            extra = f", {info['embedded_svgs']} svgBlips" if embed_svg else ""
            typer.echo(f"PPTX exported:   {info['output_path']} ({info['element_count']} elements, {info['size_bytes']} bytes{extra})")
        elif target == "bundle":
            out_bundle = exports_dir / "canva_bundle"
            archived = archive_export_dir(out_bundle)
            if archived:
                typer.echo(f"Archived previous bundle: {archived.name}")
            info = export_canva_bundle(manifest, job_dir, out_bundle)
            typer.echo(f"Bundle exported: {info['bundle_dir']} ({info['png_layers']} PNGs, {info['svg_vectors']} SVGs)")
        elif target == "psd":
            out_psd = exports_dir / "design.psd"
            archived = archive_export_file(out_psd)
            if archived:
                typer.echo(f"Archived previous PSD: {archived.name}")
            info = export_psd(job_dir, out_psd)
            typer.echo(f"PSD exported:    {info['output_path']} ({info['size_bytes']} bytes)")
        elif target == "pdf":
            out_pdf = exports_dir / "figure_print.pdf"
            archived = archive_export_file(out_pdf)
            if archived:
                typer.echo(f"Archived previous PDF: {archived.name}")
            info = export_print_pdf(manifest, job_dir, out_pdf, dpi=manifest.dpi)
            typer.echo(f"PDF exported:    {info['output_path']} ({info['dpi']} DPI, {info['size_bytes']} bytes)")
        elif target == "tiff":
            out_tiff = exports_dir / f"figure_print_{print_dpi}dpi.tiff"
            archived = archive_export_file(out_tiff)
            if archived:
                typer.echo(f"Archived previous TIFF: {archived.name}")
            info = export_print_tiff(manifest, job_dir, out_tiff, target_dpi=print_dpi)
            typer.echo(f"TIFF exported:   {info['output_path']} ({info['width_px']}x{info['height_px']} @ {info['dpi']} DPI, {info['size_bytes']} bytes)")
        else:
            typer.echo(f"Error: unknown export target '{target}'. Use pptx, bundle, psd, pdf, or tiff.", err=True)
            raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
