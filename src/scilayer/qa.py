"""Automated QA verification v2 for scilayer jobs before Canva export."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from PIL import Image, ImageDraw
import numpy as np

from scilayer.compositor import _load_font
from scilayer.cvd import check_palette_cvd, hex_to_srgb01
from scilayer.image_ops import analyze_alpha
from scilayer.job import CANVA_RECOMMENDED_FONTS, resolve_job_path
from scilayer.renderers import CANVA_MAX_SVG_BYTES
from scilayer.rich_text import strip_markup
from scilayer.schema import BBox, IllustrationManifest, LayerSpec, is_green_subject
from scilayer.units import resolve_unit_instances

CANVA_MAX_PPTX_ELEMENTS = 1400


@dataclass
class QAIssue:
    severity: Literal["error", "warning"]
    layer_id: str
    code: str
    message: str


@dataclass
class QAReport:
    issues: list[QAIssue] = field(default_factory=list)
    stats: dict[str, object] = field(default_factory=dict)

    @property
    def errors(self) -> list[QAIssue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[QAIssue]:
        return [i for i in self.issues if i.severity == "warning"]

    @property
    def passed(self) -> bool:
        return len(self.errors) == 0


def _bbox_overlap_ratio(a: BBox, b: BBox) -> float:
    x0 = max(a.x, b.x)
    y0 = max(a.y, b.y)
    x1 = min(a.x + a.w, b.x + b.w)
    y1 = min(a.y + a.h, b.y + b.h)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    inter = (x1 - x0) * (y1 - y0)
    smaller = min(a.w * a.h, b.w * b.h)
    return inter / smaller if smaller > 0 else 0.0


def _estimate_text_overflow(layer: LayerSpec, cw: int, ch: int, dpi_scale: float) -> float:
    """Return ratio of estimated rendered height to box height (>1.0 = overflows vertically).

    Uses a gentle width adjustment when Arial/Helvetica is measured with DejaVu Sans locally.
    """
    if not layer.text:
        return 0.0
    style = layer.text_style
    font_size_pt = style.font_size_pt if style else 14.0
    font_px = max(10, int(round(font_size_pt * dpi_scale / 72.0)))
    font = _load_font(
        font_px,
        bold=bool(style.bold) if style else False,
        italic=bool(style.italic) if style else False,
    )
    line_spacing = style.line_spacing if style else 1.15
    _, _, box_w, box_h = layer.bbox.to_px(cw, ch)
    pad_x = max(6, int(round(box_w * 0.04))) if (style and style.bg_pill_hex) else 4
    usable_w = max(12.0, float(box_w - 2 * pad_x))
    # Account for DejaVu Sans being ~8% wider than Arial/Helvetica
    font_name = (style.font_family if style else "Arial").lower()
    if font_name in ("arial", "helvetica") and "dejavu" in getattr(font, "path", "").lower():
        usable_w *= 1.08

    probe = ImageDraw.Draw(Image.new("RGBA", (16, 16)))
    plain = strip_markup(layer.text)
    total_lines = 0
    for para in plain.split("\n"):
        words = para.split(" ")
        cur = ""
        for word in words:
            candidate = word if not cur else f"{cur} {word}"
            bb = probe.textbbox((0, 0), candidate, font=font)
            if (bb[2] - bb[0]) <= usable_w or not cur:
                cur = candidate
            else:
                total_lines += 1
                cur = word
        total_lines += 1

    est_h = total_lines * font_px * line_spacing
    return est_h / max(1.0, float(box_h))


def run_qa(manifest: IllustrationManifest, job_dir: Path) -> QAReport:
    """Validate assets, transparency, chroma choice, text overflow, journal rules, and Canva limits."""
    report = QAReport()
    text_layers: list[LayerSpec] = []
    element_count = 0
    cw, ch = manifest.canvas_px
    dpi_scale = cw / manifest.width_in

    if not manifest.layers:
        report.issues.append(QAIssue("error", "*", "EMPTY_MANIFEST", "Manifest contains no layers."))

    jp = manifest.journal_profile
    if jp and manifest.dpi < jp.min_dpi:
        report.issues.append(
            QAIssue(
                "warning",
                "*",
                "JOURNAL_DPI",
                f"Manifest DPI ({manifest.dpi}) is below {jp.name} minimum ({jp.min_dpi} DPI).",
            )
        )

    for layer in manifest.ordered_layers:
        if not layer.visible:
            continue

        if layer.kind == "text_label":
            element_count += 2 if (layer.text_style and layer.text_style.bg_pill_hex) else 1
            text_layers.append(layer)
            font_name = (layer.text_style.font_family if layer.text_style else manifest.style.default_font).lower()
            font_size = layer.text_style.font_size_pt if layer.text_style else 14.0
            if font_name not in CANVA_RECOMMENDED_FONTS:
                report.issues.append(
                    QAIssue(
                        "warning",
                        layer.id,
                        "FONT_SUBSTITUTION_RISK",
                        f"Font '{font_name}' may be substituted on Canva import.",
                    )
                )
            if jp and font_size < jp.min_font_pt:
                report.issues.append(
                    QAIssue(
                        "error",
                        layer.id,
                        "JOURNAL_MIN_FONT",
                        f"Font size {font_size} pt is below {jp.name} minimum ({jp.min_font_pt} pt).",
                    )
                )
            if (
                layer.bbox.x < 0.005
                or layer.bbox.y < 0.005
                or (layer.bbox.x + layer.bbox.w) > 0.995
                or (layer.bbox.y + layer.bbox.h) > 0.995
            ):
                report.issues.append(
                    QAIssue(
                        "warning",
                        layer.id,
                        "MARGIN_TIGHT",
                        "Text label sits very close to canvas edge; may clip on export.",
                    )
                )
            ratio = _estimate_text_overflow(layer, cw, ch, dpi_scale)
            if ratio > 1.25:
                report.issues.append(
                    QAIssue(
                        "error",
                        layer.id,
                        "TEXT_OVERFLOW",
                        f"Text likely overflows bbox height ({ratio * 100:.0f}%). Increase bbox.h or reduce font_size_pt.",
                    )
                )
            elif ratio > 1.02:
                report.issues.append(
                    QAIssue(
                        "warning",
                        layer.id,
                        "TEXT_TIGHT",
                        f"Text fit is tight ({ratio * 100:.0f}% of bbox height); consider slight extra height.",
                    )
                )
            continue

        if layer.kind == "callout_leader":
            element_count += 2 if layer.leader_arrow == "inhibit" else 1
            continue

        if layer.kind == "vector_shape":
            element_count += 1
            continue

        if layer.kind == "unit_group":
            insts = resolve_unit_instances(layer)
            element_count += len(insts)
            spec = layer.unit_spec
            if not insts:
                report.issues.append(
                    QAIssue("warning", layer.id, "EMPTY_UNIT_GROUP", "unit_group produces 0 stamped instances.")
                )
            if spec:
                if spec.unit_variants:
                    for v in spec.unit_variants:
                        if not resolve_job_path(job_dir, v.asset_path).is_file():
                            report.issues.append(
                                QAIssue(
                                    "error",
                                    layer.id,
                                    "MISSING_UNIT_VARIANT",
                                    f"Unit variant asset not found: {v.asset_path}",
                                )
                            )
                elif not spec.unit_asset_path or not resolve_job_path(job_dir, spec.unit_asset_path).is_file():
                    report.issues.append(
                        QAIssue(
                            "error",
                            layer.id,
                            "MISSING_UNIT_ASSET",
                            f"Unit asset not found: {spec.unit_asset_path}",
                        )
                    )
                if spec.dual_leaflet and spec.gap_ranges:
                    domain: tuple[float, float] | None = None
                    if spec.mode == "linear":
                        d_min = layer.bbox.x + spec.unit_width / 2.0
                        d_max = layer.bbox.x + layer.bbox.w - spec.unit_width / 2.0
                        if d_max <= d_min:
                            d_max = layer.bbox.x + layer.bbox.w
                        domain = (d_min, d_max)
                    elif spec.mode == "curve":
                        domain = (0.0, 1.0)

                    if domain is not None:
                        d_min, d_max = domain
                        clipped: list[tuple[float, float]] = []
                        for lo, hi in spec.gap_ranges:
                            c_lo = max(d_min, lo)
                            c_hi = min(d_max, hi)
                            if c_hi > c_lo:
                                clipped.append((c_lo, c_hi))
                        clipped.sort()
                        merged: list[tuple[float, float]] = []
                        for lo, hi in clipped:
                            if not merged or lo > merged[-1][1]:
                                merged.append((lo, hi))
                            else:
                                merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
                        covered = sum(hi - lo for lo, hi in merged)
                        frac = covered / max(1e-6, d_max - d_min)
                        if frac > 0.15:
                            report.issues.append(
                                QAIssue(
                                    "warning",
                                    layer.id,
                                    "BILAYER_HOLE_RISK",
                                    f"Bilayer gap_ranges omit {frac * 100:.0f}% of membrane span, leaving empty background holes behind movable proteins.",
                                )
                            )
            continue

        if layer.kind == "render_3d":
            script_rel = (layer.render_3d.script_path if layer.render_3d else None) or layer.script_path
            if script_rel and not resolve_job_path(job_dir, script_rel).is_file():
                report.issues.append(
                    QAIssue(
                        "error",
                        layer.id,
                        "MISSING_SCRIPT",
                        f"3D render script not found: {script_rel}",
                    )
                )
            if layer.render_3d and layer.render_3d.trim_to_bbox:
                # Suppress only for compact sub-canvas zoom insets (not full/half-canvas locked scenes)
                is_small_inset = layer.bbox.w < 0.25 and layer.bbox.h < 0.40
                if not is_small_inset:
                    resolved_h = layer.render_3d.ray_height or max(
                        128,
                        int(round(layer.render_3d.ray_width * manifest.height_in / manifest.width_in)),
                    )
                    ray_aspect = layer.render_3d.ray_width / resolved_h
                    canvas_aspect = manifest.width_in / manifest.height_in
                    if abs(ray_aspect - canvas_aspect) > 0.02:
                        report.issues.append(
                            QAIssue(
                                "warning",
                                layer.id,
                                "ASPECT_RATIO_MISMATCH",
                                f"3D ray aspect ratio ({ray_aspect:.3f}) differs from canvas aspect ratio ({canvas_aspect:.3f}) with trim_to_bbox=True.",
                            )
                        )

        # File-backed layers
        element_count += 1
        if not layer.asset_path:
            report.issues.append(
                QAIssue(
                    "error",
                    layer.id,
                    "MISSING_ASSET",
                    f"Layer '{layer.id}' ({layer.kind}) has no asset_path set.",
                )
            )
            continue

        asset_file = resolve_job_path(job_dir, layer.asset_path)
        if not asset_file.is_file():
            report.issues.append(
                QAIssue("error", layer.id, "ASSET_NOT_FOUND", f"Asset file not found: {asset_file}")
            )
            continue

        if layer.kind in ("raster_object", "code_plot", "vector_svg", "render_3d"):
            img = Image.open(asset_file)
            alpha_stats = analyze_alpha(img)
            min_transparent_pct = 5.0 if layer.kind == "render_3d" else 1.0
            if alpha_stats["transparent_pct"] < min_transparent_pct:
                report.issues.append(
                    QAIssue(
                        "warning",
                        layer.id,
                        "LOW_TRANSPARENCY",
                        f"Only {alpha_stats['transparent_pct']:.1f}% transparent pixels — check for unremoved background rectangle.",
                    )
                )
            if layer.kind in ("raster_object", "render_3d") and alpha_stats["border_opaque_pct"] > 35.0:
                report.issues.append(
                    QAIssue(
                        "warning",
                        layer.id,
                        "BORDER_OPAQUE",
                        f"{alpha_stats['border_opaque_pct']:.1f}% of outer border pixels are opaque — check crop/alpha cleanup.",
                    )
                )

        if layer.svg_path:
            svg_file = resolve_job_path(job_dir, layer.svg_path)
            if svg_file.is_file():
                svg_bytes = svg_file.stat().st_size
                if svg_bytes > CANVA_MAX_SVG_BYTES:
                    report.issues.append(
                        QAIssue(
                            "error",
                            layer.id,
                            "SVG_TOO_LARGE",
                            f"SVG exceeds Canva's 3 MB cap ({svg_bytes / (1024 * 1024):.2f} MB).",
                        )
                    )

        if layer.kind == "raster_object" and layer.prompt:
            low = layer.prompt.lower()
            for token in ("with label", "labeled ", "text saying", "caption ", "annotated with"):
                if token in low:
                    report.issues.append(
                        QAIssue(
                            "warning",
                            layer.id,
                            "PROMPT_TEXT_RISK",
                            f"Raster prompt mentions '{token.strip()}'. Keep all text in separate text_label layers!",
                        )
                    )
                    break
            if layer.chroma_hex == "#00FF00" and is_green_subject(f"{layer.name} {layer.prompt}"):
                report.issues.append(
                    QAIssue(
                        "warning",
                        layer.id,
                        "CHROMA_MISMATCH",
                        "Subject mentions green/teal tones while chroma_hex=#00FF00. Consider #FF00FF magenta!",
                    )
                )

    for i in range(len(text_layers)):
        for j in range(i + 1, len(text_layers)):
            a, b = text_layers[i], text_layers[j]
            overlap = _bbox_overlap_ratio(a.bbox, b.bbox)
            if overlap > 0.12:
                report.issues.append(
                    QAIssue(
                        "error",
                        f"{a.id},{b.id}",
                        "TEXT_OVERLAP",
                        f"Text labels '{a.id}' and '{b.id}' overlap by {overlap * 100:.0f}%.",
                    )
                )

    if element_count > CANVA_MAX_PPTX_ELEMENTS:
        report.issues.append(
            QAIssue(
                "error",
                "*",
                "PPTX_ELEMENT_CAP",
                f"Element count ({element_count}) exceeds Canva's 1,400 PPTX element limit.",
            )
        )

    # --- v4 Universal Scientific Integrity, Soul Targets, CVD & Minimalism Gates ---
    sc = manifest.scientific_contract
    if sc is not None:
        if not sc.story_flow.strip():
            report.issues.append(
                QAIssue("warning", "*", "MISSING_STORY_FLOW", "scientific_contract.story_flow is empty; add a 1-sentence entry -> transformation -> outcome summary.")
            )
        for flag in sc.audit_flags:
            if flag.status == "open":
                report.issues.append(
                    QAIssue(
                        "error",
                        flag.id,
                        "SCIENTIFIC_AUDIT_OPEN",
                        f"Unresolved scientific audit flag ({flag.severity}): {flag.description}",
                    )
                )
        layer_map = {l.id: l for l in manifest.layers}
        for st in sc.soul_targets:
            if not st.layer_ids:
                report.issues.append(
                    QAIssue("error", st.id, "SOUL_TARGET_BROKEN", f"Soul target '{st.id}' lists no layer_ids.")
                )
                continue
            missing_or_hidden = [lid for lid in st.layer_ids if lid not in layer_map or not layer_map[lid].visible]
            if missing_or_hidden:
                report.issues.append(
                    QAIssue(
                        "error",
                        st.id,
                        "SOUL_TARGET_BROKEN",
                        f"Soul target '{st.id}' references missing or hidden layers: {missing_or_hidden}.",
                    )
                )

    # Dynamic role-based text readability floor (scaled to canvas width)
    width_scale = manifest.width_in / 14.0
    role_mins = {
        "title": 20.0 * width_scale,
        "panel_header": 12.5 * width_scale,
        "heading": 10.0 * width_scale,
        "body": 8.8 * width_scale,
        "caption": 7.5 * width_scale,
        "micro": 6.0 * width_scale,
    }
    total_words = 0
    for tl in text_layers:
        total_words += len((tl.text or "").split())
        ts = tl.text_style
        if ts and ts.role and ts.font_size_pt < role_mins[ts.role]:
            report.issues.append(
                QAIssue(
                    "warning",
                    tl.id,
                    "TEXT_TOO_SMALL",
                    f"Role '{ts.role}' font ({ts.font_size_pt:.1f} pt) is below recommended minimum ({role_mins[ts.role]:.1f} pt for {manifest.width_in:.1f}\" canvas).",
                )
            )
    if sc is not None and total_words > 190:
        report.issues.append(
            QAIssue(
                "warning",
                "*",
                "TEXT_DENSITY_HIGH",
                f"Figure contains {total_words} words; consider trimming for single-glance clarity.",
            )
        )

    # Hard CVD gate when semantic palette conflicts under deuteranopia/protanopia/tritanopia
    if sc is not None:
        cvd_rep = check_palette_cvd(manifest.style.palette_hex, exclude_hex=manifest.style.neutral_palette_hex)
        for c in cvd_rep.conflicts:
            report.issues.append(
                QAIssue(
                    "error",
                    "*",
                    "CVD_CONFLICT",
                    f"Colorblind conflict ({c.condition}): {c.color_a} vs {c.color_b} collapse (ΔE {c.original_de:.3f} -> {c.simulated_de:.3f}). Use Okabe-Ito-safe contrast + redundant shape/label encoding.",
                )
            )

    # Whitespace check on rendered composite if available
    comp_file = job_dir / "preview" / "composite.png"
    whitespace_pct: float | None = None
    if comp_file.is_file():
        arr = np.asarray(Image.open(comp_file).convert("RGB"), dtype=np.float32) / 255.0
        bg = hex_to_srgb01(manifest.style.bg_color_hex)
        dist = np.linalg.norm(arr - bg[None, None, :], axis=2)
        whitespace_pct = round(float(np.mean(dist < 0.08)) * 100.0, 1)
        if sc is not None and whitespace_pct < 25.0:
            report.issues.append(
                QAIssue(
                    "warning",
                    "*",
                    "LOW_WHITESPACE",
                    f"Only {whitespace_pct:.1f}% open background whitespace (<25%). Consider decluttering for single-glance readability.",
                )
            )

    report.stats = {
        "total_layers": len(manifest.layers),
        "visible_layers": sum(1 for l in manifest.layers if l.visible),
        "estimated_pptx_elements": element_count,
        "text_labels": len(text_layers),
        "total_words": total_words,
        "whitespace_pct": whitespace_pct,
        "error_count": len(report.errors),
        "warning_count": len(report.warnings),
    }
    return report
