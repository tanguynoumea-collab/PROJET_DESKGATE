# SPDX-License-Identifier: MIT
# pyright: basic, reportMissingImports=false
"""Rejeu du seul post-traitement d'un job ifc.clash, sans détection, sans runner ni n8n.

Non packagé : exécuté par l'interpréteur de l'env du plugin (`python replay_post.py ...`). Lit
`input.json` et `clashes.json` d'un dossier de tâche, rouvre les IFC, reconstruit les groupes puis
appelle la même fonction `postprocess` que le job réel (aucun code recopié). Le dossier de la tâche
source n'est jamais modifié : tout s'écrit dans `--out`.

Usage :
    replay_post.py --task-dir <dossier de tâche> --out <dossier> [--bcf-exe <deskgate-bcf.exe>]
                   [--group-radius R] [--sample-hz 10]

Codes de sortie : 0 succès, 1 erreur de calcul (`timings.json` écrit quand même), 2 usage.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from deskgate_bim import clash, grouping
from deskgate_bim.params import ClashError
from deskgate_bim.stages import Recorder


class ReplayCtx:
    """Faux contexte du SDK : ce que `postprocess` lit (settings, work_dir, log, artifact)."""

    def __init__(self, settings: dict[str, Any], work_dir: Path, params: dict[str, Any]) -> None:
        self.settings = settings
        self.work_dir = str(work_dir)
        self.params = params
        self.artifacts: list[tuple[str, str]] = []

    def log(self, message: str) -> None:
        print(message, file=sys.stderr)

    def artifact(self, path: str, kind: str) -> None:
        self.artifacts.append((str(path), kind))

    def progress(self, *_args: Any, **_kwargs: Any) -> None:
        return None


def _usage(message: str) -> int:
    print(f"Erreur d'usage : {message}", file=sys.stderr)
    return 2


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Rejeu du post-traitement d'ifc.clash")
    ap.add_argument("--task-dir", required=True, help="dossier de la tâche source (lecture seule)")
    ap.add_argument("--out", required=True, help="dossier de sortie, vide ou absent")
    ap.add_argument("--input", help="entrée du worker ; défaut : <tâche>/input.json")
    ap.add_argument("--bcf-exe", help="deskgate-bcf.exe, remplace settings.bcf_executable")
    ap.add_argument(
        "--group-radius", type=float, help="rayon de regroupement imposé (0 = 1/conflit)"
    )
    ap.add_argument("--sample-hz", type=float, default=10.0, help="fréquence d'échantillonnage")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    task = Path(args.task_dir).resolve()
    out = Path(args.out).resolve()
    if task == out:
        return _usage("--out doit être distinct de --task-dir")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        return _usage("--out doit être vide ou absent")
    try:
        input_path = Path(args.input) if args.input else task / "input.json"
        source = json.loads(input_path.read_text(encoding="utf-8"))
        clashes = json.loads((task / "clashes.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return _usage(f"dossier de tâche illisible ({type(exc).__name__})")
    out.mkdir(parents=True, exist_ok=True)

    raw: dict[str, Any] = dict(source["params"])
    if args.group_radius is not None:
        raw["group_radius"] = args.group_radius
    settings: dict[str, Any] = dict(source.get("settings") or {})
    if args.bcf_exe:
        settings["bcf_executable"] = args.bcf_exe

    rec = Recorder(jsonl_path=out / "stages.jsonl", sampler_hz=args.sample_hz)
    warnings: list[str] = []
    details: list[dict[str, Any]] = []
    topics = 0
    code = 0
    radius: Any = None
    try:
        p = clash.parse_params(raw)
        radius = p.group_radius
        with rec.stage("open"):
            opened: dict[str, Any] = {}
            for path in (p.ifc_a, p.ifc_b):
                if path and path not in opened:
                    opened[path] = clash._open(path)
        with rec.stage("regroup"):
            pairs = [c for g in clashes["groups"] for c in g["clashes"]]
            pairs.sort(key=grouping.sort_key)
            groups = grouping.build_groups(pairs, p.group_radius, p.mode, p.threshold)
        ctx = ReplayCtx(settings, out, raw)
        if groups:
            topics = clash.postprocess(
                p,
                ctx,
                opened,
                clash.resolve_threads(p, settings),
                groups,
                warnings,
                details,
                lambda *a, **k: None,
                rec,
            )
    except ClashError as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        code = 1
    finally:
        rec.close()
        report = {
            "timings": rec.summary(),
            "bcf_topics": topics,
            "warnings": warnings,
            "group_radius": radius,
        }
        text = json.dumps(report, ensure_ascii=False, allow_nan=False)
        (out / "timings.json").write_text(text, encoding="utf-8")
    print(text)
    return code


if __name__ == "__main__":
    sys.exit(main())
