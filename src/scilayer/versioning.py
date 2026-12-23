"""Non-destructive job snapshotting, version listing, rollback, and export history archiving."""

from __future__ import annotations

import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

VERSION_DIR_NAME = "versions"
MANAGED_SUBDIRS = ("raw", "layers", "scripts", "svg", "preview", "exports")
MANAGED_FILES = ("journal_profile.json", "scientific_audit.md", "canva_polish_notes.md")
META_FILENAME = "version_meta.json"

_VERSION_TAG_RE = re.compile(r"^v(\d+)(?:_|$)")


def _read_manifest_summary(manifest_path: Path, fallback_name: str) -> dict[str, object]:
    """Read job_id, title, and layer_count from manifest.json without failing on malformed JSON."""
    default: dict[str, object] = {
        "job_id": fallback_name,
        "title": fallback_name,
        "layer_count": 0,
    }
    if not manifest_path.is_file():
        return default
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return default
    if not isinstance(data, dict):
        return default
    layers = data.get("layers")
    layer_count = len(layers) if isinstance(layers, list) else 0
    return {
        "job_id": str(data.get("job_id") or fallback_name),
        "title": str(data.get("title") or fallback_name),
        "layer_count": layer_count,
    }


def _sanitize_label(label: Optional[str]) -> str:
    if not label:
        return ""
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", label.strip()).strip("_")


def _parse_version_sort_key(name: str) -> tuple[int, int, str]:
    m = _VERSION_TAG_RE.match(name)
    if m:
        return (0, int(m.group(1)), name)
    return (1, 0, name)


def _copy_managed_subdir(src_sub: Path, dest_sub: Path, sub_name: str, job_dir: Path) -> None:
    """Copy a managed subdir while excluding nested version/history/cache directories."""
    if not src_sub.is_dir():
        return

    exports_root = (job_dir / "exports").resolve()
    preview_root = (job_dir / "preview").resolve()
    job_root = job_dir.resolve()

    def _ignore(directory: str, names: list[str]) -> set[str]:
        ignored: set[str] = set()
        cur = Path(directory).resolve()
        if "versions" in names and cur == job_root:
            ignored.add("versions")
        if sub_name == "exports" and cur == exports_root and "history" in names:
            ignored.add("history")
        if sub_name == "preview" and cur == preview_root and "_unit_shaded" in names:
            ignored.add("_unit_shaded")
        return ignored

    shutil.copytree(src_sub, dest_sub, ignore=_ignore, dirs_exist_ok=True)


def snapshot_job(job_dir: Path, label: Optional[str] = None) -> dict[str, object]:
    """Create an immutable versioned snapshot under `job_dir/versions/<version_tag>/`."""
    job_dir = Path(job_dir)
    manifest_path = job_dir / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Manifest not found at {manifest_path}")

    versions_dir = job_dir / VERSION_DIR_NAME
    versions_dir.mkdir(parents=True, exist_ok=True)

    max_num = 0
    for entry in versions_dir.iterdir():
        if not entry.is_dir():
            continue
        m = _VERSION_TAG_RE.match(entry.name)
        if m:
            max_num = max(max_num, int(m.group(1)))

    clean_label = _sanitize_label(label)
    next_num = max_num + 1
    while True:
        version_tag = f"v{next_num:02d}_{clean_label}" if clean_label else f"v{next_num:02d}"
        dest_dir = versions_dir / version_tag
        if not dest_dir.exists():
            break
        next_num += 1

    dest_dir.mkdir(parents=True, exist_ok=False)

    shutil.copy2(manifest_path, dest_dir / "manifest.json")
    for fname in MANAGED_FILES:
        src_file = job_dir / fname
        if src_file.is_file():
            shutil.copy2(src_file, dest_dir / fname)

    for sub in MANAGED_SUBDIRS:
        _copy_managed_subdir(job_dir / sub, dest_dir / sub, sub, job_dir)

    summary = _read_manifest_summary(manifest_path, job_dir.name)
    created_at = datetime.now(timezone.utc).isoformat()
    meta: dict[str, object] = {
        "version_tag": version_tag,
        "created_at": created_at,
        "label": clean_label or None,
        "job_id": summary["job_id"],
        "title": summary["title"],
        "layer_count": summary["layer_count"],
    }
    (dest_dir / META_FILENAME).write_text(
        json.dumps(meta, indent=2) + "\n",
        encoding="utf-8",
    )
    return {**meta, "version_dir": str(dest_dir)}


