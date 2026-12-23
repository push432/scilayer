"""Render layout_guide.png v2 showing layer bboxes, shapes, unit groups, and curved/elbow leaders."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from scilayer.compositor import default_curve_control, _quadratic_points
from scilayer.schema import IllustrationManifest

_KIND_COLORS: dict[str, tuple[int, int, int]] = {
    "background": (100, 116, 139),
    "raster_object": (231, 111, 81),
    "vector_svg": (42, 157, 143),
    "vector_shape": (14, 165, 233),
    "unit_group": (13, 148, 136),
    "code_plot": (15, 76, 129),
    "callout_leader": (109, 89, 122),
    "text_label": (217, 119, 6),
    "render_3d": (6, 182, 212),
}


def _load_font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    for candidate in (
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def render_layout_guide(
    manifest: IllustrationManifest,
    output_path: Path,
    max_width: int = 1600,
) -> Path:
    """Draw a clean spatial wireframe PNG to guide asset generation and verify layout."""
    cw, ch = manifest.canvas_px
    if cw > max_width:
        ratio = max_width / cw
        cw, ch = max_width, max(1, int(round(ch * ratio)))

    img = Image.new("RGBA", (cw, ch), (248, 250, 252, 255))
    overlay = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font = _load_font(max(13, int(ch * 0.02)))
    small_font = _load_font(max(11, int(ch * 0.016)))

    for step in range(1, 10):
        gx = int(round(cw * step / 10))
        gy = int(round(ch * step / 10))
        draw.line([(gx, 0), (gx, ch)], fill=(203, 213, 225, 110), width=1)
        draw.line([(0, gy), (cw, gy)], fill=(203, 213, 225, 110), width=1)

    for layer in manifest.ordered_layers:
        rgb = _KIND_COLORS.get(layer.kind, (71, 85, 105))
        if layer.kind == "callout_leader" and layer.leader_from and layer.leader_to:
            p0 = (layer.leader_from[0] * cw, layer.leader_from[1] * ch)
            p2 = (layer.leader_to[0] * cw, layer.leader_to[1] * ch)
            if layer.leader_style == "curve":
                cn = layer.leader_control or default_curve_control(layer.leader_from, layer.leader_to)
                pts = _quadratic_points(p0, (cn[0] * cw, cn[1] * ch), p2)
            elif layer.leader_style == "elbow":
                mx = (p0[0] + p2[0]) / 2.0
                pts = [p0, (mx, p0[1]), (mx, p2[1]), p2]
            else:
                pts = [p0, p2]
            draw.line(pts, fill=(*rgb, 230), width=3)
            ex, ey = pts[-1]
            draw.ellipse([ex - 5, ey - 5, ex + 5, ey + 5], fill=(*rgb, 255))
            draw.text((p0[0] + 4, p0[1] - 14), f"z{layer.z_index} {layer.id}", fill=(*rgb, 255), font=small_font)
            continue

        left, top, width, height = layer.bbox.to_px(cw, ch)
        right, bottom = left + width, top + height
        fill_alpha = 26 if layer.kind != "background" else 14
        draw.rectangle([left, top, right, bottom], fill=(*rgb, fill_alpha), outline=(*rgb, 230), width=3)

        tag = f"z{layer.z_index} [{layer.kind}] {layer.id}"
        tb = draw.textbbox((0, 0), tag, font=small_font)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        tx, ty = left + 4, max(2, top + 4)
        draw.rectangle([tx - 2, ty - 1, tx + tw + 6, ty + th + 4], fill=(*rgb, 220))
        draw.text((tx + 2, ty + 1), tag, fill=(255, 255, 255, 255), font=small_font)

        if layer.kind == "text_label" and layer.text:
            preview = layer.text if len(layer.text) <= 44 else layer.text[:41] + "..."
            draw.text((left + 8, min(bottom - 18, top + th + 10)), preview, fill=(17, 24, 39, 220), font=font)

    j_txt = f" | Journal: {manifest.journal_profile.name}" if manifest.journal_profile else ""
    draw.rectangle([0, 0, cw, 28], fill=(15, 23, 42, 220))
    draw.text(
        (10, 6),
        f"LAYOUT GUIDE — {manifest.title} ({manifest.width_in:.2f} x {manifest.height_in:.2f} in{j_txt} | {len(manifest.layers)} layers)",
        fill=(255, 255, 255, 255),
        font=small_font,
    )

    out = Image.alpha_composite(img, overlay).convert("RGB")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(output_path, format="PNG")
    return output_path
