"""Code-plot runner, SVG 1.1 sanitizer, cairosvg rasterizer, and vtracer wrapper."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Literal, Optional

from lxml import etree

SVG_NS = "http://www.w3.org/2000/svg"
CANVA_MAX_SVG_BYTES = 3 * 1024 * 1024

_STYLE_RULE_RE = re.compile(r"\.([a-zA-Z0-9_-]+)\s*\{([^}]*)\}")


def _parse_decls(decl_block: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in decl_block.split(";"):
        if ":" not in item:
            continue
        k, v = item.split(":", 1)
        k, v = k.strip(), v.strip()
        if k and v:
            out[k] = v
    return out


def sanitize_svg_for_canva(svg_text: str) -> tuple[str, list[str]]:
    """Convert inline CSS <style> classes and style='' into SVG 1.1 Presentation Attributes."""
    warnings: list[str] = []
    parser = etree.XMLParser(remove_blank_text=False, recover=False)
    root = etree.fromstring(svg_text.encode("utf-8"), parser=parser)

    # Ensure SVG namespace & version
    if root.tag not in (f"{{{SVG_NS}}}svg", "svg"):
        raise ValueError(f"Expected <svg> root element, got '{root.tag}'.")
    root.set("version", "1.1")

    # Collect class styles from <style> tags
    class_rules: dict[str, dict[str, str]] = {}
    for style_el in list(root.xpath(".//*[local-name()='style']")):
        text = style_el.text or ""
        for cls_name, decls in _STYLE_RULE_RE.findall(text):
            class_rules.setdefault(cls_name, {}).update(_parse_decls(decls))
        parent = style_el.getparent()
        if parent is not None:
            parent.remove(style_el)

    presentation_attrs = {
        "fill",
        "fill-opacity",
        "fill-rule",
        "stroke",
        "stroke-width",
        "stroke-linecap",
        "stroke-linejoin",
        "stroke-dasharray",
        "stroke-dashoffset",
        "stroke-opacity",
        "opacity",
        "font-family",
        "font-size",
        "font-weight",
        "font-style",
        "text-anchor",
        "stop-color",
        "stop-opacity",
    }

    for el in root.iter():
        if not isinstance(el.tag, str):
            continue
        merged: dict[str, str] = {}
        cls_attr = el.get("class")
        if cls_attr:
            for cls_name in cls_attr.split():
                if cls_name in class_rules:
                    merged.update(class_rules[cls_name])
            del el.attrib["class"]
        inline_style = el.get("style")
        if inline_style:
            merged.update(_parse_decls(inline_style))
            del el.attrib["style"]

        for prop, val in merged.items():
            if prop in presentation_attrs:
                el.set(prop, val)

    # Warn if <text> or <filter> elements exist (Canva prefers expanded paths for raw SVG uploads)
    if root.xpath(".//*[local-name()='filter']"):
        warnings.append("SVG contains <filter> elements which Canva may flatten on upload.")
    if root.xpath(".//*[local-name()='text']"):
        warnings.append(
            "SVG contains <text> elements. For Canva raw SVG upload, expand text or keep labels as PPTX text_label layers."
        )

    cleaned = etree.tostring(
        root, encoding="utf-8", xml_declaration=True, pretty_print=True
    ).decode("utf-8")
    size_bytes = len(cleaned.encode("utf-8"))
    if size_bytes > CANVA_MAX_SVG_BYTES:
        warnings.append(
            f"Sanitized SVG is {size_bytes / (1024 * 1024):.2f} MB (exceeds Canva's 3 MB SVG cap)."
        )
    return cleaned, warnings


def rasterize_svg(
    svg_path: Path,
    png_path: Path,
    output_width: Optional[int] = None,
    output_height: Optional[int] = None,
) -> Path:
    """Rasterize an SVG file to crisp transparent RGBA PNG using cairosvg."""
    import cairosvg

    png_path.parent.mkdir(parents=True, exist_ok=True)
    kwargs: dict[str, object] = {
        "url": str(svg_path.resolve()),
        "write_to": str(png_path.resolve()),
    }
    if output_width is not None:
        kwargs["output_width"] = int(output_width)
    if output_height is not None:
        kwargs["output_height"] = int(output_height)
    cairosvg.svg2png(**kwargs)
    return png_path


def vectorize_png_to_svg(
    png_path: Path,
    svg_path: Path,
    mode: Literal["polygon", "spline"] = "polygon",
    filter_speckle: int = 4,
    corner_threshold: int = 60,
    path_precision: int = 3,
) -> Path:
    """Convert flat-color transparent PNG to clean SVG using vtracer."""
    try:
        import vtracer  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "vtracer is not installed. Run `uv pip install '.[vector]'` to enable PNG->SVG tracing."
        ) from exc

    svg_path.parent.mkdir(parents=True, exist_ok=True)
    if hasattr(vtracer, "Config"):
        cfg = vtracer.Config(
            mode=mode,
            hierarchical="cutout",
            filter_speckle=filter_speckle,
            corner_threshold=corner_threshold,
            path_precision=path_precision,
        )
        cfg.convert_file(str(png_path.resolve()), str(svg_path.resolve()))
    else:
        vtracer.convert_image_to_svg_py(
            str(png_path.resolve()),
            str(svg_path.resolve()),
            colormode="color",
            hierarchical="cutout",
            mode=mode,
            filter_speckle=filter_speckle,
            corner_threshold=corner_threshold,
            path_precision=path_precision,
        )
    return svg_path


def run_plot_script(
    script_path: Path,
    output_png: Path,
    output_svg: Optional[Path] = None,
    dpi: int = 300,
    timeout_s: int = 60,
) -> tuple[Path, Optional[Path]]:
    """Execute a matplotlib/seaborn plot script with env vars specifying transparent outputs."""
    output_png.parent.mkdir(parents=True, exist_ok=True)
    if output_svg is not None:
        output_svg.parent.mkdir(parents=True, exist_ok=True)

    env = dict(os.environ)
    env["SCILAYER_OUT_PNG"] = str(output_png.resolve())
    env["SCILAYER_OUT_SVG"] = str(output_svg.resolve()) if output_svg else ""
    env["SCILAYER_DPI"] = str(dpi)
    env["MPLBACKEND"] = "Agg"

    proc = subprocess.run(
        [sys.executable, str(script_path.resolve())],
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout_s,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"Plot script failed ({script_path.name}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    if not output_png.is_file():
        raise FileNotFoundError(
            f"Plot script exited cleanly but did not write SCILAYER_OUT_PNG={output_png}"
        )
    if output_svg is not None and not output_svg.is_file():
        output_svg = None
    return output_png, output_svg
