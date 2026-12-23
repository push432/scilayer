"""Layer compositor v2 for preview/composite.png and preview/debug_boxes.png."""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from scilayer.job import resolve_job_path
from scilayer.rich_text import TextSpan, parse_rich_text
from scilayer.schema import IllustrationManifest, LayerSpec
from scilayer.units import resolve_unit_instances


def _hex_to_rgba(hex_color: str, alpha: float = 1.0) -> tuple[int, int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return (
        int(h[0:2], 16),
        int(h[2:4], 16),
        int(h[4:6], 16),
        int(round(max(0.0, min(1.0, alpha)) * 255)),
    )


def _load_font(
    size_px: int,
    bold: bool = False,
    italic: bool = False,
) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    candidates: list[str] = []
    if bold and italic:
        candidates += ["/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf"]
    elif bold:
        candidates += [
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    elif italic:
        candidates += [
            "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",
        ]
    candidates += [
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size=max(7, size_px))
    return ImageFont.load_default()


def _fit_inside(img: Image.Image, box_w: int, box_h: int) -> tuple[Image.Image, int, int]:
    iw, ih = img.size
    if iw == 0 or ih == 0:
        return img, 0, 0
    scale = min(box_w / iw, box_h / ih)
    nw = max(1, int(round(iw * scale)))
    nh = max(1, int(round(ih * scale)))
    scaled = img.resize((nw, nh), Image.Resampling.LANCZOS)
    return scaled, (box_w - nw) // 2, (box_h - nh) // 2


def _apply_opacity(img: Image.Image, opacity: float) -> Image.Image:
    if opacity >= 0.999:
        return img
    rgba = img.convert("RGBA")
    r, g, b, a = rgba.split()
    a = a.point(lambda p: int(round(p * max(0.0, min(1.0, opacity)))))
    return Image.merge("RGBA", (r, g, b, a))


def _apply_brightness(img: Image.Image, brightness: float) -> Image.Image:
    if abs(brightness - 1.0) < 0.01:
        return img
    rgba = img.convert("RGBA")
    r, g, b, a = rgba.split()
    rgb = Image.merge("RGB", (r, g, b))
    rgb = ImageEnhance.Brightness(rgb).enhance(brightness)
    nr, ng, nb = rgb.split()
    return Image.merge("RGBA", (nr, ng, nb, a))


def _quadratic_points(
    p0: tuple[float, float],
    ctrl: tuple[float, float],
    p2: tuple[float, float],
    steps: int = 36,
) -> list[tuple[float, float]]:
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1.0 - t
        x = u * u * p0[0] + 2 * u * t * ctrl[0] + t * t * p2[0]
        y = u * u * p0[1] + 2 * u * t * ctrl[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def default_curve_control(
    p0: tuple[float, float],
    p2: tuple[float, float],
    bend_frac: float = 0.22,
) -> tuple[float, float]:
    """Compute a subtle perpendicular Bezier control point for curved connectors."""
    mx, my = (p0[0] + p2[0]) / 2.0, (p0[1] + p2[1]) / 2.0
    dx, dy = p2[0] - p0[0], p2[1] - p0[1]
    dist = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / dist, dx / dist
    return (mx + nx * dist * bend_frac, my + ny * dist * bend_frac)


def _draw_polyline_with_dash(
    draw: ImageDraw.ImageDraw,
    pts: list[tuple[float, float]],
    color: tuple[int, int, int, int],
    width: int,
    dashed: bool,
) -> None:
    if not dashed:
        draw.line(pts, fill=color, width=width, joint="curve")
        return
    dash_len = max(8.0, width * 4.0)
    gap_len = max(5.0, width * 2.5)
    drawing = True
    rem = dash_len
    for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
        seg = math.hypot(x2 - x1, y2 - y1)
        if seg < 1e-6:
            continue
        dx, dy = (x2 - x1) / seg, (y2 - y1) / seg
        pos = 0.0
        while pos < seg:
            step = min(rem, seg - pos)
            if drawing:
                draw.line(
                    [(x1 + dx * pos, y1 + dy * pos), (x1 + dx * (pos + step), y1 + dy * (pos + step))],
                    fill=color,
                    width=width,
                )
            pos += step
            rem -= step
            if rem <= 1e-6:
                drawing = not drawing
                rem = dash_len if drawing else gap_len


def _draw_leader_layer(canvas: Image.Image, layer: LayerSpec, cw: int, ch: int, dpi_scale: float) -> None:
    if not layer.leader_from or not layer.leader_to:
        return
    overlay = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    p0 = (layer.leader_from[0] * cw, layer.leader_from[1] * ch)
    p2 = (layer.leader_to[0] * cw, layer.leader_to[1] * ch)
    lw = max(1, int(round(layer.leader_width_pt * dpi_scale / 72.0)))
    color = _hex_to_rgba(layer.leader_color_hex, layer.opacity)

    if layer.leader_style == "curve":
        ctrl_norm = layer.leader_control or default_curve_control(layer.leader_from, layer.leader_to)
        ctrl = (ctrl_norm[0] * cw, ctrl_norm[1] * ch)
        pts = _quadratic_points(p0, ctrl, p2)
    elif layer.leader_style == "elbow":
        mid_x = (p0[0] + p2[0]) / 2.0
        pts = [p0, (mid_x, p0[1]), (mid_x, p2[1]), p2]
    else:
        pts = [p0, p2]

    _draw_polyline_with_dash(draw, pts, color, lw, dashed=layer.leader_dashed)

    end_ang = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
    start_ang = math.atan2(pts[0][1] - pts[1][1], pts[0][0] - pts[1][0])
    head_len = max(13.0, lw * 4.8)
    head_ang = math.radians(27)

    def _triangle(tx: float, ty: float, ang: float) -> None:
        lx = tx - head_len * math.cos(ang - head_ang)
        ly = ty - head_len * math.sin(ang - head_ang)
        rx = tx - head_len * math.cos(ang + head_ang)
        ry = ty - head_len * math.sin(ang + head_ang)
        draw.polygon([(tx, ty), (lx, ly), (rx, ry)], fill=color)

    if layer.leader_arrow in ("end", "both"):
        _triangle(pts[-1][0], pts[-1][1], end_ang)
    if layer.leader_arrow in ("start", "both"):
        _triangle(pts[0][0], pts[0][1], start_ang)
    if layer.leader_arrow == "inhibit":
        perp = end_ang + math.pi / 2.0
        half_cap = max(8.0, lw * 3.5)
        tx, ty = pts[-1]
        draw.line(
            [
                (tx - half_cap * math.cos(perp), ty - half_cap * math.sin(perp)),
                (tx + half_cap * math.cos(perp), ty + half_cap * math.sin(perp)),
            ],
            fill=color,
            width=max(2, lw + 1),
        )

    canvas.alpha_composite(overlay)


def _apply_shadow_overlay(canvas: Image.Image, overlay: Image.Image, layer: LayerSpec, dpi_scale: float) -> None:
    """Composite a soft Gaussian drop shadow beneath overlay when layer.shadow=True."""
    if not layer.shadow:
        canvas.alpha_composite(overlay)
        return
    offset_px = max(1, int(round(layer.shadow_offset_pt * dpi_scale / 72.0)))
    blur_px = max(1.0, layer.shadow_blur_pt * dpi_scale / 72.0)
    alpha = overlay.split()[3].point(lambda p: int(round(p * layer.shadow_opacity)))
    shadow = Image.new("RGBA", overlay.size, (15, 23, 42, 0))
    shadow.putalpha(alpha)
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=blur_px))
    shifted = Image.new("RGBA", overlay.size, (0, 0, 0, 0))
    shifted.paste(shadow, (offset_px, offset_px))
    canvas.alpha_composite(shifted)
    canvas.alpha_composite(overlay)


def _make_linear_gradient(bw: int, bh: int, c1: tuple[int, int, int, int], c2: tuple[int, int, int, int], angle_deg: float = 90.0) -> Image.Image:
    """Fast NumPy linear gradient RGBA image matching angle_deg."""
    import numpy as np

    ys, xs = np.mgrid[0:bh, 0:bw].astype(np.float32)
    rad = math.radians(angle_deg)
    dx, dy = math.cos(rad), math.sin(rad)
    proj = (xs / max(1, bw - 1) - 0.5) * dx + (ys / max(1, bh - 1) - 0.5) * dy
    pmin, pmax = float(proj.min()), float(proj.max())
    t = (proj - pmin) / max(1e-5, pmax - pmin)
    a1 = np.array(c1, dtype=np.float32)
    a2 = np.array(c2, dtype=np.float32)
    rgba = a1[None, None, :] * (1.0 - t[:, :, None]) + a2[None, None, :] * t[:, :, None]
    return Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), mode="RGBA")


