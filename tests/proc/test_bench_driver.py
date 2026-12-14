"""Pilote de banc `scripts/bench/run_in_job.py` : délai, plafond, pic, mode script, anonymat."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

pytestmark = [
    pytest.mark.proc,
    pytest.mark.skipif(sys.platform != "win32", reason="Job Object Windows"),
    pytest.mark.timeout(120),
]

REPO = Path(__file__).resolve().parents[2]
DRIVER = REPO / "scripts" / "bench" / "run_in_job.py"
FAKES = REPO / "tests" / "fake_plugins"
CLES = {"t", "t_wall", "job_peak_mb", "commit_sum_mb", "processes", "avail_mb"}


def _lancer(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(DRIVER), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=90,
        check=False,
    )


def _worker(
    tmp_path: Path, entry: str, params: dict[str, Any], *extra: str, name: str = "out"
) -> dict[str, Any]:
    p = tmp_path / f"{name}-params.json"
    p.write_text(json.dumps(params), encoding="utf-8")
    out = tmp_path / name
    r = _lancer(
        "worker",
        "--python",
        sys.executable,
        "--params",
        str(p),
        "--out",
        str(out),
        "--entry",
        entry,
        "--sys-path",
        str(FAKES),
        *extra,
    )
    assert r.returncode == 0, r.stderr
    return json.loads((out / "run.json").read_text(encoding="utf-8"))


def test_delai_tue_le_job(tmp_path: Path) -> None:
    run = _worker(
        tmp_path,
        "deskgate_fakes:sleep",
        {"n": 30},
        "--timeout-s",
        "2",
        "--memory-mb",
        "0",
    )
    assert run["status"] == "timeout"
    assert run["wall_s"] < 10
    lignes = (tmp_path / "out" / "jobsamples.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lignes) >= 5
    for ligne in lignes:
        assert set(json.loads(ligne)) == CLES


def test_pic_du_job(tmp_path: Path) -> None:
    run = _worker(
        tmp_path, "deskgate_fakes:hog", {"stop_mb": 150}, "--memory-mb", "1024", "--timeout-s", "60"
    )
    assert run["status"] == "ok"
    assert run["peak_job_mb"] >= 150


def test_plafond_classe_en_erreur(tmp_path: Path) -> None:
    run = _worker(tmp_path, "deskgate_fakes:hog", {}, "--memory-mb", "200", "--timeout-s", "60")
    assert run["status"] == "error"
    assert run["error_type"] == "MemoryError"


def test_mode_script(tmp_path: Path) -> None:
    script = tmp_path / "petit.py"
    script.write_text("open('ok.txt', 'w').write('x')\n", encoding="utf-8")
    out = tmp_path / "out"
    r = _lancer("script", "--python", sys.executable, "--out", str(out), "--", str(script))
    assert r.returncode == 0, r.stderr
    run = json.loads((out / "run.json").read_text(encoding="utf-8"))
    assert run["status"] == "ok"
    assert run["exit_code"] == 0
    assert (out / "ok.txt").is_file()


def test_run_json_anonyme(tmp_path: Path) -> None:
    run = _worker(tmp_path, "deskgate_fakes:hog", {"stop_mb": 5}, "--timeout-s", "60")
    assert run["status"] == "ok"
    texte = (tmp_path / "out" / "run.json").read_text(encoding="utf-8")
    assert not re.search(r"[A-Za-z]:[\\/]", texte)
    assert str(tmp_path) not in texte
    assert "fake_plugins" not in texte


def test_dossier_work_non_vide_refuse(tmp_path: Path) -> None:
    out = tmp_path / "out"
    (out / "work").mkdir(parents=True)
    (out / "work" / "deja.txt").write_text("x", encoding="utf-8")
    p = tmp_path / "params.json"
    p.write_text("{}", encoding="utf-8")
    r = _lancer("worker", "--python", sys.executable, "--params", str(p), "--out", str(out))
    assert r.returncode == 2
