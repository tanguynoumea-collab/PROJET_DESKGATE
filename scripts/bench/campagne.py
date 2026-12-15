# SPDX-License-Identifier: MIT
"""Campagne de mesure de référence : inventaire, mesure sous plafond relevé, bancs.

Environnement de dev. Trois sous-commandes, à enchaîner puis à clore par `rapport.py` :

    uv run python scripts/bench/campagne.py inventaire --travail <d> --depot <d> --out <d>
    uv run python scripts/bench/campagne.py mesurer --out <dossier> --python <python du plugin bim>
    uv run python scripts/bench/campagne.py banc --out <dossier> --python <python du plugin bim>

Mode `--source <fichiers de tâche>` : fichiers `*.json` de tâches `ifc.clash` d'un autre PC
(chemins étrangers) ; chaque maquette est rattachée par son nom de fichier dans les `--depot`
(le premier qui la contient gagne ; même nom à tailles différentes = ambigu), `--bcf-exe` est
requis, `--toutes-paires` supprime le filtre sur la maquette la plus lourde. Une paire non
rattachée est comptée non rejouable, jamais devinée.

Une tâche sans `ifc_b` (paire interne à une maquette, auto-détection du plugin) est rejouable :
kind `un_fichier`, un seul fichier, aucune clé `ifc_b` dans les paramètres.

Les paramètres des paires ne sont jamais inventés : ils sont relus dans les `input.json` des
dossiers de tâches existants. Le plafond (24 576 Mio) et le délai (10 800 s) sont portés par les
arguments du pilote, jamais par la configuration du runner. `jeu.json` contient des chemins : il
reste hors dépôt, comme `interdits.txt`. La sortie standard ne porte que des comptes et
des étiquettes.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Sequence
from pathlib import Path, PureWindowsPath
from typing import Any

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DEFAULT_MEMORY_MB = 24576
DEFAULT_TIMEOUT_S = 10800
POST_STAGES = (
    "context",
    "titles",
    "bcf_doc",
    "triangulate_conflicts",
    "release_ifc",
    "images",
    "bcf_write",
)
REPLAY_MAX_S = 1200.0
SEPARATORS = re.compile(r"[^A-Za-z0-9À-ÿ]+")


def _load_anonymat() -> Any:
    spec = importlib.util.spec_from_file_location("anonymat", HERE / "anonymat.py")
    if spec is None or spec.loader is None:
        raise ImportError("anonymat.py introuvable")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


anonymat = _load_anonymat()


def read_json(path: Path) -> Any:
    """Lecture JSON tolérante : `None` si le fichier est absent ou illisible."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8"
    )


def norm(p: str) -> str:
    return os.path.normcase(os.path.abspath(p))


# --------------------------------------------------------------------------------------- inventaire


def tokens(text: str) -> list[str]:
    return [t for t in SEPARATORS.split(text) if t]


def header_info(path: Path) -> tuple[str | None, list[str]]:
    """Schéma IFC et chaînes de `FILE_NAME`, lus dans les 64 premiers Kio."""
    try:
        with path.open("rb") as fh:
            head = fh.read(65536).decode("latin-1")
    except OSError:
        return None, []
    m = re.search(r"FILE_SCHEMA\s*\(\s*\(\s*'([^']+)'", head)
    schema = m.group(1) if m else None
    strings: list[str] = []
    fn = re.search(r"FILE_NAME\s*\((.*?)\)\s*;", head, re.DOTALL)
    if fn:
        strings = re.findall(r"'([^']*)'", fn.group(1))
    return schema, strings


def flatten_strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for k, v in value.items() for s in [str(k), *flatten_strings(v)]]
    if isinstance(value, list):
        return [s for v in value for s in flatten_strings(v)]
    return []


