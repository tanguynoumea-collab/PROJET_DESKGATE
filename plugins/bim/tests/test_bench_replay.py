# SPDX-License-Identifier: MIT
"""Banc de rejeu du post-traitement : fidélité octet à octet, sans détection, rayon imposable."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from _support.clash_env import ClashEnv

pytestmark = [pytest.mark.bim, pytest.mark.proc, pytest.mark.timeout(600)]

REPLAY = Path(__file__).resolve().parents[1] / "bench" / "replay_post.py"
BASE: dict[str, Any] = {
    "selector_a": "IfcWall",
    "selector_b": "IfcDuctSegment",
    "mode": "hard",
    "tolerance": 0.002,
    "bcf": True,
    "created_at": "2026-10-21T10:00:00Z",
}
ETAPES = [
    "open",
    "regroup",
    "titles",
    "bcf_doc",
    "triangulate_conflicts",
    "release_ifc",
    "images",
    "bcf_write",
]


@pytest.fixture
def settings(plugin_envs: dict[str, Any]) -> dict[str, Any]:
    return {"bcf_executable": str(plugin_envs["bcf_exe"])}


def replay(
    plugin_envs: dict[str, Any], clash_env: ClashEnv, task: Path, out: Path, *extra: str
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            str(plugin_envs["bim"]),
            "-X",
            "utf8",
            str(REPLAY),
            "--task-dir",
            str(task),
            "--out",
            str(out),
            "--input",
            str(clash_env.control_dir / "input.json"),
            "--bcf-exe",
            str(plugin_envs["bcf_exe"]),
            *extra,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=300,
        check=False,
    )


def fingerprint(folder: Path) -> dict[str, str]:
    return {
        str(f.relative_to(folder)): hashlib.sha256(f.read_bytes()).hexdigest()
        for f in sorted(folder.rglob("*"))
        if f.is_file()
    }


def run_job(
    env: ClashEnv, settings: dict[str, Any], scene: str, **extra: Any
) -> tuple[Path, dict[str, Any]]:
    env.place(scene)
    row, res = env.run({**BASE, **extra, "ifc_a": f"/data/depot/{scene}"}, settings=settings)
    assert row.status == "succeeded", row.error_message
    return env.work_dir, res


def test_rejeu_fidele_octet_a_octet(
    clash_env: ClashEnv, settings: dict[str, Any], plugin_envs: dict[str, Any], tmp_path: Path
) -> None:
    task, _ = run_job(clash_env, settings, "contexte.ifc")
    avant = fingerprint(task)
    out = tmp_path / "rejeu"
    r = replay(plugin_envs, clash_env, task, out)
    assert r.returncode == 0, r.stderr[-3000:]
    assert fingerprint(task) == avant
    assert (out / "bcf-input.json").read_bytes() == (task / "bcf-input.json").read_bytes()
    pngs = sorted(p.name for p in (task / "snapshots").glob("*.png"))
    assert pngs
    assert sorted(p.name for p in (out / "snapshots").glob("*.png")) == pngs
    for nom in pngs:
        assert (out / "snapshots" / nom).read_bytes() == (task / "snapshots" / nom).read_bytes()


def test_rejeu_sans_detection(
    clash_env: ClashEnv, settings: dict[str, Any], plugin_envs: dict[str, Any], tmp_path: Path
) -> None:
    task, _ = run_job(clash_env, settings, "contexte.ifc")
    out = tmp_path / "rejeu"
    r = replay(plugin_envs, clash_env, task, out)
    assert r.returncode == 0, r.stderr[-3000:]
    timings = json.loads((out / "timings.json").read_text(encoding="utf-8"))["timings"]
    assert [s["name"] for s in timings["stages"]] == ETAPES


def test_rejeu_un_sujet_par_conflit(
    clash_env: ClashEnv, settings: dict[str, Any], plugin_envs: dict[str, Any], tmp_path: Path
) -> None:
    task, res = run_job(clash_env, settings, "cinq_gaines.ifc", group_radius=10.0)
    assert res["summary"]["bcf_topics"] == 1
    out = tmp_path / "rejeu"
    r = replay(plugin_envs, clash_env, task, out, "--group-radius", "0")
    assert r.returncode == 0, r.stderr[-3000:]
    report = json.loads((out / "timings.json").read_text(encoding="utf-8"))
    assert report["bcf_topics"] == 5
    assert report["group_radius"] == 0


def test_out_non_vide_refuse(
    clash_env: ClashEnv, settings: dict[str, Any], plugin_envs: dict[str, Any], tmp_path: Path
) -> None:
    task, _ = run_job(clash_env, settings, "mur_gaine.ifc")
    out = tmp_path / "plein"
    out.mkdir()
    (out / "x.txt").write_text("x", encoding="utf-8")
    assert replay(plugin_envs, clash_env, task, out).returncode == 2


def test_replay_input_absent(
    clash_env: ClashEnv, settings: dict[str, Any], plugin_envs: dict[str, Any], tmp_path: Path
) -> None:
    task, _ = run_job(clash_env, settings, "mur_gaine.ifc")
    out = tmp_path / "rejeu"
    r = replay(plugin_envs, clash_env, task, out, "--input", str(tmp_path / "absent.json"))
    assert r.returncode == 2
