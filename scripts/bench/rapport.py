# SPDX-License-Identifier: MIT
"""Rapport de référence anonymisé (Markdown et JSON) d'une campagne de mesure.

Lit un dossier de campagne (`jeu.json`, `runs/`, `banc/`) et écrit `<dest>.md` et `<dest>.json`. Le
rapport ne contient que des étiquettes `paire-NN`, des comptes, des tailles, des durées et des Mio.
Le texte d'erreur d'un résultat n'est jamais recopié, seulement son type. Avant toute écriture, le
Markdown et le JSON passent la règle d'anonymat de `anonymat.py` : un terme interdit ou un chemin
refuse l'écriture (code 3).

    uv run python scripts/bench/rapport.py --out <campagne> --dest <chemin sans extension> \
        [--interdits <interdits.txt>] [--titre "Mesure de référence v0.1.0"]
    uv run python scripts/bench/rapport.py --check <fichier> [--check <f2>] --interdits <fichier>
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
SEUIL_FRONT_PCT = 40
FRONT_PREFIXES = ("select_", "triangulate_")
FRONT_NAMES = ("open", "tree_init")
BLIND_GAP_S = 1.0


def _load_anonymat() -> Any:
    spec = importlib.util.spec_from_file_location("anonymat", HERE / "anonymat.py")
    if spec is None or spec.loader is None:
        raise ImportError("anonymat.py introuvable")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


anonymat = _load_anonymat()


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if isinstance(ev, dict):
            out.append(ev)
    return out


def num(x: Any) -> float | None:
    return float(x) if isinstance(x, int | float) and not isinstance(x, bool) else None


def is_front(name: str) -> bool:
    return name in FRONT_NAMES or name.startswith(FRONT_PREFIXES)


# --------------------------------------------------------------------------------------- étapes


def _from_jsonl(events: list[dict[str, Any]], t_end: float | None) -> list[dict[str, Any]]:
    """Étapes reconstruites de stages.jsonl ; l'étape fatale est le dernier `begin` sans `end`."""
    rows: dict[str, dict[str, Any]] = {}
    pending: dict[str, float | None] = {}
    last_error: str | None = None

    def row(name: str) -> dict[str, Any]:
        return rows.setdefault(
            name,
            {
                "name": name,
                "seconds": 0.0,
                "cpu_s": 0.0,
                "commit_end_mb": None,
                "calls": None,
                "peak_mb": None,
                "peak_exact": True,
                "blind": False,
                "intervals": [],
                "fatal": False,
                "error": None,
            },
        )

    for ev in events:
        name = ev.get("stage")
        if not isinstance(name, str):
            continue
        if ev.get("ev") == "begin":
            row(name)
            pending[name] = num(ev.get("t_wall"))
        elif ev.get("ev") == "end":
            r = row(name)
            r["seconds"] += num(ev.get("seconds")) or 0.0
            r["cpu_s"] += num(ev.get("cpu_s")) or 0.0
            r["commit_end_mb"] = ev.get("commit_mb")
            peak = num(ev.get("peak_mb"))
            if peak is not None:
                r["peak_mb"] = max(r["peak_mb"] or 0, peak)
            r["peak_exact"] = r["peak_exact"] and bool(ev.get("peak_exact"))
            gap = num(ev.get("sample_gap_max_s"))
            r["blind"] = r["blind"] or (gap is not None and gap >= BLIND_GAP_S)
            t0 = pending.pop(name, None)
            t1 = num(ev.get("t_wall"))
            if t0 is not None and t1 is not None:
                r["intervals"].append((t0, t1))
            if ev.get("error") or ev.get("error_type"):
                r["error"] = ev.get("error_type") or "error"
                last_error = name
    fatal = list(pending)[-1] if pending else last_error
    for name, t0 in pending.items():
        t1 = t_end
        if t0 is not None and t1 is not None:
            rows[name]["intervals"].append((t0, t1))
            rows[name]["seconds"] += max(0.0, t1 - t0)
    if fatal is not None and fatal in rows:
        rows[fatal]["fatal"] = True
    out = list(rows.values())
    for r in out:
        r["cpu_ratio"] = round(r["cpu_s"] / r["seconds"], 2) if r["seconds"] else None
    return out


