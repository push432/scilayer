"""Optional secondary PSD export bridge (requires Node.js 20+ and `npm install`)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from scilayer.job import find_project_root


def export_psd(job_dir: Path, output_path: Path) -> dict[str, object]:
    """Invoke scripts/build_psd.mjs to write a grouped RGBA layered PSD via ag-psd."""
    node = shutil.which("node")
    if not node:
        raise RuntimeError(
            "Node.js is not installed. The primary Canva target is `.pptx` + `canva_bundle/`. "
            "To enable optional `.psd` export, install Node.js 20+ and run `npm install` in the scilayer root."
        )
    root = find_project_root(job_dir)
    script = root / "scripts" / "build_psd.mjs"
    if not script.is_file():
        raise FileNotFoundError(f"PSD bridge script not found: {script}")
    if not (root / "node_modules" / "ag-psd").is_dir():
        raise RuntimeError(
            f"Node dependencies not installed. Run `npm install` in {root} first."
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [node, str(script), str(job_dir / "manifest.json"), str(output_path)],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"build_psd.mjs failed:\n{proc.stderr or proc.stdout}")
    return {
        "output_path": str(output_path),
        "size_bytes": output_path.stat().st_size,
    }
