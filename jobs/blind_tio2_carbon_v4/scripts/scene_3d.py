"""Headless PyMOL 3D renderer for blind_tio2_carbon_v4 using REAL ASE atomic coordinates.

Renders harmonized glossy transparent RGBA PNGs for:
- graphene_patch_b.png  (ASE curved 80-atom sp2 graphene nanoribbon)
- ti_o_c_inset_3d.png   (Ray-traced covalent Ti-O-C interfacial bond zoom inset)
- scaffold_cqd_3d.png   (0D Carbon Quantum Dot)
- scaffold_cnt_3d.png   (ASE real (6,6) 96-atom SWCNT)
- scaffold_rgo_3d.png   (ASE real rippled 64-atom graphene sheet)
- scaffold_biochar_3d.png (3D porous carbon lattice cube)
"""

from __future__ import annotations

import os
from pathlib import Path

from pymol import cmd
from pymol.cgo import COLOR, CYLINDER, SPHERE

OUT_DIR = Path(os.environ["SCILAYER_OUT_DIR"])
JOB_DIR = Path(os.environ["SCILAYER_JOB_DIR"])
RAW_DIR = JOB_DIR / "raw"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _setup_studio() -> None:
    cmd.reinitialize()
    cmd.set("ray_opaque_background", 0)
    cmd.set("ray_shadow", 0)
    cmd.set("antialias", 2)
    cmd.set("ambient", 0.36)
    cmd.set("direct", 0.78)
    cmd.set("specular", 0.42)
    cmd.set("shininess", 30.0)
    cmd.set("stick_radius", 0.24)
    cmd.set("sphere_scale", 0.36)
    cmd.set("valence", 0)


def _bond(p1, p2, r, rgb):
    return [COLOR, *rgb, CYLINDER, *p1, *p2, r, *rgb, *rgb]


def _rot_pts(pts: list[tuple[float, float, float]], rot_deg: tuple[float, float, float]) -> list[tuple[float, float, float]]:
    import math
    rx, ry, rz = [math.radians(a) for a in rot_deg]
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    out: list[tuple[float, float, float]] = []
    for x, y, z in pts:
        # Rotate X
        y, z = y * cx - z * sx, y * sx + z * cx
        # Rotate Y
        x, z = x * cy + z * sy, -x * sy + z * cy
        # Rotate Z
        x, y = x * cz - y * sz, x * sz + y * cz
        out.append((x, y, z))
    return out


def _render_ase_ball_stick(xyz_path: Path, out_png: Path, rot_xy: tuple[float, float, float], w: int, h: int, stick_r: float = 0.22, sphere_s: float = 0.34, color_rgb=(0.20, 0.26, 0.33)) -> None:
    _setup_studio()
    raw_lines = xyz_path.read_text(encoding="utf-8").splitlines()[2:]
    pts: list[tuple[float, float, float]] = []
    for line in raw_lines:
        parts = line.split()
        if len(parts) >= 4:
            pts.append((float(parts[1]), float(parts[2]), float(parts[3])))
    # Compute exact sp2 bond graph in unrotated coordinates (1.0 - 1.65 A), then rotate in Python
    bonds: list[tuple[int, int]] = []
    for i in range(len(pts)):
        x1, y1, z1 = pts[i]
        for j in range(i + 1, len(pts)):
            x2, y2, z2 = pts[j]
            d2 = (x1 - x2) ** 2 + (y1 - y2) ** 2 + (z1 - z2) ** 2
            if 1.0 < d2 <= 1.65 ** 2:
                bonds.append((i, j))
    rpts = _rot_pts(pts, rot_xy)
    bond_rgb = (min(1.0, color_rgb[0] + 0.08), min(1.0, color_rgb[1] + 0.08), min(1.0, color_rgb[2] + 0.08))
    cgo: list[float] = []
    for i, j in bonds:
        cgo += _bond(rpts[i], rpts[j], stick_r, bond_rgb)
    # Sphere radius proportional to sphere_s (approx C covalent visual radius)
    sph_r = sphere_s * 1.45
    for p in rpts:
        cgo += [COLOR, *color_rgb, SPHERE, *p, sph_r]
    cmd.load_cgo(cgo, "ase_mol")
    cmd.zoom("ase_mol", buffer=1.4, complete=1)
    cmd.png(str(out_png), width=w, height=h, ray=1)


