"""Headless PyMOL 3D renderer for blind_tio2_carbon:
1. ti_o_c_inset_3d: Ray-traced covalent Ti-O-C interfacial bond zoom inset
2. scaffold_cqd_3d: 0D Carbon Quantum Dot glossy sphere
3. scaffold_cnt_3d: 1D Carbon Nanotube hexagonal cylinder
4. scaffold_rgo_3d: 2D Reduced Graphene Oxide gently rippled sheet
5. scaffold_biochar_3d: 3D Porous Biochar lattice cube
"""

from __future__ import annotations

import math
import os
from pathlib import Path

from pymol import cmd
from pymol.cgo import COLOR, CYLINDER, SPHERE

OUT_DIR = Path(os.environ["SCILAYER_OUT_DIR"])
WIDTH = int(os.environ.get("SCILAYER_WIDTH", "1600"))
HEIGHT = int(os.environ.get("SCILAYER_HEIGHT", "800"))
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _setup_pymol() -> None:
    cmd.reinitialize()
    cmd.set("ray_opaque_background", 0)
    cmd.set("ray_shadow", 0)
    cmd.set("antialias", 2)
    cmd.set("ambient", 0.42)
    cmd.set("direct", 0.72)
    cmd.set("specular", 0.35)
    cmd.set("shininess", 28.0)


def _bond(p1: tuple[float, float, float], p2: tuple[float, float, float], r: float, rgb: tuple[float, float, float]) -> list[float]:
    return [COLOR, *rgb, CYLINDER, *p1, *p2, r, *rgb, *rgb]


def _render_ti_o_c() -> None:
    _setup_pymol()
    ti_rgb = (0.36, 0.67, 0.78)   # Anatase Ti cyan-slate
    o_rgb = (0.80, 0.23, 0.23)    # Covalent bridge O crimson
    c_rgb = (0.28, 0.32, 0.37)    # sp2 Carbon charcoal
    bond_rgb = (0.48, 0.54, 0.60)

    ti = (-2.6, -1.1, 0.0)
    o = (0.0, 0.85, 0.35)
    c = (2.6, -1.0, 0.0)
    # Surrounding lattice stubs hinting continuation of crystal & graphene
    ti_stub1 = (-4.5, 0.4, -0.8)
    ti_stub2 = (-4.2, -2.5, 0.5)
    c_stub1 = (4.5, 0.5, -0.6)
    c_stub2 = (4.2, -2.5, 0.5)

    cgo: list[float] = []
    cgo += _bond(ti, o, 0.34, bond_rgb)
    cgo += _bond(o, c, 0.34, bond_rgb)
    cgo += _bond(ti, ti_stub1, 0.24, (0.62, 0.76, 0.84))
    cgo += _bond(ti, ti_stub2, 0.24, (0.62, 0.76, 0.84))
    cgo += _bond(c, c_stub1, 0.24, (0.40, 0.44, 0.50))
    cgo += _bond(c, c_stub2, 0.24, (0.40, 0.44, 0.50))
    cgo += [COLOR, *ti_rgb, SPHERE, *ti, 1.38]
    cgo += [COLOR, *o_rgb, SPHERE, *o, 1.18]
    cgo += [COLOR, *c_rgb, SPHERE, *c, 1.24]

    cmd.load_cgo(cgo, "ti_o_c_inset_3d")
    cmd.zoom("ti_o_c_inset_3d", buffer=0.8, complete=1)
    cmd.png(str(OUT_DIR / "ti_o_c_inset_3d.png"), width=700, height=700, ray=1)


def _render_cqd() -> None:
    _setup_pymol()
    cgo = [COLOR, 0.28, 0.31, 0.36, SPHERE, 0.0, 0.0, 0.0, 2.2]
    cmd.load_cgo(cgo, "cqd")
    cmd.zoom("cqd", buffer=1.2, complete=1)
    cmd.png(str(OUT_DIR / "scaffold_cqd_3d.png"), width=300, height=300, ray=1)


