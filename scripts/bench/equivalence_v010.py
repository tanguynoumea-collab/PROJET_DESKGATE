# SPDX-License-Identifier: MIT
"""OBSOLÈTE depuis la phase 7 (sorties volontairement différentes, voir README).

Preuve d'équivalence : le code courant se comporte comme le tag v0.1.0.

Extrait `plugins/bim/src` du tag (`git archive`, lecture seule), puis rejoue quatre scènes
synthétiques deux fois sous le pilote `run_in_job.py worker` : avec le code courant (`head`) et
avec les sources du tag placées en tête de `sys.path` (`tag`). Compare `clashes.json`,
`bcf-input.json`, les images, les membres de `conflits.bcf`, `data` et `summary` (le seul écart
permis est la clé `timings`, absente du tag).

Usage :
    equivalence_v010.py --out <dossier hors dépôt> --python <python de l'env bim> \
        --bcf-exe <deskgate-bcf.exe> [--tag v0.1.0]

Code de sortie : 0 si les quatre cas sont identiques, 1 sinon, 2 en cas d'échec technique.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
DRIVER = REPO / "scripts" / "bench" / "run_in_job.py"
SYNTH = REPO / "plugins" / "bim" / "tests" / "envside" / "ifc_synth.py"
CREATED = "2026-10-21T10:00:00Z"


def _run(argv: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603  argv en liste, sans shell
        argv,
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=3600,
        check=False,
    )


def extract_tag(tag: str, out: Path) -> Path:
    git = shutil.which("git")
    if git is None:
        raise RuntimeError("git absent du PATH")
    archive = out / "tag.zip"
    r = _run([git, "archive", "--format=zip", "-o", str(archive), tag, "plugins/bim/src"], cwd=REPO)
    if r.returncode != 0:
        raise RuntimeError(f"git archive a échoué : {r.stderr[-500:]}")
    with zipfile.ZipFile(archive) as z:
        z.extractall(out / "tag")
    src = out / "tag" / "plugins" / "bim" / "src"
    if not (src / "deskgate_bim" / "clash.py").is_file():
        raise RuntimeError("sources du tag introuvables")
    return src


def cases(scenes: Path, bcf_exe: str) -> dict[str, tuple[dict[str, Any], dict[str, Any]]]:
    base: dict[str, Any] = {
        "selector_a": "IfcWall",
        "selector_b": "IfcDuctSegment",
        "mode": "hard",
        "tolerance": 0.002,
        "bcf": True,
        "created_at": CREATED,
    }

    def p(scene: str, **extra: Any) -> dict[str, Any]:
        return {**base, "ifc_a": str(scenes / scene), **extra}

    settings = {"bcf_executable": bcf_exe}
    return {
        "mur_gaine": (p("mur_gaine.ifc"), settings),
        "cinq_gaines_r3": (p("cinq_gaines.ifc", group_radius=3.0), settings),
        "contexte": (p("contexte.ifc"), settings),
        "mille_r4": (
            p("mille_conflits.ifc", selector_a="IfcSlab", group_radius=4.0),
            settings,
        ),
    }


def drive(python: str, params: dict[str, Any], settings: dict[str, Any], out: Path, *tag_src: Path):
    out.mkdir(parents=True, exist_ok=True)
    (out / "params.json").write_text(json.dumps(params), encoding="utf-8")
    (out / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
    argv = [
        sys.executable,
        str(DRIVER),
        "worker",
        "--python",
        python,
        "--params",
        str(out / "params.json"),
        "--settings",
        str(out / "settings.json"),
        "--out",
        str(out / "run"),
        "--memory-mb",
        "0",
        "--timeout-s",
        "600",
        "--label",
        out.name,
    ]
    for src in tag_src:
        argv += ["--sys-path", str(src)]
    r = _run(argv)
    if r.returncode != 0:
        raise RuntimeError(f"pilote en échec : {r.stderr[-500:]}")
    run = json.loads((out / "run" / "run.json").read_text(encoding="utf-8"))
    return run, out / "run" / "work"


def _bytes(path: Path) -> bytes | None:
    return path.read_bytes() if path.is_file() else None


def _members(path: Path) -> dict[str, bytes]:
    if not path.is_file():
        return {}
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n) for n in z.namelist()}


def compare(head: Path, tag: Path) -> list[str]:
    diffs: list[str] = []
    for name in ("clashes.json", "bcf-input.json"):
        if _bytes(head / name) != _bytes(tag / name):
            diffs.append(f"{name} différent")
    pngs_h = {p.name: p.read_bytes() for p in (head / "snapshots").glob("*.png")}
    pngs_t = {p.name: p.read_bytes() for p in (tag / "snapshots").glob("*.png")}
    if pngs_h.keys() != pngs_t.keys():
        diffs.append("noms des images différents")
    elif pngs_h != pngs_t:
        diffs.append("octets des images différents")
    if _members(head / "conflits.bcf") != _members(tag / "conflits.bcf"):
        diffs.append("membres de conflits.bcf différents")
    res_h = json.loads((head / "result.json").read_text(encoding="utf-8"))
    res_t = json.loads((tag / "result.json").read_text(encoding="utf-8"))
    if res_h.get("data") != res_t.get("data"):
        diffs.append("data différent")
    sum_h, sum_t = res_h.get("summary", {}), res_t.get("summary", {})
    if "timings" in sum_t:
        diffs.append("le run tag porte timings : masquage du paquet installé en échec")
    if set(sum_h) - set(sum_t) != {"timings"} or set(sum_t) - set(sum_h):
        diffs.append("clés de summary différentes hors timings")
    for k in set(sum_h) & set(sum_t):
        if sum_h[k] != sum_t[k]:
            diffs.append(f"summary.{k} différent")
    return diffs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Équivalence HEAD contre le tag v0.1.0")
    ap.add_argument("--out", required=True, help="dossier de travail, hors dépôt")
    ap.add_argument("--python", required=True, help="interpréteur de l'env bim")
    ap.add_argument("--bcf-exe", required=True, help="deskgate-bcf.exe")
    ap.add_argument("--tag", default="v0.1.0")
    args = ap.parse_args(argv)
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    try:
        tag_src = extract_tag(args.tag, out)
        r = _run([args.python, "-I", str(SYNTH), str(out / "scenes")])
        if r.returncode != 0:
            raise RuntimeError(f"scènes en échec : {r.stderr[-500:]}")
        report: dict[str, Any] = {"tag": args.tag, "head": None, "cases": {}}
        git = shutil.which("git")
        if git:
            report["head"] = _run([git, "rev-parse", "HEAD"], cwd=REPO).stdout.strip()
        for name, (params, settings) in cases(out / "scenes", args.bcf_exe).items():
            run_h, work_h = drive(args.python, params, settings, out / name / "head")
            run_t, work_t = drive(args.python, params, settings, out / name / "tag", tag_src)
            diffs: list[str] = []
            if run_h["status"] != "ok" or run_t["status"] != "ok":
                diffs.append(f"statuts : head={run_h['status']} tag={run_t['status']}")
            else:
                diffs = compare(work_h, work_t)
            report["cases"][name] = {"identique": not diffs, "differences": diffs}
    except (RuntimeError, OSError, ValueError) as exc:
        print(f"Échec technique : {exc}", file=sys.stderr)
        return 2
    (out / "equivalence.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if all(c["identique"] for c in report["cases"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
