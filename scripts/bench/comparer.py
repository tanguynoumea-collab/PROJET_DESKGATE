# SPDX-License-Identifier: MIT
"""Comparatif avant/après par étape de rapports de mesure anonymisés (Markdown et JSON).

Lit un rapport de référence (`--avant`) et un ou plusieurs rapports à comparer (`--apres
LIBELLE=CHEMIN`), tous produits par `rapport.py` dans `docs/mesures/`. Écrit `<dest>.md` et
`<dest>.json` : durée et mémoire engagée par étape, égalité des conflits par paire, étapes
supprimées ou ajoutées, recul mémoire après les étapes `release_*`, puis les décisions proposées
pour les phases 8 et 9 par des règles fixes. Aucune saisie humaine, aucun chemin : seuls des
libellés, des comptes, des durées et des Mio. Avant toute écriture, le Markdown et le JSON passent
la règle d'anonymat de `anonymat.py` (code 3 si un terme interdit ou un chemin apparaît).

    uv run python scripts/bench/comparer.py --avant docs/mesures/reference-v0.1.0.json \
        --apres serie-a=docs/mesures/serie-a.json --dest docs/mesures/comparatif-phase-7 \
        [--interdits <interdits.txt>] [--titre "Comparatif par étape"] \
        [--frontiere TEMOIN:ESSAI --sorties <sorties.json>] \
        [--moteur ESSAI --banc <banc.json>] \
        [--cache TEMOIN:ESSAI --sorties <sorties.json>]

Avec `--frontiere` et `--sorties` (JSON de `sorties.py`), la règle fixe de la frontière de processus
de détection (phase 8, quatre critères, premier critère en défaut = motif) produit seule la phrase
de décision.

Avec `--moteur` et `--banc` (JSON de `banc_rendu.py`), la règle fixe du moteur de rendu (phase 9,
trois critères : exactitude contre l'oracle, temps de l'étape images, pic du Job ; le premier en
défaut donne le motif, une valeur absente donne « indéterminé ») produit seule la phrase de
décision. Le témoin est le rapport `--avant`.

Avec `--cache` et `--sorties` (JSON de `sorties.py`), la règle fixe du cache de géométrie
(phase 10, EXE-02) rend deux verdicts, un par usage (détection, rendu), chacun sur quatre
critères évalués dans l'ordre : sorties identiques, gain d'au moins 20 % sur les étapes de
l'usage, surcoût à froid borné sur la première paire de l'essai, pic du Job. Le premier critère
en défaut donne le motif, une valeur absente donne « indéterminé ». Les phrases de décision sont
produites par le générateur. Le témoin est la série sans cache, l'essai la série avec cache.

Avec `--echelle SERIE` (phase 11, PERF-05), la règle fixe de l'échelle porte sur les paires
mesurées de la série d'au moins 2 000 sujets BCF, deux critères dans l'ordre : l'étape la plus
longue du post-traitement n'est ni `titles`, ni `bcf_doc`, ni `bcf_write` ; le coût par sujet de
`titles` et de `bcf_write` à la plus grande paire reste dans 1,5 fois celui de la plus petite
paire d'au moins 1 000 sujets, et l'exposant du banc BCF ne dépasse pas 1,15. Une valeur absente
(dont le compteur `titles_spatial_s`) donne « indéterminé ».

Avec `--preuve SERIE` (phase 11, PERF-06, option répétable), la règle fixe de la preuve exige les
plafonds 8 192 Mio et 3 600 s dans la série, puis pour chaque paire : mesurée, sans erreur, pic du
Job < 8 192 Mio, durée < 3 600 s. Un échec, un délai ou un dépassement donne « non tenu » avant
toute paire non mesurée ou non rejouable (« indéterminé »).

Avec `--final` (phase 11, MES-03), une section « Bilan final » par série de `--apres` : durées,
pics et sujets par paire avant/après, sommes par étape, plafonds différents signalés, phrase
produite par le générateur. `--sorties` (JSON de `sorties.py`) est alors recopié (égalité des
sorties, phrases de contrat). La ligne de parallélisme dit « non mesuré … ; preuve valable pour
max_parallel_jobs = 1 », complétée par la recommandation de la phase 10 si `--parallele`
(JSON de `parallele.py rapport`) est fourni. Appel de la phase 11 (gabarit) :

    uv run python scripts/bench/comparer.py --avant docs/mesures/reference-v0.1.0.json \
        --apres serie-a=<serie-a.json> --dest docs/mesures/phase-11-comparatif \
        --echelle serie-a --preuve serie-a --final --sorties <sorties.json> \
        --parallele <parallele.json>

Codes de retour : 0 réussi, 2 entrée illisible ou sans liste `pairs`, 3 écriture refusée.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
RECUL_MIN_MB = 256
GAIN_MIN_MB = RECUL_MIN_MB
SURCOUT_MAX_S = 5.0
PEAK_MARGIN_MB = 256
SEUIL_FRONT_PCT = 40
TEMPS_MAX_RATIO = 0.5
ENGINE_PEAK_MARGIN_MB = 1024
CACHE_GAIN_MAX_RATIO = 0.80
CACHE_FROID_RATIO = 1.05
CACHE_FROID_MARGE_S = 2.0
CACHE_PEAK_MARGIN_MB = 256
CACHE_ETAPES = {
    "detection": (
        "triangulate_a",
        "triangulate_b",
        "detect",
        "geometry_cache_key",
        "geometry_cache_write",
    ),
    "rendu": ("triangulate_conflicts",),
}
ECHELLE_SUJETS_MIN = 2000
ECHELLE_LINEAIRE_MIN = 1000
ECHELLE_RATIO_MAX = 1.5
ECHELLE_EXPOSANT_MAX = 1.15
POST_ETAPES = (
    "titles",
    "bcf_doc",
    "triangulate_conflicts",
    "release_ifc",
    "images",
    "bcf_write",
    "finalize",
)
ECHELLE_CIBLES = ("titles", "bcf_doc", "bcf_write")
COMPTEUR_SPATIAL = "titles_spatial_s"
PREUVE_MEMOIRE_MB = 8192
PREUVE_DELAI_S = 3600
MESUREE = "mesurée"
FUSIBLE = "snapshots_budget_exceeded"
IMAGE_KEYS = ("requested", "rendered", "no_geometry", "failed", "capped", "over_budget")


def _load_anonymat() -> Any:
    spec = importlib.util.spec_from_file_location("anonymat", HERE / "anonymat.py")
    if spec is None or spec.loader is None:
        raise ImportError("anonymat.py introuvable")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


anonymat = _load_anonymat()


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


def load_report(path: str | Path) -> dict[str, Any] | None:
    """Rapport JSON avec une liste `pairs`, sinon `None`."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("pairs"), list):
        return None
    return data


# --------------------------------------------------------------------------------------- calculs


