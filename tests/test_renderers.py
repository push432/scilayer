"""Tests for SVG 1.1 sanitization, cairosvg rasterization, and matplotlib plot runner."""

from PIL import Image

from scilayer.renderers import rasterize_svg, run_plot_script, sanitize_svg_for_canva


def test_sanitize_svg_converts_style_to_presentation_attrs():
    raw_svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
      <style>.box { fill: #2A9D8F; stroke: #1F2937; stroke-width: 2; }</style>
      <rect class="box" style="opacity: 0.9" x="10" y="10" width="80" height="80" rx="8"/>
    </svg>"""
    cleaned, warnings = sanitize_svg_for_canva(raw_svg)
    assert "<style" not in cleaned
    assert 'version="1.1"' in cleaned
    assert 'fill="#2A9D8F"' in cleaned
    assert 'stroke="#1F2937"' in cleaned
    assert 'opacity="0.9"' in cleaned
    assert "class=" not in cleaned
    assert "style=" not in cleaned
    assert warnings == []


def test_rasterize_svg_produces_transparent_png(tmp_path):
    svg_path = tmp_path / "icon.svg"
    png_path = tmp_path / "icon.png"
    svg_path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" version="1.1" viewBox="0 0 100 100">'
        '<circle cx="50" cy="50" r="30" fill="#0F4C81"/></svg>',
        encoding="utf-8",
    )
    rasterize_svg(svg_path, png_path, output_width=200)
    im = Image.open(png_path).convert("RGBA")
    assert im.size == (200, 200)
    assert im.getpixel((0, 0))[3] == 0
    assert im.getpixel((100, 100))[3] == 255


def test_run_plot_script_outputs_transparent_png_and_svg(tmp_path):
    script = tmp_path / "plot.py"
    out_png = tmp_path / "plot.png"
    out_svg = tmp_path / "plot.svg"
    script.write_text(
        "import os\n"
        "import matplotlib.pyplot as plt\n"
        "fig, ax = plt.subplots(figsize=(3, 2))\n"
        "ax.bar(['A', 'B'], [3, 5], color=['#0F4C81', '#2A9D8F'])\n"
        "fig.savefig(os.environ['SCILAYER_OUT_PNG'], transparent=True, dpi=int(os.environ['SCILAYER_DPI']))\n"
        "if os.environ.get('SCILAYER_OUT_SVG'):\n"
        "    fig.savefig(os.environ['SCILAYER_OUT_SVG'], transparent=True)\n",
        encoding="utf-8",
    )
    png_p, svg_p = run_plot_script(script, out_png, out_svg, dpi=150)
    assert png_p.is_file()
    assert svg_p is not None and svg_p.is_file()
    im = Image.open(png_p).convert("RGBA")
    assert im.getpixel((0, 0))[3] == 0
