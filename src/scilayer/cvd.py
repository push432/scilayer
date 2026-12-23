"""Universal colorblind-safety (CVD) simulation & perceptual conflict checker.

Implements Machado et al. (2009) severity=1.0 simulation matrices in linear RGB
for deuteranopia, protanopia, and tritanopia, plus OKLab Euclidean ΔE separation
checks so semantic figure colors never collapse for colorblind readers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

# Machado et al. (2009) severity = 1.0 linear-RGB matrices
_CVD_MATRICES: dict[str, np.ndarray] = {
    "deuteranopia": np.array(
        [
            [0.367322, 0.860646, -0.227968],
            [0.280085, 0.672501, 0.047413],
            [-0.011820, 0.042940, 0.968881],
        ],
        dtype=np.float32,
    ),
    "protanopia": np.array(
        [
            [0.152286, 1.052583, -0.204868],
            [0.114503, 0.786281, 0.099216],
            [-0.003882, -0.048116, 1.051998],
        ],
        dtype=np.float32,
    ),
    "tritanopia": np.array(
        [
            [1.255528, -0.076749, -0.178779],
            [-0.078411, 0.930809, 0.147602],
            [0.004733, 0.691367, 0.303900],
        ],
        dtype=np.float32,
    ),
}


def hex_to_srgb01(hex_color: str) -> np.ndarray:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return np.array([int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)], dtype=np.float32) / 255.0


def _srgb_to_linear(c: np.ndarray) -> np.ndarray:
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _linear_to_srgb(c: np.ndarray) -> np.ndarray:
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * (c ** (1.0 / 2.4)) - 0.055)


def _linear_rgb_to_oklab(rgb: np.ndarray) -> np.ndarray:
    """Convert linear sRGB (..., 3) to OKLab (..., 3) for perceptual ΔE distance."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    l_ = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m_ = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s_ = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l_c = np.cbrt(np.maximum(l_, 0.0))
    m_c = np.cbrt(np.maximum(m_, 0.0))
    s_c = np.cbrt(np.maximum(s_, 0.0))
    L = 0.2104542553 * l_c + 0.7936177850 * m_c - 0.0040720468 * s_c
    a = 1.9779984951 * l_c - 2.4285922050 * m_c + 0.4505937099 * s_c
    bb = 0.0259040371 * l_c + 0.7827717662 * m_c - 0.8086757660 * s_c
    return np.stack([L, a, bb], axis=-1)


def simulate_cvd_hex(hex_color: str, condition: str) -> str:
    lin = _srgb_to_linear(hex_to_srgb01(hex_color))
    sim_lin = np.clip(_CVD_MATRICES[condition] @ lin, 0.0, 1.0)
    srgb = np.round(_linear_to_srgb(sim_lin) * 255.0).astype(int)
    return f"#{srgb[0]:02X}{srgb[1]:02X}{srgb[2]:02X}"


def simulate_cvd_image(img: Image.Image, condition: str) -> Image.Image:
    arr = np.asarray(img.convert("RGB"), dtype=np.float32) / 255.0
    lin = _srgb_to_linear(arr)
    mat = _CVD_MATRICES[condition]
    sim_lin = np.clip(lin @ mat.T, 0.0, 1.0)
    out = np.round(_linear_to_srgb(sim_lin) * 255.0).astype(np.uint8)
    return Image.fromarray(out, mode="RGB")


def _is_neutral(hex_color: str) -> bool:
    """Identify near-white, near-black, or low-saturation neutral UI/text colors."""
    srgb = hex_to_srgb01(hex_color)
    sat = float(srgb.max() - srgb.min())
    lum = float(0.2126 * srgb[0] + 0.7152 * srgb[1] + 0.0722 * srgb[2])
    return sat < 0.14 or lum > 0.93 or lum < 0.10


def oklab_delta_e(hex_a: str, hex_b: str) -> float:
    la = _linear_rgb_to_oklab(_srgb_to_linear(hex_to_srgb01(hex_a)))
    lb = _linear_rgb_to_oklab(_srgb_to_linear(hex_to_srgb01(hex_b)))
    return float(np.linalg.norm(la - lb))


