# SPDX-License-Identifier: MIT
"""Comparaison anonyme des sorties de deux campagnes de mesure (conflits, bcf-input, images).

Pour chaque paire mesurée dans les deux campagnes, compare à l'octet `clashes.json` et
`bcf-input.json`, puis chaque image PNG par nom (octets, puis pixels si les octets diffèrent).
Le BCF (`conflits.bcf`) est comparé par contenu, entrée de zip par entrée (noms et octets), jamais à
l'octet du zip : l'horodatage des en-têtes n'est pas une différence.
Écrit `<dest>.md` et `<dest>.json` : uniquement des étiquettes de paires et des comptes, jamais un
chemin ni un nom de fichier d'image. Avant toute écriture, les deux sorties passent la règle
d'anonymat de `anonymat.py` (code 3 si un terme interdit ou un chemin apparaît).

    uv run python scripts/bench/sorties.py --comparer temoin=<dossier> essai=<dossier> \
        --dest docs/mesures/sorties-phase-8 [--interdits <interdits.txt>] [--titre "..."]

Codes de retour : 0 réussi, 2 usage ou étiquette invalide, 3 écriture refusée.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
LABEL_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,40}")


def _load_anonymat() -> Any:
    spec = importlib.util.spec_from_file_location("anonymat", HERE / "anonymat.py")
    if spec is None or spec.loader is None:
        raise ImportError("anonymat.py introuvable")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


anonymat = _load_anonymat()


def _labels(campagne: Path) -> list[str]:
    try:
        data = json.loads((campagne / "jeu.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    paires = data.get("paires") if isinstance(data, dict) else None
    out: list[str] = []
    for p in paires or []:
        lab = p.get("label") if isinstance(p, dict) else None
        if isinstance(lab, str) and lab not in out:
            out.append(lab)
    return out


def _work(campagne: Path, label: str) -> Path:
    return campagne / "runs" / label / "pass-1" / "work"


def _ok(work: Path) -> bool:
    try:
        data = json.loads((work / "result.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and data.get("ok") is True


def _same_bytes(a: Path, b: Path) -> bool:
    try:
        return a.read_bytes() == b.read_bytes()
    except OSError:
        return False


def pixels_differents(a: Path, b: Path) -> int:
    """Nombre de pixels différents entre deux PNG (toute l'image si les formes diffèrent)."""
    import numpy as np
    from PIL import Image

    with Image.open(a) as ia, Image.open(b) as ib:
        x = np.asarray(ia.convert("RGBA"))
        y = np.asarray(ib.convert("RGBA"))
    if x.shape != y.shape:
        return int(max(x.shape[0] * x.shape[1], y.shape[0] * y.shape[1]))
    return int(np.any(x != y, axis=-1).sum())


def _pngs(work: Path) -> dict[str, Path]:
    snap = work / "snapshots"
    if not snap.is_dir():
        return {}
    return {p.name: p for p in sorted(snap.glob("*.png"))}


def _entrees_zip(path: Path) -> dict[str, bytes] | None:
    try:
        with zipfile.ZipFile(path) as z:
            return {i.filename: z.read(i) for i in z.infolist()}
    except (OSError, zipfile.BadZipFile):
        return None


def contenu_bcf(a: Path, b: Path) -> dict[str, Any]:
    """Compare deux `conflits.bcf` par entrée (noms et octets) ; aucun nom n'est écrit en sortie."""
    vide: dict[str, Any] = {
        "bcf_contenu_identique": None,
        "bcf_entrees": None,
        "bcf_entrees_differentes": None,
    }
    if not a.exists() and not b.exists():
        return vide
    ea, eb = _entrees_zip(a), _entrees_zip(b)
    if ea is None or eb is None:
        return {
            "bcf_contenu_identique": False,
            "bcf_entrees": len(ea or eb or {}),
            "bcf_entrees_differentes": None,
        }
    seul = set(ea) ^ set(eb)
    diff = sum(1 for n in set(ea) & set(eb) if ea[n] != eb[n])
    return {
        "bcf_contenu_identique": not seul and diff == 0,
        "bcf_entrees": len(set(ea) | set(eb)),
        "bcf_entrees_differentes": len(seul) + diff,
    }


def compare_pair(w0: Path, w1: Path) -> dict[str, Any]:
    p0, p1 = _pngs(w0), _pngs(w1)
    communs = sorted(set(p0) & set(p1))
    identiques = differents = pixels_max = pixels_total = 0
    for name in communs:
        if _same_bytes(p0[name], p1[name]):
            identiques += 1
            continue
        n = pixels_differents(p0[name], p1[name])
        if n == 0:
            identiques += 1  # octets différents (métadonnées), pixels identiques
            continue
        differents += 1
        pixels_max = max(pixels_max, n)
        pixels_total += n
    return {
        "comparee": True,
        "clashes_identique": _same_bytes(w0 / "clashes.json", w1 / "clashes.json"),
        "bcf_input_identique": _same_bytes(w0 / "bcf-input.json", w1 / "bcf-input.json"),
        **contenu_bcf(w0 / "conflits.bcf", w1 / "conflits.bcf"),
        "png": {
            "temoin": len(p0),
            "essai": len(p1),
            "communs": len(communs),
            "identiques": identiques,
            "differents": differents,
            "absents_essai": len(set(p0) - set(p1)),
            "absents_temoin": len(set(p1) - set(p0)),
            "pixels_max": pixels_max,
            "pixels_total": pixels_total,
        },
    }


def _pair_identique(r: dict[str, Any]) -> bool:
    png = r["png"]
    return (
        r["clashes_identique"]
        and r["bcf_input_identique"]
        and r.get("bcf_contenu_identique") in (True, None)
        and png["differents"] == 0
        and png["absents_essai"] == 0
        and png["absents_temoin"] == 0
    )


def compare_campaigns(temoin: Path, essai: Path) -> list[dict[str, Any]]:
    labels = _labels(temoin)
    labels += [lab for lab in _labels(essai) if lab not in labels]
    pairs: list[dict[str, Any]] = []
    for lab in labels:
        w0, w1 = _work(temoin, lab), _work(essai, lab)
        if _ok(w0) and _ok(w1):
            pairs.append({"label": lab, **compare_pair(w0, w1)})
        else:
            pairs.append({"label": lab, "comparee": False})
    return pairs


def _comparison(lab0: str, lab1: str, temoin: Path, essai: Path) -> dict[str, Any]:
    pairs = compare_campaigns(temoin, essai)
    done = [p for p in pairs if p["comparee"]]
    return {
        "temoin": lab0,
        "essai": lab1,
        "paires_comparees": len(done),
        "identique": bool(done) and all(_pair_identique(p) for p in done),
        "pairs": pairs,
    }


def _oui(b: bool) -> str:
    return "oui" if b else "non"


def _oui_ou_tiret(b: bool | None) -> str:
    return "-" if b is None else _oui(b)


def render_md(titre: str, comparaisons: list[dict[str, Any]]) -> str:
    md = [f"# {titre}", ""]
    head = (
        "| paire | conflits identiques | bcf-input identique | BCF identique (contenu) "
        "| PNG identiques "
        "| PNG différents | pixels max | absents |"
    )
    for c in comparaisons:
        md += [f"## {c['temoin']} -> {c['essai']}", ""]
        md += [
            f"Sorties identiques : {_oui(c['identique'])} "
            f"({c['paires_comparees']} paire(s) comparée(s))",
            "",
            head,
            "|---|---|---|---|---|---|---|---|",
        ]
        for p in c["pairs"]:
            if not p["comparee"]:
                md.append(f"| {p['label']} | - | - | - | - | - | - | - |")
                continue
            png = p["png"]
            md.append(
                f"| {p['label']} | {_oui(p['clashes_identique'])} "
                f"| {_oui(p['bcf_input_identique'])} | {_oui_ou_tiret(p['bcf_contenu_identique'])} "
                f"| {png['identiques']} | {png['differents']} "
                f"| {png['pixels_max']} | {png['absents_essai'] + png['absents_temoin']} |"
            )
        md.append("")
    return "\n".join(md)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--comparer", nargs=2, action="append", metavar="ETIQUETTE=DOSSIER")
    ap.add_argument("--dest", required=True)
    ap.add_argument("--titre", default="Sorties comparées")
    ap.add_argument("--interdits")
    args = ap.parse_args(argv)
    if not args.comparer:
        print("--comparer TEMOIN=DOSSIER ESSAI=DOSSIER est requis", file=sys.stderr)
        return 2
    jobs: list[tuple[str, Path, str, Path]] = []
    for left, right in args.comparer:
        sides: list[tuple[str, Path]] = []
        for item in (left, right):
            lab, sep, path = item.partition("=")
            if not sep or not LABEL_RE.fullmatch(lab) or not path:
                print("--comparer : étiquette invalide ou entrée mal formée", file=sys.stderr)
                return 2
            sides.append((lab, Path(path)))
        jobs.append((sides[0][0], sides[0][1], sides[1][0], sides[1][1]))
    terms = anonymat.load_terms(args.interdits) if args.interdits else set()
    comparaisons = [_comparison(a, b, pa, pb) for a, pa, b, pb in jobs]
    md = render_md(args.titre, comparaisons)
    js = json.dumps(
        {"schema": 1, "titre": args.titre, "comparaisons": comparaisons},
        ensure_ascii=False,
        indent=1,
        sort_keys=True,
        allow_nan=False,
    )
    bad = anonymat.check_denied(md, terms) + anonymat.check_denied(js, terms)
    if bad:
        print(f"sorties refusées : {bad} terme(s) interdit(s)", file=sys.stderr)
        return 3
    dest = Path(args.dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    Path(f"{dest}.md").write_text(md, encoding="utf-8", newline="\n")
    Path(f"{dest}.json").write_text(js + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
