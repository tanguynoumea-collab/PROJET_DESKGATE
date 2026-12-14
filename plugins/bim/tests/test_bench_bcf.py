# SPDX-License-Identifier: MIT
"""Banc du coût d'écriture BCF par sujet, sur un bcf-input.json réel de scène synthétique."""

from __future__ import annotations

import json
import math
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from _support.clash_env import ClashEnv

pytestmark = [pytest.mark.bim, pytest.mark.proc, pytest.mark.timeout(600)]

REPO = Path(__file__).resolve().parents[3]
SCALING = REPO / "scripts" / "bench" / "bcf_scaling.py"


@pytest.fixture
def source(clash_env: ClashEnv, plugin_envs: dict[str, Any]) -> Path:
    clash_env.place("cinq_gaines.ifc")
    row, _res = clash_env.run(
        {
            "ifc_a": "/data/depot/cinq_gaines.ifc",
            "selector_a": "IfcWall",
            "selector_b": "IfcDuctSegment",
            "mode": "hard",
            "tolerance": 0.002,
            "bcf": True,
            "group_radius": 0,
            "created_at": "2026-10-21T10:00:00Z",
        },
        settings={"bcf_executable": str(plugin_envs["bcf_exe"])},
    )
    assert row.status == "succeeded", row.error_message
    path = clash_env.work_dir / "bcf-input.json"
    assert len(json.loads(path.read_text(encoding="utf-8"))["topics"]) == 5
    return path


def run_bench(
    source: Path, plugin_envs: dict[str, Any], out: Path, *extra: str
) -> tuple[subprocess.CompletedProcess[str], dict[str, Any]]:
    r = subprocess.run(
        [
            sys.executable,
            str(SCALING),
            "--input",
            str(source),
            "--bcf-exe",
            str(plugin_envs["bcf_exe"]),
            "--out",
            str(out),
            *extra,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=500,
        check=False,
    )
    assert r.returncode == 0, r.stdout + r.stderr
    return r, json.loads((out / "bcf-scaling.json").read_text(encoding="utf-8"))


def test_cout_par_sujet(source: Path, plugin_envs: dict[str, Any], tmp_path: Path) -> None:
    out = tmp_path / "scaling"
    _r, res = run_bench(
        source, plugin_envs, out, "--sizes", "10,80,320", "--passes", "1", "--profile-at", "80"
    )
    assert res["source_topics"] == 5
    assert [p["n"] for p in res["points"]] == [10, 80, 320]
    for p in res["points"]:
        assert p["status"] == "ok"
        assert p["seconds_median"] > 0
        assert p["peak_job_mb_median"] > 0
    b = res["fit"]["b_ms_per_topic"]
    assert b is not None and math.isfinite(b) and b > 0
    assert res["profile"]["top"]
    text = (out / "bcf-scaling.json").read_text(encoding="utf-8")
    assert str(tmp_path) not in text
    assert re.search(r"[A-Za-z]:[\\/]", text) is None


def test_sans_images(source: Path, plugin_envs: dict[str, Any], tmp_path: Path) -> None:
    _r, res = run_bench(
        source,
        plugin_envs,
        tmp_path / "scaling",
        "--no-snapshots",
        "--sizes",
        "10",
        "--passes",
        "1",
        "--profile-at",
        "0",
    )
    assert res["snapshots"] is False
    assert res["profile"] is None
    assert [p["status"] for p in res["points"]] == ["ok"]
