"""Style-Token Harmonizer keeping mixed SVG, RDKit, PyMOL, and Nano Banana layers cohesive."""

from __future__ import annotations

import re

import numpy as np
from lxml import etree

from scilayer.cvd import hex_to_srgb01, oklab_delta_e
from scilayer.renderers import sanitize_svg_for_canva
from scilayer.schema import StyleGuide

_RGB_RE = re.compile(r"^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*[\d.]+)?\s*\)$", re.IGNORECASE)

# Standard CPK colors preserved optionally for heteroatoms in chemistry SVGs
_CPK_PRESERVE = {
    "#FF0000", "#DC2626", "#C93B3B", "#B91C1C",  # O
    "#0000FF", "#2563EB", "#1D4ED8", "#3050F8", "#004E89", "#0072B2",  # N
    "#1FF01F", "#16A34A", "#006B54", "#009E73",  # Cl/F
    "#FFFF30", "#EAB308", "#AD7600",  # S
    "#D95400", "#EA580C",  # P
}


def _nearest_palette_hex(hex_color: str, palette: list[str]) -> str:
    if not palette:
        return hex_color
    best = palette[0]
    best_de = 999.0
    for cand in palette:
        de = oklab_delta_e(hex_color, cand)
        if de < best_de:
            best_de = de
            best = cand
    return best


def _normalize_color_to_hex(val: str) -> str | None:
    v = val.strip()
    if v.startswith("#") and len(v) in (4, 7):
        up = v.upper()
        return ("#" + "".join(c * 2 for c in up[1:])) if len(up) == 4 else up
    m = _RGB_RE.match(v)
    if m:
        r, g, b = (max(0, min(255, int(m.group(i)))) for i in (1, 2, 3))
        return f"#{r:02X}{g:02X}{b:02X}"
    return None


def harmonize_svg(
    svg_text: str,
    style: StyleGuide,
    preserve_cpk: bool = True,
    target_stroke_width: float | None = None,
) -> tuple[str, list[str]]:
    """Sanitize and harmonize an SVG's fills, strokes, and gradient stops to match manifest.style."""
    sanitized, warnings = sanitize_svg_for_canva(svg_text)
    root = etree.fromstring(sanitized.encode("utf-8"))
    palette = [p.upper() for p in style.palette_hex]

    for el in root.iter():
        if not isinstance(el.tag, str):
            continue
        if preserve_cpk and el.get("data-role") == "cpk":
            continue

        fill = el.get("fill")
        if fill:
            f_up = _normalize_color_to_hex(fill)
            if f_up and not (preserve_cpk and f_up in _CPK_PRESERVE):
                if f_up not in ("#FFFFFF", "#FAFAFA", "#F8FAFC"):
                    el.set("fill", _nearest_palette_hex(f_up, palette))

        stop_color = el.get("stop-color")
        if stop_color:
            sc_up = _normalize_color_to_hex(stop_color)
            if sc_up and not (preserve_cpk and sc_up in _CPK_PRESERVE):
                if sc_up not in ("#FFFFFF", "#FAFAFA", "#F8FAFC"):
                    el.set("stop-color", _nearest_palette_hex(sc_up, palette))

        stroke = el.get("stroke")
        if stroke:
            s_up = _normalize_color_to_hex(stroke)
            if s_up and not (preserve_cpk and s_up in _CPK_PRESERVE):
                lum = float(np.dot(hex_to_srgb01(s_up), np.array([0.2126, 0.7152, 0.0722])))
                if lum < 0.45:
                    el.set("stroke", style.stroke_color_hex)
                else:
                    el.set("stroke", _nearest_palette_hex(s_up, palette))

        if target_stroke_width is not None and el.get("stroke-width"):
            try:
                cur_sw = float(el.get("stroke-width", "1"))
                if cur_sw > 0:
                    # Gently clamp outliers without crushing fine details
                    el.set("stroke-width", f"{max(0.8, min(target_stroke_width * 1.4, cur_sw)):.2f}")
            except ValueError:
                pass

    out = etree.tostring(root, encoding="utf-8", xml_declaration=True, pretty_print=True).decode("utf-8")
    return out, warnings


def build_pymol_style_header(style: StyleGuide) -> dict[str, object]:
    """Shared lighting and palette tokens injected into PyMOL 3D scene scripts."""
    return {
        "palette_hex": style.palette_hex,
        "stroke_color_hex": style.stroke_color_hex,
        "ray_opaque_background": 0,
        "ray_shadow": 0,
        "ambient": 0.40,
        "direct": 0.72,
        "specular": 0.34,
        "shininess": 26.0,
        "antialias": 2,
    }


def build_nano_banana_style_block(style: StyleGuide) -> str:
    """Consistent prompt suffix keeping Nano Banana outputs visually unified with code/SVG layers."""
    pal = ", ".join(style.palette_hex)
    return (
        f"Style: {style.aesthetic}. Palette strictly aligned to {pal}. "
        f"Crisp outlines in {style.stroke_color_hex}. Lighting: {style.lighting}. "
        "NO text, NO letters, NO numbers, NO labels, NO arrows, NO drop shadow on background, NO border frame."
    )