def _draw_vector_shape(canvas: Image.Image, layer: LayerSpec, cw: int, ch: int, dpi_scale: float) -> None:
    left, top, bw, bh = layer.bbox.to_px(cw, ch)
    right, bottom = left + bw, top + bh
    overlay = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    fill = _hex_to_rgba(layer.shape_fill_hex, layer.opacity) if layer.shape_fill_hex else None
    outline = _hex_to_rgba(layer.shape_stroke_hex, layer.opacity) if layer.shape_stroke_hex else None
    sw = max(1, int(round(layer.shape_stroke_pt * dpi_scale / 72.0))) if outline else 0

    st = layer.shape_type or "rect"
    use_grad = bool(layer.shape_fill_hex and layer.shape_gradient_end_hex)
    mask_fill = (255, 255, 255, 255) if use_grad else fill

    def _paint(target_draw: ImageDraw.ImageDraw, f_col, o_col, w_col: int) -> None:
        if st == "rect":
            target_draw.rectangle([left, top, right, bottom], fill=f_col, outline=o_col, width=w_col)
        elif st == "rounded_rect":
            rad = int(round(min(bw, bh) * layer.shape_radius))
            target_draw.rounded_rectangle([left, top, right, bottom], radius=rad, fill=f_col, outline=o_col, width=w_col)
        elif st == "ellipse":
            target_draw.ellipse([left, top, right, bottom], fill=f_col, outline=o_col, width=w_col)
        elif st == "diamond":
            mx, my = (left + right) / 2.0, (top + bottom) / 2.0
            target_draw.polygon([(mx, top), (right, my), (mx, bottom), (left, my)], fill=f_col, outline=o_col, width=w_col)
        elif st == "hexagon":
            dx = bw * 0.22
            my = (top + bottom) / 2.0
            target_draw.polygon(
                [(left + dx, top), (right - dx, top), (right, my), (right - dx, bottom), (left + dx, bottom), (left, my)],
                fill=f_col,
                outline=o_col,
                width=w_col,
            )

    if use_grad and layer.shape_fill_hex and layer.shape_gradient_end_hex:
        mask_im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        _paint(ImageDraw.Draw(mask_im), mask_fill, None, 0)
        grad = _make_linear_gradient(
            bw,
            bh,
            _hex_to_rgba(layer.shape_fill_hex, layer.opacity),
            _hex_to_rgba(layer.shape_gradient_end_hex, layer.opacity),
            layer.shape_gradient_angle,
        )
        grad_full = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        grad_full.paste(grad, (left, top))
        grad_full.putalpha(mask_im.split()[3])
        overlay.alpha_composite(grad_full)
        if outline:
            _paint(draw, None, outline, sw)
    else:
        _paint(draw, fill, outline, sw)

    _apply_shadow_overlay(canvas, overlay, layer, dpi_scale)


