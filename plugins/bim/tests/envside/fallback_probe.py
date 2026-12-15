# SPDX-License-Identifier: MIT
"""Sonde des replis globaux d'images, exécutée par `python -I` dans l'environnement du plugin.

Monkeypatch et fichiers synthétiques : aucun crochet de panne de production. Imprime un seul
objet JSON : un résultat par scénario (compteurs, avertissements, état des fichiers).
"""

import json
import os
import shutil
import sys
import tempfile
import types
import uuid
from pathlib import Path

from deskgate_bim import bcfdoc, clash, detection, stages
from deskgate_bim.params import parse_params

sys.stderr.reconfigure(encoding="utf-8")

PARAMS = {
    "ifc_a": "C:/x/a.ifc",
    "selector_a": "IfcWall",
    "selector_b": "IfcDuctSegment",
    "mode": "hard",
    "tolerance": 0.002,
    "bcf": True,
}


class _Sortie(Exception):
    """Remplace `os._exit` : la sonde reprend la main."""


class Ctx:
    def __init__(self, work: Path, ctrl: Path) -> None:
        self.work_dir = str(work)
        self.control_dir = str(ctrl)
        self.settings: dict = {}
        self.deadline = None
        self.artifacts: list = []

    def log(self, msg: str) -> None:
        print(msg, file=sys.stderr)

    def artifact(self, path: str, kind: str) -> None:
        self.artifacts.append((kind, path))

    def progress(self, pct: float, message: str = "") -> None:
        pass


def _pair(i: int) -> dict:
    return {
        "a_global_id": f"0A{i:020d}",
        "b_global_id": f"0B{i:020d}",
        "a_ifc_class": "IfcWall",
        "b_ifc_class": "IfcDuctSegment",
        "a_name": f"Mur{i}",
        "b_name": f"Gaine{i}",
        "type": "pierce",
        "distance": 0.2,
        "p1": [float(i), 0.0, 0.0],
        "p2": [float(i), 0.1, 0.0],
    }


def _groups() -> list:
    out = []
    for i in range(3):
        gid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"deskgate-test/fallback/{i}"))
        pair = _pair(i)
        out.append({"id": gid, "centre": [float(i), 0.05, 0.0], "count": 1, "clashes": [pair]})
    return out


def _doc(groups: list) -> dict:
    doc = bcfdoc.build_doc(
        groups,
        project="P",
        author="deskgate",
        created_at="2026-10-21T10:00:00Z",
        mode="hard",
        threshold=0.002,
    )
    bcfdoc.check_document(doc)
    return doc


def _harvest(chosen: list, *, error: str | None, capped: list) -> dict:
    return {
        "schema": 1,
        "chosen": chosen,
        "capped": capped,
        "failed": {},
        "over_budget": [],
        "failed_elements": {},
        "breaker": False,
        "meshes": [],
        "budget_used_s": 0.0,
        "error": error,
        "progress_pct": 93.0,
    }


class Scene:
    def __init__(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="dg-fallback-"))
        self.work = self.root / "work"
        self.ctrl = self.root / "ctrl"
        self.work.mkdir()
        self.ctrl.mkdir()
        self.ctx = Ctx(self.work, self.ctrl)
        self.p = parse_params(PARAMS)
        self.groups = _groups()
        self.doc = _doc(self.groups)
        self.warnings: list = []
        self.details: list = []
        self.warn = clash._warner(self.warnings, self.details, self.ctx)
        self.rec = stages.Recorder(jsonl_path=self.work / "stages.jsonl", sampler_hz=0)
        self.progress = clash._Progress(self.ctx)

    def pngs(self) -> int:
        d = self.work / "snapshots"
        return len(list(d.glob("*.png"))) if d.is_dir() else 0

    def report(self, counts: dict, **extra: object) -> dict:
        self.rec.close(write_close=False)
        out = {"counts": counts, "warnings": list(self.warnings), "pngs": self.pngs()}
        out.update(extra)
        shutil.rmtree(self.root, ignore_errors=True)
        return out


def _write(path: Path, obj: object) -> None:
    path.write_text(json.dumps(obj), encoding="utf-8")


