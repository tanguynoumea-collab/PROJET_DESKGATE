# SPDX-License-Identifier: MIT
"""Sonde de triangulation : exécutée par `python -I` dans l'env bim ; imprime un JSON.

Arguments : chemin d'un IFC, dossier de sortie (magasins a à e).
"""

import json
import sys
from pathlib import Path

import ifcopenshell
import numpy as np
from deskgate_bim import meshstore, snapshots, triangulate

path, out = sys.argv[1], Path(sys.argv[2])


class Stats:
    def __init__(self) -> None:
        self.c: dict[str, int] = {}

    def count(self, counter: str, n: int = 1) -> None:
        self.c[counter] = self.c.get(counter, 0) + n


def writer(name: str) -> meshstore.MeshStoreWriter:
    return meshstore.MeshStoreWriter(
        out / name,
        ifcopenshell_version=ifcopenshell.version,
        geometry_settings=triangulate.GEOMETRY_SETTINGS,
    )


def read(name: str) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    with meshstore.MeshStore(out / name) as store:
        return {g: store[g] for g in store}


def same(x: dict, y: dict) -> bool:
    return set(x) == set(y) and all(
        np.array_equal(x[g][0], y[g][0]) and np.array_equal(x[g][1], y[g][1]) for g in x
    )


f1 = ifcopenshell.open(path)
f2 = ifcopenshell.open(path)
guids = sorted(
    e.GlobalId for e in [*f1.by_type("IfcWall"), *f1.by_type("IfcDuctSegment")] if e.Representation
)

wa = writer("a")
triangulate.triangulate_batch([f1], guids, wa, 1)
wa.close()
wb = writer("b")
triangulate.triangulate_batch([f1], guids, wb, 4)
wb.close()

stats_c = Stats()
wc = writer("c")
order = [f"s{i}" for i in range(len(guids))]
elements = {s: [g] for s, g in zip(order, guids, strict=True)}
snapshots.harvest_ordered(
    order,
    elements,
    lambda gs: triangulate.triangulate_batch([f1], gs, wc, 1, stats=stats_c),
    deadline=None,
    batch_size=1,
    growth=2,
)
wc.close()

stats_d = Stats()
wd = writer("d")
triangulate.triangulate_batch([f1, f2], guids, wd, 1, stats=stats_d)
wd.close()

we = writer("e")
raised = False
try:
    triangulate.triangulate_batch([f1], guids, we, 1, deadline=1.0, clock=lambda: 2.0)
except snapshots.OverBudget:
    raised = True
we.close(complete=False)

a, b, c, d = read("a"), read("b"), read("c"), read("d")
print(
    json.dumps(
        {
            "guids": len(guids),
            "stored": len(a),
            "same_threads": same(a, b),
            "same_batches": same(a, c),
            "same_two_files": same(a, d),
            "iterators_c": stats_c.c.get("triangulate_iterators", 0),
            "d_elements": wd.elements,
            "d_duplicates": wd.duplicates,
            "d_iterators": stats_d.c.get("triangulate_iterators", 0),
            "e_raised": raised,
            "e_elements": we.elements,
            "stats_meshes": stats_c.c.get("meshes", 0),
            "stats_iterators": stats_c.c.get("triangulate_iterators", 0),
        }
    )
)
