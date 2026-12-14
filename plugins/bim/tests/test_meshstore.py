# SPDX-License-Identifier: MIT
"""Magasin de maillages deskgate-meshes v1 (meshstore.py) : vrai disque sous tmp_path."""

from __future__ import annotations

import ast
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
import pytest

pytestmark = pytest.mark.fs

SRC = Path(__file__).resolve().parents[1] / "src" / "deskgate_bim" / "meshstore.py"
DOC = Path(__file__).resolve().parents[3] / "docs" / "contrats" / "deskgate-meshes-v1.md"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("dg_meshstore", SRC)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["dg_meshstore"] = mod
    spec.loader.exec_module(mod)
    return mod


m = _load()

BASE = np.array([2_600_000.0, 1_200_000.0, 400.0])


def tri(offset: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """Un tétraèdre loin de l'origine, en coordonnées monde float64."""
    verts = (
        BASE
        + offset
        + np.array([[0.0, 0.0, 0.0], [1.5, 0.0, 0.0], [0.0, 2.25, 0.0], [0.0, 0.0, 3.125]])
    )
    faces = np.array([[0, 1, 2], [0, 1, 3], [0, 2, 3], [1, 2, 3]], dtype="<i4")
    return verts, faces


def build(directory: Path, items: dict[str, tuple[np.ndarray, np.ndarray]], **kw: Any) -> Path:
    w = m.MeshStoreWriter(directory, **kw)
    for guid, (v, f) in items.items():
        assert w.add(guid, v, f)
    w.close()
    return directory


def test_aller_retour_exact(tmp_path: Path) -> None:
    a, b = tri(0.0), tri(10.0)
    d = build(tmp_path / "meshes", {"2abc": a, "1xyz": b})
    with m.MeshStore(d) as store:
        assert len(store) == 2
        for guid, (v, f) in (("2abc", a), ("1xyz", b)):
            rv, rf = store[guid]
            assert rv.dtype == np.float64
            assert np.abs(rv - v).max() < 1e-6
            assert np.array_equal(rf, f)
            assert rf.dtype == np.dtype("<i4")


def test_index_trie_par_guid(tmp_path: Path) -> None:
    d = build(tmp_path / "meshes", {"Z1": tri(), "A1": tri(1.0), "M1": tri(2.0)})
    with m.MeshStore(d) as store:
        guids = [g.decode() for g in store.index["guid"]]
        assert guids == sorted(guids) == ["A1", "M1", "Z1"]
        assert list(store) == ["A1", "M1", "Z1"]


def test_guid_en_double_refuse_et_compte(tmp_path: Path) -> None:
    w = m.MeshStoreWriter(tmp_path / "meshes")
    first, second = tri(0.0), tri(5.0)
    assert w.add("G1", *first) is True
    assert "G1" in w
    assert w.add("G1", *second) is False
    assert w.duplicates == 1
    assert w.elements == 1
    w.close()
    with m.MeshStore(tmp_path / "meshes") as store:
        rv, _ = store["G1"]
        assert np.abs(rv - first[0]).max() < 1e-6


def test_element_vide(tmp_path: Path) -> None:
    empty = (np.zeros((0, 3)), np.zeros((0, 3), dtype="<i4"))
    d = build(tmp_path / "meshes", {"E1": empty, "F1": tri()})
    with m.MeshStore(d) as store:
        row = store.index[np.searchsorted(store.index["guid"], b"E1")]
        assert not row["origin"].any() and not row["bbox_max"].any()
        assert row["v_count"] == row["f_count"] == 0
        v, f = store["E1"]
        assert v.shape == (0, 3) and f.shape == (0, 3)
        assert store["F1"][0].shape == (4, 3)


def test_magasin_vide(tmp_path: Path) -> None:
    d = build(tmp_path / "meshes", {})
    with m.MeshStore(d) as store:
        assert len(store) == 0
        assert not isinstance(store._verts, np.memmap)
        assert not isinstance(store._faces, np.memmap)
        assert "x" not in store
        with pytest.raises(KeyError):
            store["x"]


def _manifest(d: Path) -> dict[str, Any]:
    return json.loads((d / "manifest.json").read_text(encoding="utf-8"))


def _rewrite(d: Path, **changes: Any) -> None:
    data = _manifest(d)
    data.update(changes)
    (d / "manifest.json").write_text(json.dumps(data), encoding="utf-8")


def test_manifeste_absent_refuse(tmp_path: Path) -> None:
    d = build(tmp_path / "meshes", {"A": tri()})
    (d / "manifest.json").unlink()
    with pytest.raises(m.MeshStoreError):
        m.MeshStore(d)


def test_format_inconnu_refuse(tmp_path: Path) -> None:
    d = build(tmp_path / "meshes", {"A": tri()})
    _rewrite(d, format="autre")
    with pytest.raises(m.MeshStoreError):
        m.MeshStore(d)


def test_version_inconnue_refusee(tmp_path: Path) -> None:
    d = build(tmp_path / "meshes", {"A": tri()})
    _rewrite(d, version=2)
    with pytest.raises(m.MeshStoreError):
        m.MeshStore(d)


@pytest.mark.parametrize("cle", ["vertices", "triangles", "elements"])
def test_formes_incoherentes_refusees(tmp_path: Path, cle: str) -> None:
    d = build(tmp_path / "meshes", {"A": tri()})
    _rewrite(d, **{cle: _manifest(d)[cle] + 1})
    with pytest.raises(m.MeshStoreError):
        m.MeshStore(d)


def test_incomplet(tmp_path: Path) -> None:
    w = m.MeshStoreWriter(tmp_path / "meshes")
    w.add("A", *tri())
    manifest = w.close(complete=False)
    assert manifest["complete"] is False
    with m.MeshStore(tmp_path / "meshes") as store:
        assert store.complete is False
        assert store.manifest["complete"] is False


def test_entete_128_octets(tmp_path: Path) -> None:
    d = build(tmp_path / "meshes", {"A": tri(), "B": tri(3.0)})
    raw = (d / "verts.npy").read_bytes()
    assert raw[:6] == b"\x93NUMPY"
    assert len(raw) == 128 + 8 * 3 * 4
    arr = np.load(d / "verts.npy", mmap_mode="r")
    assert isinstance(arr, np.memmap)
    assert arr.dtype == np.dtype("<f4") and arr.shape == (8, 3)
    del arr


def test_memmap_lecture_seule(tmp_path: Path) -> None:
    d = build(tmp_path / "meshes", {"A": tri()})
    with m.MeshStore(d) as store:
        assert store._verts is not None
        with pytest.raises(ValueError):
            store._verts[0, 0] = 1.0


def test_effacement_apres_fermeture(tmp_path: Path) -> None:
    d = build(tmp_path / "meshes", {"A": tri(), "B": tri(1.0)})
    store = m.MeshStore(d)
    store["A"]
    store.close()
    assert m.remove_store(d) is True
    assert not d.exists()
    assert m.remove_store(d) is True


class _BrokenFile:
    def write(self, _data: bytes) -> int:
        raise OSError("disque plein")

    def close(self) -> None:
        pass


def test_ecrivain_casse_apres_oserror(tmp_path: Path) -> None:
    w = m.MeshStoreWriter(tmp_path / "meshes")
    assert w.add("A", *tri())
    real = w._faces_fh
    w._faces_fh = _BrokenFile()
    with pytest.raises(m.MeshStoreBroken):
        w.add("B", *tri(1.0))
    real.close()
    assert w.broken == "OSError"
    assert (w.elements, w.vertices, w.triangles) == (1, 4, 4)
    with pytest.raises(m.MeshStoreBroken):
        w.add("C", *tri(2.0))
    assert (w.elements, w.vertices, w.triangles) == (1, 4, 4)
    w.abort()


def test_taille(tmp_path: Path) -> None:
    d = build(tmp_path / "meshes", {"A": tri()})
    attendu = sum(
        (d / n).stat().st_size for n in ("verts.npy", "faces.npy", "index.npy", "manifest.json")
    )
    assert m.store_bytes(d) == attendu > 0
    assert m.store_bytes(tmp_path / "absent") == 0


def test_meshstore_numpy_et_stdlib_seuls() -> None:
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    autorises = set(sys.stdlib_module_names) | {"__future__", "numpy"}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            assert {a.name.split(".")[0] for a in n.names} <= autorises
        elif isinstance(n, ast.ImportFrom):
            assert n.level == 0 and n.module is not None
            assert n.module.split(".")[0] in autorises


def test_contrat_documente() -> None:
    texte = DOC.read_text(encoding="utf-8")
    titre = "## Constantes (verrouillées par test)"
    assert titre in texte
    apres = texte.split(titre, 1)[1]
    assert apres.count("```json") == 1
    bloc = apres.split("```json", 1)[1].split("```", 1)[0]
    assert json.loads(bloc) == m.contract_constants()


def test_contrat_mentionne_les_fichiers() -> None:
    texte = DOC.read_text(encoding="utf-8")
    for needle in ("verts.npy", "faces.npy", "index.npy", "manifest.json", '"version": 1'):
        assert needle in texte
