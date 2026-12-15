# SPDX-License-Identifier: MIT
"""Banc des scénarios parallèles et règle fixe du nombre de tâches en parallèle (EXE-01).

Environnement de dev. Deux sous-commandes :

    uv run python scripts/bench/parallele.py mesurer --jeu <jeu.json> --out <dossier> \
        --python <python du plugin bim> --n 1,2,4 [--budget-h H] [--phys-floor-mb 1024]
    uv run python scripts/bench/parallele.py rapport --out <dossier> --dest <préfixe> \
        [--sans-cache <dossier>] [--interdits <interdits.txt>] [--titre T]

`mesurer` pilote un vrai runner (`deskgate serve`) par scénario, avec sa propre configuration, son
propre dossier de données, son nom d'instance et son port, tous dans `--out` : la configuration et
les données de l'auteur ne sont jamais lues ni modifiées. Les paires du jeu sont soumises ensemble ;
les rappels sont reçus par un récepteur local.

Règle fixe, écrite avant toute mesure et jamais réglée sur des données réelles (scénarios P1,
P2, P4 ; N = `max_parallel_jobs`, budget = N x `memory_mb`). Un N est valide si :
  a) toutes les tâches finissent `succeeded`, aucune `memory_limit` ;
  b) le `clashes.json` de chaque paire est identique octet pour octet à celui de P1 ;
  c) la hausse de la mémoire engagée de la machine reste au plus égale au budget ;
  d) la mémoire physique disponible ne descend jamais sous 1 024 Mio.
Un scénario « non mesuré » ou « interrompu pour protection » n'est pas valide ; P1 non valide donne
« indéterminé ». Recommandation : le plus petit N valide dont le makespan est au plus 1,10 fois le
meilleur makespan valide.

Codes de retour de `rapport` : 0 réussi, 2 entrée illisible, 3 écriture refusée (anonymat).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PHYS_MIN_MB = 1024
MAKESPAN_TOL = 1.10
SAMPLE_HZ = 2.0
CAP_PREFIX = "bench."
MESURE = "mesuré"
NON_MESURE = "non mesuré"
INTERROMPU = "interrompu pour protection"
MOTIF_PHYS = "mémoire physique disponible sous 1 024 Mio"
SANS_CACHE_TITRE = "Ordonnancement seul (cache de géométrie désactivé, information hors règle)"
NOTE = (
    "Le pipeline de coordination soumet aujourd'hui les paires une par une (sous-workflow "
    "attendu) : le gain mesuré ici n'apparaîtra qu'après le passage du pipeline à une soumission "
    "simultanée (suite hors de ce dépôt). Chaque scénario part d'un cache de géométrie vide. "
    "La recommandation vaut pour la configuration livrée (défauts du cache de géométrie de la "
    "phase 10). Défaut du code : max_parallel_jobs = 1."
)


def _load(name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    if spec is None or spec.loader is None:
        raise ImportError(f"{name}.py introuvable")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


anonymat = _load("anonymat")
campagne = _load("campagne")


# ------------------------------------------------------------------------------------------ règle


def _by_label(scenario: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(t.get("label")): t for t in scenario.get("taches") or []}


def same_conflicts(scenario: dict[str, Any], p1: dict[str, Any] | None) -> bool:
    """Vrai si chaque paire a le même `clashes.json` que dans P1 (empreintes non nulles)."""
    if p1 is None:
        return False
    ref = _by_label(p1)
    mine = _by_label(scenario)
    if not mine or set(mine) != set(ref):
        return False
    for label, task in mine.items():
        sha = task.get("clashes_sha256")
        if not sha or sha != ref[label].get("clashes_sha256"):
            return False
    return True


def validite(
    scenario: dict[str, Any], p1: dict[str, Any] | None, budget_mb: int
) -> tuple[bool, str]:
    """Critères a à d dans l'ordre ; le motif est celui du premier en défaut."""
    statut = scenario.get("statut")
    if statut != MESURE:
        return False, str(scenario.get("motif") or statut or "scénario absent")
    taches = scenario.get("taches") or []
    if not taches:
        return False, "aucune tâche relevée"
    if any(t.get("error_code") == "memory_limit" for t in taches):
        return False, "une tâche a dépassé sa limite mémoire (memory_limit)"
    if any(t.get("status") != "succeeded" for t in taches):
        return False, "une tâche n'a pas fini en succeeded"
    if not same_conflicts(scenario, p1 if p1 is not None else scenario):
        return False, "conflits différents de P1 ou absents"
    hausse = scenario.get("commit_hausse_max_mb")
    if not isinstance(hausse, int | float):
        return False, "hausse de la mémoire engagée non relevée"
    if hausse > budget_mb:
        return False, "mémoire engagée au-delà du budget"
    phys = scenario.get("phys_dispo_min_mb")
    if not isinstance(phys, int | float):
        return False, "mémoire physique disponible non relevée"
    if phys < PHYS_MIN_MB:
        return False, MOTIF_PHYS
    return True, ""


