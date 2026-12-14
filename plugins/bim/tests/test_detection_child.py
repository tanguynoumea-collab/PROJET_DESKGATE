# SPDX-License-Identifier: MIT
"""Frontière de processus de détection : identité child/inline, étapes, codes d'erreur, OPENBLAS."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any

import pytest

from _support.clash_env import ClashEnv
from _support.plugin_envs import run_json

pytestmark = [pytest.mark.bim, pytest.mark.proc]

BASE: dict[str, Any] = {
    "ifc_a": "/data/depot/cinq_gaines.ifc",
    "selector_a": "IfcWall",
    "selector_b": "IfcDuctSegment",
    "mode": "hard",
    "tolerance": 0.002,
    "bcf": True,
    "group_radius": 0,
    "created_at": "2026-10-21T10:00:00Z",
}
ORDRE_CHILD = [
    "open",
    "tree_init",
    "select_a",
    "triangulate_a",
    "select_b",
    "triangulate_b",
    "detect",
    "release_detection",
    "prepare",
    "write_clashes",
    "titles",
    "bcf_doc",
    "triangulate_conflicts",
    "images",
    "bcf_write",
    "finalize",
]
DANS_L_ENFANT = ORDRE_CHILD[: ORDRE_CHILD.index("triangulate_conflicts") + 1]
PROBE = Path(__file__).resolve().parent / "envside" / "openblas_probe.py"


@pytest.fixture
def settings(plugin_envs: dict[str, Any]) -> dict[str, Any]:
    return {"bcf_executable": str(plugin_envs["bcf_exe"]), "detection_process": "child"}


def run_mode(
    env: ClashEnv, settings: dict[str, Any], mode: str, params: dict[str, Any] | None = None
) -> tuple[Any, dict[str, Any]]:
    env.place("cinq_gaines.ifc")
    row, res = env.run({**BASE, **(params or {})}, settings={**settings, "detection_process": mode})
    assert row.status == "succeeded", row.error_message
    return row, res


def _members(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n) for n in z.namelist()}


def _jsonl(env: ClashEnv) -> list[dict[str, Any]]:
    text = (env.work_dir / "stages.jsonl").read_text(encoding="utf-8")
    return [json.loads(x) for x in text.splitlines() if x.strip()]


def test_fumee_child_cinq_gaines(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    run_mode(clash_env, settings, "inline")
    inline = (clash_env.work_dir / "clashes.json").read_bytes()
    run_mode(clash_env, settings, "child")
    assert (clash_env.work_dir / "clashes.json").read_bytes() == inline
    result = json.loads((clash_env.work_dir / "detect-result.json").read_text(encoding="utf-8"))
    assert result["ok"] is True


def test_sorties_identiques_child_inline(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    _, a = run_mode(clash_env, settings, "inline")
    dir_a = clash_env.work_dir
    _, b = run_mode(clash_env, settings, "child")
    dir_b = clash_env.work_dir
    assert dir_a != dir_b
    assert (dir_a / "clashes.json").read_bytes() == (dir_b / "clashes.json").read_bytes()
    assert (dir_a / "bcf-input.json").read_bytes() == (dir_b / "bcf-input.json").read_bytes()
    ma, mb = _members(dir_a / "conflits.bcf"), _members(dir_b / "conflits.bcf")
    pngs = {n for n in ma if n.endswith(".png")}
    assert pngs and pngs == {n for n in mb if n.endswith(".png")}
    assert all(ma[n] == mb[n] for n in pngs)
    assert a["data"] == b["data"]
    sa = {k: v for k, v in a["summary"].items() if k != "timings"}
    sb = {k: v for k, v in b["summary"].items() if k != "timings"}
    assert sa == sb


def test_ordre_des_etapes_child(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    _, res = run_mode(clash_env, settings, "child")
    t = res["summary"]["timings"]
    assert [s["name"] for s in t["stages"]] == ORDRE_CHILD
    assert sum(s["seconds"] for s in t["stages"]) <= t["total_s"] + 0.05
    lines = _jsonl(clash_env)
    begins = [x["stage"] for x in lines if x["ev"] == "begin"]
    ends = [x["stage"] for x in lines if x["ev"] == "end"]
    assert begins == ends
    for x in lines:
        if x["ev"] == "close":
            continue
        assert (x.get("proc") == "detection") == (x["stage"] in DANS_L_ENFANT), x
    assert lines[-1]["ev"] == "close"
    assert [x["ev"] for x in lines].count("close") == 1


def test_compteurs_child(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    _, res = run_mode(clash_env, settings, "child")
    t = res["summary"]["timings"]
    c = t["counters"]
    assert c["detection_process_s"] > 0
    assert c["detection_overhead_s"] >= 0
    assert isinstance(c["detection_start_commit_mb"], int)
    assert c["conflict_elements"] == c["meshes"]
    assert c["mesh_duplicates"] == 0
    tri = next(s for s in t["stages"] if s["name"] == "triangulate_conflicts")
    assert tri["calls"] == 1
    assert not (clash_env.work_dir / "meshes").exists()


@pytest.mark.parametrize(
    ("extra", "prefix"),
    [
        ({"selector_a": "IfcWall, Name=/[/"}, "invalid_selector : "),
        ({"ifc_a": "/data/depot/pas_un_ifc.ifc"}, "ifc_unreadable : "),
        ({"ifc_a": "/data/depot/absent.ifc"}, "ifc_not_found : "),
    ],
)
def test_erreurs_relevees_child(
    clash_env: ClashEnv, settings: dict[str, Any], extra: dict[str, Any], prefix: str
) -> None:
    clash_env.place("cinq_gaines.ifc", "pas_un_ifc.ifc")
    row, _ = clash_env.run({**BASE, **extra}, settings=settings)
    assert row.status == "failed", row.result_json
    assert row.error_code == "plugin_error"
    assert (row.error_message or "").startswith(prefix)


def test_progression_child(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    run_mode(clash_env, settings, "child")
    lines = (clash_env.work_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
    pcts = [e["pct"] for e in map(json.loads, lines) if e["type"] == "progress"]
    assert len(pcts) >= 3
    assert pcts == sorted(pcts) and pcts[-1] == 100


def test_reglage_detection_process_invalide(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    clash_env.place("cinq_gaines.ifc")
    row, _ = clash_env.run(BASE, settings={**settings, "detection_process": "thread"})
    assert row.status == "failed"
    assert (row.error_message or "").startswith("invalid_settings : ")


def test_sans_bcf_child(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    _, res = run_mode(clash_env, settings, "child", {"bcf": False})
    names = [s["name"] for s in res["summary"]["timings"]["stages"]]
    assert "triangulate_conflicts" not in names and "release_ifc" not in names
    assert (clash_env.work_dir / "clashes.json").is_file()


def test_openblas_un_thread(plugin_envs: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENBLAS_NUM_THREADS", raising=False)
    out = run_json(plugin_envs["bim"], PROBE)
    assert out == {"worker": "1", "child": "1", "child_kept": "4"}


def test_openblas_transmis_a_l_enfant(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    run_mode(clash_env, settings, "child")
    pid = json.loads((clash_env.work_dir / "detect-pid.json").read_text(encoding="utf-8"))
    assert pid["openblas_threads"] == "1"
    assert pid["pid"] != pid["parent_pid"]
