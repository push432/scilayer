"""Tests for local open-source asset library, harmonizer, and CREDITS.md."""

from scilayer.assets_lib import generate_credits_md, import_local_asset, search_assets
from scilayer.harmonizer import harmonize_svg
from scilayer.schema import AssetRef, BBox, IllustrationManifest, LayerSpec, ScientificContract, SoulTarget, StyleGuide


def test_asset_import_search_and_credits(tmp_path):
    raw_svg = tmp_path / "cell.svg"
    raw_svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
        '<circle cx="50" cy="50" r="40" fill="#FF8800" stroke="#000000" stroke-width="4"/></svg>',
        encoding="utf-8",
    )
    info = import_local_asset(
        raw_svg,
        asset_id="test_cell",
        name="Test Cell",
        domain="biology",
        tags="cell organelle",
        source="NIH BioArt Source",
        license_name="Public Domain",
        attribution="NIAID BioArt",
        root=tmp_path,
    )
    assert info["id"] == "test_cell"
    found = search_assets("organelle", domain="biology", root=tmp_path)
    assert len(found) == 1
    assert found[0]["source"] == "NIH BioArt Source"

    manifest = IllustrationManifest(
        job_id="cred_job",
        title="Credits Test",
        scientific_contract=ScientificContract(
            story_flow="A -> B -> C",
            soul_targets=[SoulTarget(id="s1", claim="Core link", layer_ids=["l1"], must_preserve=["visible"])],
        ),
        layers=[
            LayerSpec(
                id="l1",
                name="Cell",
                z_index=10,
                kind="vector_svg",
                bbox=BBox(x=0.1, y=0.1, w=0.3, h=0.3),
                asset_ref=AssetRef(source="NIH BioArt Source", license="Public Domain", attribution="NIAID BioArt"),
            )
        ],
    )
    cred_path = generate_credits_md(manifest, tmp_path / "CREDITS.md")
    text = cred_path.read_text(encoding="utf-8")
    assert "NIH BioArt Source" in text
    assert "Core link" in text


def test_harmonize_svg_recolors_and_preserves_cpk():
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
        '<circle cx="30" cy="50" r="20" fill="#FF0000" stroke="#111111" stroke-width="8"/>'
        '<rect x="60" y="30" width="25" height="25" fill="#123456" stroke="#222222" stroke-width="1"/>'
        "</svg>"
    )
    style = StyleGuide(palette_hex=["#FFFFFF", "#0072B2", "#E69F00"], stroke_color_hex="#1E293B")
    out, _ = harmonize_svg(svg, style, preserve_cpk=True, target_stroke_width=2.5)
    assert 'fill="#FF0000"' in out  # CPK oxygen crimson preserved!
    assert 'fill="#123456"' not in out  # Arbitrary fill harmonized!
    assert 'stroke="#1E293B"' in out
