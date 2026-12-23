"""Lightweight local RGBA cleanup, edge-only spill suppression, matte QA, and cutouts."""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Literal, Optional

import numpy as np
from PIL import Image, ImageDraw

CleanMode = Literal["chroma", "white", "rembg", "none"]


def _parse_hex(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _dilate_bool(mask: np.ndarray, radius: int = 3) -> np.ndarray:
    """Fast pure-NumPy 4-neighbor binary dilation."""
    out = mask.copy()
    for _ in range(radius):
        cur = out.copy()
        if cur.shape[0] > 1:
            out[1:, :] |= cur[:-1, :]
            out[:-1, :] |= cur[1:, :]
        if cur.shape[1] > 1:
            out[:, 1:] |= cur[:, :-1]
            out[:, :-1] |= cur[:, 1:]
    return out


def remove_chroma_background(
    img: Image.Image,
    chroma_hex: str = "#00FF00",
    threshold: float = 95.0,
    softness: float = 55.0,
    suppress_spill: bool = True,
    fringe_radius: int = 4,
) -> Image.Image:
    """Remove solid chroma background (green, magenta, etc.) with EDGE-ONLY spill suppression.

    Opaque interior pixels (even teal/emerald/GFP/chloroplast colors!) are left untouched.
    """
    rgba = img.convert("RGBA")
    arr = np.asarray(rgba, dtype=np.float32)
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]

    bg = np.array(_parse_hex(chroma_hex), dtype=np.float32)
    dist = np.linalg.norm(rgb - bg[None, None, :], axis=2)

    # Smooth alpha ramp between threshold and threshold + softness
    matte = np.clip((dist - threshold) / max(softness, 1e-3), 0.0, 1.0)
    new_alpha = np.minimum(alpha / 255.0, matte) * 255.0

    out_rgb = rgb.copy()
    if suppress_spill:
        # Strict edge/fringe zone: only pixels near the transparent boundary OR semi-transparent.
        transparent_or_semi = new_alpha < 248.0
        edge_zone = _dilate_bool(transparent_or_semi, radius=fringe_radius) & (new_alpha > 4.0)

        # Green chroma spill suppression (ONLY on edge_zone)
        if bg[1] > bg[0] + 40 and bg[1] > bg[2] + 40:
            max_rb = np.maximum(out_rgb[:, :, 0], out_rgb[:, :, 2])
            spill = np.maximum(out_rgb[:, :, 1] - max_rb, 0.0)
            weight = np.where(
                new_alpha < 240.0,
                1.0,
                np.clip(1.0 - (dist - threshold) / max(softness * 2.0, 1e-3), 0.0, 0.8),
            )
            out_rgb[:, :, 1] = np.where(edge_zone, out_rgb[:, :, 1] - spill * weight, out_rgb[:, :, 1])
        # Magenta chroma spill suppression (ONLY on edge_zone)
        elif bg[0] > bg[1] + 40 and bg[2] > bg[1] + 40:
            # Excess red & blue relative to green on fringe pixels
            excess_r = np.maximum(out_rgb[:, :, 0] - out_rgb[:, :, 1], 0.0)
            excess_b = np.maximum(out_rgb[:, :, 2] - out_rgb[:, :, 1], 0.0)
            weight = np.where(
                new_alpha < 240.0,
                0.9,
                np.clip(1.0 - (dist - threshold) / max(softness * 2.0, 1e-3), 0.0, 0.6),
            )
            out_rgb[:, :, 0] = np.where(edge_zone, out_rgb[:, :, 0] - excess_r * weight * 0.65, out_rgb[:, :, 0])
            out_rgb[:, :, 2] = np.where(edge_zone, out_rgb[:, :, 2] - excess_b * weight * 0.65, out_rgb[:, :, 2])

        # Un-premultiply semi-transparent fringe pixels away from chroma color
        semi = (new_alpha > 5.0) & (new_alpha < 248.0)
        if np.any(semi):
            a_frac = np.clip(new_alpha[semi] / 255.0, 0.18, 1.0)[:, None]
            unmixed = (out_rgb[semi] - (1.0 - a_frac) * bg[None, :]) / a_frac
            out_rgb[semi] = np.clip(unmixed, 0.0, 255.0)

    out = np.dstack([np.clip(out_rgb, 0, 255), np.clip(new_alpha, 0, 255)]).astype(np.uint8)
    return Image.fromarray(out, mode="RGBA")


