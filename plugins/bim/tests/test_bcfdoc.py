# SPDX-License-Identifier: MIT
"""Document bcf-write-v3 (bcfdoc.py) : chargé par chemin, validé contre le contrat JSON."""

from __future__ import annotations

import ast
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from jsonschema import Draft202012Validator

pytestmark = pytest.mark.unit

SRC = Path(__file__).resolve().parents[1] / "src" / "deskgate_bim" / "bcfdoc.py"
SCHEMA = Path(__file__).resolve().parents[3] / "docs" / "contrats" / "bcf-write-v3.json"
GUID_A = "0AAAAAAAAAAAAAAAAAAAAA"
GUID_B = "0BBBBBBBBBBBBBBBBBBBBB"
GUID_C = "0CCCCCCCCCCCCCCCCCCCCC"
GUID_D = "0DDDDDDDDDDDDDDDDDDDDD"
GROUP_ID = "5b6e8d1e-6a0c-5f3c-8a46-0e1d9a3c7b21"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("dg_bcfdoc", SRC)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["dg_bcfdoc"] = mod
    spec.loader.exec_module(mod)
    return mod


m = _load()
VALIDATOR = Draft202012Validator(json.loads(SCHEMA.read_text(encoding="utf-8")))


def pair(a: str, b: str, p1: list[float], p2: list[float], na: str = "Mur1", nb: str = "Gaine1"):
    return {
        "a_global_id": a,
        "b_global_id": b,
        "a_ifc_class": "IfcWall",
        "b_ifc_class": "IfcDuctSegment",
        "a_name": na,
        "b_name": nb,
        "type": "pierce",
        "distance": 0.2,
        "p1": p1,
        "p2": p2,
    }


def group(pairs: list[dict[str, Any]], centre: list[float]) -> dict[str, Any]:
    return {"id": GROUP_ID, "centre": centre, "count": len(pairs), "clashes": pairs}


def doc(groups: list[dict[str, Any]], **kw: Any) -> dict[str, Any]:
    args: dict[str, Any] = {
        "project": "P",
        "author": "deskgate",
        "created_at": "2026-10-21T10:00:00Z",
        "mode": "hard",
        "threshold": 0.002,
    }
    args.update(kw)
    return m.build_doc(groups, **args)


def test_document_valide_contre_le_contrat() -> None:
    g = group([pair(GUID_A, GUID_B, [0, 0, 0], [0, 0.2, 0])], [0, 0.1, 0])
    d = doc([g])
    assert list(VALIDATOR.iter_errors(d)) == []
    assert d["schema_version"] == 3
    assert d["colors"] == {"a": "FFE53935", "b": "FF1E88E5"} == m.DEFAULT_COLORS


def test_un_sujet_par_groupe_et_champs_du_sujet() -> None:
    g = group([pair(GUID_A, GUID_B, [0, 0, 0], [0, 0.2, 0])], [0, 0.1, 0])
    (t,) = doc([g])["topics"]
    assert t["guid"] == GROUP_ID and t["type"] == "Clash" and t["status"] == "Open"
    assert t["title"] == "Mur1 x Gaine1"
    assert (
        "hard" in t["description"] and "0.002" in t["description"] and "1 paire" in t["description"]
    )
    assert t["camera"] == m.camera_pose([0, 0.1, 0], 1.0)


def test_guids_tries_uniques_et_titre_sans_surplus() -> None:
    pairs = [
        pair(GUID_B, GUID_D, [0, 0, 0], [0, 0, 0]),
        pair(GUID_A, GUID_D, [0, 0, 0], [0, 0, 0]),
        pair(GUID_A, GUID_C, [0, 0, 0], [0, 0, 0]),
    ]
    (t,) = doc([group(pairs, [0, 0, 0])])["topics"]
    assert t["guids_a"] == [GUID_A, GUID_B]
    assert t["guids_b"] == [GUID_C, GUID_D]
    assert t["title"] == "Mur1 x Gaine1"


def test_titre_replie_sur_la_classe_ifc_si_nom_vide() -> None:
    g = group([pair(GUID_A, GUID_B, [0, 0, 0], [0, 0, 0], na="", nb="")], [0, 0, 0])
    assert doc([g])["topics"][0]["title"] == "IfcWall x IfcDuctSegment"


def test_rayon_de_camera() -> None:
    near = group([pair(GUID_A, GUID_B, [0, 0, 0], [0, 0, 0])], [0, 0, 0])
    assert m._radius(near) == 1.0
    far = group(
        [pair(GUID_A, GUID_B, [0, 0, 0], [0, 0, 0]), pair(GUID_C, GUID_D, [10, 0, 0], [10, 0, 0])],
        [0, 0, 0],
    )
    assert m._radius(far) == pytest.approx(10.5)


def test_camera_pose() -> None:
    c = m.camera_pose([0, 0, 0], 1.0)
    assert c["position"] == [1.846372, -1.846372, 1.477098]
    assert c["up"][2] > 0 and c["field_of_view"] == 60.0