def _draw_unit_group(canvas: Image.Image, layer: LayerSpec, job_dir: Path, cw: int, ch: int) -> None:
    spec = layer.unit_spec
    if spec is None:
        return
    instances = resolve_unit_instances(layer)
    if not instances:
        return

    cache: dict[str, Image.Image] = {}

    def _get_img(path_str: str) -> Image.Image | None:
        if path_str in cache:
            return cache[path_str]
        p = resolve_job_path(job_dir, path_str)
        if not p.is_file():
            return None
        im = Image.open(p).convert("RGBA")
        cache[path_str] = im
        return im

    base_w = max(4, int(round(spec.unit_width * cw)))
    base_h = max(4, int(round(spec.unit_height * ch)))

    for inst in instances:
        rel_path = None
        if spec.unit_variants and 0 <= inst.variant_idx < len(spec.unit_variants):
            rel_path = spec.unit_variants[inst.variant_idx].asset_path
        elif spec.unit_asset_path:
            rel_path = spec.unit_asset_path
        if not rel_path:
            continue
        base_im = _get_img(rel_path)
        if base_im is None:
            continue

        uw = max(2, int(round(base_w * inst.scale_x)))
        uh = max(2, int(round(base_h * inst.scale_y)))
        im = base_im.resize((uw, uh), Image.Resampling.LANCZOS)
        if inst.flip_x:
            im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        if inst.flip_y:
            im = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        im = _apply_brightness(im, inst.brightness)
        im = _apply_opacity(im, inst.opacity)
        if abs(inst.rotation_deg) > 0.1:
            # PIL rotates counter-clockwise; negate for clockwise screen rotation matching PPTX
            im = im.rotate(-inst.rotation_deg, resample=Image.Resampling.BICUBIC, expand=True)

        dx = int(round(inst.x * cw - im.width / 2.0))
        dy = int(round(inst.y * ch - im.height / 2.0))
        canvas.alpha_composite(im, dest=(dx, dy))


