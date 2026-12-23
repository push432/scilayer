"""Style-Token Harmonizer keeping mixed SVG, RDKit, PyMOL, and Nano Banana layers cohesive."""

from __future__ import annotations

import numpy as np
from lxml import etree

from scilayer.cvd import hex_to_srgb01, oklab_delta_e
from scilayer.renderers import sanitize_svg_for_canva
from scilayer.schema import StyleGuide

# Standard CPK colors preserved optionally for heteroatoms in chemistry SVGs
_CPK_PRESERVE = {
    "#FF0000", "#DC2626", "#C93B3B", "#B91C1C",  # O
    "#0000FF", "#2563EB", "#1D4ED8", "#3050F8",  # N
    "#1FF01F", "#16A34A",                        # Cl/F
    "#FFFF30", "#EAB308",                        # S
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


def _is_hex_like(val: str) -> bool:
    v = val.strip()
    return v.startswith("#") and len(v) in (4, 7)


def harmonize_svg(
    svg_text: str,
    style: StyleGuide,
    preserve_cpk: bool = True,
    target_stroke_width: float | None = None,
) -> tuple[str, list[str]]:
    """Sanitize and harmonize an SVG's fills & strokes to match manifest.style."""
    sanitized, warnings = sanitize_svg_for_canva(svg_text)
    root = etree.fromstring(sanitized.encode("utf-8"))
    palette = [p.upper() for p in style.palette_hex]

    for el in root.iter():
        if not isinstance(el.tag, str):
            continue
        fill = el.get("fill")
        if fill and _is_hex_like(fill):
            f_up = fill.upper()
            if len(f_up) == 4:
                f_up = "#" + "".join(c * 2 for c in f_up[1:])
            if not (preserve_cpk and f_up in _CPK_PRESERVE):
                # Keep pure white fills intact for clean highlights/holes
                if f_up not in ("#FFFFFF", "#FAFAFA", "#F8FAFC"):
                    el.set("fill", _nearest_palette_hex(f_up, palette))

        stroke = el.get("stroke")
        if stroke and _is_hex_like(stroke):
            s_up = stroke.upper()
            if len(s_up) == 4:
                s_up = "#" + "".join(c * 2 for c in s_up[1:])
            if not (preserve_cpk and s_up in _CPK_PRESERVE):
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
