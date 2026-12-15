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
import contextlib
import ctypes
import hashlib
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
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


# ------------------------------------------------------------------------------------------ gardes

MIB = 1024 * 1024


def budget_epuise(debut_s: float, maintenant_s: float, budget_h: float | None) -> bool:
    """Vrai si le budget de temps global de la campagne est dépassé."""
    return budget_h is not None and (maintenant_s - debut_s) > budget_h * 3600.0


def prevol(budget_mb: int, dispo_mb: int, plancher_mb: int) -> str | None:
    """Motif de refus si le budget dépasse la mémoire physique disponible moins le plancher."""
    if budget_mb > dispo_mb - plancher_mb:
        return "budget mémoire au-delà de la mémoire physique disponible"
    return None


def taskkill_args(pid: int) -> list[str]:
    """Arrêt de l'arbre d'un seul processus, par son PID (jamais de nom d'image)."""
    return ["taskkill", "/PID", str(pid), "/T", "/F"]


class Garde:
    """Chien de garde : `tuer` est appelé une seule fois sous le plancher de mémoire disponible."""

    def __init__(self, plancher_mb: int, tuer: Callable[[], None]) -> None:
        self.plancher_mb = plancher_mb
        self._tuer = tuer
        self.tripped = False

    def observe(self, dispo_mb: float) -> bool:
        if not self.tripped and dispo_mb < self.plancher_mb:
            self.tripped = True
            self._tuer()
        return self.tripped


