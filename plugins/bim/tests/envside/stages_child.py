# SPDX-License-Identifier: MIT
"""Enfant de test de stages.py : alloue, libère et meurt dans une étape (stdlib seule).

Usage : python stages_child.py <dossier_sortie> <normal|crash>
"""

from __future__ import annotations

import gc
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src" / "deskgate_bim" / "stages.py"


def _load():
    spec = importlib.util.spec_from_file_location("dg_stages_child", SRC)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["dg_stages_child"] = mod
    spec.loader.exec_module(mod)
    return mod


def main() -> None:
    out = Path(sys.argv[1])
    mode = sys.argv[2]
    stages = _load()
    rec = stages.Recorder(jsonl_path=out / "stages.jsonl", sampler_hz=20)
    with rec.stage("base"):
        time.sleep(0.05)
    if mode == "crash":
        with rec.stage("fatal"):
            os._exit(3)
    with rec.stage("alloc"):
        buf = bytearray(200 * 1024 * 1024)
        buf[::4096] = b"\x01" * len(range(0, len(buf), 4096))
        time.sleep(0.3)
    with rec.stage("free"):
        del buf
        gc.collect()
        time.sleep(0.2)
    with rec.stage("small"):
        small = bytearray(10 * 1024 * 1024)
        time.sleep(0.1)
        del small
    rec.close()
    (out / "summary.json").write_text(json.dumps(rec.summary()), encoding="utf-8")


if __name__ == "__main__":
    main()
