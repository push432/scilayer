"""Reusable unit stamp-and-group placement engine (2D in-plane + pseudo-3D rings)."""

from __future__ import annotations

import math

from scilayer.schema import LayerSpec, UnitGroupSpec, UnitInstance


def _eval_bezier(points: list[tuple[float, float]], t: float) -> tuple[float, float]:
    """Evaluate quadratic (3 pts) or cubic (4 pts) or linear (2 pts) Bezier at t."""
    u = 1.0 - t
    if len(points) == 2:
        (x0, y0), (x1, y1) = points
        return u * x0 + t * x1, u * y0 + t * y1
    if len(points) == 3:
        (x0, y0), (x1, y1), (x2, y2) = points
        return (
            u * u * x0 + 2 * u * t * x1 + t * t * x2,
            u * u * y0 + 2 * u * t * y1 + t * t * y2,
        )
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = points[:4]
    return (
        u**3 * x0 + 3 * u**2 * t * x1 + 3 * u * t**2 * x2 + t**3 * x3,
        u**3 * y0 + 3 * u**2 * t * y1 + 3 * u * t**2 * y2 + t**3 * y3,
    )


def _eval_bezier_tangent(points: list[tuple[float, float]], t: float) -> tuple[float, float]:
    """Approximate tangent vector at t along a Bezier curve."""
    eps = 1e-3
    t0 = max(0.0, t - eps)
    t1 = min(1.0, t + eps)
    x0, y0 = _eval_bezier(points, t0)
    x1, y1 = _eval_bezier(points, t1)
    return x1 - x0, y1 - y0


def _in_gap(val: float, gap_ranges: list[tuple[float, float]]) -> bool:
    for lo, hi in gap_ranges:
        if lo <= val <= hi:
            return True
    return False


def _pick_variant(spec: UnitGroupSpec, abs_cos: float) -> int:
    """Choose best multi-angle variant index matching |cos(theta)| if variants are configured."""
    if not spec.unit_variants:
        return 0
    best_idx = 0
    best_thresh = -1.0
    for idx, var in enumerate(spec.unit_variants):
        if abs_cos >= var.min_abs_cos and var.min_abs_cos >= best_thresh:
            best_idx = idx
            best_thresh = var.min_abs_cos
    return best_idx


def _filter_arc(instances: list[UnitInstance], arc_filter: str) -> list[UnitInstance]:
    if arc_filter == "back":
        return [inst for inst in instances if inst.z_offset < 0.0]
    if arc_filter == "front":
        return [inst for inst in instances if inst.z_offset >= 0.0]
    return instances


