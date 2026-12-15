# SPDX-License-Identifier: MIT
"""Cache disque de géométrie (geomcache.py) : vrai disque sous tmp_path, données synthétiques."""

from __future__ import annotations

import ast
import importlib.util
import os
import subprocess
import sys
import time
from pathlib import Path
from types import ModuleType

import numpy as np
import pytest

pytestmark = pytest.mark.fs

SRC = Path(__file__).resolve().parents[1] / "src" / "deskgate_bim" / "geomcache.py"
WRITER = Path(__file__).resolve().parent / "envside" / "geomcache_writer.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("dg_geomcache", SRC)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["dg_geomcache"] = mod
    spec.loader.exec_module(mod)
    return mod


g = _load()

BASE = np.array([2_600_000.0, 1_200_000.0, 400.0])
KEY = "a" * 64


def tri(offset: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    verts = (
        BASE
        + offset
        + np.array([[0.0, 0.0, 0.0], [1.5, 0.0, 0.0], [0.0, 2.25, 0.0], [0.0, 0.0, 3.125]])
    )
    faces = np.array([[0, 1, 2], [0, 1, 3], [0, 2, 3], [1, 2, 3]], dtype="<i4")
    return verts, faces


def publish(root: Path, key: str, ids: list[int]) -> None:
    w = g.CacheWriter(root, key)
    for i in ids:
        v, f = tri(float(i))
        w.add(i, f"G{i}", 7, f"n{i}", "IfcWall", "Body", v, f)
    assert w.close()


def segs(root: Path, key: str = KEY) -> list[Path]:
    return sorted((root / "v1" / key).glob("seg-*"))


def test_aller_retour_exact(tmp_path: Path) -> None:
    a, b = tri(0.0), tri(10.0)
    w = g.CacheWriter(tmp_path, KEY)
    w.add(11, "2abc", 5, "Mur", "IfcWall", "Body", *a)
    w.add_empty(12, "3def")
    w.add(13, "1xyz", 6, "Dalle", "IfcSlab", "Axis", *b)
    assert w.close() is True
    assert w.count == 3 and not w.failed
    r = g.CacheReader(tmp_path, KEY)
    assert len(r) == 3 and r.errors == 0
    e = r.get(11)
    assert e is not None and e.verts is not None and e.faces is not None
    assert e.verts.tobytes() == a[0].tobytes()
    assert e.faces.tobytes() == a[1].tobytes()
    assert (e.step_id, e.guid, e.parent_id) == (11, "2abc", 5)
    assert (e.name, e.type, e.context) == ("Mur", "IfcWall", "Body")
    e3 = r.get(13)
    assert e3 is not None and e3.verts is not None
    assert e3.verts.tobytes() == b[0].tobytes() and e3.context == "Axis"
    empty = r.get(12)
    assert empty is not None and empty.verts is None and empty.faces is None
    assert r.get(99) is None
    r.close()


def test_lecture_memmap(tmp_path: Path) -> None:
    publish(tmp_path, KEY, [1])
    r = g.CacheReader(tmp_path, KEY)
    e = r.get(1)
    assert e is not None and e.verts is not None
    base = e.verts if isinstance(e.verts, np.memmap) else e.verts.base
    assert isinstance(base, np.memmap)
    assert not e.verts.flags.writeable
    del e, base
    r.close()


def test_cle_depend_du_contenu_pas_du_chemin(tmp_path: Path) -> None:
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    p1, p2 = tmp_path / "a" / "x.ifc", tmp_path / "b" / "y.ifc"
    p1.write_bytes(b"ISO-10303-21;\nDATA;\n" * 50)
    p2.write_bytes(p1.read_bytes())
    d1 = g.file_digest(p1)
    assert d1 == g.file_digest(p2)
    p2.write_bytes(p1.read_bytes() + b"x")
    assert g.file_digest(p2) != d1
    base = {"digest": d1, "ifcopenshell_version": "0.9", "usage": "detect"}
    k = g.cache_key(**base, settings={"a": "1"})
    assert k == g.cache_key(**base, settings={"a": "1"})
    assert k != g.cache_key(**{**base, "ifcopenshell_version": "0.8"}, settings={"a": "1"})
    assert k != g.cache_key(**{**base, "usage": "render"}, settings={"a": "1"})
    assert k != g.cache_key(**base, settings={"a": "2"})
    with pytest.raises(ValueError):
        g.cache_key(**{**base, "usage": "autre"}, settings={})


def test_tmp_ignore(tmp_path: Path) -> None:
    publish(tmp_path, KEY, [1])
    (seg,) = segs(tmp_path)
    seg.rename(seg.parent / "tmp-deadbeef")
    r = g.CacheReader(tmp_path, KEY)
    assert len(r) == 0 and r.get(1) is None
    r.close()


def test_manifeste_absent_ou_tronque_ignore(tmp_path: Path) -> None:
    publish(tmp_path, KEY, [1])
    publish(tmp_path, KEY, [2])
    publish(tmp_path, KEY, [3])
    s = segs(tmp_path)
    (s[0] / "manifest.json").unlink()
    data = (s[1] / "verts.npy").read_bytes()
    (s[1] / "verts.npy").write_bytes(data[: len(data) - 40])
    r = g.CacheReader(tmp_path, KEY)
    assert r.errors >= 1
    assert r.errors == 2 and len(r) == 1
    r.close()


def test_premier_segment_gagnant(tmp_path: Path) -> None:
    publish(tmp_path, KEY, [1])
    w = g.CacheWriter(tmp_path, KEY)
    w.add(1, "G1", 0, "autre", "IfcWall", "Body", *tri(500.0))
    assert w.close()
    s = segs(tmp_path)
    assert len(s) == 2
    names = {p.name: g._load_segment(p, KEY).meta[0]["name"] for p in s}
    # force l'ordre trié : le segment « autre » passe en premier
    first = next(p for p in s if names[p.name] == "autre")
    second = next(p for p in s if names[p.name] == "n1")
    first.rename(first.parent / "seg-0")
    second.rename(second.parent / "seg-1")
    r = g.CacheReader(tmp_path, KEY)
    e = r.get(1)
    assert e is not None and e.name == "autre"
    r.close()


def test_ecriture_impossible_non_fatale(tmp_path: Path) -> None:
    root = tmp_path / "fichier"
    root.write_text("je suis un fichier", encoding="utf-8")
    w = g.CacheWriter(root, KEY)
    v, f = tri()
    w.add(1, "G1", 0, "n", "t", "c", v, f)
    w.add_empty(2, "G2")
    assert w.close() is False
    assert w.failed is True and w.errors >= 1


def test_sans_ifcopenshell() -> None:
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        names: list[str] = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module]
        for n in names:
            assert n.split(".")[0] not in {"ifcopenshell", "deskgate"}