def _fmt(x: float) -> str:
    return f"{x:.0f}"


def regle(scenarios: dict[int, dict[str, Any]]) -> dict[str, Any]:
    """Règle fixe EXE-01 : verdict, nombre recommandé, phrase et détail par scénario."""
    p1 = scenarios.get(1)
    detail: dict[int, dict[str, Any]] = {}
    for n in sorted(scenarios):
        sc = scenarios[n]
        budget = int(sc.get("budget_mb") or 0)
        if n == 1:
            ok, motif = validite(sc, None, budget)
        elif p1 is None:
            ok, motif = False, "scénario P1 absent"
        else:
            ok, motif = validite(sc, p1, budget)
        mk = sc.get("makespan_s")
        detail[n] = {
            "valide": ok,
            "motif": motif,
            "statut": sc.get("statut"),
            "makespan_s": float(mk) if isinstance(mk, int | float) else None,
        }
    out: dict[str, Any] = {
        "verdict": "indéterminé",
        "recommande": None,
        "motif": "",
        "phrase": "",
        "scenarios": detail,
        "seuils": {"phys_min_mb": PHYS_MIN_MB, "makespan_tol": MAKESPAN_TOL},
    }
    if 1 not in detail or not detail[1]["valide"]:
        motif = "P1 absent" if 1 not in detail else f"P1 non valide : {detail[1]['motif']}"
        out["motif"] = motif
        out["phrase"] = f"Nombre de tâches en parallèle recommandé : indéterminé ({motif})."
        return out
    valides = {n: d for n, d in detail.items() if d["valide"] and d["makespan_s"] is not None}
    best = min(d["makespan_s"] for d in valides.values())
    pick = min(n for n, d in valides.items() if d["makespan_s"] <= MAKESPAN_TOL * best)
    out["verdict"] = "fixé"
    out["recommande"] = pick
    out["motif"] = "plus petit N valide dans 10 % du meilleur makespan valide"
    out["phrase"] = (
        f"Nombre de tâches en parallèle recommandé : {pick} "
        f"(makespan {_fmt(valides[pick]['makespan_s'])} s contre "
        f"{_fmt(valides[1]['makespan_s'])} s pour N = 1)."
    )
    return out


# ------------------------------------------------------------------------------- configuration


def container_path(host: str, ifc_root: str) -> str:
    """Chemin hôte sous la racine commune des IFC -> chemin conteneur `/data/...`."""
    rel = os.path.relpath(host, ifc_root)
    if rel.startswith("..") or os.path.isabs(rel):
        raise ValueError("chemin hors de la racine commune des maquettes")
    rel = rel.replace("\\", "/")
    return "/data" if rel == "." else f"/data/{rel}"


def _q(path: str) -> str:
    text = Path(path).as_posix()
    if "'" in text:
        raise ValueError("apostrophe interdite dans un chemin de banc")
    return f"'{text}'"


