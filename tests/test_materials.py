"""Tests for ASE crystal & nanomaterial builders."""

from scilayer.materials import build_anatase_slab, build_cnt, build_graphene_patch


def test_ase_graphene_cnt_and_anatase(tmp_path):
    g_out = build_graphene_patch(tmp_path / "graphene.xyz", size_x=4, size_y=3, curve_radius=12.0)
    assert g_out["num_atoms"] > 20
    assert (tmp_path / "graphene.xyz").is_file()

    c_out = build_cnt(tmp_path / "cnt.xyz", n=5, m=5, length=3)
    assert c_out["num_atoms"] > 30
    assert c_out["chirality"] == "(5,5)"

    a_out = build_anatase_slab(tmp_path / "anatase.xyz", repeat=(2, 2, 1))
    assert a_out["num_atoms"] > 10
    assert "Ti" in str(a_out["formula"]) and "O" in str(a_out["formula"])