class _MemStatus(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def mem_status() -> tuple[int, int]:
    """(mémoire engagée de la machine, mémoire physique disponible) en Mio ; (0, 0) si illisible."""
    if sys.platform != "win32":
        return 0, 0
    s = _MemStatus()
    s.dwLength = ctypes.sizeof(s)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)):  # type: ignore[attr-defined]
        return 0, 0
    return int((s.ullTotalPageFile - s.ullAvailPageFile) // MIB), int(s.ullAvailPhys // MIB)


class Sampler(threading.Thread):
    """Échantillonne la mémoire de la machine à `SAMPLE_HZ` Hz et nourrit le chien de garde."""

    def __init__(self, garde: Garde) -> None:
        super().__init__(daemon=True)
        self._garde = garde
        self._halt = threading.Event()
        self.commit0, _ = mem_status()
        self.hausse_max = 0
        self.phys_min: int | None = None

    def sample(self) -> None:
        commit, phys = mem_status()
        self.hausse_max = max(self.hausse_max, commit - self.commit0)
        self.phys_min = phys if self.phys_min is None else min(self.phys_min, phys)
        self._garde.observe(phys)

    def run(self) -> None:
        self.sample()
        while not self._halt.wait(1.0 / SAMPLE_HZ):
            self.sample()

    def halt(self) -> None:
        self._halt.set()
        self.join(5)


# --------------------------------------------------------------------------------------- pilote


class Recepteur:
    """Récepteur local des rappels : `time.monotonic()` d'arrivée, statut et code d'erreur."""

    def __init__(self) -> None:
        self.recus: dict[str, dict[str, Any]] = {}
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:
                return None

            def do_POST(self) -> None:
                n = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(n) if n else b""
                try:
                    body = json.loads(raw)
                except ValueError:
                    body = {}
                err = body.get("error") if isinstance(body, dict) else None
                label = self.path.split("?", 1)[0].rsplit("/", 1)[-1]
                outer.recus[label] = {
                    "t": time.monotonic(),
                    "status": body.get("status") if isinstance(body, dict) else None,
                    "error_code": err.get("code") if isinstance(err, dict) else None,
                    "job_id": body.get("job_id") if isinstance(body, dict) else None,
                }
                self.send_response(200)
                self.send_header("Content-Length", "0")
                self.end_headers()

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.port = int(self.server.server_address[1])
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self._thread.start()

    def url(self, label: str) -> str:
        return f"http://127.0.0.1:{self.port}/rappel/{label}?signature=banc"

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def api(
    port: int, method: str, path: str, token: str, body: Any = None
) -> tuple[int, dict[str, Any]]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:  # noqa: S310 - http local
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as exc:
        with exc:
            return exc.code, {}


def wait_health(port: int, proc: subprocess.Popen[bytes], timeout: float = 30.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline and proc.poll() is None:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as r:
                if r.status == 200:
                    return True
        except OSError:
            pass
        time.sleep(0.2)
    return False


def stop_tree(proc: subprocess.Popen[bytes]) -> None:
    """Arrête l'arbre du runner de banc, par son PID seulement."""
    if proc.poll() is None:
        subprocess.run(taskkill_args(proc.pid), capture_output=True, check=False)  # noqa: S603
    with contextlib.suppress(subprocess.TimeoutExpired):
        proc.wait(15)


def sha256_of(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def peak_of(summary: Any, work: Path) -> float | None:
    """Pic le plus haut des étapes (`summary.timings.stages[].peak_mb`), API puis result.json."""
    cands = [summary]
    res = campagne.read_json(work / "result.json")
    if isinstance(res, dict):
        cands.append(res.get("summary"))
    for s in cands:
        stages = ((s or {}).get("timings") or {}).get("stages") if isinstance(s, dict) else None
        vals = [
            float(st["peak_mb"])
            for st in stages or []
            if isinstance(st, dict) and isinstance(st.get("peak_mb"), int | float)
        ]
        if vals:
            return max(vals)
    return None


def write_scenario(scen_dir: Path, doc: dict[str, Any]) -> None:
    campagne.write_json(scen_dir / "scenario.json", doc)


def run_scenario(
    *,
    n: int,
    jeu: dict[str, Any],
    scen_dir: Path,
    opts: argparse.Namespace,
    overrides: list[tuple[str, Any]],
    settings_overrides: list[tuple[str, Any]],
) -> dict[str, Any]:
    from deskgate.core.tokens import generate_token, hash_token

    pairs = jeu["paires"]
    budget_mb = n * opts.memory_mb
    base: dict[str, Any] = {"n": n, "budget_mb": budget_mb, "motif": "", "taches": []}
    dispo = mem_status()[1]
    motif = prevol(budget_mb, dispo, opts.phys_floor_mb)
    if motif is not None:
        return {**base, "statut": NON_MESURE, "motif": motif}
    shutil.rmtree(scen_dir, ignore_errors=True)
    home, travail, cache = scen_dir / "home", scen_dir / "travail", scen_dir / "cache"
    for d in (home, travail, cache):
        d.mkdir(parents=True, exist_ok=True)
    folders = [str(Path(f["path"]).parent) for p in pairs for f in p["fichiers"]]
    try:
        ifc_root = os.path.commonpath(folders)
    except ValueError:
        return {**base, "statut": "erreur", "motif": "maquettes sur des volumes différents"}
    token = generate_token()
    port = free_port()
    (home / "runner.toml").write_text(
        runner_toml(
            n=n,
            memory_mb=opts.memory_mb,
            port=port,
            token_sha256=hash_token(token),
            ifc_root=ifc_root,
            work_root=str(travail),
            cache_dir=str(cache),
            python=opts.python,
            timeout_s=int(opts.timeout_s),
            pairs=pairs,
            settings_overrides=settings_overrides,
            bcf_exe=opts.bcf_exe,
            entry=opts.entry,
            pythonpath=opts.pythonpath or None,
        ),
        encoding="utf-8",
        newline="\n",
    )
    env = {
        **os.environ,
        "DESKGATE_HOME": str(home),
        "DESKGATE_INSTANCE_NAME": f"Local\\DeskgateBanc-p{n}-{os.getpid()}",
        "PYTHONUTF8": "1",
    }
    recepteur = Recepteur()
    sampler: Sampler | None = None
    proc: subprocess.Popen[bytes] | None = None
    try:
        with (scen_dir / "runner.log").open("wb") as log:
            proc = subprocess.Popen(
                [sys.executable, "-m", "deskgate", "serve"],
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
            )
        runner = proc
        if not wait_health(port, runner):
            return {**base, "statut": "erreur", "motif": "le runner n'a pas répondu à /health"}
        garde = Garde(opts.phys_floor_mb, lambda: stop_tree(runner))
        sampler = Sampler(garde)
        sampler.start()
        t0 = time.monotonic()
        jobs: dict[str, str] = {}
        for pair in pairs:
            params = campagne.apply_overrides(pair["params"], overrides)
            for key in ("ifc_a", "ifc_b"):
                if isinstance(params.get(key), str):
                    params[key] = container_path(params[key], ifc_root)
            code, resp = api(
                port,
                "POST",
                "/jobs",
                token,
                {
                    "capability": f"{CAP_PREFIX}{pair['label']}",
                    "params": params,
                    "callback": {"url": recepteur.url(pair["label"])},
                    "timeout": int(opts.timeout_s),
                },
            )
            if code != 202:
                return {**base, "statut": "erreur", "motif": f"soumission refusée ({code})"}
            jobs[pair["label"]] = str(resp["job_id"])
        deadline = t0 + opts.timeout_s + 600
        while (
            len(recepteur.recus) < len(pairs)
            and time.monotonic() < deadline
            and not garde.tripped
            and runner.poll() is None
        ):
            time.sleep(0.2)
        sampler.halt()
        base["rappels_recus"] = len(recepteur.recus)
        base["commit_hausse_max_mb"] = sampler.hausse_max
        base["phys_dispo_min_mb"] = sampler.phys_min
        if garde.tripped:
            return {
                **base,
                "statut": INTERROMPU,
                "motif": "mémoire physique disponible sous le plancher",
            }
        if len(recepteur.recus) < len(pairs):
            return {**base, "statut": "erreur", "motif": "rappels manquants"}
        base["makespan_s"] = round(max(r["t"] for r in recepteur.recus.values()) - t0, 3)
        taches = []
        for pair in pairs:
            label = pair["label"]
            recu = recepteur.recus[label]
            _, view = api(port, "GET", f"/jobs/{jobs[label]}", token)
            work = travail / jobs[label]
            err = view.get("error")
            taches.append(
                {
                    "label": label,
                    "status": view.get("status") or recu["status"],
                    "error_code": err.get("code") if isinstance(err, dict) else recu["error_code"],
                    "duration_s": view.get("duration_s"),
                    "peak_job_mb": peak_of(view.get("summary"), work),
                    "clashes_sha256": sha256_of(work / "clashes.json"),
                }
            )
        return {**base, "statut": MESURE, "taches": taches}
    finally:
        if sampler is not None and sampler.is_alive():
            sampler.halt()
        if proc is not None:
            stop_tree(proc)
        recepteur.close()


def mesurer(args: argparse.Namespace) -> int:
    try:
        overrides = [campagne.parse_param(x) for x in args.param]
        settings_overrides = [campagne.parse_param(x, "--setting") for x in args.setting]
        ns = sorted({int(x) for x in args.n.split(",") if x.strip()})
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    jeu = campagne.read_json(Path(args.jeu))
    if not isinstance(jeu, dict) or not jeu.get("paires") or not ns:
        print("jeu.json illisible ou sans paire, ou --n vide", file=sys.stderr)
        return 2
    out = Path(args.out)
    debut = time.monotonic()
    for i, n in enumerate(ns):
        scen_dir = out / f"P{n}"
        prev = campagne.read_json(scen_dir / "scenario.json")
        if isinstance(prev, dict) and prev.get("statut") != NON_MESURE:
            continue
        if i > 0 and budget_epuise(debut, time.monotonic(), args.budget_h):
            doc = {
                "n": n,
                "statut": NON_MESURE,
                "motif": "budget de temps épuisé",
                "budget_mb": n * args.memory_mb,
                "taches": [],
            }
        else:
            doc = run_scenario(
                n=n,
                jeu=jeu,
                scen_dir=scen_dir,
                opts=args,
                overrides=overrides,
                settings_overrides=settings_overrides,
            )
        write_scenario(scen_dir, doc)
        print(f"P{n} : {doc['statut']}")
    return 0


# ----------------------------------------------------------------------------------------- main


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    rap = sub.add_parser("rapport", help="rapport anonyme et phrase de la règle fixe")
    rap.add_argument("--out", required=True)
    rap.add_argument("--dest", required=True)
    rap.add_argument("--sans-cache")
    rap.add_argument("--interdits")
    rap.add_argument("--titre", default="Scénarios parallèles")
    mes = sub.add_parser("mesurer", help="scénarios P<N> sur un vrai runner isolé")
    mes.add_argument("--jeu", required=True)
    mes.add_argument("--out", required=True)
    mes.add_argument("--python", required=True)
    mes.add_argument("--bcf-exe")
    mes.add_argument("--n", default="1,2,4")
    mes.add_argument("--memory-mb", type=int, default=8192)
    mes.add_argument("--timeout-s", type=float, default=3600)
    mes.add_argument("--param", action="append", default=[], metavar="CLE=VALEUR")
    mes.add_argument("--setting", action="append", default=[], metavar="CLE=VALEUR")
    mes.add_argument("--budget-h", type=float, default=None)
    mes.add_argument("--phys-floor-mb", type=int, default=PHYS_MIN_MB)
    mes.add_argument("--entry", default="deskgate_bim.clash:run", help=argparse.SUPPRESS)
    mes.add_argument("--pythonpath", action="append", default=[], help=argparse.SUPPRESS)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return {"rapport": rapport, "mesurer": mesurer}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