def derive_terms(pairs: list[dict[str, Any]], strings_by_file: dict[str, list[str]]) -> list[str]:
    """Termes interdits : fichiers, dossiers, en-têtes, projet, auteur, sélecteurs, titres."""
    raw: list[str] = []

    def add(text: str) -> None:
        raw.append(text)
        raw.extend(tokens(text))

    seen: set[str] = set()
    for pair in pairs:
        params = pair["params"]
        for f in pair["fichiers"]:
            path = f["path"]
            if path in seen:
                continue
            seen.add(path)
            p = Path(path)
            add(p.stem)
            for part in p.parent.parts:
                add(part)
            for s in strings_by_file.get(path, []):
                add(s)
        for orig in pair.get("chemins_origine", []):
            win = PureWindowsPath(orig)
            add(win.stem)
            for part in win.parent.parts:
                add(part)
        for key in ("bcf_project", "bcf_author"):
            v = params.get(key)
            if isinstance(v, str) and v.lower() != "deskgate":
                add(v)
        for s in flatten_strings(params.get("mappings")):
            add(s)
        for key in ("selector_a", "selector_b"):
            sel = params.get(key)
            if isinstance(sel, str):
                for a, b in re.findall(r"'([^']*)'|\"([^\"]*)\"", sel):
                    add(a or b)
        tpl = params.get("title_template")
        if isinstance(tpl, str):
            add(re.sub(r"\{[^}]*\}", " ", tpl).strip())
    return anonymat.clean_terms(raw)


def heaviest_ifc(depot: Path) -> Path | None:
    best: tuple[int, str, Path] | None = None
    for root, _dirs, files in os.walk(depot):
        for name in files:
            if name.lower().endswith(".ifc"):
                p = Path(root) / name
                try:
                    size = p.stat().st_size
                except OSError:
                    continue
                cand = (size, str(p), p)
                if best is None or (cand[0], cand[1]) > (best[0], best[1]):
                    best = cand
    return best[2] if best else None


def heaviest_of(depots: list[Path]) -> Path | None:
    """Maquette la plus lourde de tous les dépôts (taille, puis chemin)."""
    cands = [h for h in (heaviest_ifc(d) for d in depots) if h is not None]
    return max(cands, key=lambda h: (h.stat().st_size, str(h)), default=None)


def nom_de_base(chemin: str) -> str:
    """Nom du fichier d'un chemin d'un autre PC, séparateurs `\\` ou `/`."""
    return PureWindowsPath(chemin).name


def index_depots(depots: list[Path]) -> list[dict[str, list[Path]]]:
    """Un index par dépôt (ordre = priorité) : nom en minuscules vers les `.ifc` trouvés."""
    out: list[dict[str, list[Path]]] = []
    for depot in depots:
        idx: dict[str, list[Path]] = {}
        for root, _dirs, files in os.walk(depot):
            for name in files:
                if name.lower().endswith(".ifc"):
                    idx.setdefault(name.casefold(), []).append(Path(root) / name)
        out.append(idx)
    return out


def rattacher(
    nom: str, depots: list[Path] | list[dict[str, list[Path]]]
) -> tuple[Path | None, bool]:
    """Maquette locale de même nom : (chemin, False), (None, True) si ambigu, sinon (None, False).

    Le premier dépôt qui contient le nom l'emporte ; plusieurs copies de tailles différentes
    dans ce dépôt sont ambiguës, jamais devinées.
    """
    indexes = [d if isinstance(d, dict) else index_depots([d])[0] for d in depots]
    for idx in indexes:
        cands = idx.get(nom.casefold())
        if not cands:
            continue
        try:
            sizes = {c.stat().st_size for c in cands}
        except OSError:
            return None, True
        if len(sizes) == 1:
            return min(cands, key=str), False
        return None, True
    return None, False


def _pair_key(params: dict[str, Any], a: Any, b: Any) -> tuple[Any, ...]:
    return (
        a,
        b,
        params.get("selector_a"),
        params.get("selector_b"),
        params.get("mode"),
        params.get("tolerance", params.get("clearance")),
        params.get("include_openings"),
    )


