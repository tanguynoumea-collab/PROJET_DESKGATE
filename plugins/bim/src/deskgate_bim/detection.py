# SPDX-License-Identifier: MIT
"""Enfant de détection : `python -m deskgate_bim.detection --input <detect-input.json>`.

Tout ce qui a besoin des IFC (ouverture, détection, préparation, clashes.json, titres, document
BCF, triangulation vers le magasin de maillages) tourne ici, puis le processus s'arrête par
`os._exit(0)` : la mémoire engagée revient au système avant le rendu des images, qui reste dans
le worker. Aucun import du cœur ; les fichiers de dialogue (`clash.DETECT_FILES`) sont écrits
dans le dossier de contrôle privé de la tâche (`control_dir`, hors partage) ;
`stages.jsonl` et `events.jsonl` restent dans le dossier de travail.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from contextlib import suppress
from pathlib import Path
from typing import Any, NoReturn

from . import clash
from .params import ClashError, parse_params
from .stages import Recorder

write_json = clash.write_json


class ChildCtx:
    """Surface du Ctx du SDK pour la détection ; le parent déclare les artefacts."""

    def __init__(
        self,
        work_dir: str,
        settings: dict[str, Any],
        params: dict[str, Any],
        *,
        control_dir: str | None = None,
        deadline: float | None = None,
    ) -> None:
        self.work_dir = work_dir
        self.deadline = deadline
        self.control_dir = control_dir or work_dir
        self.settings = settings
        self.params = params
        self.artifacts: list[dict[str, str]] = []
        self._events = open(  # noqa: SIM115  fermé par close()
            os.path.join(work_dir, "events.jsonl"), "ab", buffering=0
        )

    def log(self, msg: str) -> None:
        print(f"[{time.strftime('%H:%M:%S')}] {msg}", file=sys.stderr, flush=True)

    def progress(self, pct: float, message: str = "") -> None:
        line = json.dumps(
            {"type": "progress", "pct": float(pct), "message": str(message)},
            ensure_ascii=False,
            allow_nan=False,
        )
        self._events.write((line + "\n").encode("utf-8"))

    def artifact(self, path: str, kind: str) -> None:
        self.artifacts.append({"kind": kind, "path": str(path)})

    def close(self) -> None:
        with suppress(OSError):
            self._events.close()


def _failure(code: str, message: str) -> dict[str, Any]:
    return {"schema": 1, "ok": False, "error": {"type": code, "message": message}}


def main(argv: list[str]) -> NoReturn:
    parser = argparse.ArgumentParser(prog="deskgate_bim.detection")
    parser.add_argument("--input", required=True)
    inp = json.loads(Path(parser.parse_args(argv).input).read_text(encoding="utf-8"))
    work = Path(inp["work_dir"])
    private = Path(inp.get("control_dir") or inp["work_dir"])
    raw_deadline = inp.get("task_deadline_unix")
    deadline = (
        float(raw_deadline)
        if isinstance(raw_deadline, int | float) and not isinstance(raw_deadline, bool)
        else None
    )
    ctx = ChildCtx(
        str(work), inp["settings"], inp["params"], control_dir=str(private), deadline=deadline
    )
    files = clash.DETECT_FILES
    write_json(
        private / files["pid"],
        {
            "pid": os.getpid(),
            "parent_pid": os.getppid(),
            "openblas_threads": os.environ.get("OPENBLAS_NUM_THREADS"),
        },
    )
    fault = inp.get("fault")
    if fault == "hang":
        time.sleep(3600)
    elif fault == "exit_before_result":
        os._exit(17)
    rec = Recorder(
        jsonl_path=work / clash.STAGES_FILE,
        sampler_hz=inp["sampler_hz"],
        line_extra={"proc": "detection"},
    )
    progress = clash._Progress(ctx)
    progress.last_pct = float(inp["last_pct"])
    try:
        p = parse_params(inp["params"])
        clash.read_settings(ctx.settings)
        warnings: list[str] = []
        details: list[dict[str, Any]] = []
        warn = clash._warner(warnings, details, ctx)
        det = clash.detect_phase(p, ctx, rec, progress, warnings, details)
        doc: dict[str, Any] | None = None
        if p.bcf and det.groups:
            doc = clash.prepare_post(p, ctx, det.opened, det.groups, warn, progress, rec)
            write_json(private / files["doc"], doc)
        write_json(
            private / files["result"],
            {
                "schema": 1,
                "ok": True,
                "warnings": warnings,
                "warning_details": details,
                "total": det.total,
                "truncated": det.truncated,
                "artifacts": ctx.artifacts,
                "doc": doc is not None,
                "progress_pct": progress.last_pct,
            },
            atomic=True,
        )
        if fault == "exit_after_result":
            os._exit(18)
        if doc is not None and p.snapshots:
            # Après le point de reprise : jamais d'échec du résultat, le parent livre sans images.
            try:
                progress(93, "rendu des images", force=True)
                _triangulate(p, ctx, det, doc, rec, progress, private / files["harvest"])
            except Exception as exc:  # y compris MemoryError
                ctx.log(
                    f"Préparation des images interrompue après le point de reprise : "
                    f"{type(exc).__name__}."
                )
                with suppress(Exception):
                    write_json(
                        private / files["harvest"],
                        {
                            "schema": 1,
                            "error": type(exc).__name__,
                            "chosen": [],
                            "capped": [],
                            "failed": {},
                            "over_budget": [],
                            "failed_elements": {},
                            "breaker": False,
                            "meshes": [],
                            "budget_used_s": 0.0,
                            "progress_pct": progress.last_pct,
                        },
                        atomic=True,
                    )
    except ClashError as exc:
        write_json(private / files["result"], _failure(exc.error_code, str(exc)), atomic=True)
    except MemoryError:
        write_json(private / files["result"], _failure("memory", clash.MEMORY_MESSAGE), atomic=True)
    except Exception as exc:
        message = f"{type(exc).__name__} : {exc}"[:2000]
        write_json(private / files["result"], _failure("detection_failed", message), atomic=True)
    finally:
        rec.close(write_close=False)
        with suppress(Exception):
            write_json(private / files["timings"], rec.summary())
        ctx.close()
        with suppress(Exception):
            sys.stdout.flush()
            sys.stderr.flush()
    os._exit(0)


def _triangulate(
    p: Any,
    ctx: ChildCtx,
    det: clash.Detected,
    doc: dict[str, Any],
    rec: Recorder,
    progress: clash._Progress,
    dest: Path,
) -> None:
    """Triangulation unique ; une panne y est transmise au parent, qui la traite comme l'inline."""
    out: dict[str, Any] = {
        "schema": 1,
        "chosen": [],
        "capped": [],
        "failed": {},
        "over_budget": [],
        "failed_elements": {},
        "breaker": False,
        "meshes": [],
        "budget_used_s": 0.0,
        "error": None,
    }
    try:
        prepared = clash.triangulate_phase(
            p, ctx, det.opened, det.threads, doc, det.groups, rec, det.cache
        )
    except Exception as exc:  # y compris MemoryError : une image ne fait jamais échouer le job
        out["error"] = type(exc).__name__
        with suppress(Exception):
            out["chosen"], out["capped"] = clash._plan(p, det.groups)
    else:
        got = prepared.got
        out.update(
            chosen=prepared.chosen,
            capped=prepared.capped,
            failed=got.failed,
            over_budget=got.over_budget,
            failed_elements=got.failed_elements,
            breaker=got.breaker,
            meshes=sorted(got.meshes),
            budget_used_s=prepared.budget_used_s,
        )
    out["progress_pct"] = progress.last_pct
    write_json(dest, out, atomic=True)


if __name__ == "__main__":
    main(sys.argv[1:])
