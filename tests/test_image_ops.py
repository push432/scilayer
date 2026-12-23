"""Tests for edge-only chroma spill suppression, magenta chroma, matte preview, and cutouts."""

import numpy as np
from PIL import Image, ImageDraw

from scilayer.image_ops import analyze_alpha, clean_alpha_file, extract_components


def _make_circle_image(bg_color: tuple[int, int, int], fg_color: tuple[int, int, int]) -> Image.Image:
    img = Image.new("RGB", (300, 300), bg_color)
    draw = ImageDraw.Draw(img)
    draw.ellipse([70, 70, 230, 230], fill=fg_color)
    draw.ellipse([110, 100, 145, 135], fill=(255, 255, 255))
    return img


def test_chroma_cleanup_removes_green_and_trims(tmp_path):
    src = tmp_path / "src_chroma.png"
    out = tmp_path / "out_chroma.png"
    matte = tmp_path / "matte.png"
    _make_circle_image((0, 255, 0), (15, 76, 129)).save(src)

    stats = clean_alpha_file(src, out, mode="chroma", chroma_hex="#00FF00", trim=True, padding_px=2, matte_preview_path=matte)
    cleaned = Image.open(out).convert("RGBA")
    arr = np.asarray(cleaned)

    assert 155 <= cleaned.width <= 175
    assert 155 <= cleaned.height <= 175
    assert arr[0, 0, 3] == 0
    assert arr[cleaned.height // 2, cleaned.width // 2, 3] > 240
    assert stats["border_opaque_pct"] < 5.0
    assert matte.is_file()


def test_edge_only_spill_preserves_teal_interior_rgb(tmp_path):
    """Critical v2 regression test: teal/green interior pixels must NOT shift color."""
    src = tmp_path / "teal_src.png"
    out = tmp_path / "teal_out.png"
    teal = (42, 157, 143)
    _make_circle_image((0, 255, 0), teal).save(src)

    clean_alpha_file(src, out, mode="chroma", chroma_hex="#00FF00", trim=True, padding_px=2)
    cleaned = Image.open(out).convert("RGBA")
    px = cleaned.getpixel((cleaned.width // 2, cleaned.height // 2))
    assert px[:3] == teal, f"Interior teal shifted from {teal} to {px[:3]}"


def test_magenta_chroma_cleanup(tmp_path):
    src = tmp_path / "mag_src.png"
    out = tmp_path / "mag_out.png"
    emerald = (0, 158, 115)
    _make_circle_image((255, 0, 255), emerald).save(src)

    clean_alpha_file(src, out, mode="chroma", chroma_hex="#FF00FF", trim=True, padding_px=2)
    cleaned = Image.open(out).convert("RGBA")
    px = cleaned.getpixel((cleaned.width // 2, cleaned.height // 2))
    assert px[3] > 240
    assert px[:3] == emerald


def test_white_cleanup_preserves_interior_highlight(tmp_path):
    src = tmp_path / "src_white.png"
    out = tmp_path / "out_white.png"
    _make_circle_image((255, 255, 255), (231, 111, 81)).save(src)

    clean_alpha_file(src, out, mode="white", trim=True, padding_px=2)
    cleaned = Image.open(out).convert("RGBA")
    arr = np.asarray(cleaned)
    stats = analyze_alpha(cleaned)

    assert stats["transparent_pct"] > 10.0
    assert stats["border_opaque_pct"] < 5.0
    assert arr[50, 50, 3] == 255


def test_extract_components_splits_separated_islands(tmp_path):
    sheet = tmp_path / "sheet.png"
    im = Image.new("RGB", (400, 200), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.ellipse([20, 40, 120, 140], fill=(15, 76, 129))
    d.ellipse([160, 50, 240, 130], fill=(42, 157, 143))
    d.rectangle([280, 40, 370, 140], fill=(231, 111, 81))
    im.save(sheet)

    results = extract_components(sheet, tmp_path / "out", bg_hex="#FFFFFF", min_area_frac=0.02)
    assert len(results) == 3
    assert results[0]["bbox"][0] < results[1]["bbox"][0] < results[2]["bbox"][0]
