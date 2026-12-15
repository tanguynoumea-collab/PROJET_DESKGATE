# SPDX-License-Identifier: MIT
"""Écrivain de test du cache de géométrie : 200 entrées déterministes sur une clé donnée.

Usage : geomcache_writer.py <racine> <clé> <graine>. Code 0 si le segment est publié, 1 sinon.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np

SRC = Path(__file__).resolve().parents[2] / "src" / "deskgate_bim" / "geomcache.py"


def main(argv: list[str]) -> int:
    root, key, seed = Path(argv[1]), argv[2], int(argv[3])
    spec = importlib.util.spec_from_file_location("dg_geomcache_child", SRC)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["dg_geomcache_child"] = mod
    spec.loader.exec_module(mod)
    rng = np.random.default_rng(0)  # géométrie identique quelle que soit la graine
    writer = mod.CacheWriter(root, key)
    faces = np.array([[0, 1, 2], [0, 1, 3], [0, 2, 3], [1, 2, 3]], dtype="<i4")
    for i in range(200):
        verts = rng.random((4, 3)) + 2_600_000.0 + i
        writer.add(1000 + i, f"G{i:04d}", seed, f"n{i}", "IfcWall", "Body", verts, faces)
    return 0 if writer.close() else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