def stage_rows(run_dir: Path) -> list[dict[str, Any]]:
    """Lignes d'étapes d'un run : `summary.timings` si succès, sinon stages.jsonl."""
    work = run_dir / "work"
    info = read_json(run_dir / "run.json")
    t_end = num(info.get("t_wall_end")) if isinstance(info, dict) else None
    from_log = _from_jsonl(read_jsonl(work / "stages.jsonl"), t_end)
    res = read_json(work / "result.json")
    timings = None
    if isinstance(res, dict) and res.get("ok"):
        timings = (res.get("summary") or {}).get("timings")
    if not isinstance(timings, dict) or not timings.get("stages"):
        return from_log
    intervals = {r["name"]: r["intervals"] for r in from_log}
    rows: list[dict[str, Any]] = []
    for st in timings["stages"]:
        seconds = num(st.get("seconds")) or 0.0
        cpu = num(st.get("cpu_s"))
        rows.append(
            {
                "name": st.get("name"),
                "seconds": seconds,
                "cpu_s": cpu,
                "cpu_ratio": round(cpu / seconds, 2) if cpu is not None and seconds else None,
                "commit_end_mb": st.get("commit_end_mb"),
                "calls": st.get("calls"),
                "peak_mb": st.get("peak_mb"),
                "peak_exact": bool(st.get("peak_exact")),
                "blind": bool(st.get("sampler_blind")),
                "intervals": intervals.get(st.get("name"), []),
                "fatal": False,
                "error": st.get("error"),
            }
        )
    return rows


def pilot_peaks(stages: list[dict[str, Any]], samples: list[dict[str, Any]]) -> dict[str, int]:
    """Pic du Job vu par le pilote, par étape : maximum des échantillons dans ses intervalles."""
    out: dict[str, int] = {}
    for st in stages:
        best: int | None = None
        for t0, t1 in st.get("intervals", []):
            for s in samples:
                t = num(s.get("t_wall"))
                v = s.get("job_peak_mb")
                if t is not None and t0 <= t <= t1 and isinstance(v, int | float):
                    best = int(v) if best is None else max(best, int(v))
        if best is not None:
            out[st["name"]] = best
    return out


# --------------------------------------------------------------------------------------- campagne


def pair_status(
    pair: dict[str, Any],
    info: dict[str, Any] | None,
    state: dict[str, Any],
    error_type: str | None = None,
) -> str:
    label = pair["label"]
    rid = f"{label}/pass-1"
    if info is None:
        if rid in (state.get("non_mesuree") or []):
            return "non mesurée (budget atteint)"
        return "non mesurée"
    if rid in (state.get("coupe_par_budget") or []):
        return "non mesurée (budget atteint)"
    status = info.get("status")
    if status == "ok":
        return "mesurée"
    if status == "timeout":
        hours = (num((info.get("limits") or {}).get("timeout_s")) or 0.0) / 3600
        return f"délai atteint à {hours:g} h"
    return f"échec ({error_type or info.get('error_type') or status or 'inconnu'})"