def _build_pair(
    doc: dict[str, Any],
    params: dict[str, Any],
    key: tuple[Any, ...],
    source: str,
    bcf_exe: str | None,
    strings_by_file: dict[str, list[str]],
    origine: list[str] | None = None,
) -> dict[str, Any]:
    settings = dict(doc.get("settings") or {})
    if bcf_exe:
        settings["bcf_executable"] = bcf_exe
    files: list[dict[str, Any]] = []
    b = params.get("ifc_b") if isinstance(params.get("ifc_b"), str) else None
    for path in dict.fromkeys([params["ifc_a"], *([b] if b else [])]):
        schema, strings = header_info(Path(path))
        strings_by_file[path] = strings
        files.append(
            {
                "path": path,
                "size_mb": round(Path(path).stat().st_size / (1024 * 1024), 1),
                "schema": schema,
            }
        )
    pair: dict[str, Any] = {
        "label": "",
        "kind": "un_fichier"
        if b is None
        else ("auto" if norm(params["ifc_a"]) == norm(b) else "deux_fichiers"),
        "params": params,
        "settings": settings,
        "source": source,
        "fichiers": files,
        "_sort": (
            -sum(Path(f["path"]).stat().st_size for f in files),
            hashlib.sha256(repr(key).encode("utf-8")).hexdigest(),
        ),
    }
    if origine is not None:
        pair["chemins_origine"] = origine
    return pair


def _collect_travail(args: argparse.Namespace, depots: list[Path]) -> tuple[dict[Any, Any], int]:
    heavy_n = ""
    if not args.toutes_paires:
        heavy = heaviest_of(depots)
        if heavy is None or heavy.stat().st_size < args.min_mo * 1024 * 1024:
            raise SystemExit("maquette lourde introuvable ou trop petite")
        heavy_n = norm(str(heavy))
    best: dict[tuple[Any, ...], tuple[float, dict[str, Any]]] = {}
    missing: set[tuple[Any, ...]] = set()
    for inp in sorted(Path(args.travail).glob("*/input.json")):
        doc = read_json(inp)
        if not isinstance(doc, dict) or doc.get("capability") != "ifc.clash":
            continue
        params = doc.get("params")
        if not isinstance(params, dict):
            continue
        a, b = params.get("ifc_a"), params.get("ifc_b")
        names = [x for x in (a, b) if isinstance(x, str)]
        if heavy_n and not any(norm(x) == heavy_n for x in names):
            continue
        key = _pair_key(params, a, b)
        b_ok = b is None or (isinstance(b, str) and Path(b).is_file())
        if not (isinstance(a, str) and Path(a).is_file() and b_ok):
            missing.add(key)
            continue
        mtime = inp.stat().st_mtime
        if key not in best or mtime > best[key][0]:
            best[key] = (mtime, doc)
    return {
        k: (v[1], str(Path(args.travail) / str(v[1].get("job_id", "")))) for k, v in best.items()
    }, len(missing)


def _collect_source(
    args: argparse.Namespace, depots: list[Path]
) -> tuple[dict[Any, Any], int, int]:
    heavy_name = ""
    if not args.toutes_paires:
        heavy = heaviest_of(depots)
        if heavy is None or heavy.stat().st_size < args.min_mo * 1024 * 1024:
            raise SystemExit("maquette lourde introuvable ou trop petite")
        heavy_name = heavy.name.casefold()
    best: dict[tuple[Any, ...], tuple[float, dict[str, Any], Path]] = {}
    for inp in sorted(Path(args.source).rglob("*.json")):
        doc = read_json(inp)
        if not isinstance(doc, dict) or doc.get("capability") != "ifc.clash":
            continue
        params = doc.get("params")
        if not isinstance(params, dict) or not isinstance(params.get("ifc_a"), str):
            continue
        a = params["ifc_a"]
        b = params.get("ifc_b") if isinstance(params.get("ifc_b"), str) else None
        names = [nom_de_base(x).casefold() for x in (a, b) if x]
        if heavy_name and heavy_name not in names:
            continue
        key = _pair_key(params, names[0], names[1] if b else None)
        try:
            mtime = inp.stat().st_mtime
        except OSError:
            continue
        if key not in best or mtime > best[key][0]:
            best[key] = (mtime, doc, inp)
    indexes = index_depots(depots)
    found: dict[tuple[Any, ...], tuple[dict[str, Any], str]] = {}
    non_rej = 0
    ambigues = 0
    for key, (_mtime, doc, inp) in best.items():
        params = dict(doc["params"])
        origine = [params["ifc_a"]]
        if isinstance(params.get("ifc_b"), str):
            origine.append(params["ifc_b"])
        local: list[Path | None] = []
        ambig = False
        for orig in origine:
            path, amb = rattacher(nom_de_base(orig), indexes)
            local.append(path)
            ambig = ambig or amb
        if any(x is None for x in local):
            non_rej += 1
            ambigues += 1 if ambig else 0
            continue
        params["ifc_a"] = str(local[0])
        if len(local) == 2:
            params["ifc_b"] = str(local[1])
        found[key] = ({**doc, "params": params, "_origine": origine}, str(inp))
    return found, non_rej, ambigues