def resolve_unit_instances(layer: LayerSpec) -> list[UnitInstance]:
    """Compute ordered (back-to-front) UnitInstance list for a `unit_group` layer."""
    spec = layer.unit_spec
    if spec is None:
        return []

    if spec.mode == "explicit":
        ordered = sorted(spec.instances, key=lambda inst: inst.z_offset)
        return _filter_arc(ordered, spec.arc_filter)

    out: list[UnitInstance] = []
    bbox = layer.bbox
    count = max(1, spec.count)

    if spec.mode == "linear":
        x_start = bbox.x + spec.unit_width / 2.0
        x_end = bbox.x + bbox.w - spec.unit_width / 2.0
        xs = (
            [(x_start + x_end) / 2.0]
            if count == 1
            else [x_start + (x_end - x_start) * i / (count - 1) for i in range(count)]
        )
        if spec.dual_leaflet:
            cy_top = bbox.y + spec.unit_height / 2.0
            cy_bot = bbox.y + bbox.h - spec.unit_height / 2.0
            if spec.leaflet_gap > 0.0:
                mid = bbox.y + bbox.h / 2.0
                cy_top = mid - spec.leaflet_gap / 2.0 - spec.unit_height / 2.0
                cy_bot = mid + spec.leaflet_gap / 2.0 + spec.unit_height / 2.0
            for x in xs:
                if _in_gap(x, spec.gap_ranges):
                    continue
                out.append(
                    UnitInstance(
                        x=x,
                        y=cy_top,
                        rotation_deg=spec.rotation_offset_deg,
                        flip_x=spec.flip_x,
                        flip_y=spec.flip_y,
                        opacity=layer.opacity,
                    )
                )
                out.append(
                    UnitInstance(
                        x=x,
                        y=cy_bot,
                        rotation_deg=spec.rotation_offset_deg,
                        flip_x=spec.flip_x,
                        flip_y=not spec.flip_y,
                        opacity=layer.opacity,
                    )
                )
        else:
            cy = bbox.y + bbox.h / 2.0
            for x in xs:
                if _in_gap(x, spec.gap_ranges):
                    continue
                out.append(
                    UnitInstance(
                        x=x,
                        y=cy,
                        rotation_deg=spec.rotation_offset_deg,
                        flip_x=spec.flip_x,
                        flip_y=spec.flip_y,
                        opacity=layer.opacity,
                    )
                )
        return out

    if spec.mode == "curve":
        pts = spec.bezier_points
        if len(pts) < 2:
            pts = [
                (bbox.x, bbox.y + bbox.h / 2.0),
                (bbox.x + bbox.w / 2.0, bbox.y),
                (bbox.x + bbox.w, bbox.y + bbox.h / 2.0),
            ]
        for i in range(count):
            t = 0.5 if count == 1 else i / (count - 1)
            if _in_gap(t, spec.gap_ranges):
                continue
            cx, cy = _eval_bezier(pts, t)
            tx, ty = _eval_bezier_tangent(pts, t)
            angle_deg = math.degrees(math.atan2(ty, tx)) + spec.rotation_offset_deg
            if spec.dual_leaflet:
                # Normal vector perpendicular to curve tangent
                length = math.hypot(tx, ty) or 1.0
                nx, ny = -ty / length, tx / length
                half_sep = (spec.unit_height + spec.leaflet_gap) / 2.0
                out.append(
                    UnitInstance(
                        x=min(1.0, max(0.0, cx - nx * half_sep)),
                        y=min(1.0, max(0.0, cy - ny * half_sep)),
                        rotation_deg=angle_deg,
                        flip_x=spec.flip_x,
                        flip_y=spec.flip_y,
                        opacity=layer.opacity,
                    )
                )
                out.append(
                    UnitInstance(
                        x=min(1.0, max(0.0, cx + nx * half_sep)),
                        y=min(1.0, max(0.0, cy + ny * half_sep)),
                        rotation_deg=angle_deg,
                        flip_x=spec.flip_x,
                        flip_y=not spec.flip_y,
                        opacity=layer.opacity,
                    )
                )
            else:
                out.append(
                    UnitInstance(
                        x=min(1.0, max(0.0, cx)),
                        y=min(1.0, max(0.0, cy)),
                        rotation_deg=angle_deg,
                        flip_x=spec.flip_x,
                        flip_y=spec.flip_y,
                        opacity=layer.opacity,
                    )
                )
        return out

    if spec.mode in ("radial", "pseudo_3d_ring"):
        cx, cy = spec.center or (bbox.x + bbox.w / 2.0, bbox.y + bbox.h / 2.0)
        full_circle = abs((spec.end_deg - spec.start_deg) % 360.0) < 1e-6 and spec.end_deg != spec.start_deg
        span = spec.end_deg - spec.start_deg
        for i in range(count):
            denom = count if full_circle else max(1, count - 1)
            deg = spec.start_deg + span * i / denom
            if _in_gap(deg, spec.gap_ranges):
                continue
            rad = math.radians(deg)
            px = cx + spec.radius_x * math.cos(rad)
            py = cy + spec.radius_y * math.sin(rad)

            if spec.mode == "radial":
                rot = deg + 90.0 + spec.rotation_offset_deg
                out.append(
                    UnitInstance(
                        x=min(1.0, max(0.0, px)),
                        y=min(1.0, max(0.0, py)),
                        rotation_deg=rot,
                        flip_x=spec.flip_x,
                        flip_y=spec.flip_y,
                        opacity=layer.opacity,
                    )
                )
            else:
                # pseudo_3d_ring: front-facing cylindrical barrel (sin(theta) = depth, cos(theta) = side/front)
                # Shift by -90 deg so 0 deg is front-facing center (depth = +1), +-90 is sides
                sin_d = math.sin(rad)  # -1 back .. +1 front
                # Unit facing angle from front center: horizontal tangent compression
                cos_f = abs(math.sin(rad))
                scale_x = max(spec.min_scale_x, cos_f)
                depth_norm = (sin_d + 1.0) / 2.0  # 0 back .. 1 front
                brightness = 1.0 - spec.shade_depth * (1.0 - depth_norm)
                if spec.unit_variants:
                    variant_idx = (i % len(spec.unit_variants)) if spec.alternate_variants else _pick_variant(spec, cos_f)
                else:
                    variant_idx = 0
                # Mirror subunits on right half when using asymmetric multi-angle variants (unless alternating variants)
                flip_x = spec.flip_x ^ (
                    bool(spec.unit_variants) and not spec.alternate_variants and math.cos(rad) > 0
                )
                z_val = round(sin_d, 5)
                out.append(
                    UnitInstance(
                        x=min(1.0, max(0.0, px)),
                        y=min(1.0, max(0.0, py)),
                        scale_x=round(scale_x, 4),
                        scale_y=1.0,
                        rotation_deg=spec.rotation_offset_deg,
                        flip_x=flip_x,
                        flip_y=spec.flip_y,
                        opacity=layer.opacity,
                        brightness=round(brightness, 4),
                        z_offset=z_val,
                        variant_idx=variant_idx,
                    )
                )
        ordered = sorted(out, key=lambda inst: inst.z_offset)
        return _filter_arc(ordered, spec.arc_filter)

    return out