def _child(s: Scene) -> dict:
    return clash._child_snapshots(s.p, s.ctx, s.work, s.doc, s.warn, s.progress, s.rec, False, 0)


def harvest_en_erreur() -> dict:
    s = Scene()
    guids = [t["guid"] for t in s.doc["topics"]]
    _write(
        s.ctrl / clash.DETECT_FILES["harvest"],
        _harvest([], error="MemoryError", capped=[guids[2]]),
    )
    return s.report(_child(s))


def rendu_qui_leve() -> dict:
    s = Scene()
    guids = [t["guid"] for t in s.doc["topics"]]
    _write(s.ctrl / clash.DETECT_FILES["harvest"], _harvest(guids, error=None, capped=[]))
    saved = clash.render_phase

    def boom(*args: object, **kwargs: object) -> dict:
        raise MemoryError

    clash.render_phase = boom
    try:
        counts = _child(s)
    finally:
        clash.render_phase = saved
    return s.report(counts)


def triangulation_inline_qui_leve() -> dict:
    s = Scene()
    saved = (clash.triangulate_phase, clash.release_ifc)
    calls: list = []

    def boom(*args: object, **kwargs: object) -> object:
        raise MemoryError

    clash.triangulate_phase = boom
    clash.release_ifc = lambda opened: calls.append(1)
    try:
        counts = clash._render_snapshots(
            s.p, s.ctx, {"x": object()}, 1, s.doc, s.groups, s.warn, s.progress, s.rec
        )
    finally:
        clash.triangulate_phase, clash.release_ifc = saved
    return s.report(counts, release_calls=len(calls))


def panne_apres_reprise(variant: str) -> dict:
    s = Scene()
    inp = s.ctrl / clash.DETECT_FILES["input"]
    _write(
        inp,
        {
            "schema": 1,
            "params": PARAMS,
            "settings": {},
            "work_dir": str(s.work),
            "control_dir": str(s.ctrl),
            "sampler_hz": 0,
            "last_pct": 0,
            "fault": None,
            "task_deadline_unix": None,
        },
    )
    det = types.SimpleNamespace(
        groups=s.groups, opened={}, total=3, truncated=False, threads=1, cache=None, data={}
    )

    def boom(*args: object, **kwargs: object) -> None:
        raise OSError("disque")

    def sortie(code: int) -> None:
        raise _Sortie(code)

    saved = (
        clash.detect_phase,
        clash.prepare_post,
        detection._triangulate,
        detection.ChildCtx.progress,
        os._exit,
    )
    clash.detect_phase = lambda *a, **k: det
    clash.prepare_post = lambda *a, **k: s.doc
    if variant == "harvest":
        detection._triangulate = boom
    else:
        real = detection.ChildCtx.progress

        def progress(self: object, pct: float, message: str = "") -> None:
            if pct >= 93:
                raise OSError("disque")
            real(self, pct, message)  # type: ignore[arg-type]

        detection.ChildCtx.progress = progress  # type: ignore[method-assign]
    os._exit = sortie  # type: ignore[assignment]
    code = None
    try:
        try:
            detection.main(["--input", str(inp)])
        except _Sortie as exc:
            code = exc.args[0]
    finally:
        (
            clash.detect_phase,
            clash.prepare_post,
            detection._triangulate,
            detection.ChildCtx.progress,
            os._exit,
        ) = saved
    result = json.loads((s.ctrl / clash.DETECT_FILES["result"]).read_text(encoding="utf-8"))
    harv = json.loads((s.ctrl / clash.DETECT_FILES["harvest"]).read_text(encoding="utf-8"))
    return s.report(
        _child(s), exit_code=code, result_ok=result.get("ok"), harvest_error=harv.get("error")
    )


def main() -> None:
    out = {
        "harvest_en_erreur": harvest_en_erreur(),
        "rendu_qui_leve": rendu_qui_leve(),
        "triangulation_inline": triangulation_inline_qui_leve(),
        "apres_reprise_harvest": panne_apres_reprise("harvest"),
        "apres_reprise_progress": panne_apres_reprise("progress"),
    }
    print(json.dumps(out))


main()
