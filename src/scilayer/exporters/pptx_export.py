"""Primary Canva-compatible PPTX exporter v2 using python-pptx.

Supports:
- Native editable shapes (`vector_shape`)
- True grouped repeating units (`unit_group` -> `<p:grpSp>`)
- Curved / elbow / straight / T-bar inhibition connectors
- Live rich-text runs with OOXML subscripts & superscripts (`baseline`)
- Native OOXML opacity (`a:alpha` and `a:alphaModFix`) matching composite preview
- Optional opt-in `<a:svgBlip>` vector embedding (`embed_svg=True`)
"""

from __future__ import annotations

import math
from pathlib import Path

from lxml import etree
from PIL import Image, ImageEnhance
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.util import Inches, Pt

from scilayer.compositor import default_curve_control
from scilayer.job import resolve_job_path
from scilayer.rich_text import parse_rich_text
from scilayer.schema import IllustrationManifest, LayerSpec
from scilayer.units import resolve_unit_instances

CANVA_MAX_PPTX_BYTES = 300 * 1024 * 1024
CANVA_MAX_PPTX_ELEMENTS = 1400

_A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
_R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_ASVG_NS = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"
_SVG_REL_TYPE = "http://schemas.microsoft.com/office/2007/relationships/svgImage"

_SHAPE_MAP = {
    "rect": MSO_SHAPE.RECTANGLE,
    "rounded_rect": MSO_SHAPE.ROUNDED_RECTANGLE,
    "ellipse": MSO_SHAPE.OVAL,
    "diamond": MSO_SHAPE.DIAMOND,
    "hexagon": MSO_SHAPE.HEXAGON,
}


def _rgb(hex_color: str) -> RGBColor:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _fit_inches(img_path: Path, box_w_in: float, box_h_in: float) -> tuple[float, float, float, float]:
    with Image.open(img_path) as im:
        iw, ih = im.size
    if iw <= 0 or ih <= 0:
        return 0.0, 0.0, box_w_in, box_h_in
    scale = min(box_w_in / iw, box_h_in / ih)
    nw = iw * scale
    nh = ih * scale
    return (box_w_in - nw) / 2.0, (box_h_in - nh) / 2.0, nw, nh


def _apply_solidfill_alpha(element, opacity: float) -> None:
    """Attach <a:alpha val='...'/> to the first srgbClr under solidFill elements."""
    if opacity >= 0.999:
        return
    alpha_val = str(int(round(max(0.0, min(1.0, opacity)) * 100000)))
    for solid in element.findall(f".//{{{_A_NS}}}solidFill"):
        clr = solid.find(f"{{{_A_NS}}}srgbClr")
        if clr is None:
            continue
        for existing in clr.findall(f"{{{_A_NS}}}alpha"):
            clr.remove(existing)
        etree.SubElement(clr, f"{{{_A_NS}}}alpha", val=alpha_val)


def _apply_picture_alpha(pic, opacity: float) -> None:
    """Attach <a:alphaModFix amt='...'/> to a picture blip for Canva/PPTX transparency."""
    if opacity >= 0.999:
        return
    blip = pic._element.find(f".//{{{_A_NS}}}blip")
    if blip is None:
        return
    for existing in blip.findall(f"{{{_A_NS}}}alphaModFix"):
        blip.remove(existing)
    amt = str(int(round(max(0.0, min(1.0, opacity)) * 100000)))
    etree.SubElement(blip, f"{{{_A_NS}}}alphaModFix", amt=amt)


def _apply_flip_xml(shape, flip_x: bool, flip_y: bool) -> None:
    if not (flip_x or flip_y):
        return
    xfrm = shape._element.find(f".//{{{_A_NS}}}xfrm")
    if xfrm is None:
        return
    if flip_x:
        xfrm.set("flipH", "1")
    if flip_y:
        xfrm.set("flipV", "1")


def _embed_svg_blip(slide, pic, svg_path: Path, counter: int) -> None:
    """Opt-in OOXML <a:svgBlip> embedding alongside PNG fallback."""
    blip = pic._element.find(f".//{{{_A_NS}}}blip")
    if blip is None or not svg_path.is_file():
        return
    partname = PackURI(f"/ppt/media/scilayer_vec_{counter}.svg")
    svg_part = Part(partname, "image/svg+xml", slide.part.package, svg_path.read_bytes())
    rel_id = slide.part.relate_to(svg_part, _SVG_REL_TYPE)
    ext_lst = blip.find(f"{{{_A_NS}}}extLst")
    if ext_lst is None:
        ext_lst = etree.SubElement(blip, f"{{{_A_NS}}}extLst")
    ext = etree.SubElement(ext_lst, f"{{{_A_NS}}}ext", uri="{96DAC541-7B7A-43D3-8B79-37D633B846F1}")
    svg_blip = etree.SubElement(ext, f"{{{_ASVG_NS}}}svgBlip")
    svg_blip.set(f"{{{_R_NS}}}embed", rel_id)


