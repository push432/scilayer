"""ASE (Atomic Simulation Environment) builders for real crystal & nanomaterial coordinates."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Optional


def build_graphene_patch(
    out_path: Path,
    size_x: int = 6,
    size_y: int = 5,
    curve_radius: Optional[float] = None,
    ripple_amp: float = 0.0,
) -> dict[str, object]:
    """Build a real hexagonal sp2 graphene sheet (flat, rippled, or cylindrically curved) via ASE."""
    from ase.build import graphene_nanoribbon
    from ase.io import write

    # Armchair/zigzag nanoribbon gives clean crisp finite hexagonal boundaries
    atoms = graphene_nanoribbon(size_x, size_y, type="armchair", saturated=False, sheet=True, vacuum=5.0)
    pos = atoms.get_positions().copy()
    # Center around origin in XZ plane
    pos -= pos.mean(axis=0)

    if curve_radius is not None and curve_radius > 0:
        # Detect the sheet's out-of-plane normal axis (ASE graphene_nanoribbon sheet=True lies in XZ, normal=Y)
        spans = np.ptp(pos, axis=0)
        normal_ax = int(np.argmin(spans))
        if normal_ax == 1:
            # Sheet in XZ plane: curve X into Y so Z remains the ribbon length axis
            xs = pos[:, 0]
            ys = pos[:, 1]
            thetas = xs / curve_radius
            pos[:, 0] = (curve_radius + ys) * np.sin(thetas)
            pos[:, 1] = (curve_radius + ys) * np.cos(thetas) - curve_radius
        else:
            # Sheet in XY plane: curve X into Z
            xs = pos[:, 0]
            zs = pos[:, 2]
            thetas = xs / curve_radius
            pos[:, 0] = (curve_radius + zs) * np.sin(thetas)
            pos[:, 2] = (curve_radius + zs) * np.cos(thetas) - curve_radius

    if ripple_amp > 0:
        pos[:, 1] += ripple_amp * np.sin(pos[:, 0] * 0.45) * np.cos(pos[:, 2] * 0.35)

    atoms.set_positions(pos)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    write(str(out_path), atoms)
    return {"path": str(out_path), "num_atoms": len(atoms), "kind": "graphene"}


def build_cnt(
    out_path: Path,
    n: int = 6,
    m: int = 6,
    length: int = 4,
) -> dict[str, object]:
    """Build a real single-walled carbon nanotube (n, m) via ASE."""
    from ase.build import nanotube
    from ase.io import write

    atoms = nanotube(n, m, length=length, bond=1.42)
    pos = atoms.get_positions()
    pos -= pos.mean(axis=0)
    atoms.set_positions(pos)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    write(str(out_path), atoms)
    return {"path": str(out_path), "num_atoms": len(atoms), "chirality": f"({n},{m})"}


def build_anatase_slab(
    out_path: Path,
    repeat: tuple[int, int, int] = (2, 2, 1),
) -> dict[str, object]:
    """Build a real tetragonal anatase TiO2 (I41/amd) atomic slab via ASE."""
    from ase.io import write
    from ase.spacegroup import crystal

    # Experimental anatase TiO2 lattice parameters (a=3.784 A, c=9.515 A, z_O=0.208)
    atoms = crystal(
        ["Ti", "O"],
        basis=[(0.0, 0.0, 0.0), (0.0, 0.0, 0.208)],
        spacegroup=141,
        cellpar=[3.784, 3.784, 9.515, 90, 90, 90],
        setting=1,
    )
    atoms = atoms.repeat(repeat)
    pos = atoms.get_positions()
    pos -= pos.mean(axis=0)
    atoms.set_positions(pos)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    write(str(out_path), atoms)
    return {"path": str(out_path), "num_atoms": len(atoms), "formula": atoms.get_chemical_formula()}


# Import numpy lazily inside helper? Better at module level since numpy is core dep.
import numpy as np  # noqa: E402