def remove_white_background(
    img: Image.Image,
    bg_hex: str = "#FFFFFF",
    tolerance: float = 28.0,
    softness: float = 24.0,
) -> Image.Image:
    """Flood-fill remove exterior background matching bg_hex without eating interior highlights."""
    rgba = img.convert("RGBA")
    arr = np.asarray(rgba, dtype=np.float32)
    h, w, _ = arr.shape
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3].copy()

    bg = np.array(_parse_hex(bg_hex), dtype=np.float32)
    dist = np.linalg.norm(rgb - bg[None, None, :], axis=2)
    is_bg_like = dist <= (tolerance + softness)

    visited = np.zeros((h, w), dtype=bool)
    queue: deque[tuple[int, int]] = deque()

    for x in range(w):
        for y in (0, h - 1):
            if is_bg_like[y, x] and not visited[y, x]:
                visited[y, x] = True
                queue.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg_like[y, x] and not visited[y, x]:
                visited[y, x] = True
                queue.append((y, x))

    while queue:
        cy, cx = queue.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg_like[ny, nx]:
                visited[ny, nx] = True
                queue.append((ny, nx))

    out_rgb = rgb.copy()
    bg_dist = dist[visited]
    matte = np.clip((bg_dist - tolerance) / max(softness, 1e-3), 0.0, 1.0)
    alpha[visited] = np.minimum(alpha[visited], matte * 255.0)

    fringe = visited & (alpha > 5.0) & (alpha < 248.0)
    if np.any(fringe):
        a_frac = np.clip(alpha[fringe] / 255.0, 0.18, 1.0)[:, None]
        unmixed = (out_rgb[fringe] - (1.0 - a_frac) * bg[None, :]) / a_frac
        out_rgb[fringe] = np.clip(unmixed, 0.0, 255.0)

    out = np.dstack([np.clip(out_rgb, 0, 255), np.clip(alpha, 0, 255)]).astype(np.uint8)
    return Image.fromarray(out, mode="RGBA")


def remove_background_rembg(img: Image.Image) -> Image.Image:
    """Use lightweight rembg ONNX model (safe on CPU / <=6GB VRAM GPUs)."""
    try:
        from rembg import remove  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "rembg is not installed. Run `uv pip install '.[rembg]'` or use --mode chroma / --mode white."
        ) from exc
    result = remove(img.convert("RGBA"))
    if isinstance(result, bytes):
        import io

        return Image.open(io.BytesIO(result)).convert("RGBA")
    return result.convert("RGBA")