def _set_arrow_ends(shape_el, arrow_mode: str, dashed: bool) -> None:
    ln = shape_el.find(f".//{{{_A_NS}}}ln")
    if ln is None:
        return
    if dashed:
        for child in list(ln):
            if child.tag == f"{{{_A_NS}}}prstDash":
                ln.remove(child)
        etree.SubElement(ln, f"{{{_A_NS}}}prstDash", val="dash")
    if arrow_mode in ("start", "both"):
        etree.SubElement(ln, f"{{{_A_NS}}}headEnd", type="triangle", w="med", len="med")
    if arrow_mode in ("end", "both"):
        etree.SubElement(ln, f"{{{_A_NS}}}tailEnd", type="triangle", w="med", len="med")


def _add_bezier_curve(slide, layer: LayerSpec, sw: float, sh: float) -> tuple[object, float]:
    """Create a quadratic Bezier path via OOXML freeform builder, returning (shape, end_angle_rad)."""
    assert layer.leader_from is not None and layer.leader_to is not None
    p0 = (layer.leader_from[0] * sw, layer.leader_from[1] * sh)
    p2 = (layer.leader_to[0] * sw, layer.leader_to[1] * sh)
    ctrl_norm = layer.leader_control or default_curve_control(layer.leader_from, layer.leader_to)
    ctrl = (ctrl_norm[0] * sw, ctrl_norm[1] * sh)

    steps = 16
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1.0 - t
        x = u * u * p0[0] + 2 * u * t * ctrl[0] + t * t * p2[0]
        y = u * u * p0[1] + 2 * u * t * ctrl[1] + t * t * p2[1]
        pts.append((x, y))

    fb = slide.shapes.build_freeform(Inches(pts[0][0]), Inches(pts[0][1]))
    fb.add_line_segments([(Inches(x), Inches(y)) for x, y in pts[1:]], close=False)
    shape = fb.convert_to_shape()
    shape.name = layer.id
    shape.fill.background()
    shape.line.color.rgb = _rgb(layer.leader_color_hex)
    shape.line.width = Pt(layer.leader_width_pt)
    _set_arrow_ends(shape._element, layer.leader_arrow, layer.leader_dashed)
    _apply_solidfill_alpha(shape._element, layer.opacity)
    end_ang = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
    return shape, end_ang


def _add_leader_layer(slide, layer: LayerSpec, sw: float, sh: float) -> int:
    if not layer.leader_from or not layer.leader_to:
        return 0
    added = 0
    x1_in, y1_in = layer.leader_from[0] * sw, layer.leader_from[1] * sh
    x2_in, y2_in = layer.leader_to[0] * sw, layer.leader_to[1] * sh

    if layer.leader_style == "curve":
        _, end_ang = _add_bezier_curve(slide, layer, sw, sh)
        added += 1
    else:
        ctype = MSO_CONNECTOR.ELBOW if layer.leader_style == "elbow" else MSO_CONNECTOR.STRAIGHT
        conn = slide.shapes.add_connector(ctype, Inches(x1_in), Inches(y1_in), Inches(x2_in), Inches(y2_in))
        conn.name = layer.id
        conn.line.color.rgb = _rgb(layer.leader_color_hex)
        conn.line.width = Pt(layer.leader_width_pt)
        _set_arrow_ends(conn._element, layer.leader_arrow, layer.leader_dashed)
        _apply_solidfill_alpha(conn._element, layer.opacity)
        end_ang = math.atan2(y2_in - y1_in, x2_in - x1_in)
        if layer.leader_style == "elbow":
            end_ang = 0.0 if x2_in >= x1_in else math.pi
        added += 1

    # Explicit perpendicular T-bar cap for `inhibit` (works identically in Canva & PowerPoint!)
    if layer.leader_arrow == "inhibit":
        perp = end_ang + math.pi / 2.0
        half_cap_in = max(0.08, layer.leader_width_pt * 0.04)
        cap = slide.shapes.add_connector(
            MSO_CONNECTOR.STRAIGHT,
            Inches(x2_in - half_cap_in * math.cos(perp)),
            Inches(y2_in - half_cap_in * math.sin(perp)),
            Inches(x2_in + half_cap_in * math.cos(perp)),
            Inches(y2_in + half_cap_in * math.sin(perp)),
        )
        cap.name = f"{layer.id}_inhibit_cap"
        cap.line.color.rgb = _rgb(layer.leader_color_hex)
        cap.line.width = Pt(layer.leader_width_pt + 0.5)
        _apply_solidfill_alpha(cap._element, layer.opacity)
        added += 1

    return added