def load_pair(out: Path, pair: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
    label = pair["label"]
    run_dir = out / "runs" / label / "pass-1"
    info = read_json(run_dir / "run.json")
    info = info if isinstance(info, dict) else None
    res = read_json(run_dir / "work" / "result.json")
    summary = (res.get("summary") or {}) if isinstance(res, dict) and res.get("ok") else {}
    timings = summary.get("timings") if isinstance(summary.get("timings"), dict) else {}
    counts = {}
    if isinstance(res, dict) and res.get("ok"):
        counts = (res.get("data") or {}).get("counts") or {}
    error_type = None
    if isinstance(res, dict) and not res.get("ok"):
        error_type = (res.get("error") or {}).get("type")
    rows = stage_rows(run_dir) if info is not None else []
    samples = read_jsonl(run_dir / "jobsamples.jsonl")
    peaks = pilot_peaks(rows, samples)
    for r in rows:
        r["pilot_peak_mb"] = peaks.get(r["name"])
    total = num(timings.get("total_s")) if timings else None
    if total is None and info is not None:
        total = num(info.get("wall_s"))
    fatal = next((r["name"] for r in rows if r["fatal"]), None)
    return {
        "label": label,
        "kind": pair.get("kind"),
        "schemas": sorted({f.get("schema") for f in pair.get("fichiers", []) if f.get("schema")}),
        "sizes_mb": [f.get("size_mb") for f in pair.get("fichiers", [])],
        "status": pair_status(pair, info, state, error_type),
        "error_type": error_type or (info or {}).get("error_type"),
        "fatal_stage": fatal,
        "total_s": total,
        "peak_job_mb": (info or {}).get("peak_job_mb"),
        "selection_a": counts.get("selection_a"),
        "selection_b": counts.get("selection_b"),
        "clashes": counts.get("clashes"),
        "groups": counts.get("groups"),
        "bcf_topics": summary.get("bcf_topics"),
        "snapshots": summary.get("snapshots")
        if isinstance(summary.get("snapshots"), dict)
        else None,
        "warnings": sorted({str(w) for w in summary.get("warnings") or []}),
        "ifcopenshell": summary.get("ifcopenshell"),
        "counters": timings.get("counters") or {},
        "derived": timings.get("derived") or {},
        "sampler_hz": timings.get("sampler_hz"),
        "start_commit_mb": timings.get("start_commit_mb"),
        "stages": rows,
        "run": info,
    }


def load_banc(out: Path) -> dict[str, Any]:
    banc = out / "banc"
    passes: list[dict[str, Any]] = []
    for d in sorted(banc.glob("replay-[0-9]*")):
        t = read_json(d / "sortie" / "timings.json")
        if isinstance(t, dict) and isinstance(t.get("timings"), dict):
            passes.append(t)
    r0 = read_json(banc / "replay-r0" / "sortie" / "timings.json")
    scaling = read_json(banc / "bcf-scaling" / "bcf-scaling.json")
    return {
        "replay": passes,
        "replay_r0": r0 if isinstance(r0, dict) else None,
        "bcf_scaling": scaling if isinstance(scaling, dict) else None,
        "choix": read_json(banc / "choix.json"),
    }


def load_campaign(out: str | Path) -> dict[str, Any]:
    out = Path(out)
    jeu = read_json(out / "jeu.json")
    if not isinstance(jeu, dict):
        jeu = {"paires": [], "non_rejouables": 0}
    state = read_json(out / "campagne-etat.json")
    state = state if isinstance(state, dict) else {}
    fin_m = read_json(out / "mesurer-termine.json")
    fin_b = read_json(out / "banc-termine.json")
    pairs = [load_pair(out, p, state) for p in jeu.get("paires", [])]
    partial = any(isinstance(f, dict) and f.get("partiel") for f in (fin_m, fin_b))
    partial = partial or any(p["status"].startswith("non mesurée") for p in pairs)
    return {
        "pairs": pairs,
        "non_rejouables": jeu.get("non_rejouables", 0),
        "banc": load_banc(out),
        "partial": partial,
        "passes": max(
            (len(list((out / "runs" / p["label"]).glob("pass-*"))) for p in pairs), default=0
        ),
    }


# ------------------------------------------------------------------------------ indicateurs


def stage_seconds(pair: dict[str, Any], names: Any) -> float:
    return sum(r["seconds"] or 0.0 for r in pair["stages"] if names(r["name"]))


def pct(part: float, whole: float) -> float | None:
    return round(100.0 * part / whole, 1) if whole else None


def indicators(pairs: list[dict[str, Any]], banc: dict[str, Any] | None = None) -> dict[str, Any]:
    """Valeurs chiffrées demandées pour les phases suivantes ; aucune décision."""
    front: dict[str, float | None] = {}
    sum_front = sum_total = 0.0
    draw = png = proj = images_s = 0.0
    n_images = 0
    bcf_ms: dict[str, float] = {}
    blind: set[str] = set()
    commit_end: dict[str, int] = {}
    for p in pairs:
        total = p["total_s"] or 0.0
        part = stage_seconds(p, is_front)
        front[p["label"]] = pct(part, total)
        if total:
            sum_front += part
            sum_total += total
        c = p["counters"]
        img = next((r for r in p["stages"] if r["name"] == "images"), None)
        if img and img["seconds"] and c.get("images"):
            images_s += img["seconds"]
            draw += num(c.get("images_draw_s")) or 0.0
            png += num(c.get("images_png_s")) or 0.0
            proj += num(c.get("images_project_s")) or 0.0
            n_images += int(c.get("images") or 0)
        ms = p["derived"].get("bcf_ms_per_topic")
        if ms is not None:
            bcf_ms[p["label"]] = ms
        for r in p["stages"]:
            if r["blind"]:
                blind.add(r["name"])
            v = r.get("commit_end_mb")
            if isinstance(v, int | float):
                commit_end[r["name"]] = max(commit_end.get(r["name"], 0), int(v))
    scaling = (banc or {}).get("bcf_scaling") or {}
    fit = scaling.get("fit") or {}
    return {
        "seuil_pct": SEUIL_FRONT_PCT,
        "part_ouverture_triangulation_pct": {**front, "global": pct(sum_front, sum_total)},
        "images": {
            "nombre": n_images,
            "ms_par_image": round(images_s * 1000 / n_images, 2) if n_images else None,
            "part_dessin_pct": pct(draw, images_s),
            "part_png_pct": pct(png, images_s),
            "part_projection_pct": pct(proj, images_s),
        },
        "bcf_ms_par_sujet": bcf_ms,
        "bcf_ms_par_sujet_banc": fit.get("b_ms_per_topic"),
        "etapes_aveugles": sorted(blind),
        "commit_fin_mb": commit_end,
    }


def median_stages(passes: list[dict[str, Any]]) -> dict[str, float]:
    by: dict[str, list[float]] = {}
    for t in passes:
        for st in t["timings"].get("stages", []):
            s = num(st.get("seconds"))
            if s is not None:
                by.setdefault(st["name"], []).append(s)
    return {k: round(statistics.median(v), 3) for k, v in by.items()}


def r0_stages(r0: dict[str, Any] | None) -> dict[str, float]:
    if not r0:
        return {}
    return {
        st["name"]: s
        for st in r0["timings"].get("stages", [])
        if (s := num(st.get("seconds"))) is not None
    }


# --------------------------------------------------------------------------------------- rendu


def f(x: Any, nd: int = 1) -> str:
    v = num(x)
    return "-" if v is None else f"{v:.{nd}f}".rstrip("0").rstrip(".") if nd else f"{v:.0f}"


def table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    lines += ["| " + " | ".join("-" if c is None else str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


def _phase8_lines(p: dict[str, Any]) -> list[str]:
    """Preuve de la triangulation unique et surcoût de la frontière (compteurs de la phase 8)."""
    c = p.get("counters") or {}
    out: list[str] = []
    if "conflict_elements" in c:
        calls = next(
            (r.get("calls") for r in p["stages"] if r.get("name") == "triangulate_conflicts"), None
        )
        store = num(c.get("mesh_store_bytes"))
        out.append(
            f"Triangulation des conflits : {'-' if calls is None else calls} passe, "
            f"{c.get('meshes')} maillage(s) pour {c.get('conflict_elements')} objet(s) en conflit, "
            f"{c.get('mesh_duplicates')} doublon(s), "
            f"{c.get('triangulate_iterators')} itérateur(s), "
            f"magasin {'-' if store is None else round(store / 1048576)} Mio."
        )
    if "detection_overhead_s" in c:
        out.append(f"Frontière de processus : surcoût {c['detection_overhead_s']} s.")
    return out


def render_pair(p: dict[str, Any]) -> list[str]:
    out = [f"### {p['label']}", "", f"Statut : {p['status']}."]
    snap = p.get("snapshots")
    if snap:
        out.append(
            f"Images : demandées {snap.get('requested')}, rendues {snap.get('rendered')}, "
            f"sans géométrie {snap.get('no_geometry')}, en erreur {snap.get('failed')}, "
            f"plafond {snap.get('capped')}, budget {snap.get('over_budget')}."
        )
    if p.get("warnings"):
        out.append(f"Avertissements : {', '.join(p['warnings'])}.")
    out += _phase8_lines(p)
    if p["fatal_stage"]:
        out.append(f"étape fatale : {p['fatal_stage']}")
    if not p["stages"]:
        return [*out, ""]
    rows = [
        [
            r["name"] + (" (interrompue)" if r["fatal"] else ""),
            f(r["seconds"], 2),
            f(r["cpu_ratio"], 2),
            f(r["commit_end_mb"], 0),
            f(r["peak_mb"], 0),
            "exact" if r["peak_exact"] else "minorant",
            f(r.get("pilot_peak_mb"), 0),
            "aveugle" if r["blind"] else "",
        ]
        for r in p["stages"]
    ]
    head = ["étape", "durée (s)", "CPU/durée", "commit fin (Mio)", "pic plugin (Mio)"]
    head += ["pic", "pic pilote (Mio)", "échantillonneur"]
    return [*out, "", table(head, rows), ""]


def render_md(data: dict[str, Any]) -> str:
    pairs, banc = data["pairs"], data["banc"]
    first = next((p["run"] for p in pairs if p["run"]), None) or {}
    machine, git, limits = (
        first.get("machine") or {},
        first.get("git") or {},
        first.get("limits") or {},
    )
    sampler = first.get("sampler") or {}
    ifc_version = next((p["ifcopenshell"] for p in pairs if p["ifcopenshell"]), None)
    plugin_hz = next((p["sampler_hz"] for p in pairs if p["sampler_hz"]), None)
    avail_min = min(
        (
            v
            for p in pairs
            if p["run"]
            and (v := num((p["run"].get("sampler") or {}).get("avail_mb_min"))) is not None
        ),
        default=None,
    )
    md: list[str] = [f"# {data['title']}", "", f"Date : {data['date']}", ""]
    if data["partial"]:
        md += [
            "> **Rapport partiel** : des paires ou des bancs ne sont pas mesurés (voir statuts).",
            "",
        ]
    md += [
        "## Environnement",
        "",
        f"- Commit : {git.get('commit', '-')} ({git.get('describe', '-')})",
        f"- Empreinte uv.lock : {git.get('uv_lock_sha256', '-')}",
        f"- Processeur : {machine.get('cpu', '-')}, "
        f"{machine.get('logical_cpus', '-')} cœurs logiques",
        f"- RAM : {machine.get('ram_mb', '-')} Mio ; Windows {machine.get('windows', '-')} ;"
        f" Python {machine.get('python', '-')}",
        f"- IfcOpenShell : {ifc_version or '-'}",
        "",
        "## Protocole",
        "",
        f"- Plafond du Job : {limits.get('memory_mb', '-')} Mio ; "
        f"délai : {limits.get('timeout_s', '-')} s",
        f"- Passes par paire : {data['passes']} (médiane des passes de rejeu : "
        f"{len(banc['replay'])})",
        f"- Échantillonnage : pilote {sampler.get('hz', '-')} Hz, plugin {plugin_hz or '-'} Hz",
        f"- Mémoire libre au départ : {f(sampler.get('avail_mb_start'), 0)} Mio ; "
        f"minimale : {f(avail_min, 0)} Mio",
        "",
        "## Jeu de paires mesurées",
        "",
    ]
    head = ["paire", "type", "schémas", "tailles (Mio)", "sélection A", "sélection B", "conflits"]
    head += ["groupes", "sujets BCF", "statut", "durée totale (s)", "pic du Job (Mio)"]
    md.append(
        table(
            head,
            [
                [
                    p["label"],
                    p["kind"],
                    ", ".join(p["schemas"]),
                    ", ".join(f(s, 1) for s in p["sizes_mb"]),
                    p["selection_a"],
                    p["selection_b"],
                    p["clashes"],
                    p["groups"],
                    p["bcf_topics"],
                    p["status"],
                    f(p["total_s"], 1),
                    f(p["peak_job_mb"], 0),
                ]
                for p in pairs
            ],
        )
    )
    md += ["", "## Étapes par paire", ""]
    for p in pairs:
        md += render_pair(p)
    md += ["## Banc de rejeu", ""]
    med, r0 = median_stages(banc["replay"]), r0_stages(banc["replay_r0"])
    if med or r0:
        names = list(dict.fromkeys([*med, *r0]))
        md.append(
            table(
                ["étape", "médiane des passes (s)", "un sujet par conflit (s)"],
                [[n, f(med.get(n), 2), f(r0.get(n), 2)] for n in names],
            )
        )
    else:
        md.append("Banc non mesuré.")
    md += ["", "## Écriture du BCF", ""]
    sc = banc["bcf_scaling"]
    if sc:
        md.append(
            table(
                ["N", "durée (s)", "ms/sujet", "pic du Job (Mio)", "BCF (Ko)"],
                [
                    [
                        pt.get("n"),
                        f(pt.get("seconds_median"), 2),
                        f(pt.get("ms_per_topic"), 2),
                        f(pt.get("peak_job_mb_median"), 0),
                        f(pt.get("bcf_kb"), 0),
                    ]
                    for pt in sc.get("points", [])
                ],
            )
        )
        fit = sc.get("fit") or {}
        md += [
            "",
            f"Ajustement t(N) = a + b·N : a = {f(fit.get('a_s'), 3)} s, "
            f"b = {f(fit.get('b_ms_per_topic'), 3)} ms/sujet, "
            f"exposant = {f(fit.get('exponent_k'), 2)}"
            f" ({'sur-linéaire' if fit.get('superlinear') else 'linéaire'}).",
        ]
        prof = sc.get("profile")
        if prof:
            md += ["", f"Profil à N = {prof.get('n')} :", ""]
            md.append(
                table(
                    ["fonction", "fichier", "cumul (s)"],
                    [
                        [t.get("function"), t.get("file"), f(t.get("cumtime_s"), 2)]
                        for t in prof.get("top", [])
                    ],
                )
            )
    else:
        md.append("Banc non mesuré.")
    ind = data["indicators"]
    md += [
        "",
        "## Indicateurs pour les phases 7 à 10",
        "",
        "- Part ouverture + sélection + triangulation "
        f"(seuil de référence EXE-02 : {ind['seuil_pct']} %) :",
    ]
    for k, v in ind["part_ouverture_triangulation_pct"].items():
        md.append(f"  - {k} : {f(v, 1)} %")
    im = ind["images"]
    md += [
        f"- Images : {im['nombre']} ; {f(im['ms_par_image'], 2)} ms par image ; dessin "
        f"{f(im['part_dessin_pct'], 1)} %, PNG {f(im['part_png_pct'], 1)} %, "
        f"projection {f(im['part_projection_pct'], 1)} %",
        "- BCF par sujet (ms) : "
        + (", ".join(f"{k} {f(v, 2)}" for k, v in ind["bcf_ms_par_sujet"].items()) or "-")
        + f" ; banc : {f(ind['bcf_ms_par_sujet_banc'], 2)}",
        "- Étapes où l'échantillonneur est aveugle : "
        + (", ".join(ind["etapes_aveugles"]) or "aucune"),
        "- Mémoire engagée de fin par étape (Mio) : "
        + (", ".join(f"{k} {v}" for k, v in ind["commit_fin_mb"].items()) or "-"),
        "",
        "## Paires non rejouables sur ce PC",
        "",
        f"{data['non_rejouables']} paire(s), à mesurer chez le testeur.",
        "",
        "## Limites",
        "",
        "- Le pic mémoire d'une étape est monotone : quand « minorant » est indiqué, "
        "le pic réel peut être plus haut (`peak_exact` faux).",
        "- L'échantillonneur du plugin est aveugle pendant les appels longs de détection"
        " (`clash_*_many`) : le pic pilote complète la lecture.",
        "- Le Job est immédiat : les processus enfants sont comptés.",
        "",
    ]
    return "\n".join(md)


# --------------------------------------------------------------------------------------- principal


def build(out: str | Path, title: str) -> dict[str, Any]:
    data = load_campaign(out)
    data["title"] = title
    data["date"] = time.strftime("%Y-%m-%d")
    data["indicators"] = indicators(data["pairs"], data["banc"])
    return data


def strip_for_json(data: dict[str, Any]) -> dict[str, Any]:
    """Copie pour le JSON : environnement relevé, sans les blocs bruts ni les intervalles."""
    first = next((p["run"] for p in data["pairs"] if p["run"]), None) or {}
    out = {k: v for k, v in data.items() if k != "pairs"}
    out["environment"] = {k: first.get(k) for k in ("machine", "git", "limits", "sampler")}
    out["pairs"] = [
        {
            **{k: v for k, v in p.items() if k not in ("run", "stages")},
            "stages": [{k: v for k, v in r.items() if k != "intervals"} for r in p["stages"]],
        }
        for p in data["pairs"]
    ]
    return out


def refuse(count: int) -> int:
    print(f"rapport refusé : {count} terme(s) interdit(s)", file=sys.stderr)
    return 3


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out")
    ap.add_argument("--dest")
    ap.add_argument("--interdits")
    ap.add_argument("--titre", default="Mesure de référence")
    ap.add_argument("--check", action="append", default=[])
    args = ap.parse_args(argv)
    terms = anonymat.load_terms(args.interdits) if args.interdits else set()
    if args.check:
        bad = sum(
            anonymat.check_denied(Path(c).read_text(encoding="utf-8"), terms) for c in args.check
        )
        return refuse(bad) if bad else 0
    if not args.out or not args.dest:
        ap.error("--out et --dest sont requis (ou --check)")
    data = build(args.out, args.titre)
    md = render_md(data)
    js = json.dumps(
        strip_for_json(data), ensure_ascii=False, indent=1, sort_keys=True, allow_nan=False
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