def inventaire(args: argparse.Namespace) -> int:
    depots = [Path(d) for d in args.depot]
    if bool(args.source) == bool(args.travail):
        print("--travail ou --source (un seul des deux)", file=sys.stderr)
        return 2
    if args.source and not args.bcf_exe:
        print("--bcf-exe est requis avec --source", file=sys.stderr)
        return 2
    try:
        if args.source:
            found, non_rej, ambigues = _collect_source(args, depots)
        else:
            found, non_rej = _collect_travail(args, depots)
            ambigues = 0
    except SystemExit as exc:
        print(str(exc), file=sys.stderr)
        return 2
    pairs: list[dict[str, Any]] = []
    strings_by_file: dict[str, list[str]] = {}
    for key, (doc, source) in found.items():
        origine = doc.get("_origine")
        pairs.append(
            _build_pair(doc, doc["params"], key, source, args.bcf_exe, strings_by_file, origine)
        )
    pairs.sort(key=lambda p: p["_sort"])
    for i, pair in enumerate(pairs, 1):
        pair["label"] = f"paire-{i:02d}"
        del pair["_sort"]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    jeu: dict[str, Any] = {"schema": 1, "paires": pairs, "non_rejouables": non_rej}
    summary: dict[str, int] = {"paires": len(pairs), "non_rejouables": non_rej}
    if args.source:
        jeu["ambigues"] = ambigues
        summary["ambigues"] = ambigues
    write_json(out / "jeu.json", jeu)
    terms = derive_terms(pairs, strings_by_file)
    (out / "interdits.txt").write_text("".join(t + "\n" for t in terms), encoding="utf-8")
    print(json.dumps(summary))
    return 0


# --------------------------------------------------------------------------------------- budget


class Budget:
    """Horloge de campagne : `t_debut` est conservé dans le fichier d'état pour la reprise."""

    def __init__(self, state_path: Path, key: str, hours: float) -> None:
        self.state_path = state_path
        self.state: dict[str, Any] = read_json(state_path) or {}
        self.state.setdefault(key, time.time())
        self.key = key
        self.total = hours * 3600.0
        self.save()

    def save(self) -> None:
        write_json(self.state_path, self.state)

    def remaining(self) -> float:
        return self.total - (time.time() - float(self.state[self.key]))


def run_driver(cmd: list[str], limit_s: float) -> None:
    with contextlib.suppress(subprocess.TimeoutExpired):
        subprocess.run(cmd, check=False, timeout=limit_s + 600)  # noqa: S603 - liste, sans shell


# --------------------------------------------------------------------------------------- mesurer


def parse_param(item: str, option: str = "--param") -> tuple[str, Any]:
    """`CLE=VALEUR` : la valeur est du JSON, sinon le texte brut."""
    key, sep, raw = item.partition("=")
    if not sep or not key.strip():
        raise ValueError(f"{option} attend CLE=VALEUR")
    try:
        value: Any = json.loads(raw)
    except json.JSONDecodeError:
        value = raw
    return key.strip(), value


