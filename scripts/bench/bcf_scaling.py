# SPDX-License-Identifier: MIT
"""Banc du coût d'écriture du BCF par sujet : durée et pic mémoire selon le nombre de sujets N.

Prend un `bcf-input.json` réel, le tronque ou le duplique à N sujets (GUID déterministes), lance
`deskgate-bcf write` en sous-processus dans un Job Object par exécution, répète, prend la médiane et
ajuste `t(N) = a + b*N`. Une taille est profilée par cProfile, lancé en sous-processus : ce banc
n'importe jamais `bcf`, `deskgate_bcf` ni `deskgate_bim` (frontière GPL, règle 10).

Usage (environnement de dev) :
    uv run python scripts/bench/bcf_scaling.py --input <bcf-input.json> \
        --bcf-exe <deskgate-bcf.exe> --out <dossier> [--sizes 50,100,...] [--passes 3] \
        [--profile-at 400] [--no-snapshots]
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import os
import pstats
import shutil
import statistics
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any

from deskgate.core.env import build_env
from deskgate.jobobject import create_job, spawn_in_job

MIB = 1024 * 1024
DEFAULT_SIZES = "50,100,200,400,800,1600,3200"
SUPERLINEAR_K = 1.15


def finite(x: float | None) -> float | None:
    """Valeur finie ou `None` (le JSON de sortie interdit NaN et l'infini)."""
    if x is None or not math.isfinite(x):
        return None
    return float(x)


def prepare(doc: dict[str, Any], input_path: Path, base: Path, *, snapshots: bool) -> None:
    """Copie les PNG référencés (même chemin relatif) ou retire les `snapshots`."""
    base.mkdir(parents=True, exist_ok=True)
    for topic in doc.get("topics", []):
        snaps = topic.get("snapshots")
        if not snapshots:
            topic.pop("snapshots", None)
            continue
        if not isinstance(snaps, dict):
            continue
        for rel in snaps.values():
            src = input_path.parent / rel
            dst = base / rel
            if src.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)


def make_doc(doc: dict[str, Any], n: int) -> dict[str, Any]:
    """Document à N sujets : sujets source puis copies à GUID déterministes (uuid5)."""
    topics = doc["topics"]
    if not topics:
        raise ValueError("document sans sujet")
    out = {k: copy.deepcopy(v) for k, v in doc.items() if k != "topics"}
    new: list[dict[str, Any]] = []
    for i in range(n):
        if i < len(topics):
            new.append(copy.deepcopy(topics[i]))
        else:
            src = topics[i % len(topics)]
            t = copy.deepcopy(src)
            t["guid"] = str(uuid.uuid5(uuid.UUID(src["guid"]), f"bench-{i}"))
            new.append(t)
    out["topics"] = new
    return out