@dataclass
class CVDConflict:
    condition: str
    color_a: str
    color_b: str
    sim_a: str
    sim_b: str
    original_de: float
    simulated_de: float


@dataclass
class CVDReport:
    passed: bool
    semantic_palette: list[str]
    conflicts: list[CVDConflict] = field(default_factory=list)


def check_palette_cvd(
    palette_hex: list[str],
    min_orig_de: float = 0.14,
    min_sim_de: float = 0.060,
    exclude_hex: list[str] | None = None,
) -> CVDReport:
    """Check whether distinct semantic palette colors stay distinguishable under all 3 CVDs."""
    excluded = {h.upper() for h in (exclude_hex or [])}
    seen: list[str] = []
    for raw in palette_hex:
        norm = raw.upper()
        if norm in excluded or norm in seen or _is_neutral(norm):
            continue
        seen.append(norm)

    conflicts: list[CVDConflict] = []
    for i in range(len(seen)):
        for j in range(i + 1, len(seen)):
            ca, cb = seen[i], seen[j]
            orig_de = oklab_delta_e(ca, cb)
            if orig_de < min_orig_de:
                # Intentionally close shades/tints aren't competing semantic series
                continue
            for cond in ("deuteranopia", "protanopia", "tritanopia"):
                sa = simulate_cvd_hex(ca, cond)
                sb = simulate_cvd_hex(cb, cond)
                sim_de = oklab_delta_e(sa, sb)
                if sim_de < min_sim_de:
                    conflicts.append(
                        CVDConflict(
                            condition=cond,
                            color_a=ca,
                            color_b=cb,
                            sim_a=sa,
                            sim_b=sb,
                            original_de=round(orig_de, 4),
                            simulated_de=round(sim_de, 4),
                        )
                    )
    return CVDReport(passed=len(conflicts) == 0, semantic_palette=seen, conflicts=conflicts)


def render_cvd_check_grid(
    composite_path: Path,
    output_path: Path,
    palette_hex: list[str] | None = None,
    max_panel_w: int = 720,
) -> Path:
    """Render 2x2 grid: Original | Deuteranopia | Protanopia | Tritanopia."""
    src = Image.open(composite_path).convert("RGB")
    if src.width > max_panel_w:
        scale = max_panel_w / src.width
        src = src.resize((max_panel_w, max(1, int(round(src.height * scale)))), Image.Resampling.LANCZOS)

    pw, ph = src.size
    header_h = 26
    pad = 12
    swatch_h = 34 if palette_hex else 0
    canvas = Image.new("RGB", (pw * 2 + pad * 3, (ph + header_h) * 2 + pad * 3 + swatch_h), (241, 245, 249))
    draw = ImageDraw.Draw(canvas)

    panels = [
        ("Original (Trichromatic)", src, 0, 0),
        ("Deuteranopia (Green-Blind)", simulate_cvd_image(src, "deuteranopia"), 1, 0),
        ("Protanopia (Red-Blind)", simulate_cvd_image(src, "protanopia"), 0, 1),
        ("Tritanopia (Blue-Blind)", simulate_cvd_image(src, "tritanopia"), 1, 1),
    ]
    for title, im, col, row in panels:
        ox = pad + col * (pw + pad)
        oy = pad + row * (ph + header_h + pad)
        draw.rectangle([ox, oy, ox + pw, oy + header_h], fill=(30, 41, 59))
        draw.text((ox + 8, oy + 7), title, fill=(255, 255, 255))
        canvas.paste(im, (ox, oy + header_h))

    if palette_hex:
        sy = pad + 2 * (ph + header_h + pad)
        sx = pad
        draw.text((sx, sy + 8), "Palette:", fill=(30, 41, 59))
        sx += 62
        for col_hex in palette_hex[:12]:
            rgb = tuple(int(round(v * 255)) for v in hex_to_srgb01(col_hex))
            draw.rectangle([sx, sy + 2, sx + 26, sy + 24], fill=rgb, outline=(51, 65, 85))
            sx += 32

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, format="PNG")
    return output_path