def _toml_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        return repr(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ", ".join(_toml_value(v) for v in value) + "]"
    raise ValueError("réglage non représentable en TOML")


def runner_toml(
    *,
    n: int,
    memory_mb: int,
    port: int,
    token_sha256: str,
    ifc_root: str,
    work_root: str,
    cache_dir: str,
    python: str,
    timeout_s: int,
    pairs: list[dict[str, Any]],
    settings_overrides: list[tuple[str, Any]],
    bcf_exe: str | None,
    entry: str = "deskgate_bim.clash:run",
    pythonpath: list[str] | None = None,
) -> str:
    """`runner.toml` du scénario, validé par `parse_config` avant d'être rendu."""
    from deskgate.core.config import ConfigError, parse_config

    lines = [
        'host = "127.0.0.1"',
        f"port = {port}",
        f'token_sha256 = "{token_sha256}"',
        'callback_allowed_hosts = ["127.0.0.1"]',
        f"work_root = {_q(work_root)}",
        "",
        "[paths]",
        f"allowed_roots = [{_q(ifc_root)}, {_q(work_root)}]",
        "",
        "[[paths.mapping]]",
        'container = "/data"',
        f"host = {_q(ifc_root)}",
        "",
        "[[paths.mapping]]",
        'container = "/travail"',
        f"host = {_q(work_root)}",
        "",
        "[execution]",
        f"max_parallel_jobs = {n}",
        f"memory_budget_mb = {n * memory_mb}",
        "",
    ]
    for pair in pairs:
        cap = f'[capabilities."{CAP_PREFIX}{pair["label"]}"]'
        settings = campagne.run_settings(pair.get("settings") or {}, bcf_exe, settings_overrides)
        settings["geometry_cache_dir"] = Path(cache_dir).as_posix()
        lines += [
            cap,
            'kind = "python"',
            f"python = {_q(python)}",
            f"entry = {json.dumps(entry)}",
            f"timeout_max = {timeout_s}",
            f"memory_mb = {memory_mb}",
            'path_params = ["ifc_a", "ifc_b"]',
        ]
        if pythonpath:
            lines.append("pythonpath = [" + ", ".join(_q(p) for p in pythonpath) + "]")
        lines += ["", cap.replace("]", ".settings]", 1)]
        lines += [f"{k} = {_toml_value(v)}" for k, v in settings.items()]
        lines.append("")
    text = "\n".join(lines)
    try:
        parse_config(text, "banc")
    except ConfigError as exc:
        raise ValueError(f"configuration de banc invalide : {exc.message}") from None
    return text


# ------------------------------------------------------------------------------------- rapport


def _f(x: Any, nd: int = 0) -> str:
    return "n/d" if not isinstance(x, int | float) else f"{x:.{nd}f}"


def _ligne_scenario(
    n: int, sc: dict[str, Any], d: dict[str, Any], p1: dict[str, Any] | None
) -> str:
    ident = "oui" if sc.get("statut") == MESURE and same_conflicts(sc, p1 or sc) else "non"
    return (
        f"| P{n} | {sc.get('statut', 'n/d')} | {_f(sc.get('makespan_s'), 1)} | "
        f"{'oui' if d['valide'] else 'non'} | {d['motif'] or '-'} | "
        f"{_f(sc.get('commit_hausse_max_mb'))} | {_f(sc.get('budget_mb'))} | "
        f"{_f(sc.get('phys_dispo_min_mb'))} | {ident} |"
    )


def render_md(
    titre: str,
    reg: dict[str, Any],
    scenarios: dict[int, dict[str, Any]],
    sans_cache: tuple[dict[int, dict[str, Any]], dict[str, Any]] | None = None,
) -> str:
    p1 = scenarios.get(1)
    out = [f"# {titre}", "", reg["phrase"], ""]
    out += [f"Règle : {reg['motif'] or 'voir motif du verdict'}.", "", NOTE, ""]
    out += [
        "## Scénarios",
        "",
        "| Scénario | Statut | Makespan (s) | Valide | Motif | Hausse du commit (Mio) | "
        "Budget (Mio) | Mémoire physique dispo. min. (Mio) | Conflits identiques à P1 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for n in sorted(scenarios):
        out.append(_ligne_scenario(n, scenarios[n], reg["scenarios"][n], p1))
    for n in sorted(scenarios):
        out += [
            "",
            f"### P{n}: tâches",
            "",
            "| Tâche | Statut | Durée (s) | Pic (Mio) |",
            "|---|---|---|---|",
        ]
        for t in scenarios[n].get("taches") or []:
            out.append(
                f"| {t.get('label')} | {t.get('status')} | {_f(t.get('duration_s'), 1)} | "
                f"{_f(t.get('peak_job_mb'))} |"
            )
    if sans_cache is not None:
        sc_all, sc_reg = sans_cache
        out += [
            "",
            f"## {SANS_CACHE_TITRE}",
            "",
            "| Scénario | Statut | Makespan (s) | Valide |",
            "|---|---|---|---|",
        ]
        for n in sorted(sc_all):
            d = sc_reg["scenarios"][n]
            out.append(
                f"| P{n} | {sc_all[n].get('statut', 'n/d')} | "
                f"{_f(sc_all[n].get('makespan_s'), 1)} | "
                f"{'oui' if d['valide'] else 'non'} |"
            )
        out += ["", "La recommandation vaut pour la configuration livrée, jamais pour cette série."]
    return "\n".join(out) + "\n"


def _task_json(t: dict[str, Any]) -> dict[str, Any]:
    return {k: t.get(k) for k in ("label", "status", "error_code", "duration_s", "peak_job_mb")}


def build_json(
    titre: str,
    reg: dict[str, Any],
    scenarios: dict[int, dict[str, Any]],
    sans_cache: tuple[dict[int, dict[str, Any]], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    p1 = scenarios.get(1)
    rows: dict[str, Any] = {}
    for n in sorted(scenarios):
        sc = scenarios[n]
        rows[str(n)] = {
            **reg["scenarios"][n],
            "budget_mb": sc.get("budget_mb"),
            "commit_hausse_max_mb": sc.get("commit_hausse_max_mb"),
            "phys_dispo_min_mb": sc.get("phys_dispo_min_mb"),
            "conflits_identiques": sc.get("statut") == MESURE and same_conflicts(sc, p1 or sc),
            "taches": [_task_json(t) for t in sc.get("taches") or []],
        }
    doc: dict[str, Any] = {
        "schema": 1,
        "titre": titre,
        "verdict": reg["verdict"],
        "recommande": reg["recommande"],
        "motif": reg["motif"],
        "phrase": reg["phrase"],
        "seuils": reg["seuils"],
        "scenarios": rows,
        "note": NOTE,
    }
    if sans_cache is not None:
        sc_all, sc_reg = sans_cache
        doc["sans_cache"] = {
            "titre": SANS_CACHE_TITRE,
            "scenarios": {
                str(n): {
                    "statut": sc_all[n].get("statut"),
                    "makespan_s": sc_reg["scenarios"][n]["makespan_s"],
                    "valide": sc_reg["scenarios"][n]["valide"],
                }
                for n in sorted(sc_all)
            },
        }
    return doc


def load_scenarios(out: Path) -> dict[int, dict[str, Any]]:
    found: dict[int, dict[str, Any]] = {}
    for d in sorted(out.glob("P*")):
        m = re.fullmatch(r"P(\d+)", d.name)
        if not m:
            continue
        doc = campagne.read_json(d / "scenario.json")
        if isinstance(doc, dict):
            found[int(m.group(1))] = doc
    return found


def rapport(args: argparse.Namespace) -> int:
    scenarios = load_scenarios(Path(args.out))
    if not scenarios:
        print("aucun scénario lisible dans --out", file=sys.stderr)
        return 2
    sans: tuple[dict[int, dict[str, Any]], dict[str, Any]] | None = None
    if args.sans_cache:
        sc_all = load_scenarios(Path(args.sans_cache))
        if not sc_all:
            print("aucun scénario lisible dans --sans-cache", file=sys.stderr)
            return 2
        sans = (sc_all, regle(sc_all))
    reg = regle(scenarios)
    md = render_md(args.titre, reg, scenarios, sans)
    doc = build_json(args.titre, reg, scenarios, sans)
    js = json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    terms = anonymat.load_terms(args.interdits) if args.interdits else set()
    if anonymat.check_denied(md, terms) or anonymat.check_denied(js, terms):
        print("rapport refusé : terme interdit, chemin ou nom de fichier détecté", file=sys.stderr)
        return 3
    dest = Path(args.dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.with_name(dest.name + ".md").write_text(md, encoding="utf-8", newline="\n")
    dest.with_name(dest.name + ".json").write_text(js, encoding="utf-8", newline="\n")
    print(reg["phrase"])
    return 0


# ----------------------------------------------------------------------------------------- main


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    rap = sub.add_parser("rapport", help="rapport anonyme et phrase de la règle fixe")
    rap.add_argument("--out", required=True)
    rap.add_argument("--dest", required=True)
    rap.add_argument("--sans-cache")
    rap.add_argument("--interdits")
    rap.add_argument("--titre", default="Scénarios parallèles")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return {"rapport": rapport}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