def deconvolve_transparent_edges(img: Image.Image, alpha_threshold: int = 8) -> Image.Image:
    """Fill RGB values of fully transparent pixels from nearest opaque edge to prevent resize halos."""
    rgba = img.convert("RGBA")
    arr = np.asarray(rgba, dtype=np.uint8).copy()
    alpha = arr[:, :, 3]
    opaque_mask = alpha > alpha_threshold
    if not np.any(opaque_mask) or np.all(opaque_mask):
        return rgba

    rgb = arr[:, :, :3].astype(np.float32)
    filled = opaque_mask.copy()
    for _ in range(3):
        if np.all(filled):
            break
        acc = np.zeros_like(rgb)
        cnt = np.zeros(alpha.shape, dtype=np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            shifted_mask = np.roll(np.roll(filled, dy, axis=0), dx, axis=1)
            shifted_rgb = np.roll(np.roll(rgb, dy, axis=0), dx, axis=1)
            if dy == 1:
                shifted_mask[0, :] = False
            elif dy == -1:
                shifted_mask[-1, :] = False
            if dx == 1:
                shifted_mask[:, 0] = False
            elif dx == -1:
                shifted_mask[:, -1] = False
            acc += shifted_rgb * shifted_mask[:, :, None]
            cnt += shifted_mask.astype(np.float32)
        target = (~filled) & (cnt > 0)
        if not np.any(target):
            break
        rgb[target] = acc[target] / cnt[target, None]
        filled[target] = True

    arr[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGBA")


def trim_transparent_with_bbox(
    img: Image.Image,
    padding_px: int = 4,
    alpha_threshold: int = 10,
) -> tuple[Image.Image, tuple[float, float, float, float]]:
    """Crop transparent margins and return (cropped_img, normalized_bbox (x, y, w, h))."""
    rgba = img.convert("RGBA")
    alpha = np.asarray(rgba)[:, :, 3]
    ys, xs = np.where(alpha > alpha_threshold)
    h, w = alpha.shape
    if len(xs) == 0 or len(ys) == 0:
        return rgba, (0.0, 0.0, 1.0, 1.0)
    x0 = max(0, int(xs.min()) - padding_px)
    y0 = max(0, int(ys.min()) - padding_px)
    x1 = min(w, int(xs.max()) + 1 + padding_px)
    y1 = min(h, int(ys.max()) + 1 + padding_px)
    crop = rgba.crop((x0, y0, x1, y1))
    return crop, (x0 / w, y0 / h, (x1 - x0) / w, (y1 - y0) / h)


def trim_transparent(img: Image.Image, padding_px: int = 4, alpha_threshold: int = 10) -> Image.Image:
    cropped, _ = trim_transparent_with_bbox(img, padding_px=padding_px, alpha_threshold=alpha_threshold)
    return cropped


def render_matte_preview(img: Image.Image, output_path: Path, max_side: int = 520) -> Path:
    """Save a side-by-side QA preview over light checkerboard and dark slate (#0F172A)."""
    rgba = img.convert("RGBA")
    if max(rgba.size) > max_side:
        rgba.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    w, h = rgba.size
    pad = 16
    tile = 16

    canvas = Image.new("RGBA", (w * 2 + pad * 3, h + pad * 2 + 24), (241, 245, 249, 255))
    draw = ImageDraw.Draw(canvas)

    # Left: light checkerboard
    ox1, oy = pad, pad + 20
    for ty in range(0, h, tile):
        for tx in range(0, w, tile):
            col = (255, 255, 255, 255) if ((tx // tile) + (ty // tile)) % 2 == 0 else (226, 232, 240, 255)
            draw.rectangle(
                [ox1 + tx, oy + ty, ox1 + min(w, tx + tile), oy + min(h, ty + tile)],
                fill=col,
            )
    canvas.alpha_composite(rgba, dest=(ox1, oy))

    # Right: dark slate backing (exposes white/green/magenta halos immediately!)
    ox2 = pad * 2 + w
    draw.rectangle([ox2, oy, ox2 + w, oy + h], fill=(15, 23, 42, 255))
    canvas.alpha_composite(rgba, dest=(ox2, oy))

    draw.text((ox1, 8), "Light Checkerboard (holes / dark fringe)", fill=(30, 41, 59, 255))
    draw.text((ox2, 8), "Dark Slate #0F172A (white / chroma halo check)", fill=(30, 41, 59, 255))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(output_path, format="PNG")
    return output_path


def extract_components(
    image_path: Path,
    output_dir: Path,
    bg_hex: str = "#FFFFFF",
    tolerance: float = 30.0,
    min_area_frac: float = 0.005,
    padding_px: int = 4,
    merge_gap_px: int = 2,
) -> list[dict[str, object]]:
    """Zero-key connected-component cutout splitting separated diagram islands into RGBA PNGs."""
    raw = Image.open(image_path).convert("RGBA")
    cleaned = remove_white_background(raw, bg_hex=bg_hex, tolerance=tolerance, softness=20.0)
    cleaned = deconvolve_transparent_edges(cleaned)
    arr = np.asarray(cleaned)
    h, w, _ = arr.shape
    alpha = arr[:, :, 3]
    fg = alpha > 24
    if merge_gap_px > 0:
        fg_conn = _dilate_bool(fg, radius=merge_gap_px)
    else:
        fg_conn = fg

    labels = np.zeros((h, w), dtype=np.int32)
    min_px = max(16, int(round(min_area_frac * w * h)))
    cur_label = 0
    results: list[dict[str, object]] = []

    output_dir.mkdir(parents=True, exist_ok=True)

    # Pure-NumPy BFS connected components
    ys_all, xs_all = np.where(fg_conn)
    for sy, sx in zip(ys_all.tolist(), xs_all.tolist()):
        if labels[sy, sx] != 0:
            continue
        cur_label += 1
        q: deque[tuple[int, int]] = deque([(sy, sx)])
        labels[sy, sx] = cur_label
        min_x = max_x = sx
        min_y = max_y = sy
        area = 0
        while q:
            cy, cx = q.popleft()
            area += 1
            if cx < min_x:
                min_x = cx
            if cx > max_x:
                max_x = cx
            if cy < min_y:
                min_y = cy
            if cy > max_y:
                max_y = cy
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and fg_conn[ny, nx] and labels[ny, nx] == 0:
                    labels[ny, nx] = cur_label
                    q.append((ny, nx))

        if area < min_px:
            continue

        x0 = max(0, min_x - padding_px)
        y0 = max(0, min_y - padding_px)
        x1 = min(w, max_x + 1 + padding_px)
        y1 = min(h, max_y + 1 + padding_px)

        comp_mask = (labels[y0:y1, x0:x1] == cur_label) & fg[y0:y1, x0:x1]
        sub_arr = arr[y0:y1, x0:x1].copy()
        # Zero alpha for any neighboring island pixels that fell inside this bbox
        sub_arr[:, :, 3] = np.where(comp_mask | (alpha[y0:y1, x0:x1] > 0) & (labels[y0:y1, x0:x1] == cur_label), sub_arr[:, :, 3], 0)
        comp_img = Image.fromarray(sub_arr, mode="RGBA")
        idx = len(results)
        out_path = output_dir / f"cutout_{idx:02d}.png"
        comp_img.save(out_path, format="PNG")
        results.append(
            {
                "id": f"cutout_{idx:02d}",
                "path": out_path,
                "bbox": (
                    round(x0 / w, 4),
                    round(y0 / h, 4),
                    round((x1 - x0) / w, 4),
                    round((y1 - y0) / h, 4),
                ),
                "area_px": area,
                "size": comp_img.size,
            }
        )

    # Sort into visual rows (10% vertical buckets) then left-to-right for intuitive ordering
    results.sort(key=lambda r: (round(r["bbox"][1] * 10), r["bbox"][0]))  # type: ignore[index]
    return results


def clean_alpha_file(
    input_path: Path,
    output_path: Path,
    mode: CleanMode = "white",
    chroma_hex: str = "#00FF00",
    trim: bool = True,
    padding_px: int = 4,
    max_dim: Optional[int] = None,
    matte_preview_path: Optional[Path] = None,
) -> dict[str, object]:
    """Run full local cleanup pipeline and save a clean, Canva-ready RGBA PNG."""
    img = Image.open(input_path).convert("RGBA")
    if mode == "chroma":
        cleaned = remove_chroma_background(img, chroma_hex=chroma_hex)
    elif mode == "white":
        cleaned = remove_white_background(img, bg_hex="#FFFFFF")
    elif mode == "rembg":
        cleaned = remove_background_rembg(img)
    elif mode == "none":
        cleaned = img
    else:
        raise ValueError(f"Unsupported clean mode: {mode}")

    cleaned = deconvolve_transparent_edges(cleaned)
    norm_bbox = (0.0, 0.0, 1.0, 1.0)
    if trim:
        cleaned, norm_bbox = trim_transparent_with_bbox(cleaned, padding_px=padding_px)

    if max_dim is not None and max(cleaned.size) > max_dim:
        cleaned.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned.save(output_path, format="PNG")

    if matte_preview_path is not None:
        render_matte_preview(cleaned, matte_preview_path)

    stats: dict[str, object] = dict(analyze_alpha(cleaned))
    stats["output_path"] = str(output_path)
    stats["size"] = cleaned.size
    stats["trimmed_bbox"] = [round(v, 4) for v in norm_bbox]
    if matte_preview_path is not None:
        stats["matte_preview"] = str(matte_preview_path)
    return stats


def analyze_alpha(img: Image.Image) -> dict[str, float]:
    """Return transparency fraction and border-opacity metrics for QA."""
    rgba = np.asarray(img.convert("RGBA"))
    alpha = rgba[:, :, 3]
    total = float(alpha.size)
    transparent_pct = float(np.sum(alpha < 16)) / total * 100.0
    opaque_pct = float(np.sum(alpha > 240)) / total * 100.0

    border = np.concatenate([alpha[0, :], alpha[-1, :], alpha[:, 0], alpha[:, -1]])
    border_opaque_pct = float(np.sum(border > 200)) / float(border.size) * 100.0

    return {
        "transparent_pct": round(transparent_pct, 2),
        "opaque_pct": round(opaque_pct, 2),
        "border_opaque_pct": round(border_opaque_pct, 2),
    }
