# SPDX-License-Identifier: MIT
# pyright: basic, reportMissingImports=false
"""Banc de rendu seul : rejoue l'étape images depuis les magasins gardés d'une série.

Non packagé : exécuté par l'interpréteur de l'env du plugin (`python render_bench.py ...`), sous le
pilote `run_in_job.py script`. Aucune détection, aucune triangulation : seuls le magasin de
maillages
(`keep_meshes = true`), `bcf-input.json` et `input.json` de chaque paire sont lus. La série n'est
jamais modifiée : tout s'écrit sous `--out`.

Usage :
    render_bench.py --serie <dossier de série> --out <dossier> --workers N
                    [--engine zbuffer|painter] [--png-mode palette|rgb] [--paires L1,L2]
    render_bench.py --serie <dossier de série> --out <dossier> --references K
                    [--echantillons 2000] [--paires paire-01,paire-02,paire-04]

Mode rendu : `banc.json` (temps, empreinte des PNG, nombre d'images par paire).

Mode références, règle déterministe de choix des K sujets (K = 10 par défaut) :
  1. candidats = sujets des paires `--paires` dont tous les objets sont dans le magasin ;
  2. divergence = nombre de pixels où le côté vu diffère entre z-buffer et peintre ;
  3. d'abord les plus divergents (tri par -divergence, étiquette, GUID) : 5 si K >= 10, sinon
     ceil(K/2) ;
  4. puis le reste « à pas fixe » parmi les candidats restants triés par (étiquette, GUID) :
     indices floor(k * n / m), k = 0..m-1 (indice déjà pris : le suivant).
Échantillons d'un sujet : pixels où l'un des deux moteurs dessine un objet, tirés sans remise par
`default_rng(sha256(guid)[:8])`, au plus `--echantillons`, triés ; le côté vu est comparé à
l'oracle (lancer de rayons). Sont exclus : les égalités coplanaires et les pixels gagnés par un
triangle fin (`thin_ids`) ; les deux moteurs sont comptés sur le même ensemble.

Codes de sortie : 0 succès, 1 erreur de calcul, 2 usage.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any

DEFAULT_PAIRES = "paire-01,paire-02,paire-04"


def _usage(message: str) -> int:
    print(f"Erreur d'usage : {message}", file=sys.stderr)
    return 2


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Banc de rendu des images d'ifc.clash")
    ap.add_argument("--serie", required=True, help="dossier de série (lecture seule)")
    ap.add_argument("--out", required=True, help="dossier de sortie, vide ou absent")
    ap.add_argument(
        "--input",
        help="entrée du worker commune à toutes les paires ; défaut : <work>/input.json",
    )
    ap.add_argument("--workers", type=int, help="nombre de processus de rendu (mode rendu)")
    ap.add_argument("--engine", default="zbuffer", choices=["zbuffer", "painter"])
    ap.add_argument("--png-mode", default="palette", choices=["palette", "rgb"])
    ap.add_argument("--paires", help="étiquettes séparées par des virgules")
    ap.add_argument(
        "--references", type=int, help="nombre de sujets de référence (mode références)"
    )
    ap.add_argument("--echantillons", type=int, default=2000, help="échantillons par sujet")
    return ap


def _work_dir(serie: Path, label: str) -> Path:
    return serie / "runs" / label / "pass-1" / "work"


def _labels(serie: Path, wanted: list[str] | None) -> list[str]:
    runs = serie / "runs"
    found = sorted(p.name for p in runs.iterdir() if p.is_dir()) if runs.is_dir() else []
    if wanted is not None:
        found = [x for x in found if x in wanted]
    return [x for x in found if (_work_dir(serie, x) / "meshes" / "manifest.json").is_file()]


def _load_pair(
    serie: Path, label: str, input_path: Path | None = None
) -> tuple[dict[str, Any], list[dict[str, Any]], tuple[int, int]]:
    work = _work_dir(serie, label)
    bcf = json.loads((work / "bcf-input.json").read_text(encoding="utf-8"))
    source = json.loads((input_path or work / "input.json").read_text(encoding="utf-8"))
    raw = (source.get("settings") or {}).get("snapshot_size", [800, 450])
    return bcf["colors"], list(bcf["topics"]), (int(raw[0]), int(raw[1]))


def _entree(args: argparse.Namespace) -> Path | None:
    return Path(args.input) if args.input else None


def _subjects(topics: list[dict[str, Any]], store: Any) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for t in topics:
        ids = [*t["guids_a"], *t["guids_b"]]
        if ids and all(g in store for g in ids):
            out[t["guid"]] = t
    return out


def _fingerprint(folder: Path) -> str:
    h = hashlib.sha256()
    for f in sorted(folder.glob("*.png"), key=lambda p: p.name):
        h.update(f.name.encode("utf-8"))
        h.update(hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def _mode_rendu(args: argparse.Namespace, serie: Path, out: Path, wanted: list[str] | None) -> int:
    from deskgate_bim import meshstore, renderpool

    rows: list[dict[str, Any]] = []
    total = 0.0
    for label in _labels(serie, wanted):
        colors, topics, size = _load_pair(serie, label, _entree(args))
        store = meshstore.MeshStore(_work_dir(serie, label) / "meshes")
        try:
            subs = _subjects(topics, store)
            order = sorted(subs)
            snaps = out / label / "snapshots"
            t0 = time.perf_counter()
            res = renderpool.render_subjects(
                order,
                subs,
                store,
                _work_dir(serie, label) / "meshes",
                snaps,
                colors=colors,
                size=size,
                engine=args.engine,
                png_mode=args.png_mode,
                workers=args.workers,
                deadline=None,
            )
            secs = time.perf_counter() - t0
        finally:
            store.close()
        images = len(res.outcome.rendered)
        total += secs
        rows.append(
            {
                "label": label,
                "images": images,
                "secondes": round(secs, 3),
                "ms_par_image": round(secs * 1000 / images, 2) if images else None,
                "empreinte": _fingerprint(snaps) if snaps.is_dir() else None,
                "taille": f"{size[0]}x{size[1]}",
                "workers": res.workers,
                "echecs": len(res.outcome.failed),
            }
        )
    doc = {
        "schema": 1,
        "mode": "rendu",
        "workers_demandes": args.workers,
        "engine": args.engine,
        "png_mode": args.png_mode,
        "cpu_count": os.cpu_count(),
        "total_s": round(total, 3),
        "paires": rows,
    }
    (out / "banc.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return 0


def _opaque(topic: dict[str, Any], store: Any, colors: dict[str, str]) -> list[Any]:
    from deskgate_bim import render

    rgba_a, rgba_b = render.argb_to_rgba(colors["a"]), render.argb_to_rgba(colors["b"])
    return [(rgba_a, store[g]) for g in topic["guids_a"] if g in store] + [
        (rgba_b, store[g]) for g in topic["guids_b"] if g in store
    ]


def _divergence(topic: dict[str, Any], store: Any, colors: dict[str, str], size: Any) -> int:
    import numpy as np
    from deskgate_bim import raster, render

    opaque = _opaque(topic, store, colors)
    fz, _ = render.render_frame(topic["camera"], opaque, size, engine="zbuffer")
    fp, _ = render.render_frame(topic["camera"], opaque, size, engine="painter")
    return int(np.count_nonzero(raster.sides(fz.index) != raster.sides(fp.index)))


def _choose(cands: list[tuple[str, str, int]], k: int) -> list[tuple[str, str, int]]:
    """cands = (label, guid, divergence) ; applique la règle de la docstring."""
    nd = 5 if k >= 10 else math.ceil(k / 2)
    nd = min(nd, len(cands))
    chosen = sorted(cands, key=lambda c: (-c[2], c[0], c[1]))[:nd]
    taken = {(c[0], c[1]) for c in chosen}
    rest = sorted((c for c in cands if (c[0], c[1]) not in taken), key=lambda c: (c[0], c[1]))
    nf = min(k - len(chosen), len(rest))
    used: set[int] = set()
    for j in range(nf):
        i = (j * len(rest)) // nf
        while i in used and i < len(rest) - 1:
            i += 1
        if i in used:
            i = next((x for x in range(len(rest)) if x not in used), 0)
        used.add(i)
        chosen.append(rest[i])
    return chosen


def _measure(
    topic: dict[str, Any],
    store: Any,
    colors: dict[str, str],
    size: Any,
    n_max: int,
) -> dict[str, Any]:
    import numpy as np
    from deskgate_bim import oracle, raster, render

    opaque = _opaque(topic, store, colors)
    fz, _ = render.render_frame(topic["camera"], opaque, size, engine="zbuffer", winners=True)
    fp, _ = render.render_frame(topic["camera"], opaque, size, engine="painter")
    sz = raster.sides(fz.index).reshape(-1)
    sp = raster.sides(fp.index).reshape(-1)
    drawn = np.flatnonzero((sz != 0) | (sp != 0))
    seed = int.from_bytes(hashlib.sha256(topic["guid"].encode()).digest()[:8], "little")
    rng = np.random.default_rng(seed)
    if len(drawn) > n_max:
        drawn = np.sort(rng.choice(drawn, size=n_max, replace=False))
    w = size[0]
    pixels = np.stack([drawn % w, drawn // w], axis=1)
    meshes = [(1, store[g]) for g in topic["guids_a"] if g in store] + [
        (2, store[g]) for g in topic["guids_b"] if g in store
    ]
    hits = oracle.cast(topic["camera"], size, meshes, pixels)
    exclude = np.zeros(len(drawn), dtype=bool)
    if fz.winner is not None and len(fz.thin_ids):
        exclude = np.isin(fz.winner.reshape(-1)[drawn], fz.thin_ids)
    rz = oracle.compare(sz[drawn], hits, exclude=exclude)
    rp = oracle.compare(sp[drawn], hits, exclude=exclude)
    return {
        "echantillons": rz["echantillons"],
        "exclus": rz["exclus"],
        "erreurs_zbuffer": rz["erreurs"],
        "erreurs_painter": rp["erreurs"],
    }


def _mode_references(
    args: argparse.Namespace, serie: Path, out: Path, wanted: list[str] | None
) -> int:
    from deskgate_bim import meshstore, render

    labels = _labels(serie, wanted if wanted is not None else DEFAULT_PAIRES.split(","))
    stores: dict[str, Any] = {}
    pairs: dict[str, tuple[dict[str, str], dict[str, dict[str, Any]], tuple[int, int]]] = {}
    cands: list[tuple[str, str, int]] = []
    try:
        for label in labels:
            colors, topics, size = _load_pair(serie, label, _entree(args))
            stores[label] = meshstore.MeshStore(_work_dir(serie, label) / "meshes")
            subs = _subjects(topics, stores[label])
            pairs[label] = (colors, subs, size)
            for g in sorted(subs):
                cands.append((label, g, _divergence(subs[g], stores[label], colors, size)))
        chosen = _choose(cands, args.references)
        refs = out / "references"
        refs.mkdir(parents=True, exist_ok=True)
        sujets: list[dict[str, Any]] = []
        totaux = {
            m: {"sujets": 0, "echantillons": 0, "exclus": 0, "erreurs": 0}
            for m in ("zbuffer", "painter")
        }
        for n, (label, guid, div) in enumerate(chosen, start=1):
            colors, subs, size = pairs[label]
            topic = subs[guid]
            m = _measure(topic, stores[label], colors, size, args.echantillons)
            opaque = _opaque(topic, stores[label], colors)
            for eng in ("zbuffer", "painter"):
                png = render.render_view(topic["camera"], opaque, size, engine=eng)
                (refs / f"{label}-{n}-{eng}.png").write_bytes(png)
            src = _work_dir(serie, label) / "snapshots" / f"{guid}.png"
            if src.is_file():
                shutil.copyfile(src, refs / f"{label}-{n}-serie.png")
            sujets.append(
                {
                    "label": label,
                    "n": n,
                    "guid": guid,
                    "divergence": div,
                    "taille": f"{size[0]}x{size[1]}",
                    **m,
                }
            )
            for eng in ("zbuffer", "painter"):
                t = totaux[eng]
                t["sujets"] += 1
                t["echantillons"] += m["echantillons"]
                t["exclus"] += m["exclus"]
                t["erreurs"] += m[f"erreurs_{eng}"]
    finally:
        for s in stores.values():
            s.close()
    doc = {
        "schema": 1,
        "mode": "references",
        "regle": (
            "divergents d'abord (5 si K >= 10, sinon ceil(K/2)), puis pas fixe parmi les restants "
            "triés par (étiquette, GUID) ; échantillons tirés sans remise depuis sha256(GUID)"
        ),
        "sujets": sujets,
        "totaux": totaux,
    }
    (out / "references.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    serie = Path(args.serie).resolve()
    out = Path(args.out).resolve()
    if (args.workers is None) == (args.references is None):
        return _usage("indiquer exactement un de --workers et --references")
    if args.workers is not None and args.workers < 1:
        return _usage("--workers doit valoir au moins 1")
    if args.references is not None and args.references < 1:
        return _usage("--references doit valoir au moins 1")
    if args.echantillons < 1:
        return _usage("--echantillons doit valoir au moins 1")
    if not (serie / "runs").is_dir():
        return _usage("série illisible : dossier runs/ absent")
    if out == serie or serie in out.parents:
        return _usage("--out doit être hors de la série")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        return _usage("--out doit être vide ou absent")
    wanted = [x for x in args.paires.split(",") if x] if args.paires else None
    out.mkdir(parents=True, exist_ok=True)
    try:
        if args.workers is not None:
            return _mode_rendu(args, serie, out, wanted)
        return _mode_references(args, serie, out, wanted)
    except (OSError, ValueError, KeyError) as exc:
        print(f"Erreur : {type(exc).__name__} : {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