def _set_used(root: Path, key: str, age_s: float, now: float) -> None:
    marker = root / "v1" / key / "last_used"
    marker.touch()
    os.utime(marker, (now - age_s, now - age_s))


def _big(root: Path, key: str, ids: list[int]) -> None:
    publish(root, key, ids)


def test_eviction_lru(tmp_path: Path) -> None:
    now = time.time()
    keys = {"k1": 7 * 3600.0, "k2": 6 * 3600.0, "k3": 120.0}
    for k, age in keys.items():
        _big(tmp_path, k, [1, 2, 3])
        _set_used(tmp_path, k, age, now)
    one = g._tree_size(tmp_path / "v1" / "k1")
    res = g.evict(tmp_path, int(one * 2.5), set(), now)
    assert res["errors"] == 0 and res["evicted"] == 1 and res["bytes"] > 0
    assert not (tmp_path / "v1" / "k1").exists()
    assert (tmp_path / "v1" / "k2").exists() and (tmp_path / "v1" / "k3").exists()
    res = g.evict(tmp_path, 0, {"k2"}, now)
    assert (tmp_path / "v1" / "k2").exists() and (tmp_path / "v1" / "k3").exists()
    assert res["evicted"] == 0


def test_eviction_tmp_ancien(tmp_path: Path) -> None:
    now = time.time()
    publish(tmp_path, KEY, [1])
    old = tmp_path / "v1" / KEY / "tmp-old"
    new = tmp_path / "v1" / KEY / "tmp-new"
    for d, age in ((old, g.RECENT_S + 60), (new, 60.0)):
        d.mkdir()
        (d / "verts.npy").write_bytes(b"x" * 10)
        os.utime(d, (now - age, now - age))
    g.evict(tmp_path, 10**12, set(), now)
    assert not old.exists() and new.exists()


def test_eviction_epargne_recent(tmp_path: Path) -> None:
    assert g.RECENT_S >= 14400 and g.RECENT_S > 3600
    now = time.time()
    publish(tmp_path, "recent", [1])
    publish(tmp_path, "vieux", [1])
    _set_used(tmp_path, "recent", g.RECENT_S - 60, now)
    _set_used(tmp_path, "vieux", g.RECENT_S + 60, now)
    g.evict(tmp_path, 0, set(), now)
    assert (tmp_path / "v1" / "recent").exists()
    assert not (tmp_path / "v1" / "vieux").exists()


def test_eviction_fichier_ouvert(tmp_path: Path) -> None:
    now = time.time()
    publish(tmp_path, KEY, [1, 2])
    _set_used(tmp_path, KEY, g.RECENT_S + 60, now)
    r = g.CacheReader(tmp_path, KEY)
    entry = r.get(1)
    assert entry is not None
    os.utime(tmp_path / "v1" / KEY / "last_used", (now - g.RECENT_S - 60,) * 2)
    res = g.evict(tmp_path, 0, set(), now)
    if (tmp_path / "v1" / KEY).exists():
        assert res["errors"] >= 1
    del entry
    r.close()
    g.evict(tmp_path, 0, set(), now)
    assert not (tmp_path / "v1" / KEY).exists()


@pytest.mark.proc
def test_concurrent(tmp_path: Path) -> None:
    procs = [
        subprocess.Popen([sys.executable, str(WRITER), str(tmp_path), KEY, str(seed)])
        for seed in (1, 2)
    ]
    assert [p.wait(timeout=120) for p in procs] == [0, 0]
    assert len(segs(tmp_path)) == 2
    assert not list((tmp_path / "v1" / KEY).glob("tmp-*"))
    r = g.CacheReader(tmp_path, KEY)
    assert r.errors == 0 and len(r) == 200
    assert all(r.get(1000 + i) is not None for i in range(200))
    r.close()
