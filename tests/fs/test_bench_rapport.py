"""Rapport de référence : étapes, indicateurs, anonymat par construction (06-06)."""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

pytestmark = pytest.mark.fs

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts" / "bench"
RAPPORT = SCRIPTS / "rapport.py"
WORD = re.compile(r"[^\W\d_]{4,}")


def _module(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"bench_{name}", SCRIPTS / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _write(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj), encoding="utf-8")


def _lines(path: Path, items: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(i) + "\n" for i in items), encoding="utf-8")


RUN = {
    "schema": 1,
    "label": "x",
    "mode": "worker",
    "status": "ok",
    "error_type": None,
    "exit_code": 0,
    "wall_s": 101.0,
    "peak_job_mb": 3000,
    "sampler": {"hz": 10, "samples": 900, "avail_mb_start": 20000, "avail_mb_min": 9000},
    "limits": {"memory_mb": 24576, "timeout_s": 10800},
    "machine": {
        "cpu": "CPU",
        "logical_cpus": 8,
        "ram_mb": 32768,
        "windows": "11",
        "python": "3.12.1",
    },
    "git": {"commit": "01a2b3c4", "describe": "v0.1.0", "uv_lock_sha256": "01a2b3c4d5"},
    "t_wall_start": 1000.0,
    "t_wall_end": 1101.0,
}

STAGES = [  # nom, durée, CPU, commit de fin, pic, exact
    ("open", 30.0, 24.0, 4000, 4200, True),
    ("select_a", 10.0, 9.0, 4100, 4200, True),
    ("triangulate_a", 20.0, 19.0, 5000, 5200, False),
    ("images", 30.0, 29.0, 6000, 6100, True),
]


def _success(run_dir: Path) -> None:
    _write(run_dir / "run.json", RUN)
    stages = [
        {
            "name": n,
            "calls": 1,
            "seconds": s,
            "cpu_s": c,
            "commit_end_mb": ce,
            "peak_mb": pk,
            "peak_exact": ex,
            "sample_gap_max_s": 0.1,
            "sampler_blind": n == "triangulate_a",
            "error": None,
        }
        for n, s, c, ce, pk, ex in STAGES
    ]
    summary = {
        "ifcopenshell": "0.9.0",
        "bcf_topics": 3,
        "timings": {
            "schema": 1,
            "total_s": 100.0,
            "sampler_hz": 10,
            "stages": stages,
            "counters": {
                "images": 30,
                "images_draw_s": 6.0,
                "images_png_s": 3.0,
                "images_project_s": 1.0,
            },
            "derived": {"image_ms": 1000.0, "bcf_ms_per_topic": 2.5},
            "notes": [],
        },
    }
    counts = {"selection_a": 40, "selection_b": 4, "clashes": 12, "groups": 3}
    _write(
        run_dir / "work" / "result.json",
        {"ok": True, "summary": summary, "data": {"counts": counts}},
    )
    events: list[dict[str, Any]] = []
    t = 1000.0
    for n, s, *_ in STAGES:
        events.append({"ev": "begin", "stage": n, "t_wall": t})
        events.append({"ev": "end", "stage": n, "t_wall": t + s, "seconds": s})
        t += s
    _lines(run_dir / "work" / "stages.jsonl", events)
    samples = [
        {"t_wall": 1010.0, "job_peak_mb": 500},
        {"t_wall": 1020.0, "job_peak_mb": 800},
        {"t_wall": 1070.0, "job_peak_mb": 3000},
    ]
    _lines(run_dir / "jobsamples.jsonl", samples)


def _fatal(run_dir: Path, *, status: str = "timeout", message: str | None = None) -> None:
    _write(run_dir / "run.json", {**RUN, "status": status, "wall_s": 10800.0, "t_wall_end": 1090.0})
    _lines(
        run_dir / "work" / "stages.jsonl",
        [
            {"ev": "begin", "stage": "open", "t_wall": 1000.0},
            {"ev": "end", "stage": "open", "t_wall": 1030.0, "seconds": 30.0, "commit_mb": 4000},
            {"ev": "begin", "stage": "images", "t_wall": 1060.0},
        ],
    )
    if message is not None:
        _write(
            run_dir / "work" / "result.json",
            {"ok": False, "error": {"type": "MemErr", "message": message}},
        )


