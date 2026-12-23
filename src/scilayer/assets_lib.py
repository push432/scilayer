"""Reusable local open-source scientific asset library (SQLite index + CREDITS.md).

Supports importing CC0 / Public Domain / CC-BY SVGs & PNGs from repositories like
NIH BioArt Source (bioart.niaid.nih.gov), BioIcons, Servier Medical Art, SciDraw,
Reactome Icon Library, and PhyloPic, plus optional curated BioIcons GitHub sync.
"""

from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import httpx

from scilayer.job import find_project_root
from scilayer.renderers import sanitize_svg_for_canva
from scilayer.schema import IllustrationManifest

BIOICONS_INDEX_URL = "https://raw.githubusercontent.com/duerrsimon/bioicons/main/static/icons/icons.json"
BIOICONS_RAW_BASE = "https://raw.githubusercontent.com/duerrsimon/bioicons/main/static/icons"


def get_assets_lib_dir(root: Optional[Path] = None) -> Path:
    d = find_project_root(root) / "assets_lib"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _connect(lib_dir: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(lib_dir / "index.sqlite")
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS assets (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            domain TEXT NOT NULL,
            tags TEXT NOT NULL,
            source TEXT NOT NULL,
            license TEXT NOT NULL,
            attribution TEXT NOT NULL,
            source_url TEXT NOT NULL,
            file_path TEXT NOT NULL,
            format TEXT NOT NULL,
            added_at TEXT NOT NULL
        )
        """
    )
    return conn


def count_assets(root: Optional[Path] = None) -> int:
    lib_dir = get_assets_lib_dir(root)
    with _connect(lib_dir) as conn:
        row = conn.execute("SELECT COUNT(*) AS n FROM assets").fetchone()
        return int(row["n"]) if row else 0


def import_local_asset(
    src_path: Path,
    asset_id: str,
    name: str,
    domain: str = "biology",
    tags: str = "",
    source: str = "local",
    license_name: str = "CC0",
    attribution: str = "",
    source_url: str = "",
    root: Optional[Path] = None,
) -> dict[str, object]:
    """Copy, sanitize (if SVG), and index a reusable open-source scientific asset."""
    src = Path(src_path).resolve()
    if not src.is_file():
        raise FileNotFoundError(f"Asset file not found: {src}")

    lib_dir = get_assets_lib_dir(root)
    dest_dir = lib_dir / domain
    dest_dir.mkdir(parents=True, exist_ok=True)
    ext = src.suffix.lower().lstrip(".") or "svg"
    dest = dest_dir / f"{asset_id}.{ext}"

    if ext == "svg":
        cleaned, _ = sanitize_svg_for_canva(src.read_text(encoding="utf-8"))
        dest.write_text(cleaned, encoding="utf-8")
    else:
        shutil.copy2(src, dest)

    rel_path = dest.relative_to(lib_dir).as_posix()
    now = datetime.now(timezone.utc).isoformat()
    with _connect(lib_dir) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO assets
                (id, name, domain, tags, source, license, attribution, source_url, file_path, format, added_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (asset_id, name, domain, tags, source, license_name, attribution, source_url, rel_path, ext, now),
        )
        conn.commit()
    return {
        "id": asset_id,
        "name": name,
        "domain": domain,
        "source": source,
        "license": license_name,
        "file_path": str(dest),
    }


def search_assets(
    query: str = "",
    domain: Optional[str] = None,
    license_filter: Optional[str] = None,
    limit: int = 25,
    root: Optional[Path] = None,
) -> list[dict[str, object]]:
    """Search the local reusable asset library by keyword, domain, or license."""
    lib_dir = get_assets_lib_dir(root)
    clauses: list[str] = []
    params: list[object] = []

    if query.strip():
        q = f"%{query.strip().lower()}%"
        clauses.append("(LOWER(id) LIKE ? OR LOWER(name) LIKE ? OR LOWER(tags) LIKE ? OR LOWER(source) LIKE ?)")
        params.extend([q, q, q, q])
    if domain:
        clauses.append("LOWER(domain) = ?")
        params.append(domain.strip().lower())
    if license_filter:
        clauses.append("LOWER(license) LIKE ?")
        params.append(f"%{license_filter.strip().lower()}%")

    sql = "SELECT * FROM assets"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY added_at DESC LIMIT ?"
    params.append(int(limit))

    with _connect(lib_dir) as conn:
        rows = conn.execute(sql, params).fetchall()
        out = []
        for r in rows:
            item = dict(r)
            item["abs_path"] = str(lib_dir / item["file_path"])
            out.append(item)
        return out


def sync_bioicons_subset(
    categories: list[str] | None = None,
    max_per_category: int = 12,
    root: Optional[Path] = None,
    timeout_s: float = 20.0,
) -> dict[str, object]:
    """Fetch a curated CC0/CC-BY subset from BioIcons GitHub into assets_lib/bioicons/."""
    cats = [c.strip().lower() for c in (categories or ["Chemistry", "Cell_lines", "Nucleic_acids"])]
    lib_dir = get_assets_lib_dir(root)
    fetched = 0
    skipped = 0
    try:
        with httpx.Client(timeout=timeout_s, follow_redirects=True) as client:
            resp = client.get(BIOICONS_INDEX_URL)
            resp.raise_for_status()
            catalog = resp.json()
            counts: dict[str, int] = {}
            for entry in catalog:
                cat = str(entry.get("category", "")).strip()
                if cat.lower() not in cats:
                    continue
                if counts.get(cat, 0) >= max_per_category:
                    continue
                lic = str(entry.get("license", "")).strip()
                if not any(ok in lic.upper() for ok in ("CC0", "CC-BY", "CC BY", "MIT", "PUBLIC")):
                    skipped += 1
                    continue
                name = str(entry.get("name", "")).strip()
                author = str(entry.get("author", "BioIcons contributor")).strip()
                svg_url = f"{BIOICONS_RAW_BASE}/{lic.replace(' ', '_')}/{cat}/{author}/{name}.svg"
                try:
                    dl = client.get(svg_url)
                    if dl.status_code != 200 or b"<svg" not in dl.content.lower():
                        skipped += 1
                        continue
                    tmp = lib_dir / f".tmp_{name}.svg"
                    tmp.write_bytes(dl.content)
                    aid = f"bioicons_{cat.lower()}_{name.lower()}".replace(" ", "_")
                    import_local_asset(
                        tmp,
                        asset_id=aid,
                        name=name.replace("_", " ").replace("-", " "),
                        domain=cat.lower(),
                        tags=f"{cat} {name} {author}",
                        source="BioIcons",
                        license_name=lic,
                        attribution=f"{author} via BioIcons ({lic})",
                        source_url=svg_url,
                        root=root,
                    )
                    tmp.unlink(missing_ok=True)
                    counts[cat] = counts.get(cat, 0) + 1
                    fetched += 1
                except Exception:
                    skipped += 1
    except Exception as exc:
        return {"ok": False, "fetched": fetched, "skipped": skipped, "error": str(exc)}
    return {"ok": True, "fetched": fetched, "skipped": skipped}


def generate_credits_md(manifest: IllustrationManifest, output_path: Path) -> Path:
    """Emit CREDITS.md containing asset licenses, PDB/chem sources, and Soul Targets checklist."""
    lines = [
        f"# Credits, Licenses & Scientific Contract — {manifest.title}",
        "",
        f"- **Job ID:** `{manifest.job_id}`",
    ]
    if manifest.journal_profile:
        lines.append(f"- **Target Journal:** {manifest.journal_profile.name} (`min_font_pt={manifest.journal_profile.min_font_pt}`, `min_dpi={manifest.journal_profile.min_dpi}`)")

    sc = manifest.scientific_contract
    if sc:
        lines += [
            "",
            "## Single-Glance Story Contract",
            f"- **Story Flow:** {sc.story_flow}",
            f"- **Reading Path:** `{sc.reading_path}`",
            f"- **Redundant Encoding (CVD):** `{'verified' if sc.redundant_encoding_verified else 'pending'}`",
        ]
        if sc.soul_targets:
            lines += ["", "## Locked Soul Targets (Verify After Canva Stage 2 Polish)", ""]
            for st in sc.soul_targets:
                layers_str = ", ".join(f"`{lid}`" for lid in st.layer_ids)
                checks = "; ".join(st.must_preserve) if st.must_preserve else "-"
                lines.append(f"- [ ] **{st.id}:** {st.claim} *(layers: {layers_str}; preserve: {checks})*")
        if sc.audit_flags:
            lines += ["", "## Scientific Audit Log", ""]
            for af in sc.audit_flags:
                lines.append(f"- **`{af.id}` [{af.status.upper()}]:** {af.description} → *{af.proposed_correction}*")

    # Asset attributions
    attributions: list[str] = []
    seen_refs: set[str] = set()
    for layer in manifest.ordered_layers:
        if layer.asset_ref:
            key = f"{layer.asset_ref.source}|{layer.asset_ref.license}|{layer.asset_ref.attribution}"
            if key not in seen_refs:
                seen_refs.add(key)
                url_part = f" ([link]({layer.asset_ref.source_url}))" if layer.asset_ref.source_url else ""
                attributions.append(
                    f"- **{layer.asset_ref.source}** — `{layer.asset_ref.license}` — {layer.asset_ref.attribution or layer.name}{url_part}"
                )
        if layer.kind == "render_3d" and layer.render_3d and layer.render_3d.pdb_id:
            pdb = layer.render_3d.pdb_id.upper()
            key = f"PDB:{pdb}"
            if key not in seen_refs:
                seen_refs.add(key)
                attributions.append(f"- **RCSB PDB:** `{pdb}` (experimental structural coordinates)")
        if layer.kind == "molecule" and layer.molecule:
            mol_label = layer.molecule.name or layer.molecule.smiles
            attributions.append(f"- **RDKit depiction:** `{mol_label}` (generated programmatically from verified SMILES)")

    lines += ["", "## Asset Sources & Licenses", ""]
    lines.extend(attributions if attributions else ["- All visual elements generated locally via scilayer code/SVG/PyMOL/Nano Banana."])
    lines.append("")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path
