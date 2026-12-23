"""Target journal / publication style profile lookup and canvas preset helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from scilayer.job import find_project_root
from scilayer.schema import JournalProfile, StyleGuide


def _normalize_key(name: str) -> str:
    return name.strip().lower().replace("-", "_").replace(" ", "_")


def load_canvas_presets(root: Optional[Path] = None) -> dict[str, dict[str, object]]:
    path = find_project_root(root) / "templates" / "canvas_presets.json"
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def get_canvas_preset(preset_name: str, root: Optional[Path] = None) -> dict[str, object]:
    presets = load_canvas_presets(root)
    key = _normalize_key(preset_name)
    if key not in presets:
        available = ", ".join(sorted(presets.keys()))
        raise ValueError(f"Unknown canvas preset '{preset_name}'. Available: {available}")
    return dict(presets[key])


def load_journal_profiles(root: Optional[Path] = None) -> dict[str, dict[str, object]]:
    path = find_project_root(root) / "templates" / "journal_profiles.json"
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def lookup_journal_profile(name: str, root: Optional[Path] = None) -> tuple[JournalProfile, StyleGuide, bool]:
    """Return (JournalProfile, StyleGuide, found_in_cache).

    If not cached, returns a clean stub profile flagged with found_in_cache=False
    so Antigravity can populate it after researching live author guidelines.
    """
    profiles = load_journal_profiles(root)
    key = _normalize_key(name)
    if key in profiles:
        data = profiles[key]
        jp = JournalProfile(
            name=str(data["name"]),
            key=key,
            width_1col_in=float(data["width_1col_in"]),
            width_2col_in=float(data["width_2col_in"]),
            min_font_pt=float(data["min_font_pt"]),
            recommended_font=str(data["recommended_font"]),
            min_dpi=int(data["min_dpi"]),
            colorblind_safe=bool(data.get("colorblind_safe", True)),
            source_note=str(data.get("source_note", "")),
            researched=True,
        )
        sg = StyleGuide(
            preset=f"journal:{key}",
            aesthetic=str(data["aesthetic"]),
            palette_hex=list(data["palette_hex"]),
            stroke_color_hex=str(data["stroke_color_hex"]),
            lighting="soft uniform editorial lighting",
            default_font=str(data["recommended_font"]),
            bg_color_hex=str(data.get("bg_color_hex", "#FFFFFF")),
        )
        return jp, sg, True

    # Fuzzy partial match (e.g., "Cell Press" -> "cell", "Nature Comm" -> stub)
    for k, data in profiles.items():
        if key == _normalize_key(str(data.get("name", ""))):
            return lookup_journal_profile(k, root=root)

    jp = JournalProfile(
        name=name.strip(),
        key=key,
        source_note="Custom journal stub — run web research for official figure guidelines and update journal_profile.json.",
        researched=False,
    )
    return jp, StyleGuide(preset=f"journal:{key}"), False