def _banc(out: Path) -> None:
    for n, secs in ((1, 10.0), (2, 12.0), (3, 11.0)):
        t = {"timings": {"stages": [{"name": "images", "seconds": secs}]}, "bcf_topics": 3}
        _write(out / "banc" / f"replay-{n}" / "sortie" / "timings.json", t)
    r0 = {"timings": {"stages": [{"name": "images", "seconds": 40.0}]}, "bcf_topics": 12}
    _write(out / "banc" / "replay-r0" / "sortie" / "timings.json", r0)
    scaling = {
        "schema": 1,
        "points": [
            {
                "n": 50,
                "seconds_median": 1.5,
                "ms_per_topic": 30.0,
                "peak_job_mb_median": 200,
                "bcf_kb": 900,
            },
            {
                "n": 100,
                "seconds_median": 3.0,
                "ms_per_topic": 30.0,
                "peak_job_mb_median": 250,
                "bcf_kb": 1800,
            },
        ],
        "fit": {"a_s": 0.1, "b_ms_per_topic": 29.0, "exponent_k": 1.02, "superlinear": False},
        "profile": {"n": 100, "top": [{"function": "write", "file": "bcf.py", "cumtime_s": 1.2}]},
        "notes": [],
    }
    _write(out / "banc" / "bcf-scaling" / "bcf-scaling.json", scaling)


def _jeu(out: Path, labels: list[str]) -> None:
    pairs = [
        {
            "label": lab,
            "kind": "deux_fichiers",
            "fichiers": [{"path": "x", "size_mb": 10.5, "schema": "IFC2X3"}],
        }
        for lab in labels
    ]
    _write(out / "jeu.json", {"paires": pairs, "non_rejouables": 2})


@pytest.fixture
def camp(tmp_path: Path) -> Path:
    out = tmp_path / "camp"
    _jeu(out, ["paire-01", "paire-02"])
    _success(out / "runs" / "paire-01" / "pass-1")
    _fatal(out / "runs" / "paire-02" / "pass-1")
    _banc(out)
    return out


def _cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(RAPPORT), *args], capture_output=True, text=True, check=False
    )