def _render_ti_o_c() -> None:
    _setup_studio()
    ti_rgb = (0.00, 0.54, 0.65)   # High-contrast teal-cyan Ti
    o_rgb = (0.835, 0.369, 0.00)  # CVD-safe vermilion-crimson O (#D55E00)
    c_rgb = (0.20, 0.25, 0.32)    # Deep charcoal C
    bond_rgb = (0.45, 0.52, 0.60)

    ti = (-2.6, -1.05, 0.0)
    o = (0.0, 0.90, 0.35)
    c = (2.6, -1.00, 0.0)
    cgo: list[float] = []
    cgo += _bond(ti, o, 0.36, bond_rgb)
    cgo += _bond(o, c, 0.36, bond_rgb)
    cgo += _bond(ti, (-4.5, 0.5, -0.8), 0.25, (0.56, 0.74, 0.84))
    cgo += _bond(ti, (-4.2, -2.5, 0.5), 0.25, (0.56, 0.74, 0.84))
    cgo += _bond(c, (4.5, 0.5, -0.6), 0.25, (0.36, 0.41, 0.48))
    cgo += _bond(c, (4.2, -2.5, 0.5), 0.25, (0.36, 0.41, 0.48))
    cgo += [COLOR, *ti_rgb, SPHERE, *ti, 1.42]
    cgo += [COLOR, *o_rgb, SPHERE, *o, 1.24]
    cgo += [COLOR, *c_rgb, SPHERE, *c, 1.28]
    cmd.load_cgo(cgo, "ti_o_c_inset_3d")
    cmd.zoom("ti_o_c_inset_3d", buffer=0.8, complete=1)
    cmd.png(str(OUT_DIR / "ti_o_c_inset_3d.png"), width=700, height=700, ray=1)


def _render_cqd() -> None:
    _setup_studio()
    cmd.load_cgo([COLOR, 0.20, 0.25, 0.32, SPHERE, 0.0, 0.0, 0.0, 2.2], "cqd")
    cmd.zoom("cqd", buffer=1.1, complete=1)
    cmd.png(str(OUT_DIR / "scaffold_cqd_3d.png"), width=320, height=320, ray=1)


def _render_biochar() -> None:
    _setup_studio()
    cgo: list[float] = []
    n = 4
    s = 1.15
    col = (0.20, 0.25, 0.32)
    bcol = (0.35, 0.42, 0.50)
    for ix in range(n):
        for iy in range(n):
            for iz in range(n):
                if ix in (0, n - 1) or iy in (0, n - 1) or iz in (0, n - 1):
                    p = ((ix - 1.5) * s, (iy - 1.5) * s, (iz - 1.5) * s)
                    cgo += [COLOR, *col, SPHERE, *p, 0.28]
                    if ix + 1 < n and (iy in (0, n - 1) or iz in (0, n - 1)):
                        cgo += _bond(p, ((ix - 0.5) * s, p[1], p[2]), 0.12, bcol)
                    if iy + 1 < n and (ix in (0, n - 1) or iz in (0, n - 1)):
                        cgo += _bond(p, (p[0], (iy - 0.5) * s, p[2]), 0.12, bcol)
                    if iz + 1 < n and (ix in (0, n - 1) or iy in (0, n - 1)):
                        cgo += _bond(p, (p[0], p[1], (iz - 0.5) * s), 0.12, bcol)
    cmd.load_cgo(cgo, "biochar")
    cmd.set_view([0.76, -0.35, 0.55, 0.0, 0.84, 0.54, -0.65, -0.41, 0.64, 0.0, 0.0, -14.0, 0.0, 0.0, 0.0, 6.0, 22.0, -20.0])
    cmd.zoom("biochar", buffer=0.8, complete=1)
    cmd.png(str(OUT_DIR / "scaffold_biochar_3d.png"), width=340, height=340, ray=1)


_render_ase_ball_stick(RAW_DIR / "graphene_curved.xyz", OUT_DIR / "graphene_patch_b.png", (90.0, 26.0, 8.0), 700, 960, stick_r=0.17, sphere_s=0.25, color_rgb=(0.18, 0.24, 0.31))
_render_ase_ball_stick(RAW_DIR / "cnt_6_6.xyz", OUT_DIR / "scaffold_cnt_3d.png", (38.0, 28.0, 18.0), 340, 340, stick_r=0.17, sphere_s=0.26, color_rgb=(0.20, 0.25, 0.32))
_render_ase_ball_stick(RAW_DIR / "graphene_flat.xyz", OUT_DIR / "scaffold_rgo_3d.png", (62.0, 18.0, 14.0), 360, 320, stick_r=0.17, sphere_s=0.26, color_rgb=(0.22, 0.28, 0.36))
_render_ti_o_c()
_render_cqd()
_render_biochar()
print("[scene_3d_v4] Rendered all 6 PyMOL + ASE 3D assets cleanly.", flush=True)