def list_versions(job_dir: Path) -> list[dict[str, object]]:
    """List saved snapshots under `job_dir/versions/` sorted chronologically."""
    job_dir = Path(job_dir)
    versions_dir = job_dir / VERSION_DIR_NAME
    if not versions_dir.is_dir():
        return []

    dirs = [d for d in versions_dir.iterdir() if d.is_dir()]
    dirs.sort(key=lambda d: _parse_version_sort_key(d.name))

    out: list[dict[str, object]] = []
    for d in dirs:
        meta_path = d / META_FILENAME
        meta: dict[str, object] | None = None
        if meta_path.is_file():
            try:
                parsed = json.loads(meta_path.read_text(encoding="utf-8"))
                if isinstance(parsed, dict):
                    meta = parsed
            except (OSError, ValueError, TypeError):
                meta = None

        summary = _read_manifest_summary(d / "manifest.json", job_dir.name)
        if meta is not None:
            version_tag = str(meta.get("version_tag") or d.name)
            created_at = str(meta.get("created_at") or "")
            label = meta.get("label")
            title = str(meta.get("title") or summary["title"])
            layer_count = meta.get("layer_count")
            if not isinstance(layer_count, int):
                layer_count = int(summary["layer_count"])  # type: ignore[arg-type]
        else:
            manifest_file = d / "manifest.json"
            stat_target = manifest_file if manifest_file.is_file() else d
            mtime = datetime.fromtimestamp(stat_target.stat().st_mtime, tz=timezone.utc).isoformat()
            version_tag = d.name
            created_at = mtime
            label = None
            title = str(summary["title"])
            layer_count = int(summary["layer_count"])  # type: ignore[arg-type]

        out.append(
            {
                "version_tag": version_tag,
                "created_at": created_at,
                "label": label,
                "title": title,
                "layer_count": layer_count,
                "path": str(d),
            }
        )
    return out


def rollback_job(job_dir: Path, version_tag: str) -> dict[str, object]:
    """Safely restore a job to `version_tag` after taking an automatic safety snapshot."""
    job_dir = Path(job_dir)
    if (
        not isinstance(version_tag, str)
        or not version_tag.strip()
        or version_tag in (".", "..")
        or "/" in version_tag
        or "\\" in version_tag
        or ".." in version_tag
    ):
        raise ValueError(f"Invalid version_tag '{version_tag}': path traversal or empty tag is forbidden.")

    versions_root = (job_dir / VERSION_DIR_NAME).resolve()
    target_dir = job_dir / VERSION_DIR_NAME / version_tag
    if target_dir.resolve().parent != versions_root:
        raise ValueError(f"Invalid version_tag '{version_tag}': escapes versions directory.")

    if not target_dir.is_dir() or not (target_dir / "manifest.json").is_file():
        raise FileNotFoundError(f"Snapshot '{version_tag}' not found or missing manifest.json at {target_dir}")

    safety = snapshot_job(job_dir, label="auto_before_rollback")

    shutil.copy2(target_dir / "manifest.json", job_dir / "manifest.json")

    for fname in MANAGED_FILES:
        src_file = target_dir / fname
        dest_file = job_dir / fname
        if src_file.is_file():
            shutil.copy2(src_file, dest_file)
        elif dest_file.exists():
            dest_file.unlink()

    for sub in MANAGED_SUBDIRS:
        dest_sub = job_dir / sub
        src_sub = target_dir / sub
        if sub == "exports":
            dest_sub.mkdir(parents=True, exist_ok=True)
            for item in list(dest_sub.iterdir()):
                if item.name == "history":
                    continue
                if item.is_dir() and not item.is_symlink():
                    shutil.rmtree(item)
                else:
                    item.unlink()
            if src_sub.is_dir():
                for item in src_sub.iterdir():
                    if item.name == "history":
                        continue
                    target_item = dest_sub / item.name
                    if item.is_dir() and not item.is_symlink():
                        shutil.copytree(item, target_item, dirs_exist_ok=True)
                    else:
                        shutil.copy2(item, target_item)
        else:
            if dest_sub.exists():
                shutil.rmtree(dest_sub)
            if src_sub.is_dir():
                shutil.copytree(src_sub, dest_sub)
            else:
                dest_sub.mkdir(parents=True, exist_ok=True)

    return {
        "restored_version": version_tag,
        "safety_snapshot": safety["version_tag"],
        "job_dir": str(job_dir),
    }


def archive_export_file(export_path: Path) -> Optional[Path]:
    """Archive an existing exported file to `exports/history/<stem>_<ts>[_NN]<suffix>`."""
    export_path = Path(export_path)
    if not export_path.is_file():
        return None

    history_dir = export_path.parent / "history"
    history_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    dest = history_dir / f"{export_path.stem}_{ts}{export_path.suffix}"
    if dest.exists():
        idx = 1
        while True:
            candidate = history_dir / f"{export_path.stem}_{ts}_{idx:02d}{export_path.suffix}"
            if not candidate.exists():
                dest = candidate
                break
            idx += 1
    shutil.copy2(export_path, dest)
    return dest


def archive_export_dir(bundle_dir: Path) -> Optional[Path]:
    """Archive an existing exported bundle directory to `exports/history/<name>_<ts>[_NN]`."""
    bundle_dir = Path(bundle_dir)
    if not bundle_dir.is_dir() or not any(bundle_dir.iterdir()):
        return None

    history_dir = bundle_dir.parent / "history"
    history_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    dest = history_dir / f"{bundle_dir.name}_{ts}"
    if dest.exists():
        idx = 1
        while True:
            candidate = history_dir / f"{bundle_dir.name}_{ts}_{idx:02d}"
            if not candidate.exists():
                dest = candidate
                break
            idx += 1
    shutil.copytree(bundle_dir, dest)
    return dest