def by_label(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {p["label"]: p for p in report["pairs"] if isinstance(p, dict) and "label" in p}


def measured(pair: dict[str, Any] | None) -> bool:
    return pair is not None and pair.get("status") == MESUREE


def stage_map(pair: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for st in (pair or {}).get("stages") or []:
        if isinstance(st, dict) and isinstance(st.get("name"), str):
            out.setdefault(st["name"], st)
    return out


def commit_end(pair: dict[str, Any] | None, name: str) -> float | None:
    return num(stage_map(pair).get(name, {}).get("commit_end_mb"))


def recul(pair: dict[str, Any] | None) -> dict[str, float | None]:
    """Mémoire engagée rendue : après la détection, puis après la libération des IFC."""
    after_detect = None
    before, after = commit_end(pair, "detect"), commit_end(pair, "release_detection")
    if before is not None and after is not None:
        after_detect = before - after
    after_ifc = None
    names = [st.get("name") for st in (pair or {}).get("stages") or [] if isinstance(st, dict)]
    if "release_ifc" in names and names.index("release_ifc") > 0:
        prev = commit_end(pair, str(names[names.index("release_ifc") - 1]))
        end = commit_end(pair, "release_ifc")
        if prev is not None and end is not None:
            after_ifc = prev - end
    return {"apres_detection": after_detect, "apres_liberation_ifc": after_ifc}


def stage_names(
    avant: dict[str, Any] | None, series: dict[str, dict[str, Any] | None]
) -> list[str]:
    names: list[str] = []
    for pair in (avant, *series.values()):
        for st in (pair or {}).get("stages") or []:
            if isinstance(st, dict) and isinstance(st.get("name"), str) and st["name"] not in names:
                names.append(st["name"])
    return names


def images_total(pairs: list[dict[str, Any]]) -> dict[str, int] | None:
    total = dict.fromkeys(IMAGE_KEYS, 0)
    found = False
    for p in pairs:
        snap = p.get("snapshots")
        if isinstance(snap, dict):
            found = True
            for k in IMAGE_KEYS:
                v = num(snap.get(k))
                total[k] += int(v) if v is not None else 0
    return total if found else None


def compare(avant: dict[str, Any], series: dict[str, dict[str, Any]]) -> dict[str, Any]:
    ref = by_label(avant)
    sers = {lab: by_label(rep) for lab, rep in series.items()}
    labels = list(ref)
    for s in sers.values():
        labels += [lab for lab in s if lab not in labels]
    pairs: list[dict[str, Any]] = []
    same = total = 0
    ecarts: list[str] = []
    for lab in labels:
        p0 = ref.get(lab)
        ps = {name: s.get(lab) for name, s in sers.items()}
        entry: dict[str, Any] = {
            "label": lab,
            "conflits": {
                "avant": (p0 or {}).get("clashes"),
                **{n: (p or {}).get("clashes") for n, p in ps.items()},
            },
            "totaux": {
                "avant": _totaux(p0),
                **{n: _totaux(p) for n, p in ps.items()},
            },
            "recul_mb": {n: recul(p) for n, p in ps.items()},
            "etapes": [],
        }
        for name, p in ps.items():
            c0, c1 = (p0 or {}).get("clashes"), (p or {}).get("clashes")
            if measured(p0) and measured(p) and c0 is not None and c1 is not None:
                total += 1
                if c0 == c1:
                    same += 1
                else:
                    ecarts.append(f"{lab} ({name})")
        added_or_removed = {}
        for st in stage_names(p0, ps):
            in_avant = st in stage_map(p0)
            in_series = any(st in stage_map(p) for p in ps.values())
            if in_avant and not in_series:
                added_or_removed[st] = "supprimée"
            elif in_series and not in_avant:
                added_or_removed[st] = "ajoutée"
            else:
                added_or_removed[st] = ""
            entry["etapes"].append(
                {
                    "nom": st,
                    "statut": added_or_removed[st],
                    "avant": _stage_values(p0, st),
                    "series": {n: _stage_values(p, st) for n, p in ps.items()},
                }
            )
        pairs.append(entry)
    return {
        "pairs": pairs,
        "identiques": same,
        "comparees": total,
        "ecarts": ecarts,
        "decisions": decisions(avant, series, sers),
    }


def _totaux(pair: dict[str, Any] | None) -> dict[str, Any]:
    p = pair or {}
    return {
        "statut": p.get("status"),
        "total_s": p.get("total_s"),
        "peak_job_mb": p.get("peak_job_mb"),
        "bcf_topics": p.get("bcf_topics"),
    }


def _stage_values(pair: dict[str, Any] | None, name: str) -> dict[str, Any] | None:
    st = stage_map(pair).get(name)
    if st is None:
        return None
    return {"seconds": st.get("seconds"), "commit_end_mb": st.get("commit_end_mb")}


def decisions(
    avant: dict[str, Any],
    series: dict[str, dict[str, Any]],
    sers: dict[str, dict[str, dict[str, Any]]],
) -> dict[str, Any]:
    """Règles fixes : mémoire (phase 8), EXE-02 (phase 8), images et fusible (phase 9)."""
    reculs: list[float] = []
    for pairs in sers.values():
        for p in pairs.values():
            if measured(p):
                v = recul(p)["apres_detection"]
                if v is not None:
                    reculs.append(v)
    if not reculs:
        memoire = "indéterminée"
        texte = "phase 8 : aucune étape release_detection mesurée, mesure à refaire"
    elif all(v >= RECUL_MIN_MB for v in reculs):
        memoire = "rendue"
        texte = "phase 8 : frontière de processus non requise par la mémoire"
    else:
        memoire = "partielle" if any(v > 0 for v in reculs) else "non rendue"
        texte = "phase 8 : détection en sous-processus à retenir (protection n°6 du conseil)"
    par_serie: dict[str, Any] = {}
    for name, rep in series.items():
        ind = rep.get("indicators") or {}
        part = num(((ind.get("part_ouverture_triangulation_pct")) or {}).get("global"))
        if part is None:
            exe02 = "EXE-02 indéterminé"
        elif part >= SEUIL_FRONT_PCT:
            exe02 = "EXE-02 candidat"
        else:
            exe02 = "EXE-02 à écarter sauf nouvelle mesure"
        img = ind.get("images") or {}
        parts = {
            "projection": num(img.get("part_projection_pct")),
            "dessin": num(img.get("part_dessin_pct")),
            "PNG": num(img.get("part_png_pct")),
        }
        known = {k: v for k, v in parts.items() if v is not None}
        cible = max(known, key=lambda k: known[k]) if known else None
        pairs = list(sers[name].values())
        fusible = [p for p in pairs if FUSIBLE in (p.get("warnings") or [])]
        over = sum(
            int(v)
            for p in pairs
            if isinstance(p.get("snapshots"), dict)
            and (v := num(p["snapshots"].get("over_budget"))) is not None
        )
        par_serie[name] = {
            "part_ouverture_triangulation_pct": part,
            "exe02": exe02,
            "ms_par_image": num(img.get("ms_par_image")),
            "parts_images_pct": parts,
            "cible_phase_9": cible,
            "fusible_paires": len(fusible),
            "images_hors_budget": over,
        }
    return {
        "memoire": memoire,
        "memoire_texte": texte,
        "recul_min_mb": RECUL_MIN_MB,
        "seuil_exe02_pct": SEUIL_FRONT_PCT,
        "series": par_serie,
    }


def frontiere(
    temoin: dict[str, dict[str, Any]],
    essai: dict[str, dict[str, Any]],
    sorties: dict[str, Any] | None,
    labels: tuple[str, str],
) -> dict[str, Any]:
    """Règle fixe de la frontière de processus : quatre critères, le premier en défaut fait foi."""
    paires: list[dict[str, Any]] = []
    for lab, t in temoin.items():
        e = essai.get(lab)
        if not (measured(t) and measured(e)):
            continue
        c_t, c_e = commit_end(t, "images"), commit_end(e, "images")
        paires.append(
            {
                "label": lab,
                "gain_images_mb": None if c_t is None or c_e is None else c_t - c_e,
                "surcout_s": num(((e or {}).get("counters") or {}).get("detection_overhead_s")),
                "pic_temoin_mb": num(t.get("peak_job_mb")),
                "pic_essai_mb": num((e or {}).get("peak_job_mb")),
            }
        )
    comp = None
    for c in (sorties or {}).get("comparaisons") or []:
        if isinstance(c, dict) and (c.get("temoin"), c.get("essai")) == labels:
            comp = c
            break
    identiques = None if comp is None else bool(comp.get("identique"))
    verdict, motif = _verdict(paires, comp)
    return {
        "verdict": verdict,
        "motif": motif,
        "temoin": labels[0],
        "essai": labels[1],
        "seuils": {
            "gain_min_mb": GAIN_MIN_MB,
            "surcout_max_s": SURCOUT_MAX_S,
            "pic_marge_mb": PEAK_MARGIN_MB,
        },
        "paires": paires,
        "sorties_identiques": identiques,
    }


def _verdict(paires: list[dict[str, Any]], comp: dict[str, Any] | None) -> tuple[str, str]:
    ind = "indéterminée"
    if not paires:
        return ind, "aucune paire mesurée dans les deux séries"
    if comp is None:
        return ind, "critère 1 : comparaison des sorties absente"
    if not comp.get("identique"):
        return "écartée", "critère 1 : sorties différentes entre témoin et essai"
    for p in paires:
        if p["gain_images_mb"] is None:
            return ind, f"critère 2 : valeur absente ({p['label']})"
        if p["gain_images_mb"] < GAIN_MIN_MB:
            return "écartée", (
                "critère 2 : gain mémoire pendant images inférieur à 256 Mio "
                f"({p['label']} : {f(p['gain_images_mb'], 0)} Mio)"
            )
    for p in paires:
        if p["surcout_s"] is None:
            return ind, f"critère 3 : valeur absente ({p['label']})"
        if p["surcout_s"] > SURCOUT_MAX_S:
            return "écartée", (
                "critère 3 : surcoût de la frontière supérieur à 5 s "
                f"({p['label']} : {f(p['surcout_s'], 1)} s)"
            )
    for p in paires:
        if p["pic_temoin_mb"] is None or p["pic_essai_mb"] is None:
            return ind, f"critère 4 : valeur absente ({p['label']})"
        if p["pic_essai_mb"] > p["pic_temoin_mb"] + PEAK_MARGIN_MB:
            return "écartée", (
                f"critère 4 : pic du Job de l'essai supérieur au témoin + 256 Mio ({p['label']})"
            )
    return "retenue", "4 critères tenus"


def moteur(
    temoin: dict[str, dict[str, Any]],
    essai: dict[str, dict[str, Any]],
    banc: dict[str, Any] | None,
    memory_mb: float | None,
) -> dict[str, Any]:
    """Règle fixe du moteur de rendu : trois critères, le premier en défaut fait foi."""
    paires: list[dict[str, Any]] = []
    for lab, t in temoin.items():
        e = essai.get(lab)
        if not (measured(t) and measured(e)):
            continue
        s_t = num(stage_map(t).get("images", {}).get("seconds"))
        s_e = num(stage_map(e).get("images", {}).get("seconds"))
        cnt = (e or {}).get("counters") or {}
        total, culled = num(cnt.get("images_triangles")), num(cnt.get("images_triangles_culled"))
        paires.append(
            {
                "label": lab,
                "images_temoin_s": s_t,
                "images_essai_s": s_e,
                "ratio": None if s_t is None or s_e is None or s_t <= 0 else s_e / s_t,
                "pic_temoin_mb": num(t.get("peak_job_mb")),
                "pic_essai_mb": num((e or {}).get("peak_job_mb")),
                "elimines_pct": None if not total or culled is None else 100 * culled / total,
            }
        )
    oracle = (banc or {}).get("oracle")
    verdict, motif = _verdict_moteur(paires, oracle, memory_mb)
    if verdict == "zbuffer":
        phrase = "Moteur de rendu : z-buffer retenu (3 critères tenus)."
    elif verdict == "painter":
        phrase = f"Moteur de rendu : peintre retenu ({motif})."
    elif verdict == "à corriger":
        phrase = f"Moteur de rendu : z-buffer à corriger ({motif})."
    else:
        phrase = f"Moteur de rendu : indéterminé ({motif})."
    return {
        "verdict": verdict,
        "motif": motif,
        "phrase": phrase,
        "seuils": {"temps_max_ratio": TEMPS_MAX_RATIO, "pic_marge_mb": ENGINE_PEAK_MARGIN_MB},
        "paires": paires,
        "oracle": oracle if isinstance(oracle, dict) else None,
    }


def _verdict_moteur(
    paires: list[dict[str, Any]], oracle: Any, memory_mb: float | None
) -> tuple[str, str]:
    ind = "indéterminé"
    if not paires:
        return ind, "aucune paire mesurée dans les deux séries"
    zb = oracle.get("zbuffer") if isinstance(oracle, dict) else None
    erreurs = zb.get("erreurs") if isinstance(zb, dict) else None
    if not isinstance(erreurs, int) or isinstance(erreurs, bool):
        return ind, "critère 1 : valeur absente"
    if erreurs > 0:
        return "à corriger", f"critère 1 : {erreurs} erreur(s) d'objet du z-buffer contre l'oracle"
    for p in paires:
        if p["ratio"] is None:
            return ind, f"critère 2 : valeur absente ({p['label']})"
        if p["ratio"] > TEMPS_MAX_RATIO:
            return "painter", (
                "critère 2 : étape images au-dessus de 50 % de la référence "
                f"({p['label']} : {f(p['images_essai_s'], 1)} s "
                f"contre {f(p['images_temoin_s'], 1)} s)"
            )
    for p in paires:
        if p["pic_temoin_mb"] is None or p["pic_essai_mb"] is None or memory_mb is None:
            return ind, f"critère 3 : valeur absente ({p['label']})"
        if p["pic_essai_mb"] > p["pic_temoin_mb"] + ENGINE_PEAK_MARGIN_MB or (
            p["pic_essai_mb"] >= memory_mb
        ):
            return "painter", (
                "critère 3 : pic du Job au-delà de la référence + 1 024 Mio ou du plafond "
                f"({p['label']})"
            )
    return "zbuffer", "3 critères tenus"


def _somme_etapes(pair: dict[str, Any] | None, noms: tuple[str, ...]) -> float | None:
    """Somme des secondes des étapes `noms` d'une paire ; une étape absente compte 0 s."""
    stages = stage_map(pair)
    total = 0.0
    for nom in noms:
        if nom not in stages:
            continue
        s = num(stages[nom].get("seconds"))
        if s is None:
            return None
        total += s
    return total


def cache_geometrie(
    temoin: dict[str, dict[str, Any]],
    essai: dict[str, dict[str, Any]],
    sorties: dict[str, Any] | None,
    labels: tuple[str, str],
    memory_mb: float | None,
    premiere: str | None,
) -> dict[str, Any]:
    """Règle fixe du cache de géométrie (EXE-02) : un verdict par usage, quatre critères chacun.

    `premiere` est l'étiquette de la première paire de l'essai (dossier du cache vide).
    """
    comp = None
    for c in (sorties or {}).get("comparaisons") or []:
        if isinstance(c, dict) and (c.get("temoin"), c.get("essai")) == labels:
            comp = c
            break
    comparees = {
        str(p.get("label")): p
        for p in ((comp or {}).get("pairs") or [])
        if isinstance(p, dict) and p.get("comparee")
    }
    res: dict[str, Any] = {
        "temoin": labels[0],
        "essai": labels[1],
        "seuils": {
            "gain_max_ratio": CACHE_GAIN_MAX_RATIO,
            "froid_ratio": CACHE_FROID_RATIO,
            "froid_marge_s": CACHE_FROID_MARGE_S,
            "pic_marge_mb": CACHE_PEAK_MARGIN_MB,
        },
    }
    for usage, noms in CACHE_ETAPES.items():
        paires: list[dict[str, Any]] = []
        for lab, t in temoin.items():
            e = essai.get(lab)
            if not (measured(t) and measured(e)):
                continue
            s_t, s_e = _somme_etapes(t, noms), _somme_etapes(e, noms)
            paires.append(
                {
                    "label": lab,
                    "etapes_temoin_s": s_t,
                    "etapes_essai_s": s_e,
                    "ratio": None if s_t is None or s_e is None or s_t <= 0 else s_e / s_t,
                    "pic_temoin_mb": num(t.get("peak_job_mb")),
                    "pic_essai_mb": num((e or {}).get("peak_job_mb")),
                }
            )
        verdict, motif = _verdict_cache(usage, paires, comp, comparees, memory_mb, premiere)
        nom = "détection" if usage == "detection" else "rendu"
        somme_t = _somme_liste([p["etapes_temoin_s"] for p in paires])
        somme_e = _somme_liste([p["etapes_essai_s"] for p in paires])
        res[usage] = {
            "verdict": verdict,
            "motif": motif,
            "phrase": f"Cache de géométrie, usage {nom} : {verdict} ({motif}).",
            "paires": paires,
            "somme_temoin_s": somme_t,
            "somme_essai_s": somme_e,
        }
    return res


def _somme_liste(valeurs: list[float | None]) -> float | None:
    if any(v is None for v in valeurs):
        return None
    return float(sum(v for v in valeurs if v is not None))


def _png_ok(p: dict[str, Any]) -> bool | None:
    png = p.get("png")
    if not isinstance(png, dict):
        return None
    vals = [png.get("differents"), png.get("absents_essai"), png.get("absents_temoin")]
    if any(not isinstance(v, int) or isinstance(v, bool) for v in vals):
        return None
    return all(v == 0 for v in vals)


def _verdict_cache(
    usage: str,
    paires: list[dict[str, Any]],
    comp: dict[str, Any] | None,
    comparees: dict[str, dict[str, Any]],
    memory_mb: float | None,
    premiere: str | None,
) -> tuple[str, str]:
    ind = "indéterminé"
    if not paires:
        return ind, "aucune paire mesurée dans les deux séries"
    if comp is None:
        return ind, "critère 1 : comparaison des sorties absente"
    if not comparees:
        return ind, "critère 1 : aucune paire comparée"
    for lab, p in comparees.items():
        oks = [p.get("clashes_identique"), p.get("bcf_input_identique")]
        if usage == "rendu":
            oks.append(_png_ok(p))
        if any(not isinstance(v, bool) for v in oks):
            return ind, f"critère 1 : valeur absente ({lab})"
        if not all(oks):
            quoi = "sorties" if usage == "detection" else "sorties ou PNG"
            return "écarté", f"critère 1 : {quoi} différents entre témoin et essai ({lab})"
    if any(p["etapes_temoin_s"] is None or p["etapes_essai_s"] is None for p in paires):
        return ind, "critère 2 : valeur absente"
    somme_t = sum(p["etapes_temoin_s"] for p in paires)
    somme_e = sum(p["etapes_essai_s"] for p in paires)
    if somme_t <= 0:
        return ind, "critère 2 : somme du témoin nulle"
    if somme_e > CACHE_GAIN_MAX_RATIO * somme_t:
        return "écarté", (
            "critère 2 : gain inférieur à 20 % "
            f"(essai {f(somme_e, 1)} s contre témoin {f(somme_t, 1)} s)"
        )
    froide = next((p for p in paires if p["label"] == premiere), None)
    if froide is None:
        return ind, "critère 3 : première paire de l'essai non mesurée dans les deux séries"
    limite = froide["etapes_temoin_s"] * CACHE_FROID_RATIO + CACHE_FROID_MARGE_S
    if froide["etapes_essai_s"] > limite:
        return "écarté", (
            "critère 3 : surcoût à froid supérieur à 5 % + 2 s "
            f"({froide['label']} : {f(froide['etapes_essai_s'], 1)} s "
            f"contre {f(froide['etapes_temoin_s'], 1)} s)"
        )
    for p in paires:
        if p["pic_temoin_mb"] is None or p["pic_essai_mb"] is None or memory_mb is None:
            return ind, f"critère 4 : valeur absente ({p['label']})"
        if p["pic_essai_mb"] > p["pic_temoin_mb"] + CACHE_PEAK_MARGIN_MB or (
            p["pic_essai_mb"] >= memory_mb
        ):
            return "écarté", (
                f"critère 4 : pic du Job au-delà du témoin + 256 Mio ou du plafond ({p['label']})"
            )
    return "retenu", "4 critères tenus"


def _secondes(pair: dict[str, Any], nom: str) -> float | None:
    return num(stage_map(pair).get(nom, {}).get("seconds"))


def _ms_par_sujet(secondes: float | None, sujets: float | None) -> float | None:
    if secondes is None or not sujets:
        return None
    return secondes * 1000.0 / sujets


def echelle(rep: dict[str, Any], serie: str) -> dict[str, Any]:
    """Règle fixe PERF-05 (phase 11) : le post-traitement tient l'échelle, deux critères.

    Critère 1 : l'étape la plus longue du post-traitement n'est ni titles, ni bcf_doc, ni
    bcf_write. Critère 2 : le coût par sujet à l'échelle reste dans 1,5 fois celui de la plus
    petite paire d'au moins 1 000 sujets, et l'exposant du banc BCF ne dépasse pas 1,15.
    """
    pairs = [p for p in rep["pairs"] if isinstance(p, dict) and measured(p)]
    lineaires: list[dict[str, Any]] = []
    for p in pairs:
        sujets = num(p.get("bcf_topics"))
        if sujets is None or sujets < ECHELLE_LINEAIRE_MIN:
            continue
        titles, bcf_write = _secondes(p, "titles"), _secondes(p, "bcf_write")
        spatial = num((p.get("counters") or {}).get(COMPTEUR_SPATIAL))
        longues = [(n, _secondes(p, n)) for n in POST_ETAPES]
        presentes = [(n, s) for n, s in longues if s is not None]
        plus = max(presentes, key=lambda t: t[1]) if presentes else (None, None)
        lineaires.append(
            {
                "label": str(p.get("label")),
                "bcf_topics": sujets,
                "plus_longue": plus[0],
                "plus_longue_s": plus[1],
                "titles_s": titles,
                "bcf_doc_s": _secondes(p, "bcf_doc"),
                "bcf_write_s": bcf_write,
                "titles_spatial_s": spatial,
                "titles_ms_par_sujet": _ms_par_sujet(titles, sujets),
                "bcf_ms_par_sujet": _ms_par_sujet(bcf_write, sujets),
            }
        )
    banc = rep.get("banc")
    scaling = banc.get("bcf_scaling") if isinstance(banc, dict) else None
    exposant = None
    if isinstance(scaling, dict):
        exposant = num((scaling.get("fit") or {}).get("exponent_k"))
    verdict, motif = _verdict_echelle(lineaires, scaling, exposant)
    return {
        "serie": serie,
        "verdict": verdict,
        "motif": motif,
        "phrase": f"Échelle PERF-05 ({serie}) : {verdict} ({motif}).",
        "paires": lineaires,
        "banc_exposant": exposant,
        "seuils": {
            "sujets_min": ECHELLE_SUJETS_MIN,
            "lineaire_min": ECHELLE_LINEAIRE_MIN,
            "ratio_max": ECHELLE_RATIO_MAX,
            "exposant_max": ECHELLE_EXPOSANT_MAX,
        },
    }


def _verdict_echelle(
    lineaires: list[dict[str, Any]], scaling: Any, exposant: float | None
) -> tuple[str, str]:
    ind = "indéterminé"
    eligibles = [p for p in lineaires if p["bcf_topics"] >= ECHELLE_SUJETS_MIN]
    if not eligibles:
        return ind, "aucune paire mesurée d'au moins 2 000 sujets"
    for p in eligibles:
        for cle, nom in (
            ("titles_s", "titles"),
            ("bcf_doc_s", "bcf_doc"),
            ("bcf_write_s", "bcf_write"),
            ("titles_spatial_s", COMPTEUR_SPATIAL),
        ):
            if p[cle] is None:
                return ind, f"valeur absente ({p['label']} : {nom})"
    for p in eligibles:
        if p["plus_longue"] in ECHELLE_CIBLES:
            return "non tenu", (
                f"critère 1 : {p['plus_longue']} est l'étape la plus longue du "
                f"post-traitement ({p['label']})"
            )
    petite = min(lineaires, key=lambda p: p["bcf_topics"])
    grande = max(eligibles, key=lambda p: p["bcf_topics"])
    evalue = False
    if petite is not grande:
        evalue = True
        for etape, cle in (("titles", "titles_ms_par_sujet"), ("bcf_write", "bcf_ms_par_sujet")):
            a, b = petite[cle], grande[cle]
            if a is None or b is None:
                return ind, f"valeur absente ({petite['label']} : {etape})"
            if b > ECHELLE_RATIO_MAX * a:
                return "non tenu", (
                    f"critère 2 : {etape} {f(b, 2)} ms/sujet à {f(grande['bcf_topics'], 0)} sujets "
                    f"contre {f(a, 2)} ms/sujet à {f(petite['bcf_topics'], 0)} sujets (> 1,5)"
                )
    if isinstance(scaling, dict):
        if exposant is None:
            return ind, "banc BCF sans exposant"
        if exposant > ECHELLE_EXPOSANT_MAX:
            return "non tenu", f"critère 2 : banc BCF super-linéaire (exposant {f(exposant, 2)})"
        evalue = True
    if not evalue:
        return ind, "critère 2 : linéarité non évaluable"
    noms: list[str] = []
    for p in eligibles:
        if p["plus_longue"] not in noms:
            noms.append(str(p["plus_longue"]))
    k = f(exposant, 2) if exposant is not None else "non mesuré"
    return "tenu", (
        f"2 critères tenus ({len(eligibles)} paire(s) d'au moins 2 000 sujets ; "
        f"étape la plus longue : {', '.join(noms)} ; exposant du banc BCF {k})"
    )


def preuve(rep: dict[str, Any], serie: str) -> dict[str, Any]:
    """Règle fixe PERF-06 (phase 11) : chaque paire tient sous 8 192 Mio et 3 600 s.

    Un échec, un délai ou un dépassement mesuré donne « non tenu » avant tout manque de données.
    """
    limites = (rep.get("environment") or {}).get("limits") or {}
    plafonds_ok = (
        num(limites.get("memory_mb")) == PREUVE_MEMOIRE_MB
        and num(limites.get("timeout_s")) == PREUVE_DELAI_S
    )
    pairs = [p for p in rep["pairs"] if isinstance(p, dict)]
    pairs.sort(key=lambda p: str(p.get("label")))
    paires: list[dict[str, Any]] = []
    for p in pairs:
        statut = str(p.get("status"))
        peak, total = num(p.get("peak_job_mb")), num(p.get("total_s"))
        paires.append(
            {
                "label": str(p.get("label")),
                "statut": statut,
                "total_s": total,
                "peak_job_mb": peak,
                "bcf_topics": p.get("bcf_topics"),
                "ok": statut == MESUREE
                and p.get("error_type") is None
                and peak is not None
                and peak < PREUVE_MEMOIRE_MB
                and total is not None
                and total < PREUVE_DELAI_S,
            }
        )
    verdict, motif = _verdict_preuve(plafonds_ok, pairs, paires, rep)
    mesurees = [p for p in paires if p["statut"] == MESUREE]
    pics = [p["peak_job_mb"] for p in mesurees if p["peak_job_mb"] is not None]
    durees = [p["total_s"] for p in mesurees if p["total_s"] is not None]
    return {
        "serie": serie,
        "verdict": verdict,
        "motif": motif,
        "phrase": f"Preuve PERF-06 ({serie}) : {verdict} ({motif}).",
        "paires": paires,
        "pic_max_mb": max(pics) if pics else None,
        "duree_max_s": max(durees) if durees else None,
        "non_rejouables": rep.get("non_rejouables"),
        "seuils": {"memoire_mb": PREUVE_MEMOIRE_MB, "delai_s": PREUVE_DELAI_S},
    }


def _verdict_preuve(
    plafonds_ok: bool,
    pairs: list[dict[str, Any]],
    paires: list[dict[str, Any]],
    rep: dict[str, Any],
) -> tuple[str, str]:
    ind = "indéterminé"
    if not plafonds_ok:
        return ind, "conditions de la série différentes de 8 192 Mio / 3 600 s"
    non_mesurees = 0
    for p, q in zip(pairs, paires, strict=True):
        statut = q["statut"]
        if statut.startswith("non mesurée"):
            non_mesurees += 1
            continue
        if statut != MESUREE or p.get("error_type") is not None:
            return "non tenu", f"{q['label']} : {statut}"
        if q["peak_job_mb"] is not None and q["peak_job_mb"] >= PREUVE_MEMOIRE_MB:
            return "non tenu", (
                f"{q['label']} : pic du Job {f(q['peak_job_mb'], 0)} Mio, plafond 8 192 Mio"
            )
        if q["total_s"] is not None and q["total_s"] >= PREUVE_DELAI_S:
            return "non tenu", f"{q['label']} : durée {f(q['total_s'], 1)} s, délai 3 600 s"
    if non_mesurees:
        return ind, f"{non_mesurees} paire(s) non mesurée(s)"
    rejouables = num(rep.get("non_rejouables"))
    if rejouables:
        return ind, f"{f(rejouables, 0)} paire(s) non rejouable(s)"
    for q in paires:
        if q["peak_job_mb"] is None or q["total_s"] is None:
            return ind, f"valeur absente ({q['label']})"
    if not paires:
        return ind, "aucune paire"
    pics = [q["peak_job_mb"] for q in paires]
    durees = [q["total_s"] for q in paires]
    return "tenu", (
        f"{len(paires)} paire(s) mesurée(s) sous 8 192 Mio et 3 600 s ; "
        f"pic maximal {f(max(pics), 0)} Mio ; durée maximale {f(max(durees), 1)} s"
    )


def _gain_pct(avant: float | None, apres: float | None) -> float | None:
    if avant is None or apres is None or avant <= 0:
        return None
    return (avant - apres) / avant * 100.0


def _plafonds(rep: dict[str, Any]) -> dict[str, float | None]:
    limites = (rep.get("environment") or {}).get("limits") or {}
    return {"memory_mb": num(limites.get("memory_mb")), "timeout_s": num(limites.get("timeout_s"))}


def _bornes(pairs: list[dict[str, Any]]) -> list[float | None]:
    sujets = [v for p in pairs if (v := num(p.get("bcf_topics"))) is not None]
    return [min(sujets), max(sujets)] if sujets else [None, None]


def bilan_final(avant: dict[str, Any], rep: dict[str, Any], serie: str) -> dict[str, Any]:
    """Bilan final MES-03 (phase 11) : durées, pics et sujets par paire, sommes par étape."""
    ref, cur = by_label(avant), by_label(rep)
    mes_a = [p for p in ref.values() if measured(p)]
    mes_b = [p for p in cur.values() if measured(p)]
    communes = [lab for lab in ref if measured(ref[lab]) and measured(cur.get(lab))]
    paires: list[dict[str, Any]] = []
    for lab in communes:
        a, b = ref[lab], cur[lab]
        da, db = num(a.get("total_s")), num(b.get("total_s"))
        paires.append(
            {
                "label": lab,
                "duree_avant_s": da,
                "duree_apres_s": db,
                "gain_pct": _gain_pct(da, db),
                "pic_avant_mb": num(a.get("peak_job_mb")),
                "pic_apres_mb": num(b.get("peak_job_mb")),
                "sujets_avant": a.get("bcf_topics"),
                "sujets_apres": b.get("bcf_topics"),
            }
        )
    somme_a = _somme_liste([p["duree_avant_s"] for p in paires]) if paires else None
    somme_b = _somme_liste([p["duree_apres_s"] for p in paires]) if paires else None
    pics_a = [v for p in mes_a if (v := num(p.get("peak_job_mb"))) is not None]
    pics_b = [v for p in mes_b if (v := num(p.get("peak_job_mb"))) is not None]
    au_a = sum(1 for v in pics_a if v >= PREUVE_MEMOIRE_MB)
    au_b = sum(1 for v in pics_b if v >= PREUVE_MEMOIRE_MB)
    noms: list[str] = []
    for lab in communes:
        for pair in (ref[lab], cur[lab]):
            for nom in stage_map(pair):
                if nom not in noms:
                    noms.append(nom)
    etapes: list[dict[str, Any]] = []
    for nom in noms:
        dans_a = any(nom in stage_map(ref[lab]) for lab in communes)
        dans_b = any(nom in stage_map(cur[lab]) for lab in communes)
        statut = (
            "supprimée" if dans_a and not dans_b else "ajoutée" if dans_b and not dans_a else ""
        )
        etapes.append(
            {
                "nom": nom,
                "statut": statut,
                "somme_avant_s": _somme_nom(ref, communes, nom),
                "somme_apres_s": _somme_nom(cur, communes, nom),
            }
        )
    pa, pb = _plafonds(avant), _plafonds(rep)
    pic_a = max(pics_a) if pics_a else None
    pic_b = max(pics_b) if pics_b else None
    gain = _gain_pct(somme_a, somme_b)
    phrase = (
        f"Bilan final ({serie}) : durée du jeu {f(somme_a, 1)} s → {f(somme_b, 1)} s "
        f"({f(gain, 1)} %), pic maximal {f(pic_a, 0)} → {f(pic_b, 0)} Mio, "
        f"paires au-delà de 8 192 Mio : {au_a} avant, {au_b} après."
    )
    return {
        "serie": serie,
        "phrase": phrase,
        "plafonds": {"avant": pa, "apres": pb, "differents": pa != pb},
        "sujets": {"avant": _bornes(mes_a), "apres": _bornes(mes_b)},
        "paires": paires,
        "somme_avant_s": somme_a,
        "somme_apres_s": somme_b,
        "gain_pct": gain,
        "pic_max_avant_mb": pic_a,
        "pic_max_apres_mb": pic_b,
        "au_dela_avant": au_a,
        "au_dela_apres": au_b,
        "etapes": etapes,
    }


def _somme_nom(pairs: dict[str, dict[str, Any]], labels: list[str], nom: str) -> float | None:
    valeurs = [
        s
        for lab in labels
        if nom in (m := stage_map(pairs[lab])) and (s := num(m[nom].get("seconds"))) is not None
    ]
    return float(sum(valeurs)) if valeurs else None


def parallelisme(parallele: dict[str, Any] | None) -> dict[str, Any]:
    """Ligne de parallélisme du bilan : non mesuré ici, recommandation de la phase 10 si fournie."""
    base = "Parallélisme : non mesuré dans cette mesure ; preuve valable pour max_parallel_jobs = 1"
    verdict = (parallele or {}).get("verdict")
    recommande = (parallele or {}).get("recommande")
    if parallele is None:
        ligne = f"{base}."
    elif verdict == "fixé":
        ligne = f"{base}; nombre recommandé par la mesure de la phase 10 : {recommande}."
    else:
        ligne = f"{base}; recommandation de la phase 10 : indéterminée."
    return {
        "mesure": False,
        "verdict_phase_10": verdict,
        "recommande_phase_10": recommande,
        "ligne": ligne,
    }


def _sorties_citees(sorties: dict[str, Any]) -> dict[str, Any]:
    comps = [
        {k: c.get(k) for k in ("temoin", "essai", "identique", "paires_comparees")}
        for c in sorties.get("comparaisons") or []
        if isinstance(c, dict)
    ]
    contrats = [
        {k: c.get(k) for k in ("etiquette", "verdict", "phrase")}
        for c in sorties.get("contrats") or []
        if isinstance(c, dict)
    ]
    return {"comparaisons": comps, "contrats": contrats}


# --------------------------------------------------------------------------------------- rendu


def _cond(rep: dict[str, Any]) -> tuple[str, str, str]:
    env = rep.get("environment") or {}
    git, limits = env.get("git") or {}, env.get("limits") or {}
    commit = str(git.get("commit") or "-")[:10]
    return commit, f(limits.get("memory_mb"), 0), f(limits.get("timeout_s"), 0)


def render_md(
    titre: str, avant: dict[str, Any], series: dict[str, dict[str, Any]], cmp: dict[str, Any]
) -> str:
    names = list(series)
    md: list[str] = [f"# {titre}", "", "## Conditions", ""]
    rows = []
    for lab, rep in (("avant", avant), *series.items()):
        commit, mem, delai = _cond(rep)
        rows.append([lab, commit, mem, delai])
    md += [table(["série", "commit", "plafond (Mio)", "délai (s)"], rows), ""]

    md += ["## Conflits détectés", ""]
    rows = [[p["label"], *[p["conflits"].get(k) for k in ("avant", *names)]] for p in cmp["pairs"]]
    md += [table(["paire", "avant", *names], rows), ""]
    verdict = "oui" if cmp["identiques"] == cmp["comparees"] else "non"
    md.append(
        f"Conflits identiques à la référence : {verdict} ({cmp['identiques']}/{cmp['comparees']})"
    )
    md += [f"écart : {e}" for e in cmp["ecarts"]]
    md += ["", "## Étapes par paire", ""]
    for p in cmp["pairs"]:
        md += [f"### {p['label']}", ""]
        head = ["étape", "durée avant (s)", *[f"durée {n} (s)" for n in names]]
        head += ["commit fin avant (Mio)", *[f"commit fin {n} (Mio)" for n in names]]
        rows = []
        for e in p["etapes"]:
            label = e["nom"] + (f" ({e['statut']})" if e["statut"] else "")
            a = e["avant"] or {}
            ss = [e["series"][n] or {} for n in names]
            rows.append(
                [
                    label,
                    f(a.get("seconds"), 2),
                    *[f(s.get("seconds"), 2) for s in ss],
                    f(a.get("commit_end_mb"), 0),
                    *[f(s.get("commit_end_mb"), 0) for s in ss],
                ]
            )
        md += [table(head, rows), ""]
    md += ["## Totaux", ""]
    rows = []
    for p in cmp["pairs"]:
        for k in ("avant", *names):
            t = p["totaux"][k]
            rows.append(
                [p["label"], k, f(t["total_s"], 1), f(t["peak_job_mb"], 0), t["bcf_topics"]]
            )
    md += [
        table(["paire", "série", "durée totale (s)", "pic du Job (Mio)", "sujets BCF"], rows),
        "",
    ]
    for n in names:
        im = images_total(list(by_label(series[n]).values()))
        if im:
            md.append(
                f"Images ({n}) : demandées {im['requested']}, rendues {im['rendered']}, "
                f"sans géométrie {im['no_geometry']}, en erreur {im['failed']}, "
                f"plafond {im['capped']}, budget {im['over_budget']}."
            )
    md += ["", "## Libération mémoire", ""]
    rows = []
    for p in cmp["pairs"]:
        for n in names:
            r = p["recul_mb"][n]
            rows.append(
                [p["label"], n, f(r["apres_detection"], 0), f(r["apres_liberation_ifc"], 0)]
            )
    md += [
        table(
            [
                "paire",
                "série",
                "recul après détection (Mio)",
                "recul après libération des IFC (Mio)",
            ],
            rows,
        ),
        "",
        "## Décisions proposées pour les phases 8 et 9",
        "",
    ]
    d = cmp["decisions"]
    md.append(
        f"- mémoire {d['memoire']} : {d['memoire_texte']} (recul minimal {RECUL_MIN_MB} Mio)."
    )
    for n, s in d["series"].items():
        part = s["part_ouverture_triangulation_pct"]
        md.append(f"- {n} : part ouverture + triangulation {f(part, 1)} % : {s['exe02']}.")
        pc = s["parts_images_pct"]
        cible = s["cible_phase_9"]
        md.append(
            f"- {n} : {f(s['ms_par_image'], 2)} ms par image, "
            f"projection {f(pc['projection'], 1)} %, "
            f"dessin {f(pc['dessin'], 1)} %, PNG {f(pc['PNG'], 1)} % ; "
            + (
                f"phase 9 : cible prioritaire = {cible}."
                if cible
                else "phase 9 : images non mesurées."
            )
        )
        md.append(
            f"- {n} : fusible déclenché : {s['fusible_paires']} paire(s), "
            f"{s['images_hors_budget']} image(s) hors budget."
        )
    fr = d.get("frontiere")
    if fr:
        md += ["", "## Frontière de processus de détection (phase 8)", ""]
        md += [f"Frontière de processus : {fr['verdict']} ({fr['motif']}).", ""]
        rows = [
            [
                p["label"],
                f(p["gain_images_mb"], 0),
                f(p["surcout_s"], 1),
                f(p["pic_temoin_mb"], 0),
                f(p["pic_essai_mb"], 0),
            ]
            for p in fr["paires"]
        ]
        head = [
            "paire",
            "gain mémoire pendant images (Mio)",
            "surcoût (s)",
            "pic du Job témoin (Mio)",
            "pic du Job essai (Mio)",
        ]
        md += [table(head, rows), ""]
        md.append(
            "Seuils : gain ≥ 256 Mio, surcoût ≤ 5 s, pic ≤ témoin + 256 Mio, sorties identiques."
        )
    mo = d.get("moteur")
    if mo:
        md += ["", "## Moteur de rendu (phase 9)", "", mo["phrase"], ""]
        rows = [
            [
                p["label"],
                f(p["images_temoin_s"], 1),
                f(p["images_essai_s"], 1),
                f(p["ratio"], 2),
                f(p["pic_temoin_mb"], 0),
                f(p["pic_essai_mb"], 0),
                f(p["elimines_pct"], 1),
            ]
            for p in mo["paires"]
        ]
        head = [
            "paire",
            "images témoin (s)",
            "images essai (s)",
            "ratio",
            "pic témoin (Mio)",
            "pic essai (Mio)",
            "triangles écartés (%)",
        ]
        md += [table(head, rows), ""]
        orc = mo.get("oracle") or {}
        zb, pt = orc.get("zbuffer") or {}, orc.get("painter") or {}
        md.append(
            f"Oracle : z-buffer {zb.get('erreurs', '-')} erreur(s) sur "
            f"{zb.get('echantillons', '-')} échantillons ({zb.get('sujets', '-')} sujets, "
            f"{zb.get('exclus', '-')} exclus) ; peintre {pt.get('erreurs', '-')} erreur(s)."
        )
        pcts = [p["elimines_pct"] for p in mo["paires"] if p["elimines_pct"] is not None]
        if pcts:
            lo, hi = f"{min(pcts):.1f}", f"{max(pcts):.1f}"
            md.append(
                f"Triangles écartés avant dessin : {lo} %"
                + ("" if lo == hi else f" à {hi} % selon la paire.")
            )
    ca = d.get("cache")
    if ca:
        md += ["", "## Cache de géométrie (phase 10)", ""]
        md += [ca["detection"]["phrase"], ca["rendu"]["phrase"], ""]
        head = [
            "paire",
            "étapes témoin (s)",
            "étapes essai (s)",
            "ratio",
            "pic témoin (Mio)",
            "pic essai (Mio)",
        ]
        for usage, titre in (("detection", "Usage détection"), ("rendu", "Usage rendu")):
            rows = [
                [
                    p["label"],
                    f(p["etapes_temoin_s"], 1),
                    f(p["etapes_essai_s"], 1),
                    f(p["ratio"], 2),
                    f(p["pic_temoin_mb"], 0),
                    f(p["pic_essai_mb"], 0),
                ]
                for p in ca[usage]["paires"]
            ]
            md += [f"### {titre}", "", table(head, rows), ""]
        md.append(
            "Seuils : sorties identiques, étapes de l'essai ≤ 0,80 fois le témoin, "
            "première paire de l'essai ≤ 1,05 fois le témoin + 2 s, "
            "pic du Job ≤ témoin + 256 Mio et sous le plafond."
        )
        md.append("")
        md.append(
            "Écart au conseil d'approche : le cache disque avait été écarté sur la prémisse que "
            "l'arbre ne se nourrit que de l'itérateur ; prémisse réfutée par la recherche de la "
            "phase 10 (arbre reconstruit depuis des tableaux, conflits identiques au bit près). "
            "Regroupement `pairs[]` écarté : changement de contrat (COMP-01) et travail sérialisé."
        )
    ec = d.get("echelle")
    if ec:
        md += ["", "## Échelle (PERF-05)", "", ec["phrase"], ""]
        rows = [
            [
                p["label"],
                f(p["bcf_topics"], 0),
                p["plus_longue"],
                f(p["plus_longue_s"], 1),
                f(p["titles_s"], 1),
                f(p["titles_spatial_s"], 1),
                f(p["bcf_write_s"], 1),
                f(p["titles_ms_par_sujet"], 2),
                f(p["bcf_ms_par_sujet"], 2),
            ]
            for p in ec["paires"]
        ]
        head = [
            "paire",
            "sujets",
            "étape la plus longue",
            "durée (s)",
            "titles (s)",
            "dont références spatiales (s)",
            "bcf_write (s)",
            "titres (ms/sujet)",
            "BCF (ms/sujet)",
        ]
        md += [table(head, rows), ""]
        md.append(
            "Seuils : paires d'au moins 2 000 sujets, étape la plus longue hors titles, "
            "bcf_doc et bcf_write, ms/sujet à l'échelle ≤ 1,5 fois la plus petite paire "
            "d'au moins 1 000 sujets, exposant du banc BCF ≤ 1,15."
        )
    pr = d.get("preuve")
    if pr:
        md += ["", "## Preuve (PERF-06)", ""]
        md += [e["phrase"] for e in pr]
        for e in pr:
            rows = [
                [
                    p["label"],
                    p["statut"],
                    f(p["total_s"], 1),
                    f(p["peak_job_mb"], 0),
                    p["bcf_topics"],
                ]
                for p in e["paires"]
            ]
            head = ["paire", "statut", "durée totale (s)", "pic du Job (Mio)", "sujets BCF"]
            md += ["", f"### {e['serie']}", "", table(head, rows)]
        md += [
            "",
            "Seuils : plafonds 8 192 Mio et 3 600 s exigés ; chaque paire mesurée, sans erreur, "
            "pic < 8 192 Mio, durée < 3 600 s ; aucune paire non mesurée ni non rejouable.",
        ]
    fin = d.get("final")
    if fin:
        md += ["", "## Bilan final", ""]
        for b in fin:
            pl_a, pl_b = b["plafonds"]["avant"], b["plafonds"]["apres"]
            ligne = (
                f"Plafonds : référence {f(pl_a['memory_mb'], 0)} Mio / "
                f"{f(pl_a['timeout_s'], 0)} s ; "
                f"{b['serie']} {f(pl_b['memory_mb'], 0)} Mio / {f(pl_b['timeout_s'], 0)} s"
            )
            if b["plafonds"]["differents"]:
                ligne += (
                    " (plafonds différents : les durées et pics ne se comparent qu'à titre "
                    "indicatif)."
                )
            else:
                ligne += "."
            sa, sb = b["sujets"]["avant"], b["sujets"]["apres"]
            md += [f"### {b['serie']}", "", ligne, ""]
            md += [
                f"Sujets BCF par paire : référence {f(sa[0], 0)} à {f(sa[1], 0)} ; "
                f"{b['serie']} {f(sb[0], 0)} à {f(sb[1], 0)}.",
                "",
            ]
            rows = [
                [
                    p["label"],
                    f(p["duree_avant_s"], 1),
                    f(p["duree_apres_s"], 1),
                    f(p["gain_pct"], 1),
                    f(p["pic_avant_mb"], 0),
                    f(p["pic_apres_mb"], 0),
                    p["sujets_avant"],
                    p["sujets_apres"],
                ]
                for p in b["paires"]
            ]
            head = [
                "paire",
                "durée avant (s)",
                "durée après (s)",
                "gain (%)",
                "pic avant (Mio)",
                "pic après (Mio)",
                "sujets avant",
                "sujets après",
            ]
            md += [table(head, rows), ""]
            rows = [
                [e["nom"], f(e["somme_avant_s"], 2), f(e["somme_apres_s"], 2), e["statut"]]
                for e in b["etapes"]
            ]
            md += [table(["étape", "somme avant (s)", "somme après (s)", "statut"], rows), ""]
            md += [b["phrase"], ""]
        so = d.get("sorties")
        if so:
            md += ["### Sorties et contrat du pipeline", ""]
            for c in so["comparaisons"]:
                oui = "oui" if c["identique"] else "non"
                md.append(
                    f"{c['temoin']} -> {c['essai']} : Sorties identiques : {oui} "
                    f"({c['paires_comparees'] if c['paires_comparees'] is not None else '-'} "
                    "paire(s) comparée(s))"
                )
            md += [str(c["phrase"]) for c in so["contrats"] if c.get("phrase")]
            md.append("")
        md.append(d["parallelisme"]["ligne"])
    md.append("")
    return "\n".join(md)


def build_json(
    titre: str, avant: dict[str, Any], series: dict[str, dict[str, Any]], cmp: dict[str, Any]
) -> dict[str, Any]:
    env = avant.get("environment") or {}
    return {
        "schema": 1,
        "titre": titre,
        "avant": {
            "commit": (env.get("git") or {}).get("commit"),
            "limits": env.get("limits"),
        },
        "series": list(series),
        "pairs": cmp["pairs"],
        "identiques": {"ok": cmp["identiques"], "sur": cmp["comparees"], "ecarts": cmp["ecarts"]},
        "decisions": cmp["decisions"],
    }


# --------------------------------------------------------------------------------------- principal


def _load_json(path: str | Path) -> dict[str, Any] | None:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def refuse(count: int) -> int:
    print(f"comparatif refusé : {count} terme(s) interdit(s)", file=sys.stderr)
    return 3


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--avant", required=True)
    ap.add_argument("--apres", action="append", default=[], metavar="LIBELLE=CHEMIN")
    ap.add_argument("--dest", required=True)
    ap.add_argument("--titre", default="Comparatif par étape")
    ap.add_argument("--interdits")
    ap.add_argument("--frontiere", metavar="TEMOIN:ESSAI")
    ap.add_argument("--cache", metavar="TEMOIN:ESSAI")
    ap.add_argument("--sorties")
    ap.add_argument("--moteur", metavar="ESSAI")
    ap.add_argument("--banc")
    ap.add_argument("--echelle", metavar="SERIE")
    ap.add_argument("--preuve", action="append", default=[], metavar="SERIE")
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--parallele", metavar="JSON")
    args = ap.parse_args(argv)
    avant = load_report(args.avant)
    if avant is None:
        print("--avant illisible ou sans liste pairs", file=sys.stderr)
        return 2
    if not args.apres:
        print("--apres LIBELLE=CHEMIN est requis", file=sys.stderr)
        return 2
    series: dict[str, dict[str, Any]] = {}
    for item in args.apres:
        name, sep, path = item.partition("=")
        rep = load_report(path) if sep and name.strip() else None
        if rep is None:
            print("--apres : entrée illisible, sans liste pairs ou mal formée", file=sys.stderr)
            return 2
        series[name.strip()] = rep
    front: dict[str, Any] | None = None
    if args.frontiere:
        t_lab, sep, e_lab = args.frontiere.partition(":")
        sorties = _load_json(args.sorties) if args.sorties else None
        if not sep or sorties is None or t_lab not in series or e_lab not in series:
            print(
                "--frontiere TEMOIN:ESSAI exige --sorties lisible et deux étiquettes de --apres",
                file=sys.stderr,
            )
            return 2
        front = frontiere(by_label(series[t_lab]), by_label(series[e_lab]), sorties, (t_lab, e_lab))
    elif args.sorties and not args.cache and not args.final:
        print("--sorties n'a de sens qu'avec --frontiere ou --cache, ou --final", file=sys.stderr)
        return 2
    cach: dict[str, Any] | None = None
    if args.cache:
        c_t, sep, c_e = args.cache.partition(":")
        sorties = _load_json(args.sorties) if args.sorties else None
        if not sep or sorties is None or c_t not in series or c_e not in series:
            print(
                "--cache TEMOIN:ESSAI exige --sorties lisible et deux étiquettes de --apres",
                file=sys.stderr,
            )
            return 2
        essai_rep = series[c_e]
        paires_essai = essai_rep.get("pairs") or []
        premiere = None
        if paires_essai and isinstance(paires_essai[0], dict):
            premiere = str(paires_essai[0].get("label"))
        memoire_c = num(((essai_rep.get("environment") or {}).get("limits") or {}).get("memory_mb"))
        cach = cache_geometrie(
            by_label(series[c_t]), by_label(essai_rep), sorties, (c_t, c_e), memoire_c, premiere
        )
    mot: dict[str, Any] | None = None
    if args.moteur:
        banc = _load_json(args.banc) if args.banc else None
        if banc is None or args.moteur not in series:
            print(
                "--moteur ESSAI exige --banc lisible et une étiquette de --apres", file=sys.stderr
            )
            return 2
        memoire = num(
            (((series[args.moteur].get("environment") or {}).get("limits")) or {}).get("memory_mb")
        )
        mot = moteur(by_label(avant), by_label(series[args.moteur]), banc, memoire)
    elif args.banc:
        print("--banc n'a de sens qu'avec --moteur", file=sys.stderr)
        return 2
    ech: dict[str, Any] | None = None
    if args.echelle:
        if args.echelle not in series:
            print("--echelle SERIE exige une étiquette de --apres", file=sys.stderr)
            return 2
        ech = echelle(series[args.echelle], args.echelle)
    preuves: list[dict[str, Any]] = []
    for nom in args.preuve:
        if nom not in series:
            print("--preuve SERIE exige une étiquette de --apres", file=sys.stderr)
            return 2
        preuves.append(preuve(series[nom], nom))
    finals: list[dict[str, Any]] = []
    sorties_finales: dict[str, Any] | None = None
    para: dict[str, Any] | None = None
    if args.parallele and not args.final:
        print("--parallele n'a de sens qu'avec --final", file=sys.stderr)
        return 2
    if args.final:
        if args.sorties:
            lues = _load_json(args.sorties)
            if lues is None:
                print("--sorties illisible", file=sys.stderr)
                return 2
            sorties_finales = _sorties_citees(lues)
        lu_para = _load_json(args.parallele) if args.parallele else None
        if args.parallele and lu_para is None:
            print("--parallele illisible", file=sys.stderr)
            return 2
        para = parallelisme(lu_para)
        finals = [bilan_final(avant, rep, nom) for nom, rep in series.items()]
    terms = anonymat.load_terms(args.interdits) if args.interdits else set()
    cmp = compare(avant, series)
    if args.final:
        cmp["decisions"]["final"] = finals
        cmp["decisions"]["parallelisme"] = para
        if sorties_finales is not None:
            cmp["decisions"]["sorties"] = sorties_finales
    if ech is not None:
        cmp["decisions"]["echelle"] = ech
    if preuves:
        cmp["decisions"]["preuve"] = preuves
    if front is not None:
        cmp["decisions"]["frontiere"] = front
    if mot is not None:
        cmp["decisions"]["moteur"] = mot
    if cach is not None:
        cmp["decisions"]["cache"] = cach
    md = render_md(args.titre, avant, series, cmp)
    js = json.dumps(
        build_json(args.titre, avant, series, cmp),
        ensure_ascii=False,
        indent=1,
        sort_keys=True,
        allow_nan=False,
    )
    bad = anonymat.check_denied(md, terms) + anonymat.check_denied(js, terms)
    if bad:
        return refuse(bad)
    dest = Path(args.dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    Path(f"{dest}.md").write_text(md, encoding="utf-8", newline="\n")
    Path(f"{dest}.json").write_text(js + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
