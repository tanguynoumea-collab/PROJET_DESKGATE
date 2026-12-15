# SPDX-License-Identifier: MIT
"""Banc de rendu seul : octets selon le nombre de processus, sujets de référence, usage."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from _support.clash_env import ClashEnv

pytestmark = [pytest.mark.bim, pytest.mark.proc, pytest.mark.timeout(900)]

BENCH = Path(__file__).resolve().parents[1] / "bench" / "render_bench.py"
BASE: dict[str, Any] = {
    "selector_a": "IfcWall",
    "selector_b": "IfcDuctSegment",
    "mode": "hard",
    "tolerance": 0.002,
    "bcf": True,
    "group_radius": 0,
    "created_at": "2026-10-21T10:00:00Z",
}


@pytest.fixture
def serie(clash_env: ClashEnv, plugin_envs: dict[str, Any], tmp_path: Path) -> Path:
    clash_env.place("cinq_gaines.ifc")
    row, _ = clash_env.run(
        {**BASE, "ifc_a": "/data/depot/cinq_gaines.ifc"},
        settings={
            "bcf_executable": str(plugin_envs["bcf_exe"]),
            "keep_meshes": True,
            "render_engine": "zbuffer",
        },
    )
    assert row.status == "succeeded", row.error_message
    dest = tmp_path / "serie" / "runs" / "paire-01" / "pass-1" / "work"
    shutil.copytree(clash_env.work_dir, dest)
    return tmp_path / "serie"


@pytest.fixture
def entree(serie: Path, clash_env: ClashEnv) -> Path:
    return clash_env.control_dir / "input.json"


def bench(
    plugin_envs: dict[str, Any], entree: Path, *args: str
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(plugin_envs["bim"]), "-X", "utf8", str(BENCH), "--input", str(entree), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=600,
        check=False,
    )


def test_banc_octets_selon_workers(
    serie: Path, entree: Path, plugin_envs: dict[str, Any], tmp_path: Path
) -> None:
    docs = []
    for n in (1, 2):
        out = tmp_path / f"w{n}"
        r = bench(
            plugin_envs, entree, "--serie", str(serie), "--out", str(out), "--workers", str(n)
        )
        assert r.returncode == 0, r.stderr[-3000:]
        docs.append(json.loads((out / "banc.json").read_text(encoding="utf-8")))
    a, b = (d["paires"][0] for d in docs)
    assert a["label"] == b["label"] == "paire-01"
    assert a["images"] == b["images"] >= 2
    assert a["empreinte"] == b["empreinte"] is not None
    assert docs[0]["workers_demandes"] == 1 and docs[0]["mode"] == "rendu"


def test_banc_references(
    serie: Path, entree: Path, plugin_envs: dict[str, Any], tmp_path: Path
) -> None:
    out = tmp_path / "ref"
    r = bench(
        plugin_envs,
        entree,
        "--serie",
        str(serie),
        "--out",
        str(out),
        "--references",
        "2",
        "--echantillons",
        "200",
        "--paires",
        "paire-01",
    )
    assert r.returncode == 0, r.stderr[-3000:]
    doc = json.loads((out / "references.json").read_text(encoding="utf-8"))
    assert len(doc["sujets"]) == 2
    for s in doc["sujets"]:
        assert s["erreurs_zbuffer"] == 0
        for cle in ("erreurs_painter", "exclus", "echantillons", "divergence"):
            assert cle in s
        for suffixe in ("zbuffer", "painter", "serie"):
            assert (out / "references" / f"{s['label']}-{s['n']}-{suffixe}.png").is_file()
    assert doc["totaux"]["zbuffer"]["sujets"] == 2
    assert doc["totaux"]["zbuffer"]["erreurs"] == 0


def test_banc_out_non_vide(
    serie: Path, entree: Path, plugin_envs: dict[str, Any], tmp_path: Path
) -> None:
    out = tmp_path / "plein"
    out.mkdir()
    (out / "x.txt").write_text("x", encoding="utf-8")
    r = bench(plugin_envs, entree, "--serie", str(serie), "--out", str(out), "--workers", "1")
    assert r.returncode == 2