def dump(doc: dict[str, Any], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def run_once(
    exe: str,
    n: int,
    pass_no: int,
    out: Path,
    timeout_s: float,
    *,
    extra_argv: list[str] | None = None,
) -> dict[str, Any]:
    """Une écriture dans un Job neuf : durée, pic du Job, taille du BCF, statut."""
    base = out / "base"
    dst = base / f"out-{n}-{pass_no}.bcf"
    argv = [exe, "write", "--input", str(base / f"input-{n}.json"), "--output", str(dst)]
    if extra_argv is not None:
        argv = extra_argv
    (out / "logs").mkdir(parents=True, exist_ok=True)
    job = create_job(None)
    status = "ok"
    try:
        t0 = time.perf_counter()
        proc = spawn_in_job(
            job,
            argv,
            cwd=str(base),
            log_path=str(out / "logs" / f"{n}-{pass_no}.log"),
            env=build_env(os.environ),
        )
        try:
            code = proc.wait(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            job.terminate(1)
            proc.wait()
            code = None
            status = "timeout"
        seconds = time.perf_counter() - t0
        peak_mb = round(job.peak_memory() / MIB)
    finally:
        job.close()
    if status == "ok" and code != 0:
        status = f"error:{code}"
    kb = round(dst.stat().st_size / 1024) if dst.is_file() else 0
    dst.unlink(missing_ok=True)
    return {"seconds": seconds, "peak_job_mb": peak_mb, "bcf_kb": kb, "status": status}


def fit(points: list[dict[str, Any]]) -> dict[str, Any]:
    """Moindres carrés t = a + b*N sur les médianes, exposant k de log t contre log N (N >= 100)."""
    pts = [(float(p["n"]), float(p["seconds_median"])) for p in points if p.get("seconds_median")]
    res: dict[str, Any] = {
        "a_s": None,
        "b_ms_per_topic": None,
        "exponent_k": None,
        "superlinear": None,
    }
    if len(pts) >= 2:
        mx = statistics.fmean(x for x, _ in pts)
        my = statistics.fmean(y for _, y in pts)
        sxx = sum((x - mx) ** 2 for x, _ in pts)
        if sxx > 0:
            b = sum((x - mx) * (y - my) for x, y in pts) / sxx
            res["b_ms_per_topic"] = finite(b * 1000)
            res["a_s"] = finite(my - b * mx)
    lp = [(math.log(x), math.log(y)) for x, y in pts if x >= 100 and y > 0]
    if len(lp) < 2:
        lp = [(math.log(x), math.log(y)) for x, y in pts if x > 0 and y > 0]
    if len(lp) >= 2:
        mx = statistics.fmean(x for x, _ in lp)
        my = statistics.fmean(y for _, y in lp)
        sxx = sum((x - mx) ** 2 for x, _ in lp)
        if sxx > 0:
            k = finite(sum((x - mx) * (y - my) for x, y in lp) / sxx)
            res["exponent_k"] = k
            res["superlinear"] = None if k is None else k > SUPERLINEAR_K
    return res


def profile(
    exe: str, n: int, out: Path, timeout_s: float, notes: list[str]
) -> dict[str, Any] | None:
    """Profil cProfile en sous-processus (python voisin de deskgate-bcf) : top 15."""
    py = Path(exe).parent / "python.exe"
    if not py.is_file():
        notes.append("profil indisponible : interpréteur voisin de deskgate-bcf introuvable")
        return None
    base = out / "base"
    prof = out / f"profile-{n}.prof"
    argv = [
        str(py),
        "-m",
        "cProfile",
        "-o",
        str(prof),
        "-m",
        "deskgate_bcf.cli",
        "write",
        "--input",
        str(base / f"input-{n}.json"),
        "--output",
        str(base / f"out-{n}-prof.bcf"),
    ]
    r = run_once(exe, n, 0, out, timeout_s, extra_argv=argv)
    (base / f"out-{n}-prof.bcf").unlink(missing_ok=True)
    if r["status"] != "ok" or not prof.is_file():
        notes.append(f"profil indisponible : statut {r['status']}")
        return None
    stats = pstats.Stats(str(prof))
    stats.sort_stats("cumulative")
    top: list[dict[str, Any]] = []
    for key in stats.fcn_list[:15]:  # type: ignore[attr-defined]
        file, _line, name = key
        _cc, nc, tt, ct, _callers = stats.stats[key]  # type: ignore[attr-defined]
        top.append(
            {
                "function": name,
                "file": Path(file).name,
                "cumtime_s": finite(ct),
                "tottime_s": finite(tt),
                "ncalls": nc,
            }
        )
    prof.unlink(missing_ok=True)
    return {"n": n, "top": top}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--input", required=True)
    ap.add_argument("--bcf-exe", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sizes", default=DEFAULT_SIZES)
    ap.add_argument("--passes", type=int, default=3)
    ap.add_argument("--profile-at", type=int, default=400)
    ap.add_argument("--no-snapshots", action="store_true")
    ap.add_argument("--timeout-s", type=float, default=3600)
    args = ap.parse_args(argv)

    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    input_path = Path(args.input).resolve()
    exe = str(Path(args.bcf_exe).resolve())
    doc = json.loads(input_path.read_text(encoding="utf-8"))
    base = out / "base"
    snapshots = not args.no_snapshots
    prepare(doc, input_path, base, snapshots=snapshots)
    sizes = sorted({int(s) for s in args.sizes.split(",") if s.strip()})
    if args.profile_at and args.profile_at not in sizes:
        sizes_docs = [*sizes, args.profile_at]
    else:
        sizes_docs = sizes
    for n in sizes_docs:
        dump(make_doc(doc, n), base / f"input-{n}.json")

    notes: list[str] = []
    points: list[dict[str, Any]] = []
    for n in sizes:
        runs = [run_once(exe, n, p, out, args.timeout_s) for p in range(1, args.passes + 1)]
        bad = [r["status"] for r in runs if r["status"] != "ok"]
        good = [r for r in runs if r["status"] == "ok"]
        status = "ok" if not bad else bad[0]
        point: dict[str, Any] = {
            "n": n,
            "seconds_median": None,
            "seconds_all": [round(r["seconds"], 4) for r in runs],
            "peak_job_mb_median": None,
            "ms_per_topic": None,
            "bcf_kb": good[-1]["bcf_kb"] if good else 0,
            "status": status,
        }
        if good:
            med = statistics.median(r["seconds"] for r in good)
            point["seconds_median"] = round(med, 4)
            point["peak_job_mb_median"] = statistics.median(r["peak_job_mb"] for r in good)
            point["ms_per_topic"] = round(med * 1000 / n, 3)
        points.append(point)

    prof = None
    if args.profile_at:
        prof = profile(exe, args.profile_at, out, args.timeout_s, notes)
    result = {
        "schema": 1,
        "source_topics": len(doc["topics"]),
        "snapshots": snapshots,
        "passes": args.passes,
        "points": points,
        "fit": fit([p for p in points if p["status"] == "ok"]),
        "profile": prof,
        "notes": notes,
    }
    (out / "bcf-scaling.json").write_text(
        json.dumps(result, ensure_ascii=False, allow_nan=False, indent=1) + "\n", encoding="utf-8"
    )
    print(json.dumps({"points": len(points), "fit": result["fit"]}, allow_nan=False))
    return 0 if all(p["status"] == "ok" for p in points) else 1


if __name__ == "__main__":
    sys.exit(main())