def _add_vector_shape(slide, layer: LayerSpec, sw: float, sh: float) -> int:
    shape_enum = _SHAPE_MAP.get(layer.shape_type or "rect", MSO_SHAPE.RECTANGLE)
    shape = slide.shapes.add_shape(
        shape_enum,
        Inches(layer.bbox.x * sw),
        Inches(layer.bbox.y * sh),
        Inches(layer.bbox.w * sw),
        Inches(layer.bbox.h * sh),
    )
    shape.name = layer.id
    if layer.shape_fill_hex:
        shape.fill.solid()
        shape.fill.fore_color.rgb = _rgb(layer.shape_fill_hex)
    else:
        shape.fill.background()
    if layer.shape_stroke_hex and layer.shape_stroke_pt > 0:
        shape.line.color.rgb = _rgb(layer.shape_stroke_hex)
        shape.line.width = Pt(layer.shape_stroke_pt)
    else:
        shape.line.fill.background()
    if layer.shape_type == "rounded_rect" and shape.adjustments:
        shape.adjustments[0] = layer.shape_radius
    _apply_solidfill_alpha(shape._element, layer.opacity)
    return 1


def _add_unit_group(slide, layer: LayerSpec, job_dir: Path, sw: float, sh: float, tmp_dir: Path) -> int:
    spec = layer.unit_spec
    if spec is None:
        return 0
    instances = resolve_unit_instances(layer)
    if not instances:
        return 0

    tmp_dir.mkdir(parents=True, exist_ok=True)
    grp = slide.shapes.add_group_shape()
    grp.name = layer.id
    added = 0
    shaded_cache: dict[tuple[str, int], Path] = {}

    for idx, inst in enumerate(instances):
        rel_path = None
        if spec.unit_variants and 0 <= inst.variant_idx < len(spec.unit_variants):
            rel_path = spec.unit_variants[inst.variant_idx].asset_path
        elif spec.unit_asset_path:
            rel_path = spec.unit_asset_path
        if not rel_path:
            continue
        src_path = resolve_job_path(job_dir, rel_path)
        if not src_path.is_file():
            continue

        # Cache subtle depth-shaded copies for pseudo_3d_ring subunits
        b_key = int(round(inst.brightness * 100))
        if b_key != 100:
            ck = (str(src_path), b_key)
            if ck not in shaded_cache:
                im = Image.open(src_path).convert("RGBA")
                r, g, b, a = im.split()
                rgb = ImageEnhance.Brightness(Image.merge("RGB", (r, g, b))).enhance(inst.brightness)
                nr, ng, nb = rgb.split()
                shaded = Image.merge("RGBA", (nr, ng, nb, a))
                out_shaded = tmp_dir / f"{layer.id}_b{b_key}_{len(shaded_cache)}.png"
                shaded.save(out_shaded, format="PNG")
                shaded_cache[ck] = out_shaded
            use_path = shaded_cache[ck]
        else:
            use_path = src_path

        w_in = spec.unit_width * sw * inst.scale_x
        h_in = spec.unit_height * sh * inst.scale_y
        left_in = inst.x * sw - w_in / 2.0
        top_in = inst.y * sh - h_in / 2.0
        pic = grp.shapes.add_picture(
            str(use_path),
            Inches(left_in),
            Inches(top_in),
            width=Inches(w_in),
            height=Inches(h_in),
        )
        pic.name = f"{layer.id}_{idx:02d}"
        if abs(inst.rotation_deg) > 0.1:
            pic.rotation = inst.rotation_deg
        _apply_flip_xml(pic, inst.flip_x, inst.flip_y)
        _apply_picture_alpha(pic, inst.opacity)
        added += 1

    return added


