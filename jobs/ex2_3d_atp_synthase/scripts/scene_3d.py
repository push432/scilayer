"""Headless PyMOL locked-camera per-subunit renderer for PDB 5T4O (F0-F1 ATP synthase).

Falls back to procedural 3D CGO geometry automatically if 5T4O.cif is missing.
Outputs one transparent RGBA PNG per subunit into SCILAYER_OUT_DIR using ONE shared
camera matrix so all layers register pixel-for-pixel inside design.pptx and Canva.
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path

from pymol import cmd
from pymol.cgo import ALPHA, COLOR, CYLINDER, SPHERE

OUT_DIR = Path(os.environ["SCILAYER_OUT_DIR"])
JOB_DIR = Path(os.environ["SCILAYER_JOB_DIR"])
WIDTH = int(os.environ.get("SCILAYER_WIDTH", "1600"))
HEIGHT = int(os.environ.get("SCILAYER_HEIGHT", "900"))
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _hex_to_rgb(h: str) -> list[float]:
    h = h.lstrip("#")
    return [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]


def _setup_lighting() -> None:
    cmd.set("ray_opaque_background", 0)
    cmd.set("ray_shadow", 0)  # Clean compositing without double-darkened shadows
    cmd.set("antialias", 1)
    cmd.set("ambient", 0.44)
    cmd.set("direct", 0.68)
    cmd.set("specular", 0.25)
    cmd.set("shininess", 22.0)
    cmd.set("cartoon_fancy_helices", 1)
    cmd.set("cartoon_smooth_loops", 1)
    cmd.set("cartoon_cylindrical_helices", 0)
    cmd.set("cartoon_helix_radius", 2.3)
    cmd.set("cartoon_tube_radius", 0.55)
    cmd.set("bg_rgb", [1, 1, 1])


def _rot_x(pt: tuple[float, float, float], center: tuple[float, float, float], deg: float) -> tuple[float, float, float]:
    rad = math.radians(deg)
    dx, dy, dz = pt[0] - center[0], pt[1] - center[1], pt[2] - center[2]
    ny = dy * math.cos(rad) - dz * math.sin(rad)
    nz = dy * math.sin(rad) + dz * math.cos(rad)
    return (center[0] + dx, center[1] + ny, center[2] + nz)


def _build_membrane_cgo(
    center: tuple[float, float, float],
    half_thick: float = 16.0,
    tilt_x_deg: float = 11.0,
) -> list[float]:
    """Build a crisp stylized 3D phospholipid bilayer disc centered at F0 membrane plane."""
    cx, cy, cz = center
    cgo: list[float] = [ALPHA, 0.72]
    for ring_r, n_pts in ((38.0, 22), (51.0, 28), (64.0, 34)):
        for i in range(n_pts):
            ang = 2.0 * math.pi * i / n_pts
            px = cx + ring_r * math.cos(ang)
            pz = cz + ring_r * math.sin(ang)
            top_pt = _rot_x((px, cy + half_thick, pz), center, tilt_x_deg)
            bot_pt = _rot_x((px, cy - half_thick, pz), center, tilt_x_deg)
            t1 = _rot_x((px, cy + half_thick - 3.2, pz), center, tilt_x_deg)
            t2 = _rot_x((px, cy - half_thick + 3.2, pz), center, tilt_x_deg)
            cgo += [COLOR, 0.914, 0.769, 0.416, SPHERE, *top_pt, 4.0]
            cgo += [COLOR, 0.914, 0.769, 0.416, SPHERE, *bot_pt, 4.0]
            cgo += [
                COLOR, 0.58, 0.64, 0.72,
                CYLINDER, *t1, *t2, 1.15,
                0.58, 0.64, 0.72, 0.58, 0.64, 0.72,
            ]
    return cgo


def _render_pdb_scene(cif_path: Path) -> None:
    print(f"[scene_3d] Loading {cif_path}...", flush=True)
    cmd.reinitialize()
    _setup_lighting()
    cmd.load(str(cif_path), "atp")
    cmd.remove("solvent or inorganic")
    cmd.remove("resn ATP+ADP+MG")

    # Align F0 at top (+Y), F1 at bottom (-Y), peripheral stator arm on right (+X)
    c_all = cmd.centerofmass("chain A+B+C+D+E+F+G+H+I+J+K+L+M+N+O+P+Q+R+S+T+U+V")
    cmd.translate([-c_all[0], -c_all[1], -c_all[2]], "all")
    cmd.rotate("x", 90.0, "all", origin=[0, 0, 0])
    cmd.rotate("y", 90.0, "all", origin=[0, 0, 0])
    cmd.rotate("x", 11.0, "all", origin=[0, 0, 0])
    cmd.rotate("y", -18.0, "all", origin=[0, 0, 0])

    # Render crisp secondary-structure cartoon helices/sheets per experimental chain group
    subunits = [
        ("f0_c_ring_3d", "chain M+N+O+P+Q+R+S+T+U+V", "#2A9D8F", "cartoon"),
        ("f0_a_stator_3d", "chain I+J+K+L", "#0F4C81", "cartoon"),
        ("gamma_rotor_3d", "chain G+H", "#6D597A", "cartoon"),
        ("f1_alpha_subunits_3d", "chain A+B+C", "#E76F51", "cartoon"),
        ("f1_beta_subunits_3d", "chain D+E+F", "#E9C46A", "cartoon"),
    ]
    for obj_name, sel, color_hex, rep in subunits:
        cmd.create(obj_name, f"atp and ({sel})")
        cmd.set_color(f"col_{obj_name}", _hex_to_rgb(color_hex))
        cmd.color(f"col_{obj_name}", obj_name)
        cmd.hide("everything", obj_name)
        cmd.show(rep, obj_name)

    cmd.delete("atp")

    f0_com = cmd.centerofmass("f0_c_ring_3d")
    cmd.load_cgo(_build_membrane_cgo(tuple(f0_com), half_thick=16.5, tilt_x_deg=11.0), "lipid_disc_3d")

    # Lock ONE single camera across all 6 layers, shifted right so complex sits on left ~62%
    cmd.zoom("all", buffer=18.0, complete=1)
    view = list(cmd.get_view())
    view[12] += 55.0
    view[11] -= 42.0
    cmd.set_view(view)
    (OUT_DIR / "camera_view.json").write_text(json.dumps(view, indent=2), encoding="utf-8")

    all_objs = ["lipid_disc_3d"] + [s[0] for s in subunits]
    for obj_name in all_objs:
        cmd.disable("all")
        cmd.enable(obj_name)
        cmd.set_view(view)
        out_png = OUT_DIR / f"{obj_name}.png"
        print(f"[scene_3d] Ray-tracing {obj_name} ({WIDTH}x{HEIGHT})...", flush=True)
        cmd.png(str(out_png), width=WIDTH, height=HEIGHT, ray=1)
        print(f"[scene_3d] Saved {out_png} ({out_png.stat().st_size} bytes)", flush=True)


def _render_cgo_fallback() -> None:
    cmd.reinitialize()
    _setup_lighting()
    objs: dict[str, list[float]] = {
        "lipid_disc_3d": _build_membrane_cgo((0, 48, 0), half_thick=14),
        "f0_c_ring_3d": [],
        "f0_a_stator_3d": [],
        "gamma_rotor_3d": [],
        "f1_alpha_subunits_3d": [],
        "f1_beta_subunits_3d": [],
    }
    for i in range(10):
        a = 2 * math.pi * i / 10
        x, z = 19 * math.cos(a), 19 * math.sin(a)
        objs["f0_c_ring_3d"] += [COLOR, 0.165, 0.616, 0.561, CYLINDER, x, 30, z, x, 66, z, 5.2, 0.165, 0.616, 0.561, 0.165, 0.616, 0.561]
    objs["gamma_rotor_3d"] += [COLOR, 0.427, 0.349, 0.478, CYLINDER, 0, -48, 0, 0, 62, 0, 6.2, 0.427, 0.349, 0.478, 0.427, 0.349, 0.478]
    objs["f0_a_stator_3d"] += [COLOR, 0.059, 0.298, 0.506, CYLINDER, 31, 30, 0, 31, 68, 0, 9.0, 0.059, 0.298, 0.506, 0.059, 0.298, 0.506]
    objs["f0_a_stator_3d"] += [COLOR, 0.059, 0.298, 0.506, CYLINDER, 31, 30, 0, 34, -30, 0, 4.5, 0.059, 0.298, 0.506, 0.059, 0.298, 0.506]
    for i in range(6):
        a = 2 * math.pi * i / 6
        x, z = 24 * math.cos(a), 24 * math.sin(a)
        key = "f1_alpha_subunits_3d" if i % 2 == 0 else "f1_beta_subunits_3d"
        rgb = [0.906, 0.435, 0.318] if i % 2 == 0 else [0.914, 0.769, 0.416]
        objs[key] += [COLOR, *rgb, SPHERE, x, -42, z, 15.0]
    for name, cgo in objs.items():
        cmd.load_cgo(cgo, name)
    cmd.zoom("all", buffer=18, complete=1)
    view = list(cmd.get_view())
    view[12] += 48.0
    cmd.set_view(view)
    for name in objs:
        cmd.disable("all")
        cmd.enable(name)
        cmd.set_view(view)
        cmd.png(str(OUT_DIR / f"{name}.png"), width=WIDTH, height=HEIGHT, ray=1)


cif_candidate = JOB_DIR / "raw" / "5T4O.cif"
if cif_candidate.is_file():
    _render_pdb_scene(cif_candidate)
else:
    print("[scene_3d] 5T4O.cif not found; falling back to procedural 3D CGO geometry.", flush=True)
    _render_cgo_fallback()