def apply_overrides(params: dict[str, Any], items: list[tuple[str, Any]]) -> dict[str, Any]:
    """Copie des paramètres avec les valeurs imposées ; l'entrée n'est pas modifiée."""
    out = dict(params)
    out.update(items)
    return out


def run_settings(
    settings: dict[str, Any],
    bcf_exe: str | None,
    overrides: Sequence[tuple[str, Any]] = (),
) -> dict[str, Any]:
    """Copie des réglages avec les valeurs imposées, puis `deskgate-bcf` remplacé si demandé."""
    out = dict(settings)
    out.update(overrides)
    if bcf_exe:
        out["bcf_executable"] = bcf_exe
    return out


def mesurer(args: argparse.Namespace) -> int:
    out = Path(args.out)
    try:
        overrides = [parse_param(x) for x in args.param]
        settings_overrides = [parse_param(x, "--setting") for x in args.setting]
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    jeu = read_json(out / "jeu.json")
    if not isinstance(jeu, dict):
        print("jeu.json absent : lancer d'abord inventaire", file=sys.stderr)
        return 2
    budget = Budget(out / "campagne-etat.json", "t_debut", args.budget_h)
    state = budget.state
    state["params_imposes"] = dict(overrides)
    state["reglages_imposes"] = dict(settings_overrides)
    runs = [(p, n) for p in jeu["paires"] for n in range(1, args.passes + 1)]
    ids = [f"{p['label']}/pass-{n}" for p, n in runs]
    state["fait"] = [i for i in ids if (out / "runs" / i / "run.json").is_file()]
    state["non_mesuree"] = []
    state.setdefault("coupe_par_budget", [])
    partial = False
    for (pair, n), rid in zip(runs, ids, strict=True):
        run_dir = out / "runs" / rid
        if (run_dir / "run.json").is_file():
            continue
        left = budget.remaining()
        if left <= 0:
            partial = True
            state["non_mesuree"].append(rid)
            continue
        timeout = min(float(args.timeout_s), left)
        base = out / "runs" / pair["label"]
        write_json(base / "params.json", apply_overrides(pair["params"], overrides))
        write_json(
            base / "settings.json", run_settings(pair["settings"], args.bcf_exe, settings_overrides)
        )
        if run_dir.exists():
            shutil.rmtree(run_dir)
        cmd = [
            sys.executable,
            str(REPO / "scripts" / "bench" / "run_in_job.py"),
            "worker",
            "--python",
            args.python,
            "--params",
            str(base / "params.json"),
            "--settings",
            str(base / "settings.json"),
            "--out",
            str(run_dir),
            "--memory-mb",
            str(args.memory_mb),
            "--timeout-s",
            f"{timeout:.0f}",
            "--label",
            f"{pair['label']}-pass-{n}",
        ]
        run_driver(cmd, timeout)
        info = read_json(run_dir / "run.json") or {}
        if info.get("status") == "timeout" and timeout < float(args.timeout_s):
            state["coupe_par_budget"].append(rid)
            partial = True
        if (run_dir / "run.json").is_file():
            state["fait"].append(rid)
        state["reste"] = [i for i in ids if i not in state["fait"]]
        budget.save()
    state["reste"] = [i for i in ids if i not in state["fait"]]
    budget.save()
    write_json(out / "mesurer-termine.json", {"runs": len(state["fait"]), "partiel": partial})
    return 0


# --------------------------------------------------------------------------------------- banc