def _measure_span(draw: ImageDraw.ImageDraw, span: TextSpan, font_px: int, base_bold: bool, base_italic: bool) -> tuple[float, ImageFont.ImageFont | ImageFont.FreeTypeFont, int]:
    sub_scale = 0.68 if span.script in ("sub", "super") else 1.0
    f_px = max(7, int(round(font_px * sub_scale)))
    font = _load_font(f_px, bold=(span.bold or base_bold), italic=(span.italic or base_italic))
    bb = draw.textbbox((0, 0), span.text, font=font)
    width = float(bb[2] - bb[0]) if span.text else 0.0
    y_off = int(round(-font_px * 0.24)) if span.script == "super" else (int(round(font_px * 0.24)) if span.script == "sub" else 0)
    return width, font, y_off


def _draw_text_layer(canvas: Image.Image, layer: LayerSpec, cw: int, ch: int, dpi_scale: float) -> None:
    if not layer.text:
        return
    style = layer.text_style
    left, top, box_w, box_h = layer.bbox.to_px(cw, ch)
    font_size_pt = style.font_size_pt if style else 14.0
    font_px = max(10, int(round(font_size_pt * dpi_scale / 72.0)))
    base_bold = bool(style.bold) if style else False
    base_italic = bool(style.italic) if style else False
    color = _hex_to_rgba(style.color_hex if style else "#111827", layer.opacity)
    align = style.align if style else "left"
    valign = style.valign if style else "middle"
    line_spacing = style.line_spacing if style else 1.15

    overlay = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    pad_x = max(6, int(round(box_w * 0.04))) if (style and style.bg_pill_hex) else 4
    pad_y = max(4, int(round(box_h * 0.08))) if (style and style.bg_pill_hex) else 2
    if style and style.bg_pill_hex:
        pill_fill = _hex_to_rgba(style.bg_pill_hex, style.bg_pill_opacity * layer.opacity)
        pill_outline = _hex_to_rgba(style.border_hex, layer.opacity) if style.border_hex else None
        radius = min(14, max(4, int(round(min(box_w, box_h) * 0.22))))
        draw.rounded_rectangle(
            [left, top, left + box_w, top + box_h],
            radius=radius,
            fill=pill_fill,
            outline=pill_outline,
            width=2 if pill_outline else 0,
        )

    paragraphs = parse_rich_text(layer.text, base_bold=base_bold, base_italic=base_italic)
    max_text_w = max(16.0, float(box_w - 2 * pad_x))

    # Word-wrap rich-text paragraphs across token boundaries to match PPTX word_wrap=True
    wrapped_lines: list[list[tuple[TextSpan, float, ImageFont.ImageFont | ImageFont.FreeTypeFont, int]]] = []
    for spans in paragraphs:
        cur_line: list[tuple[TextSpan, float, ImageFont.ImageFont | ImageFont.FreeTypeFont, int]] = []
        cur_w = 0.0
        for sp in spans:
            if not sp.text:
                continue
            parts = sp.text.split(" ")
            for pi, word in enumerate(parts):
                piece = word if pi == 0 else (" " + word)
                if not piece:
                    continue
                tmp_sp = TextSpan(piece, bold=sp.bold, italic=sp.italic, script=sp.script)
                sw, font, y_off = _measure_span(draw, tmp_sp, font_px, base_bold, base_italic)
                if cur_line and cur_w + sw > max_text_w:
                    wrapped_lines.append(cur_line)
                    trimmed = piece.lstrip(" ")
                    tmp_sp = TextSpan(trimmed, bold=sp.bold, italic=sp.italic, script=sp.script)
                    sw, font, y_off = _measure_span(draw, tmp_sp, font_px, base_bold, base_italic)
                    cur_line = [(tmp_sp, sw, font, y_off)]
                    cur_w = sw
                else:
                    cur_line.append((tmp_sp, sw, font, y_off))
                    cur_w += sw
        wrapped_lines.append(cur_line)

    line_h = int(round(font_px * line_spacing))
    total_h = line_h * len(wrapped_lines)

    if valign == "top":
        cur_y = top + pad_y
    elif valign == "bottom":
        cur_y = top + box_h - pad_y - total_h
    else:
        cur_y = top + (box_h - total_h) // 2

    for line_items in wrapped_lines:
        total_w = sum(m[1] for m in line_items)
        if align == "center":
            cur_x = left + (box_w - total_w) / 2.0
        elif align == "right":
            cur_x = left + box_w - pad_x - total_w
        else:
            cur_x = float(left + pad_x)
        for sp, sw, font, y_off in line_items:
            if sp.text:
                draw.text((cur_x, cur_y + y_off), sp.text, fill=color, font=font)
            cur_x += sw
        cur_y += line_h

    canvas.alpha_composite(overlay)


