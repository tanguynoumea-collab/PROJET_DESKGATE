# SPDX-License-Identifier: MIT
"""Rapport anonyme du banc de rendu de la phase 9 et règle fixe du défaut de `render_workers`.

Lit le dossier du banc : `w<N>/run.json` et `w<N>/sortie/banc.json` pour chaque nombre de processus
N mesuré (sorties de `render_bench.py --workers N` sous `run_in_job.py script`), et
`references/sortie/references.json` (+ `references/run.json`) pour les sujets de référence contre
l'oracle. Écrit `<dest>.md` et `<dest>.json` : temps par N, identité des octets selon N, défaut de
`render_workers` fixé par une règle écrite avant la mesure, écart à l'hypothèse H5 (tous les
cœurs moins un), erreurs d'objet des deux moteurs contre l'oracle. Aucun GUID, aucun chemin : seuls
des libellés, des comptes et des durées. Le JSON porte `oracle.zbuffer`, `oracle.painter` et
`decisions.render_workers` (contrat lu par `comparer.py --banc`).

    uv run python scripts/bench/banc_rendu.py --banc <dossier> \
        --dest docs/mesures/phase-9-banc-rendu --interdits <interdits.txt> \
        [--titre "Banc de rendu de la phase 9"]

Règle du défaut : parmi les N au statut `ok` dont le temps total est connu (au moins deux), le plus
petit N tel que `total_s <= (1 + MARGE_DEFAUT) * meilleur temps` ; sinon « indéterminé ».

Codes de retour : 0 réussi, 2 entrée illisible, 3 écriture refusée (anonymat).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
MARGE_DEFAUT = 0.10
MOTIF_FIXE = "plus petit nombre de processus à 10 % du meilleur temps"
ENGINES = ("zbuffer", "painter")


def _load_anonymat() -> Any:
    spec = importlib.util.spec_from_file_location("anonymat", HERE / "anonymat.py")
    if spec is None or spec.loader is None:
        raise ImportError("anonymat.py introuvable")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


anonymat = _load_anonymat()


class EntreeIllisible(Exception):
    pass


def _read(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise EntreeIllisible(f"{path.name} illisible") from exc
    if not isinstance(data, dict):
        raise EntreeIllisible(f"{path.name} n'est pas un objet JSON")
    return data


def num(x: Any) -> float | None:
    return float(x) if isinstance(x, int | float) and not isinstance(x, bool) else None


def f(x: Any, nd: int = 1) -> str:
    v = num(x)
    if v is None:
        return "-"
    return f"{v:.{nd}f}".rstrip("0").rstrip(".") if nd else f"{v:.0f}"


def table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    lines += ["| " + " | ".join("-" if c is None else str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


# --------------------------------------------------------------------------------------- lecture


def lire_balayage(banc: Path) -> list[dict[str, Any]]:
    """Une entrée par `w<N>` : N, statut, pic du Job, banc.json (ou None si absent)."""
    out: list[dict[str, Any]] = []
    for d in sorted(banc.glob("w*"), key=lambda p: p.name):
        m = re.fullmatch(r"w(\d+)", d.name)
        if m is None or not d.is_dir():
            continue
        run = _read(d / "run.json")
        sortie = d / "sortie" / "banc.json"
        doc = _read(sortie) if sortie.is_file() else None
        out.append(
            {
                "n": int(m.group(1)),
                "statut": str(run.get("status", "inconnu")),
                "pic_job_mb": num(run.get("peak_job_mb")),
                "banc": doc,
            }
        )
    out.sort(key=lambda e: e["n"])
    if not out:
        raise EntreeIllisible("aucun dossier w<N> dans le banc")
    return out


def lire_references(banc: Path) -> dict[str, Any] | None:
    path = banc / "references" / "sortie" / "references.json"
    if not path.is_file():
        return None
    return _read(path)


# --------------------------------------------------------------------------------------- calculs


def total_s(entree: dict[str, Any]) -> float | None:
    if entree["statut"] != "ok" or entree["banc"] is None:
        return None
    return num(entree["banc"].get("total_s"))


def images_total(entree: dict[str, Any]) -> int | None:
    if entree["banc"] is None:
        return None
    return sum(int(p.get("images", 0)) for p in entree["banc"].get("paires", []))


def regle_defaut(balayage: list[dict[str, Any]]) -> tuple[int | None, str, str]:
    mesures = [(e["n"], t) for e in balayage if (t := total_s(e)) is not None]
    if len(mesures) < 2:
        motif = "moins de deux valeurs de N mesurées au statut ok"
        return None, motif, f"Défaut de render_workers : indéterminé ({motif})."
    meilleur = min(t for _, t in mesures)
    defaut = min(n for n, t in mesures if t <= (1 + MARGE_DEFAUT) * meilleur)
    return defaut, MOTIF_FIXE, f"Défaut de render_workers : {defaut} ({MOTIF_FIXE})."


def phrase_h5(defaut: int | None, cpu: int | None) -> str | None:
    if cpu is None:
        return None
    if defaut is None:
        return "Écart à H5 : indéterminé (défaut non fixé)."
    if defaut != cpu - 1:
        return (
            f"Écart à H5 : tous les cœurs moins un donneraient {cpu - 1} processus ; "
            f"défaut mesuré {defaut}."
        )
    return "Conforme à H5."


def identite(balayage: list[dict[str, Any]]) -> dict[str, Any]:
    ns: list[int] = []
    par_label: dict[str, set[str]] = {}
    for e in balayage:
        if e["banc"] is None:
            continue
        ns.append(e["n"])
        for p in e["banc"].get("paires", []):
            par_label.setdefault(str(p["label"]), set()).add(str(p.get("empreinte")))
    divergentes = sorted(label for label, s in par_label.items() if len(s) > 1)
    return {"n": ns, "identiques": not divergentes, "divergentes": divergentes}


def somme_oracle(refs: dict[str, Any] | None) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """Totaux par moteur et par étiquette de paire, sans aucun GUID."""
    if refs is None:
        return None, {}
    zero = {"sujets": 0, "echantillons": 0, "exclus": 0, "erreurs": 0}
    total = {e: dict(zero) for e in ENGINES}
    par_paire: dict[str, dict[str, Any]] = {}
    for s in refs.get("sujets", []):
        label = str(s["label"])
        bucket = par_paire.setdefault(label, {e: dict(zero) for e in ENGINES})
        for e in ENGINES:
            for dest in (total[e], bucket[e]):
                dest["sujets"] += 1
                dest["echantillons"] += int(s["echantillons"])
                dest["exclus"] += int(s["exclus"])
                dest["erreurs"] += int(s[f"erreurs_{e}"])
    return total, par_paire


def construire(
    titre: str, balayage: list[dict[str, Any]], refs: dict[str, Any] | None
) -> tuple[str, dict[str, Any]]:
    defaut, motif, phrase = regle_defaut(balayage)
    cpu: int | None = None
    for e in balayage:
        if e["banc"] is not None and isinstance(e["banc"].get("cpu_count"), int):
            cpu = e["banc"]["cpu_count"]
            break
    h5 = phrase_h5(defaut, cpu)
    ident = identite(balayage)
    oracle, par_oracle = somme_oracle(refs)

    workers: list[dict[str, Any]] = []
    par_paire: dict[str, dict[str, Any]] = {}
    for e in balayage:
        t = total_s(e)
        imgs = images_total(e)
        workers.append(
            {
                "n": e["n"],
                "statut": e["statut"],
                "total_s": t,
                "images": imgs,
                "ms_par_image": round(t * 1000 / imgs, 2) if t is not None and imgs else None,
                "pic_job_mb": e["pic_job_mb"],
            }
        )
        if e["banc"] is None:
            continue
        for p in e["banc"].get("paires", []):
            row = par_paire.setdefault(str(p["label"]), {"images": p.get("images"), "secondes": {}})
            row["secondes"][str(e["n"])] = p.get("secondes")
    for label, o in par_oracle.items():
        par_paire.setdefault(label, {})["oracle"] = o

    liste_n = ", ".join(str(n) for n in ident["n"])
    if ident["identiques"]:
        ligne_id = f"Octets identiques pour N = {liste_n} : oui"
    else:
        ligne_id = f"Octets identiques pour N = {liste_n} : non ({', '.join(ident['divergentes'])})"

    md = [f"# {titre}", "", "## Balayage du nombre de processus", ""]
    md.append(
        table(
            ["N", "statut", "temps (s)", "ms par image", "pic du Job (Mio)"],
            [
                [
                    w["n"],
                    w["statut"],
                    f(w["total_s"]),
                    f(w["ms_par_image"]),
                    f(w["pic_job_mb"], 0),
                ]
                for w in workers
            ],
        )
    )
    md += ["", ligne_id, "", phrase]
    if h5:
        md += ["", h5]
    md += ["", "## Exactitude contre l'oracle", ""]
    if oracle is None:
        md.append("Aucun sujet de référence mesuré.")
    else:
        md.append(
            table(
                ["moteur", "sujets", "échantillons", "exclus", "erreurs d'objet"],
                [
                    [e, o["sujets"], o["echantillons"], o["exclus"], o["erreurs"]]
                    for e, o in oracle.items()
                ],
            )
        )
        if par_oracle:
            md += ["", "Par paire :", ""]
            md.append(
                table(
                    ["paire", "moteur", "sujets", "échantillons", "erreurs d'objet"],
                    [
                        [label, e, o[e]["sujets"], o[e]["echantillons"], o[e]["erreurs"]]
                        for label, o in sorted(par_oracle.items())
                        for e in ENGINES
                    ],
                )
            )
    doc = {
        "schema": 1,
        "titre": titre,
        "workers": workers,
        "identite": ident,
        "oracle": oracle,
        "par_paire": par_paire,
        "decisions": {
            "render_workers": {
                "defaut": defaut,
                "verdict": "fixé" if defaut is not None else "indéterminé",
                "motif": motif,
                "phrase": phrase,
                "h5": {"cpu_count": cpu, "valeur_h5": None if cpu is None else cpu - 1},
            }
        },
    }
    return "\n".join(md) + "\n", doc


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--banc", required=True)
    ap.add_argument("--dest", required=True)
    ap.add_argument("--titre", default="Banc de rendu de la phase 9")
    ap.add_argument("--interdits")
    args = ap.parse_args(argv)
    try:
        banc = Path(args.banc)
        balayage = lire_balayage(banc)
        refs = lire_references(banc)
        terms = anonymat.load_terms(args.interdits) if args.interdits else set()
    except (EntreeIllisible, OSError, KeyError, TypeError) as exc:
        print(f"entrée illisible : {exc}", file=sys.stderr)
        return 2
    try:
        md, doc = construire(args.titre, balayage, refs)
    except (KeyError, TypeError, ValueError) as exc:
        print(f"entrée mal formée : {type(exc).__name__}", file=sys.stderr)
        return 2
    js = json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True, allow_nan=False)
    bad = anonymat.check_denied(md, terms) + anonymat.check_denied(js, terms)
    if bad:
        print(f"rapport refusé : {bad} terme(s) interdit(s)", file=sys.stderr)
        return 3
    dest = Path(args.dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    Path(f"{dest}.md").write_text(md, encoding="utf-8", newline="\n")
    Path(f"{dest}.json").write_text(js + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
