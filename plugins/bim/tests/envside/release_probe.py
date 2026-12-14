# SPDX-License-Identifier: MIT
"""Sonde de libération : références faibles sur l'arbre et le fichier IFC ; imprime un JSON."""

import gc
import json
import sys
import weakref

import ifcopenshell
from deskgate_bim import clash
from deskgate_bim.stages import Recorder

path = sys.argv[1]
clasher = clash.DeskgateClasher(1, lambda *a, **k: None, rec=Recorder(sampler_hz=0))
clasher.opened[path] = ifcopenshell.open(path)
clash_set = {
    "name": "sonde",
    "mode": "intersection",
    "tolerance": 0.002,
    "a": [{"file": path, "selector": "IfcWall"}],
    "b": [{"file": path, "selector": "IfcDuctSegment"}],
}
out: dict = {}
try:
    file_ref = weakref.ref(clasher.opened[path])
    clasher.process_clash_set(clash_set)
    tree_ref = weakref.ref(clasher.tree)
except TypeError as exc:
    print(json.dumps({"weakref_unsupported": str(exc)}))
    sys.exit(0)
out["clashes"] = len(clash_set["clashes"])
clash.release_detection(clasher, clash_set)
out["tree_alive"] = tree_ref() is not None
out["file_alive_after_detection"] = file_ref() is not None
out["clashes_after"] = len(clash_set["clashes"])
clash.release_ifc(clasher.opened)
gc.collect()
alive = file_ref()
out["file_alive"] = alive is not None
out["referrers"] = (
    sorted({type(r).__name__ for r in gc.get_referrers(alive)}) if alive is not None else []
)
print(json.dumps(out))