def post_seconds(work: Path) -> float | None:
    """Somme des durées des étapes `POST_STAGES`, lue dans result.json ou stages.jsonl."""
    res = read_json(work / "result.json")
    total = 0.0
    found = False
    if isinstance(res, dict) and res.get("ok"):
        stages = ((res.get("summary") or {}).get("timings") or {}).get("stages") or []
        for st in stages:
            if st.get("name") in POST_STAGES and isinstance(st.get("seconds"), int | float):
                total += float(st["seconds"])
                found = True
        return total if found else None
    try:
        lines = (work / "stages.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in lines:
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("ev") == "end" and ev.get("stage") in POST_STAGES:
            total += float(ev.get("seconds") or 0.0)
            found = True
    return total if found else None


def topics_of(work: Path) -> int:
    res = read_json(work / "result.json")
    if isinstance(res, dict) and res.get("ok"):
        n = (res.get("summary") or {}).get("bcf_topics")
        if isinstance(n, int):
            return n
    data = read_json(work / "clashes.json")
    if isinstance(data, dict) and isinstance(data.get("groups"), list):
        return len(data["groups"])
    return 0


def choose(out: Path, jeu: dict[str, Any]) -> dict[str, Any]:
    cands: list[tuple[str, int, float | None]] = []
    for pair in jeu["paires"]:
        work = out / "runs" / pair["label"] / "pass-1" / "work"
        if (work / "clashes.json").is_file():
            cands.append((pair["label"], topics_of(work), post_seconds(work)))
    if not cands:
        return {"rejeu": None, "bcf_source": None, "motif": "aucune paire avec clashes.json"}
    bcf_src = max(
        (
            c
            for c in cands
            if (out / "runs" / c[0] / "pass-1" / "work" / "bcf-input.json").is_file()
        ),
        key=lambda c: (c[1], c[0]),
        default=None,
    )
    ok = [c for c in cands if c[2] is not None and c[2] <= REPLAY_MAX_S]
    if ok:
        pick = max(ok, key=lambda c: (c[1], c[0]))
        motif = "plus de sujets BCF parmi les post-traitements de 1200 s ou moins"
    else:
        known = [c for c in cands if c[2] is not None]
        pick = min(known, key=lambda c: (c[2], c[0])) if known else min(cands, key=lambda c: c[1])
        motif = "post-traitement le plus court (aucune paire sous 1200 s)"
    return {"rejeu": pick[0], "bcf_source": bcf_src[0] if bcf_src else None, "motif": motif}


def banc(args: argparse.Namespace) -> int:
    out = Path(args.out)
    jeu = read_json(out / "jeu.json")
    if not isinstance(jeu, dict):
        print("jeu.json absent : lancer d'abord inventaire", file=sys.stderr)
        return 2
    budget = Budget(out / "banc-etat.json", "t_debut_banc", args.budget_h)
    state = budget.state
    state["non_mesure"] = []
    banc_dir = out / "banc"
    choix = choose(out, jeu)
    write_json(banc_dir / "choix.json", choix)
    by_label = {p["label"]: p for p in jeu["paires"]}
    exe = args.bcf_exe
    if not exe and choix["rejeu"]:
        exe = by_label[choix["rejeu"]]["settings"].get("bcf_executable")
    partial = False

    def has_time() -> float:
        return budget.remaining()

    # 1. Coût d'écriture du BCF.
    scaling = banc_dir / "bcf-scaling"
    if not (scaling / "bcf-scaling.json").is_file():
        src = choix["bcf_source"]
        left = has_time()
        if src is None or not exe or left <= 0:
            state["non_mesure"].append("bcf-scaling")
            partial = True
        else:
            cmd = [
                sys.executable,
                str(REPO / "scripts" / "bench" / "bcf_scaling.py"),
                "--input",
                str(out / "runs" / src / "pass-1" / "work" / "bcf-input.json"),
                "--bcf-exe",
                str(exe),
                "--out",
                str(scaling),
                "--sizes",
                args.bcf_sizes,
                "--passes",
                "3",
                "--profile-at",
                "400",
            ]
            run_driver(cmd, left)
            if not (scaling / "bcf-scaling.json").is_file():
                state["non_mesure"].append("bcf-scaling")
                partial = True
    budget.save()

    # 2. Rejeu du post-traitement : passes puis rayon nul.
    label = choix["rejeu"]
    jobs = [(f"replay-{n}", None) for n in range(1, args.passes + 1)] + [("replay-r0", "0")]
    for name, radius in jobs:
        run_dir = banc_dir / name
        if (run_dir / "run.json").is_file():
            continue
        left = has_time()
        if label is None or left <= 0:
            state["non_mesure"].append(name)
            partial = True
            continue
        if run_dir.exists():
            shutil.rmtree(run_dir)
        script_args = [
            str(REPO / "plugins" / "bim" / "bench" / "replay_post.py"),
            "--task-dir",
            str(out / "runs" / label / "pass-1" / "work"),
            "--out",
            str(run_dir / "sortie"),
        ]
        if exe:
            script_args += ["--bcf-exe", str(exe)]
        if radius is not None:
            script_args += ["--group-radius", radius]
        timeout = min(float(args.timeout_s), left)
        cmd = [
            sys.executable,
            str(REPO / "scripts" / "bench" / "run_in_job.py"),
            "script",
            "--python",
            args.python,
            "--out",
            str(run_dir),
            "--memory-mb",
            str(args.memory_mb),
            "--timeout-s",
            f"{timeout:.0f}",
            "--label",
            name,
            "--",
            *script_args,
        ]
        run_driver(cmd, timeout)
        if not (run_dir / "run.json").is_file():
            state["non_mesure"].append(name)
            partial = True
        budget.save()
    budget.save()
    write_json(out / "banc-termine.json", {"partiel": partial, "non_mesure": state["non_mesure"]})
    return 0


# --------------------------------------------------------------------------------------- main


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    inv = sub.add_parser("inventaire", help="paires rejouables, jeu.json et interdits.txt")
    src = inv.add_mutually_exclusive_group(required=True)
    src.add_argument("--travail", help="dossiers de tâches de ce PC (*/input.json)")
    src.add_argument("--source", help="fichiers de tâche d'un autre PC (*.json, toute profondeur)")
    inv.add_argument(
        "--depot",
        action="append",
        required=True,
        help="dépôt de maquettes, répétable (ordre = priorité)",
    )
    inv.add_argument(
        "--toutes-paires", action="store_true", help="aucun filtre sur la maquette la plus lourde"
    )
    inv.add_argument("--out", required=True)
    inv.add_argument("--min-mo", type=float, default=400)
    inv.add_argument("--bcf-exe")
    mes = sub.add_parser("mesurer", help="une mesure par paire, sous plafond relevé, avec reprise")
    mes.add_argument("--out", required=True)
    mes.add_argument("--python", required=True)
    mes.add_argument("--memory-mb", type=int, default=DEFAULT_MEMORY_MB)
    mes.add_argument("--timeout-s", type=float, default=DEFAULT_TIMEOUT_S)
    mes.add_argument("--passes", type=int, default=1)
    mes.add_argument("--budget-h", type=float, default=6)
    mes.add_argument(
        "--param",
        action="append",
        default=[],
        metavar="CLE=VALEUR",
        help="paramètre imposé à toutes les paires (valeur JSON)",
    )
    mes.add_argument(
        "--setting",
        action="append",
        default=[],
        metavar="CLE=VALEUR",
        help="réglage de capacité imposé à chaque run, valeur JSON sinon texte ; "
        "n'écrit jamais dans runner.toml",
    )
    mes.add_argument("--bcf-exe")
    ban = sub.add_parser("banc", help="rejeu du post-traitement et coût d'écriture du BCF")
    ban.add_argument("--out", required=True)
    ban.add_argument("--python", required=True)
    ban.add_argument("--memory-mb", type=int, default=DEFAULT_MEMORY_MB)
    ban.add_argument("--timeout-s", type=float, default=DEFAULT_TIMEOUT_S)
    ban.add_argument("--passes", type=int, default=3)
    ban.add_argument("--bcf-sizes", default="50,100,200,400,800,1600,3200")
    ban.add_argument("--bcf-exe")
    ban.add_argument("--budget-h", type=float, default=2)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return {"inventaire": inventaire, "mesurer": mesurer, "banc": banc}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
