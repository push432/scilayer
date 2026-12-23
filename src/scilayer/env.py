"""Environment (.env) loading and local system diagnostics (`scilayer doctor`)."""

from __future__ import annotations

import ctypes.util
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

from scilayer.job import find_project_root, get_jobs_dir
from scilayer.render_3d import find_pymol_binary, get_pymol_version


def load_env(root: Optional[Path] = None) -> Optional[Path]:
    """Load .env from the scilayer project root without overriding existing env vars."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return None
    env_file = find_project_root(root) / ".env"
    if env_file.is_file():
        load_dotenv(env_file, override=False)
        return env_file
    return None


def _has_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def _check_fonts() -> dict[str, object]:
    """Check whether Arial/Liberation Sans (metric-compatible) or DejaVu Sans are available."""
    found: list[str] = []
    if shutil.which("fc-list"):
        try:
            proc = subprocess.run(
                ["fc-list", ":", "family"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            fams = {line.strip().lower() for line in proc.stdout.splitlines() if line.strip()}
            for name in ("arial", "liberation sans", "helvetica", "dejavu sans", "inter", "roboto"):
                if any(name in f for f in fams):
                    found.append(name)
        except Exception:
            pass
    else:
        for path, name in (
            ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "liberation sans"),
            ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "dejavu sans"),
        ):
            if Path(path).is_file():
                found.append(name)

    metric_match = any(f in found for f in ("arial", "liberation sans", "helvetica"))
    return {
        "found": found,
        "metric_compatible_with_arial": metric_match,
        "note": (
            "Metric-compatible Arial/Liberation Sans available."
            if metric_match
            else "Only fallback fonts (e.g. DejaVu Sans) found; QA applies +8% width safety margin for Arial/Helvetica."
        ),
    }


def _check_pymol() -> str:
    """Check local headless PyMOL binary/version and optional NVIDIA GPU info."""
    pymol_bin = find_pymol_binary()
    pymol_ver = get_pymol_version(pymol_bin) if pymol_bin else None
    if pymol_bin:
        pymol_str = f"{pymol_bin} (v{pymol_ver})" if pymol_ver else str(pymol_bin)
    else:
        pymol_str = "not installed (optional for render_3d track)"

    gpu_str = ""
    if shutil.which("nvidia-smi"):
        try:
            proc = subprocess.run(
                ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                gpu_line = proc.stdout.strip().splitlines()[0].strip()
                gpu_str = f" | GPU: {gpu_line}"
        except Exception:
            pass
    return f"{pymol_str}{gpu_str}"


def run_doctor(root: Optional[Path] = None) -> dict[str, object]:
    """Collect runtime health diagnostics across core, optional, and cloud integrations."""
    env_loaded = load_env(root)
    proj_root = find_project_root(root)
    jobs_dir = get_jobs_dir(root)
    node_path = shutil.which("node")
    ag_psd_ready = bool(node_path and (proj_root / "node_modules" / "ag-psd").is_dir())
    cairo_lib = ctypes.util.find_library("cairo")
    fonts = _check_fonts()
    pymol_info = _check_pymol()

    from scilayer.assets_lib import count_assets

    asset_n = count_assets(root)
    checks = [
        ("python", sys.version.split()[0], sys.version_info >= (3, 11)),
        ("project_root", str(proj_root), proj_root.is_dir()),
        ("jobs_dir_writable", str(jobs_dir), os.access(jobs_dir if jobs_dir.exists() else proj_root, os.W_OK)),
        ("dotenv_loaded", str(env_loaded) if env_loaded else "no .env file (using shell env)", True),
        ("libcairo", cairo_lib or "missing", cairo_lib is not None),
        ("rdkit", "installed" if _has_module("rdkit") else "not installed (optional: .[chem])", True),
        ("ase", "installed" if _has_module("ase") else "not installed (optional: .[materials])", True),
        ("scipy", "installed" if _has_module("scipy") else "not installed (optional: .[materials])", True),
        ("biotite", "installed" if _has_module("biotite") else "not installed (optional: .[structbio])", True),
        ("gemmi", "installed" if _has_module("gemmi") else "not installed (optional: .[structbio])", True),
        ("biopython", "installed" if _has_module("Bio") else "not installed (optional: .[structbio])", True),
        ("vtracer", "installed" if _has_module("vtracer") else "not installed (optional: .[vector])", True),
        ("rembg", "installed" if _has_module("rembg") else "not installed (optional: .[rembg])", True),
        ("seaborn", "installed" if _has_module("seaborn") else "not installed (optional: .[plots])", True),
        ("assets_lib", f"{asset_n} indexed open-source assets", True),
        ("pymol", pymol_info, True),
        ("FAL_KEY", "set (cloud Qwen-Image-Layered enabled)" if os.environ.get("FAL_KEY", "").strip() else "not set (zero-key hybrid mode active)", True),
        ("node_psd_bridge", "ready" if ag_psd_ready else "optional / not installed (PPTX + bundle active)", True),
        ("fonts", str(fonts["note"]), True),
    ]
    return {
        "ok": all(status for _, _, status in checks),
        "checks": [{"name": n, "value": v, "ok": ok} for n, v, ok in checks],
        "fonts": fonts,
    }
