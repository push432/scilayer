"""Regression tests for scilayer v5 Phase 1 (P0 hardening & scientific integrity)."""

from __future__ import annotations

import json
from pathlib import Path

from scilayer.assets_lib import generate_credits_md
from scilayer.chem import generate_molecule_3d_sdf
from scilayer.exporters.pptx_export import export_pptx
from scilayer.qa import run_qa
from scilayer.rich_text import parse_rich_text_line
from scilayer.schema import (
    AssetRef,
    BBox,
    IllustrationManifest,
    JournalProfile,
    LayerSpec,
    StyleGuide,
    TextStyle,
    UnitGroupSpec,
    UnitVariant,
    is_green_subject,
)
from scilayer.versioning import rollback_job, snapshot_job


def test_lim01_lim02_rdkit_3d_dummy_and_metal_guards(tmp_path: Path) -> None:
    peg = generate_molecule_3d_sdf("*OCC*", tmp_path / "peg.sdf")
    assert peg["sdf_path"] is None
    assert peg["geometry_confidence"] == "unsupported_2d_only"
    assert peg["warnings"]

    pt = generate_molecule_3d_sdf("N.N.Cl[Pt]Cl", tmp_path / "cisplatin.sdf")
    assert pt["geometry_confidence"] == "approximate"
    assert pt["warnings"]


def test_lim09_rich_text_preserves_identifiers_and_signed_exponents() -> None:
    # Literal underscores in multi-char identifiers stay intact
    assert [(s.text, s.script) for s in parse_rich_text_line("ATP_synthase_F0")] == [
        ("ATP_synthase_F0", "normal")
    ]
    assert [(s.text, s.script) for s in parse_rich_text_line("gene_alpha_1")] == [
        ("gene_alpha_1", "normal")
    ]
    # Signed exponents work cleanly as a single superscript run
    assert [(s.text, s.script) for s in parse_rich_text_line("k_cat = 12 s^-1")] == [
        ("k_cat = 12 s", "normal"),
        ("-1", "super"),
    ]
    # Single-char trailing subscripts and digits still work
    assert [(s.text, s.script) for s in parse_rich_text_line("E_g = 3.2 eV, CO_2, H_{2}O")] == [
        ("E", "normal"),
        ("g", "sub"),
        (" = 3.2 eV, CO", "normal"),
        ("2", "sub"),
        (", H", "normal"),
        ("2", "sub"),
        ("O", "normal"),
    ]


def test_lim17_versioning_preserves_audit_and_polish_notes(tmp_path: Path) -> None:
    (tmp_path / "manifest.json").write_text(json.dumps({"job_id": "v5t", "title": "T", "layers": []}))
    (tmp_path / "scientific_audit.md").write_text("v1 audit", encoding="utf-8")
    (tmp_path / "canva_polish_notes.md").write_text("v1 notes", encoding="utf-8")

    snap = snapshot_job(tmp_path, label="before")
    (tmp_path / "scientific_audit.md").write_text("corrupted", encoding="utf-8")
    (tmp_path / "canva_polish_notes.md").unlink()

    rollback_job(tmp_path, str(snap["version_tag"]))
    assert (tmp_path / "scientific_audit.md").read_text(encoding="utf-8") == "v1 audit"
    assert (tmp_path / "canva_polish_notes.md").read_text(encoding="utf-8") == "v1 notes"


def test_lim20_lim21_cvd_runs_unconditionally_and_checks_layer_colors(tmp_path: Path) -> None:
    # Okabe-Ito style palette, BUT hidden red/green shapes directly in layers, and NO scientific_contract!
    m = IllustrationManifest(
        job_id="cvd_bypass",
        title="Hidden Red Green",
        style=StyleGuide(palette_hex=["#FFFFFF", "#0072B2", "#E69F00"]),
        layers=[
            LayerSpec(
                id="r", name="Red", z_index=1, kind="vector_shape", shape_type="rect",
                shape_fill_hex="#DC2626", bbox=BBox(x=0.1, y=0.1, w=0.2, h=0.2),
            ),
            LayerSpec(
                id="g", name="Green", z_index=2, kind="vector_shape", shape_type="rect",
                shape_fill_hex="#16A34A", bbox=BBox(x=0.4, y=0.1, w=0.2, h=0.2),
            ),
        ],
    )
    rep = run_qa(m, tmp_path)
    assert not rep.passed
    assert any(i.code == "CVD_CONFLICT" for i in rep.errors)


def test_lim22_no_benchmaxed_f0_green_keyword() -> None:
    assert not is_green_subject("Acoustic resonant frequency f0 = 440 Hz")
    assert is_green_subject("Green fluorescent protein chloroplast")


def test_lim23_lim24_element_count_parity_and_effective_print_font(tmp_path: Path) -> None:
    m = IllustrationManifest(
        job_id="parity",
        title="Element & Print Font Check",
        width_in=14.0,
        height_in=7.0,
        journal_profile=JournalProfile(name="Nature Reviews", width_2col_in=7.205, min_font_pt=6.0),
        layers=[
            LayerSpec(
                id="c1", name="Curve Both", z_index=1, kind="callout_leader",
                leader_style="curve", leader_from=(0.1, 0.1), leader_to=(0.3, 0.3),
                leader_arrow="both", bbox=BBox(x=0.1, y=0.1, w=0.2, h=0.2),
            ),
            LayerSpec(
                id="t1", name="Small Print", z_index=2, kind="text_label",
                text="Label text", bbox=BBox(x=0.5, y=0.5, w=0.2, h=0.1),
                text_style=TextStyle(font_size_pt=9.0),
            ),
        ],
    )
    rep = run_qa(m, tmp_path)
    info = export_pptx(m, tmp_path, tmp_path / "out.pptx")
    assert rep.stats["estimated_pptx_elements"] == info["element_count"] == 4
    assert any(i.code == "JOURNAL_PRINT_FONT_TOO_SMALL" for i in rep.warnings)


def test_lim25_credits_md_lists_all_assets_and_ai_disclosure(tmp_path: Path) -> None:
    m = IllustrationManifest(
        job_id="credits_test",
        title="Credits Test",
        layers=[
            LayerSpec(
                id="a1", name="Crystal", z_index=1, kind="raster_object", generator="nano_banana",
                bbox=BBox(x=0.1, y=0.1, w=0.2, h=0.2),
                asset_ref=AssetRef(asset_id="crystal_a", source="assets_lib", license="CC0"),
            ),
            LayerSpec(
                id="a2", name="Bundle", z_index=2, kind="raster_object", generator="asset_lib",
                bbox=BBox(x=0.4, y=0.1, w=0.2, h=0.2),
                asset_ref=AssetRef(asset_id="bundle_b", source="assets_lib", license="CC0"),
            ),
            LayerSpec(
                id="mols", name="Class Motifs", z_index=3, kind="unit_group", generator="rdkit",
                bbox=BBox(x=0.1, y=0.4, w=0.4, h=0.2),
                unit_spec=UnitGroupSpec(
                    mode="explicit",
                    unit_variants=[
                        UnitVariant(angle_label="front", asset_path="layers/mol_a.png"),
                        UnitVariant(angle_label="side", asset_path="layers/mol_b.png"),
                    ],
                ),
            ),
        ],
    )
    out = generate_credits_md(m, tmp_path / "CREDITS.md")
    text = out.read_text(encoding="utf-8")
    assert "`crystal_a`" in text
    assert "`bundle_b`" in text
    assert "mol_a.png" in text
    assert "mol_b.png" in text
    assert "Generative-AI Disclosure" in text
