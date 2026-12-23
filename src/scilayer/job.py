"""Job folder management, manifest persistence, style presets, canvas presets, and journal profiles."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Optional

from scilayer.schema import IllustrationManifest, JournalProfile, StyleGuide

SUBDIRS = ("raw", "layers", "scripts", "svg", "preview", "exports")

CANVA_RECOMMENDED_FONTS = {
    "arial",
    "helvetica",
    "inter",
    "montserrat",
    "open sans",
    "lato",
    "roboto",
    "poppins",
    "source sans pro",
    "calibri",
    "georgia",
}


def find_project_root(start: Optional[Path] = None) -> Path:
    """Walk upward from start (or cwd) to locate pyproject.toml; fall back to cwd."""
    cur = (start or Path.cwd()).resolve()
    for candidate in (cur, *cur.parents):
        if (candidate / "pyproject.toml").is_file() and (candidate / "src" / "scilayer").is_dir():
            return candidate
    return cur


def get_jobs_dir(root: Optional[Path] = None) -> Path:
    env = os.environ.get("SCILAYER_JOBS_DIR")
    if env:
        return Path(env).resolve()
    return find_project_root(root) / "jobs"


def get_job_dir(job_id: str, root: Optional[Path] = None) -> Path:
    candidate = Path(job_id)
    if candidate.is_dir() and (candidate / "manifest.json").is_file():
        return candidate.resolve()
    return get_jobs_dir(root) / job_id


def load_style_preset(preset_name: str, root: Optional[Path] = None) -> StyleGuide:
    preset_file = find_project_root(root) / "templates" / "style_presets.json"
    if not preset_file.is_file():
        return StyleGuide(preset=preset_name)
    data = json.loads(preset_file.read_text(encoding="utf-8"))
    if preset_name not in data:
        available = ", ".join(sorted(data.keys()))
        raise ValueError(f"Unknown style preset '{preset_name}'. Available: {available}")
    entry = dict(data[preset_name])
    entry["preset"] = preset_name
    return StyleGuide.model_validate(entry)


def init_job(
    job_id: str,
    title: Optional[str] = None,
    prompt: Optional[str] = None,
    image_path: Optional[Path] = None,
    preset: str = "biorender_clean",
    canvas: Optional[str] = None,
    journal: Optional[str] = None,
    width_in: float = 13.333,
    height_in: float = 7.5,
    dpi: int = 300,
    root: Optional[Path] = None,
    overwrite: bool = False,
) -> Path:
    """Create a fresh job directory, optional journal_profile.json, and manifest.json."""
    from scilayer.env import load_env
    from scilayer.journal import get_canvas_preset, lookup_journal_profile

    load_env(root)
    job_dir = get_jobs_dir(root) / job_id
    if job_dir.exists() and not overwrite:
        raise FileExistsError(
            f"Job directory already exists: {job_dir}. Pass --overwrite to replace."
        )

    for sub in SUBDIRS:
        (job_dir / sub).mkdir(parents=True, exist_ok=True)

    source_image_rel: Optional[str] = None
    mode = "from_prompt"
    if image_path is not None:
        src = Path(image_path).resolve()
        if not src.is_file():
            raise FileNotFoundError(f"Reference image not found: {src}")
        dest = job_dir / "raw" / f"source{src.suffix.lower() or '.png'}"
        shutil.copy2(src, dest)
        source_image_rel = dest.relative_to(job_dir).as_posix()
        mode = "decompose_cloud" if os.environ.get("FAL_KEY", "").strip() else "decompose_hybrid"

    style = load_style_preset(preset, root=root)
    journal_profile: Optional[JournalProfile] = None

    if canvas:
        cp = get_canvas_preset(canvas, root=root)
        width_in = float(cp["width_in"])
        height_in = float(cp["height_in"])
        dpi = int(cp["dpi"])

    if journal:
        jp, j_style, found = lookup_journal_profile(journal, root=root)
        journal_profile = jp
        if found:
            style = j_style
            dpi = max(dpi, jp.min_dpi)
        (job_dir / "journal_profile.json").write_text(
            json.dumps(jp.model_dump(mode="json"), indent=2) + "\n",
            encoding="utf-8",
        )

    manifest = IllustrationManifest(
        job_id=job_id,
        title=title or job_id.replace("_", " ").replace("-", " ").title(),
        canvas_preset=canvas,
        width_in=width_in,
        height_in=height_in,
        dpi=dpi,
        mode=mode,  # type: ignore[arg-type]
        source_prompt=prompt,
        source_image=source_image_rel,
        journal_profile=journal_profile,
        style=style,
        layers=[],
    )
    save_manifest(manifest, job_dir)
    return job_dir


def load_manifest(job_ref: str | Path, root: Optional[Path] = None) -> tuple[IllustrationManifest, Path]:
    job_dir = Path(job_ref) if isinstance(job_ref, Path) else get_job_dir(job_ref, root=root)
    manifest_path = job_dir / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Manifest not found at {manifest_path}")
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    return IllustrationManifest.model_validate(data), job_dir


def save_manifest(manifest: IllustrationManifest, job_dir: Path) -> Path:
    manifest_path = job_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest.model_dump(mode="json"), indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest_path


def resolve_job_path(job_dir: Path, rel_or_abs: str) -> Path:
    p = Path(rel_or_abs)
    return p if p.is_absolute() else (job_dir / p)
