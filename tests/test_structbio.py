"""Tests for gemmi-based structural biology mmCIF inspection."""

from pathlib import Path

import pytest

from scilayer.structbio import inspect_structure

CIF_5T4O = Path("/home/k_pushpesh/.gemini/antigravity/scratch/scilayer/jobs/ex2_3d_atp_synthase/raw/5T4O.cif")


@pytest.mark.skipif(not CIF_5T4O.is_file(), reason="5T4O.cif sample not present")
def test_inspect_structure_5t4o():
    info = inspect_structure(CIF_5T4O)
    assert info["num_chains"] >= 20
    ids = {c["chain_id"] for c in info["chains"]}
    assert {"A", "D", "G", "M"}.issubset(ids)
    chain_a = next(c for c in info["chains"] if c["chain_id"] == "A")
    assert "alpha" in str(chain_a["entity_name"]).lower()