def _add_text_layer(slide, layer: LayerSpec, slide_w: float, slide_h: float) -> int:
    added = 0
    left = Inches(layer.bbox.x * slide_w)
    top = Inches(layer.bbox.y * slide_h)
    width = Inches(layer.bbox.w * slide_w)
    height = Inches(layer.bbox.h * slide_h)
    style = layer.text_style

    if style and style.bg_pill_hex:
        pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        pill.name = f"{layer.id}_pill"
        pill.fill.solid()
        pill.fill.fore_color.rgb = _rgb(style.bg_pill_hex)
        if style.border_hex:
            pill.line.color.rgb = _rgb(style.border_hex)
            pill.line.width = Pt(1.0)
        else:
            pill.line.fill.background()
        if pill.adjustments:
            pill.adjustments[0] = 0.22
        _apply_solidfill_alpha(pill._element, style.bg_pill_opacity * layer.opacity)
        added += 1

    tb = slide.shapes.add_textbox(left, top, width, height)
    tb.name = layer.id
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)

    valign_map = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE, "bottom": MSO_ANCHOR.BOTTOM}
    align_map = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}
    tf.vertical_anchor = valign_map.get(style.valign if style else "middle", MSO_ANCHOR.MIDDLE)

    base_bold = bool(style.bold) if style else False
    base_italic = bool(style.italic) if style else False
    paragraphs = parse_rich_text(layer.text or "", base_bold=base_bold, base_italic=base_italic)

    for idx, spans in enumerate(paragraphs):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align_map.get(style.align if style else "left", PP_ALIGN.LEFT)
        p.line_spacing = style.line_spacing if style else 1.15
        for span in spans:
            run = p.add_run()
            run.text = span.text
            run.font.name = style.font_family if style else "Arial"
            run.font.size = Pt(style.font_size_pt if style else 14.0)
            run.font.bold = bool(span.bold)
            run.font.italic = bool(span.italic)
            run.font.color.rgb = _rgb(style.color_hex if style else "#111827")
            if span.script == "super":
                run._r.get_or_add_rPr().set("baseline", "30000")
            elif span.script == "sub":
                run._r.get_or_add_rPr().set("baseline", "-25000")
        _apply_solidfill_alpha(p._p, layer.opacity)

    return added + 1


def export_pptx(
    manifest: IllustrationManifest,
    job_dir: Path,
    output_path: Path,
    embed_svg: bool = False,
) -> dict[str, object]:
    """Compile manifest layers into a Canva-importable single-slide .pptx file."""
    prs = Presentation()
    prs.slide_width = Inches(manifest.width_in)
    prs.slide_height = Inches(manifest.height_in)
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    bg_fill = slide.background.fill
    bg_fill.solid()
    bg_fill.fore_color.rgb = _rgb(manifest.style.bg_color_hex)

    sw, sh = manifest.width_in, manifest.height_in
    element_count = 0
    svg_counter = 0
    tmp_dir = job_dir / "preview" / "_unit_shaded"

    for layer in manifest.ordered_layers:
        if not layer.visible:
            continue

        if layer.kind == "text_label":
            element_count += _add_text_layer(slide, layer, sw, sh)
            continue

        if layer.kind == "callout_leader":
            element_count += _add_leader_layer(slide, layer, sw, sh)
            continue

        if layer.kind == "vector_shape":
            element_count += _add_vector_shape(slide, layer, sw, sh)
            continue

        if layer.kind == "unit_group":
            element_count += _add_unit_group(slide, layer, job_dir, sw, sh, tmp_dir)
            continue

        if not layer.asset_path:
            continue
        asset_file = resolve_job_path(job_dir, layer.asset_path)
        if not asset_file.is_file():
            continue

        bx = layer.bbox.x * sw
        by = layer.bbox.y * sh
        bw = layer.bbox.w * sw
        bh = layer.bbox.h * sh
        if layer.kind == "background":
            pic = slide.shapes.add_picture(
                str(asset_file), Inches(bx), Inches(by), width=Inches(bw), height=Inches(bh)
            )
        else:
            dx, dy, fw, fh = _fit_inches(asset_file, bw, bh)
            pic = slide.shapes.add_picture(
                str(asset_file),
                Inches(bx + dx),
                Inches(by + dy),
                width=Inches(fw),
                height=Inches(fh),
            )
        pic.name = layer.id
        _apply_picture_alpha(pic, layer.opacity)
        if embed_svg and layer.svg_path:
            svg_file = resolve_job_path(job_dir, layer.svg_path)
            if svg_file.is_file():
                svg_counter += 1
                _embed_svg_blip(slide, pic, svg_file, svg_counter)
        element_count += 1

    if element_count > CANVA_MAX_PPTX_ELEMENTS:
        raise ValueError(
            f"PPTX has {element_count} elements, exceeding Canva's {CANVA_MAX_PPTX_ELEMENTS} limit."
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))
    size_bytes = output_path.stat().st_size
    if size_bytes > CANVA_MAX_PPTX_BYTES:
        raise ValueError(
            f"PPTX size ({size_bytes / (1024 * 1024):.1f} MB) exceeds Canva's 300 MB cap."
        )

    return {
        "output_path": str(output_path),
        "element_count": element_count,
        "size_bytes": size_bytes,
        "embedded_svgs": svg_counter,
    }
