"""Fast structural biology mmCIF/PDB inspector powered by gemmi & biotite."""

from __future__ import annotations

from pathlib import Path

import numpy as np


def inspect_structure(path: Path) -> dict[str, object]:
    """Return accurate chain IDs, entity names, polymer types, atom counts, and centers of mass."""
    src = Path(path).resolve()
    if not src.is_file():
        raise FileNotFoundError(f"Structure file not found: {src}")

    import gemmi

    st = gemmi.read_structure(str(src))
    st.setup_entities()
    model = st[0]

    # Map entity id -> human-readable description from mmCIF _entity.pdbx_description if available
    ent_id_desc: dict[str, str] = {}
    if src.suffix.lower() in (".cif", ".mmcif"):
        try:
            doc = gemmi.cif.read_file(str(src))
            block = doc.sole_block()
            ids = list(block.find_values("_entity.id"))
            descs = list(block.find_values("_entity.pdbx_description"))
            for eid, d in zip(ids, descs):
                ent_id_desc[str(eid).strip()] = str(d).strip().strip("'\"")
        except Exception:
            pass

    # Map entity subchain -> description
    entity_desc: dict[str, str] = {}
    for ent in st.entities:
        label = ent_id_desc.get(ent.name, ent.name or "")
        for sub in ent.subchains:
            entity_desc[sub] = label

    chains_out: list[dict[str, object]] = []
    for chain in model:
        coords = []
        polymer_res = 0
        het_res = 0
        subchain_name = ""
        for res in chain:
            if not subchain_name and res.subchain:
                subchain_name = res.subchain
            if res.entity_type == gemmi.EntityType.Polymer:
                polymer_res += 1
            elif res.entity_type == gemmi.EntityType.NonPolymer:
                het_res += 1
            for atom in res:
                coords.append((atom.pos.x, atom.pos.y, atom.pos.z))
        if not coords:
            continue
        arr = np.asarray(coords, dtype=np.float64)
        com = arr.mean(axis=0)
        chains_out.append(
            {
                "chain_id": chain.name,
                "entity_name": entity_desc.get(subchain_name, ""),
                "atom_count": int(len(arr)),
                "polymer_residues": polymer_res,
                "ligand_residues": het_res,
                "center_of_mass": [round(float(v), 2) for v in com],
            }
        )

    return {
        "file": str(src),
        "title": st.name or src.stem,
        "num_models": len(st),
        "num_chains": len(chains_out),
        "chains": chains_out,
    }
