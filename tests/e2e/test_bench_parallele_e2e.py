"""Fumée du banc parallèle : vrai runner, faux plugin, deux paires soumises ensemble (10-10)."""

from __future__ import annotations

import json
import socket
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
from tests._support.jobs import FAKE_PLUGINS

pytestmark = [
    pytest.mark.e2e,
    pytest.mark.skipif(sys.platform != "win32", reason="Windows seul"),
]

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "bench" / "parallele.py"


def _ecoute(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", port)) == 0


@pytest.mark.timeout(180)
def test_mesurer_puis_rapport(tmp_path: Path) -> None:
    depot = tmp_path / "depot"
    depot.mkdir()
    pairs = []
    for i in (1, 2):
        a = depot / f"m{i}a.ifc"
        b = depot / f"m{i}b.ifc"
        a.write_text("ISO-10303-21;", encoding="utf-8")
        b.write_text("ISO-10303-21;", encoding="utf-8")
        pairs.append(
            {
                "label": f"paire-{i:02d}",
                "kind": "deux_fichiers",
                "fichiers": [{"path": str(a)}, {"path": str(b)}],
                "params": {"ifc_a": str(a), "ifc_b": str(b)},
                "settings": {},
            }
        )
    jeu = tmp_path / "jeu.json"
    jeu.write_text(json.dumps({"schema": 1, "paires": pairs}), encoding="utf-8")
    out = tmp_path / "out"
    done = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "mesurer",
            "--jeu",
            str(jeu),
            "--out",
            str(out),
            "--python",
            sys.executable,
            "--entry",
            "deskgate_fakes:artifact_ok",
            "--pythonpath",
            str(FAKE_PLUGINS),
            "--n",
            "1,2",
            "--memory-mb",
            "256",
            "--timeout-s",
            "60",
        ],
        capture_output=True,
        text=True,
        timeout=170,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    for n in (1, 2):
        sc = json.loads((out / f"P{n}" / "scenario.json").read_text(encoding="utf-8"))
        assert sc["statut"] == "mesuré", sc
        assert [t["status"] for t in sc["taches"]] == ["succeeded", "succeeded"]
        assert sc["rappels_recus"] == 2
        assert sc["makespan_s"] > 0
        cfg = tomllib.loads((out / f"P{n}" / "home" / "runner.toml").read_text(encoding="utf-8"))
        assert not _ecoute(cfg["port"])
    rap = subprocess.run(
        [sys.executable, str(SCRIPT), "rapport", "--out", str(out), "--dest", str(tmp_path / "r")],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert rap.returncode == 0, rap.stderr
    assert (tmp_path / "r.md").is_file()