def _rapport(camp: Path, dest: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return _cli("--out", str(camp), "--dest", str(dest), *extra)


def _md(dest: Path) -> str:
    return Path(f"{dest}.md").read_text(encoding="utf-8")


def test_rapport_par_etape(camp: Path, tmp_path: Path) -> None:
    dest = tmp_path / "rapport"
    r = _rapport(camp, dest)
    assert r.returncode == 0, r.stderr
    md = _md(dest)
    assert "paire-01" in md
    assert "paire-02" in md
    row = next(line for line in md.splitlines() if line.startswith("| triangulate_a"))
    assert "minorant" in row
    assert "aveugle" in row
    assert "5000" in row
    assert "0.95" in row  # CPU / durée
    assert any(line.startswith("| open | 30 |") and "exact" in line for line in md.splitlines())
    assert "| images | 11 | 40 |" in md  # médiane des 3 passes, puis un sujet par conflit
    assert "| 50 | 1.5 | 30 | 200 | 900 |" in md
    assert "exposant = 1.02" in md
    assert json.loads(Path(f"{dest}.json").read_text(encoding="utf-8"))["pairs"]


def test_rapport_paire_un_fichier(tmp_path: Path) -> None:
    out = tmp_path / "camp"
    _write(
        out / "jeu.json",
        {
            "paires": [
                {
                    "label": "paire-01",
                    "kind": "un_fichier",
                    "fichiers": [{"path": "x", "size_mb": 10.5, "schema": "IFC2X3"}],
                }
            ],
            "non_rejouables": 0,
        },
    )
    _success(out / "runs" / "paire-01" / "pass-1")
    _banc(out)
    dest = tmp_path / "rapport"
    r = _rapport(out, dest)
    assert r.returncode == 0, r.stderr
    assert "### paire-01" in _md(dest)
    pair = json.loads(Path(f"{dest}.json").read_text(encoding="utf-8"))["pairs"][0]
    assert pair["kind"] == "un_fichier"
    assert len(pair["sizes_mb"]) == 1


def test_etape_fatale_nommee(camp: Path, tmp_path: Path) -> None:
    dest = tmp_path / "rapport"
    assert _rapport(camp, dest).returncode == 0
    md = _md(dest)
    assert "étape fatale : images" in md
    assert "délai atteint à 3 h" in md
    assert "| open |" in md.split("### paire-02")[1]


def test_pic_pilote_par_etape(camp: Path) -> None:
    mod = _module("rapport")
    rows = mod.stage_rows(camp / "runs" / "paire-01" / "pass-1")
    samples = mod.read_jsonl(camp / "runs" / "paire-01" / "pass-1" / "jobsamples.jsonl")
    peaks = mod.pilot_peaks(rows, samples)
    assert peaks == {"open": 800, "images": 3000}


def test_indicateurs_du_conseil(camp: Path, tmp_path: Path) -> None:
    mod = _module("rapport")
    ind = mod.build(camp, "Titre")["indicators"]
    assert ind["part_ouverture_triangulation_pct"]["paire-01"] == 60.0
    assert ind["images"]["ms_par_image"] == 1000.0
    assert ind["images"]["part_dessin_pct"] == 20.0
    assert ind["bcf_ms_par_sujet"] == {"paire-01": 2.5}
    assert ind["etapes_aveugles"] == ["triangulate_a"]
    assert ind["commit_fin_mb"]["images"] == 6000
    dest = tmp_path / "rapport"
    assert _rapport(camp, dest).returncode == 0
    assert "seuil de référence EXE-02 : 40 %" in _md(dest)


def test_message_d_erreur_jamais_recopie(camp: Path, tmp_path: Path) -> None:
    _fatal(camp / "runs" / "paire-02" / "pass-1", status="error", message="Secret.ifc introuvable")
    mod = _module("rapport")
    data = mod.build(camp, "Titre")
    text = mod.render_md(data) + json.dumps(mod.strip_for_json(data))
    assert "Secret" not in text
    assert "échec (MemErr)" in text


def test_terme_interdit_refuse(camp: Path, tmp_path: Path) -> None:
    interdits = tmp_path / "interdits.txt"
    interdits.write_text("zorglub\n", encoding="utf-8")
    dest = tmp_path / "rapport"
    r = _rapport(camp, dest, "--interdits", str(interdits), "--titre", "Rapport zorglub")
    assert r.returncode == 3
    assert "zorglub" not in r.stderr
    assert "terme(s) interdit(s)" in r.stderr
    assert not Path(f"{dest}.md").exists()
    assert not Path(f"{dest}.json").exists()


@pytest.mark.parametrize("titre", ["Rapport C:\\dossier", "Rapport D:/x", "Rapport plan.ifc"])
def test_chemin_refuse(camp: Path, tmp_path: Path, titre: str) -> None:
    dest = tmp_path / "rapport"
    r = _rapport(camp, dest, "--titre", titre)
    assert r.returncode == 3
    assert not Path(f"{dest}.md").exists()


def test_aucun_faux_positif(camp: Path, tmp_path: Path) -> None:
    interdits = tmp_path / "interdits.txt"
    interdits.write_text("abc\n\npaire\nétape\ndurée\nzorg\n   \n", encoding="utf-8")
    dest = tmp_path / "rapport"
    r = _rapport(camp, dest, "--interdits", str(interdits), "--titre", "Rapport zorglub abc")
    assert r.returncode == 0, r.stderr


def test_mode_check(tmp_path: Path) -> None:
    interdits = tmp_path / "interdits.txt"
    interdits.write_text("zorglub\n", encoding="utf-8")
    propre = tmp_path / "propre.md"
    propre.write_text("Un rapport propre avec paire-01.\n", encoding="utf-8")
    sale = tmp_path / "sale.md"
    sale.write_text("Contient ZORGLUB en toutes lettres.\n", encoding="utf-8")
    assert _cli("--check", str(propre), "--interdits", str(interdits)).returncode == 0
    r = _cli("--check", str(propre), "--check", str(sale), "--interdits", str(interdits))
    assert r.returncode == 3
    assert "zorglub" not in r.stderr.lower()


def test_rapport_partiel(camp: Path, tmp_path: Path) -> None:
    _jeu(camp, ["paire-01", "paire-02", "paire-03"])
    _write(camp / "mesurer-termine.json", {"runs": 2, "partiel": True})
    dest = tmp_path / "rapport"
    assert _rapport(camp, dest).returncode == 0
    md = _md(dest)
    assert "Rapport partiel" in md
    assert "non mesurée" in md.split("### paire-03")[1]
    assert "délai atteint à 3 h" in md


def test_vocabulaire_couvre_le_gabarit(camp: Path) -> None:
    mod = _module("rapport")
    anonymat = _module("anonymat")
    md = mod.render_md(mod.build(camp, "Mesure de référence"))
    md = re.sub(r"paire-\d+", "", md)
    words = {w.lower() for w in WORD.findall(md)}
    assert words - set(anonymat.VOCABULAIRE_RAPPORT) == set()


def test_images_et_avertissements_par_paire(camp: Path, tmp_path: Path) -> None:
    run_dir = camp / "runs" / "paire-01" / "pass-1"
    res = json.loads((run_dir / "work" / "result.json").read_text(encoding="utf-8"))
    res["summary"]["snapshots"] = {
        "requested": 10,
        "rendered": 6,
        "no_geometry": 1,
        "failed": 1,
        "capped": 0,
        "over_budget": 2,
    }
    res["summary"]["warnings"] = ["snapshots_budget_exceeded", "snapshots_budget_exceeded"]
    _write(run_dir / "work" / "result.json", res)
    dest = tmp_path / "rapport"
    assert _rapport(camp, dest).returncode == 0
    md = _md(dest)
    assert "Images : demandées 10, rendues 6" in md
    assert md.count("snapshots_budget_exceeded") == 1
    pair = json.loads(Path(f"{dest}.json").read_text(encoding="utf-8"))["pairs"][0]
    assert pair["snapshots"]["over_budget"] == 2
    assert pair["warnings"] == ["snapshots_budget_exceeded"]


def _compteurs_phase_8(camp: Path) -> None:
    run_dir = camp / "runs" / "paire-01" / "pass-1"
    res = json.loads((run_dir / "work" / "result.json").read_text(encoding="utf-8"))
    timings = res["summary"]["timings"]
    timings["counters"].update(
        {
            "conflict_elements": 120,
            "meshes": 118,
            "mesh_duplicates": 0,
            "triangulate_iterators": 6,
            "mesh_store_bytes": 3145728,
            "detection_overhead_s": 0.9,
        }
    )
    timings["stages"].append(
        {"name": "triangulate_conflicts", "calls": 1, "seconds": 2.0, "commit_end_mb": 6000}
    )
    _write(run_dir / "work" / "result.json", res)


def test_rapport_triangulation_unique(camp: Path, tmp_path: Path) -> None:
    _compteurs_phase_8(camp)
    dest = tmp_path / "rapport"
    assert _rapport(camp, dest).returncode == 0
    md = _md(dest)
    assert (
        "Triangulation des conflits : 1 passe, 118 maillage(s) pour 120 objet(s) en conflit, "
        "0 doublon(s), 6 itérateur(s), magasin 3 Mio." in md
    )
    assert "Frontière de processus : surcoût 0.9 s." in md


def test_rapport_sans_compteurs_phase_8(camp: Path, tmp_path: Path) -> None:
    dest = tmp_path / "rapport"
    assert _rapport(camp, dest).returncode == 0
    md = _md(dest)
    assert "Triangulation des conflits" not in md
    assert "Frontière de processus" not in md


def test_vocabulaire_couvre_les_lignes_phase_8(camp: Path) -> None:
    _compteurs_phase_8(camp)
    mod = _module("rapport")
    anonymat = _module("anonymat")
    md = mod.render_md(mod.build(camp, "Mesure de référence"))
    md = re.sub(r"paire-\d+", "", md)
    words = {w.lower() for w in WORD.findall(md)}
    assert words - set(anonymat.VOCABULAIRE_RAPPORT) == set()