def render_composite(
    manifest: IllustrationManifest,
    job_dir: Path,
    output_path: Path,
    debug_boxes: bool = False,
) -> Path:
    """Composite all visible manifest layers in z_index order into a PNG preview."""
    cw, ch = manifest.canvas_px
    dpi_scale = cw / manifest.width_in
    bg_rgba = _hex_to_rgba(manifest.style.bg_color_hex, 1.0)
    canvas = Image.new("RGBA", (cw, ch), bg_rgba)

    for layer in manifest.ordered_layers:
        if not layer.visible:
            continue
        if layer.kind == "text_label":
            _draw_text_layer(canvas, layer, cw, ch, dpi_scale)
        elif layer.kind == "callout_leader":
            _draw_leader_layer(canvas, layer, cw, ch, dpi_scale)
        elif layer.kind == "vector_shape":
            _draw_vector_shape(canvas, layer, cw, ch, dpi_scale)
        elif layer.kind == "unit_group":
            _draw_unit_group(canvas, layer, job_dir, cw, ch)
        elif layer.asset_path:
            asset_file = resolve_job_path(job_dir, layer.asset_path)
            if not asset_file.is_file():
                continue
            img = Image.open(asset_file).convert("RGBA")
            img = _apply_opacity(img, layer.opacity)
            left, top, box_w, box_h = layer.bbox.to_px(cw, ch)
            if layer.kind == "background":
                scaled = img.resize((box_w, box_h), Image.Resampling.LANCZOS)
                canvas.alpha_composite(scaled, dest=(left, top))
            else:
                scaled, ox, oy = _fit_inside(img, box_w, box_h)
                canvas.alpha_composite(scaled, dest=(left + ox, top + oy))

    if debug_boxes:
        overlay = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        font = _load_font(max(12, int(ch * 0.015)), bold=True)
        for layer in manifest.ordered_layers:
            if not layer.visible or layer.kind == "callout_leader":
                continue
            left, top, box_w, box_h = layer.bbox.to_px(cw, ch)
            outline = (220, 38, 38, 190) if layer.kind == "text_label" else (37, 99, 235, 175)
            draw.rectangle([left, top, left + box_w, top + box_h], outline=outline, width=2)
            draw.text((left + 3, max(2, top + 2)), f"z{layer.z_index}:{layer.id}", fill=outline, font=font)
        canvas.alpha_composite(overlay)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(output_path, format="PNG")
    return output_path