def test_titres_fournis_et_tri() -> None:
    g1 = group([pair(GUID_A, GUID_B, [0, 0, 0], [0, 0, 0])], [0, 0, 0])
    g2 = {
        **group([pair(GUID_C, GUID_D, [0, 0, 0], [0, 0, 0])], [0, 0, 0]),
        "id": "a" + GROUP_ID[1:],
    }
    d = doc([g1, g2], titles={GROUP_ID: "BaJ/P01/CVC-ARC/Gaine x Mur", g2["id"]: "BaJ/P00/x"})
    assert [t["title"] for t in d["topics"]] == ["BaJ/P00/x", "BaJ/P01/CVC-ARC/Gaine x Mur"]
    assert list(VALIDATOR.iter_errors(d)) == []


def test_header_files() -> None:
    g = group([pair(GUID_A, GUID_B, [0, 0, 0], [0, 0, 0])], [0, 0, 0])
    hf = [{"filename": "A.ifc", "ifc_project": GUID_A}]
    assert doc([g], header_files=hf)["header_files"] == hf
    assert "header_files" not in doc([g])


def test_aucun_contexte() -> None:
    g = group([pair(GUID_A, GUID_B, [0, 0, 0], [0, 0, 0])], [0, 0, 0])
    d = doc([g])
    assert all("context_guids" not in t for t in d["topics"])
    assert "context" not in d["colors"]


def test_contrat_v3_refuse_le_contexte() -> None:
    g = group([pair(GUID_A, GUID_B, [0, 0, 0], [0, 0, 0])], [0, 0, 0])
    d = doc([g])
    d["topics"][0]["context_guids"] = [GUID_C]
    assert list(VALIDATOR.iter_errors(d))
    d = doc([g])
    d["colors"]["context"] = "40B0B0B0"
    assert list(VALIDATOR.iter_errors(d))


def test_sujet_avec_image_valide() -> None:
    g = group([pair(GUID_A, GUID_B, [0, 0, 0], [0, 0, 0])], [0, 0, 0])
    d = doc([g])
    d["topics"][0]["snapshots"] = {"only": "snapshots/x.png"}
    assert list(VALIDATOR.iter_errors(d)) == []
    d["topics"][0]["snapshots"] = {"only": "snapshots/x.png", "context": "snapshots/y.png"}
    assert list(VALIDATOR.iter_errors(d))


def test_determinisme() -> None:
    g = group([pair(GUID_A, GUID_B, [0, 0, 0], [0, 0.2, 0])], [0, 0.1, 0])
    assert json.dumps(doc([g]), sort_keys=True) == json.dumps(doc([g]), sort_keys=True)


def test_bcfdoc_stdlib_seule() -> None:
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    mods: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods.update(a.name.split(".")[0] for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module:
            mods.add(n.module.split(".")[0])
    assert mods <= set(sys.stdlib_module_names)


def _doc_valide() -> dict[str, Any]:
    g = group([pair(GUID_A, GUID_B, [0, 0, 0], [0, 0.2, 0])], [0, 0.1, 0])
    return doc([g])


def test_check_document_accepte_le_document_produit() -> None:
    m.check_document(_doc_valide())


@pytest.mark.parametrize("guid", ["../x", "C:/x", "\\\\srv\\p\\x", GROUP_ID.upper(), "", 42])
def test_check_document_refuse_guid_hors_format(guid: Any) -> None:
    d = _doc_valide()
    d["topics"][0]["guid"] = guid
    with pytest.raises(ValueError):
        m.check_document(d)


@pytest.mark.parametrize("valeur", [["../x"], [], [42]])
def test_check_document_refuse_guid_ifc_hors_format(valeur: Any) -> None:
    for cle in ("guids_a", "guids_b"):
        d = _doc_valide()
        d["topics"][0][cle] = valeur
        with pytest.raises(ValueError):
            m.check_document(d)


def test_check_document_refuse_structure() -> None:
    cas: list[Any] = []
    d = _doc_valide()
    d["schema_version"] = 2
    cas.append(d)
    for topics in ([], "x"):
        d = _doc_valide()
        d["topics"] = topics
        cas.append(d)
    d = _doc_valide()
    del d["topics"][0]["camera"]
    cas.append(d)
    d = _doc_valide()
    d["colors"]["a"] = "rouge"
    cas.append(d)
    cas.append([])
    for c in cas:
        with pytest.raises(ValueError):
            m.check_document(c)


def test_motifs_egaux_au_contrat() -> None:
    defs = json.loads(SCHEMA.read_text(encoding="utf-8"))["$defs"]
    assert defs["uuid"]["pattern"] == m.UUID_PATTERN
    assert defs["ifc_guid"]["pattern"] == m.IFC_GUID_PATTERN
    assert defs["argb"]["pattern"] == m.ARGB_PATTERN
    snap = SCHEMA.parent.parent.parent / "plugins" / "bim" / "src" / "deskgate_bim" / "snapshots.py"
    spec = importlib.util.spec_from_file_location("dg_snapshots_pat", snap)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["dg_snapshots_pat"] = mod
    spec.loader.exec_module(mod)
    assert defs["uuid"]["pattern"] == mod.UUID_PATTERN