def _render_cnt() -> None:
    _setup_pymol()
    cgo: list[float] = []
    rings = 7
    sides = 10
    radius = 1.15
    length = 4.6
    pts = []
    for k in range(rings):
        y = -length / 2 + length * k / (rings - 1)
        row = []
        off = 0.0 if k % 2 == 0 else math.pi / sides
        for s in range(sides):
            a = 2 * math.pi * s / sides + off
            row.append((radius * math.cos(a), y, radius * math.sin(a)))
        pts.append(row)
    bond_c = (0.35, 0.39, 0.45)
    atom_c = (0.20, 0.24, 0.29)
    for k in range(rings):
        for s in range(sides):
            p = pts[k][s]
            cgo += [COLOR, *atom_c, SPHERE, *p, 0.16]
            cgo += _bond(p, pts[k][(s + 1) % sides], 0.075, bond_c)
            if k + 1 < rings:
                cgo += _bond(p, pts[k + 1][s], 0.075, bond_c)
                cgo += _bond(p, pts[k + 1][(s - 1) % sides], 0.075, bond_c)
    cmd.load_cgo(cgo, "cnt")
    cmd.set_view([
        0.72, -0.58, 0.38,
        0.48, 0.80, 0.36,
        -0.50, -0.07, 0.86,
        0.0, 0.0, -14.0,
        0.0, 0.0, 0.0,
        6.0, 22.0, -20.0,
    ])
    cmd.zoom("cnt", buffer=0.9, complete=1)
    cmd.png(str(OUT_DIR / "scaffold_cnt_3d.png"), width=320, height=320, ray=1)


def _render_rgo() -> None:
    _setup_pymol()
    cgo: list[float] = []
    rows, cols = 6, 6
    grid = []
    for r in range(rows):
        row = []
        for c in range(cols):
            x = (c - cols / 2 + 0.5) * 0.9
            z = (r - rows / 2 + 0.5) * 0.9
            y = 0.42 * math.sin(x * 0.95) * math.cos(z * 0.7)
            row.append((x, y, z))
        grid.append(row)
    bond_c = (0.38, 0.43, 0.50)
    atom_c = (0.22, 0.25, 0.30)
    for r in range(rows):
        for c in range(cols):
            p = grid[r][c]
            cgo += [COLOR, *atom_c, SPHERE, *p, 0.14]
            if c + 1 < cols:
                cgo += _bond(p, grid[r][c + 1], 0.07, bond_c)
            if r + 1 < rows:
                cgo += _bond(p, grid[r + 1][c], 0.07, bond_c)
    cmd.load_cgo(cgo, "rgo")
    cmd.set_view([
        0.82, 0.32, -0.47,
        0.0, 0.82, 0.57,
        0.57, -0.47, 0.67,
        0.0, 0.0, -14.0,
        0.0, 0.0, 0.0,
        6.0, 22.0, -20.0,
    ])
    cmd.zoom("rgo", buffer=0.8, complete=1)
    cmd.png(str(OUT_DIR / "scaffold_rgo_3d.png"), width=320, height=320, ray=1)


def _render_biochar() -> None:
    _setup_pymol()
    cgo: list[float] = []
    n = 4
    s = 1.1
    col = (0.26, 0.29, 0.34)
    for ix in range(n):
        for iy in range(n):
            for iz in range(n):
                # Hollow porous exterior lattice cube
                if ix in (0, n - 1) or iy in (0, n - 1) or iz in (0, n - 1):
                    p = ((ix - 1.5) * s, (iy - 1.5) * s, (iz - 1.5) * s)
                    cgo += [COLOR, *col, SPHERE, *p, 0.26]
                    if ix + 1 < n and (iy in (0, n - 1) or iz in (0, n - 1)):
                        cgo += _bond(p, ((ix - 0.5) * s, p[1], p[2]), 0.11, (0.36, 0.40, 0.46))
                    if iy + 1 < n and (ix in (0, n - 1) or iz in (0, n - 1)):
                        cgo += _bond(p, (p[0], (iy - 0.5) * s, p[2]), 0.11, (0.36, 0.40, 0.46))
                    if iz + 1 < n and (ix in (0, n - 1) or iy in (0, n - 1)):
                        cgo += _bond(p, (p[0], p[1], (iz - 0.5) * s), 0.11, (0.36, 0.40, 0.46))
    cmd.load_cgo(cgo, "biochar")
    cmd.set_view([
        0.76, -0.35, 0.55,
        0.0, 0.84, 0.54,
        -0.65, -0.41, 0.64,
        0.0, 0.0, -14.0,
        0.0, 0.0, 0.0,
        6.0, 22.0, -20.0,
    ])
    cmd.zoom("biochar", buffer=0.8, complete=1)
    cmd.png(str(OUT_DIR / "scaffold_biochar_3d.png"), width=320, height=320, ray=1)


_render_ti_o_c()
_render_cqd()
_render_cnt()
_render_rgo()
_render_biochar()
print("[scene_3d] Rendered all 5 PyMOL 3D assets cleanly.", flush=True)
