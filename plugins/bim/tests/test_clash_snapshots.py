# SPDX-License-Identifier: MIT
"""Garde-fous des images de ifc.clash de bout en bout : plafond, budget, erreur non fatale."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any

import pytest

from _support.clash_env import ClashEnv
from _support.planted import planting_launcher

pytestmark = [pytest.mark.bim, pytest.mark.proc]

BASE: dict[str, Any] = {
    "ifc_a": "/data/depot/cinq_gaines.ifc",
    "selector_a": "IfcWall",
    "selector_b": "IfcDuctSegment",
    "mode": "hard",
    "tolerance": 0.002,
    "bcf": True,
    "created_at": "2026-10-21T10:00:00Z",
}
COUNTS = ("requested", "rendered", "no_geometry", "failed", "capped", "over_budget")


@pytest.fixture(params=["inline", "child"])
def settings(plugin_envs: dict[str, Any], request: pytest.FixtureRequest) -> dict[str, Any]:
    return {"bcf_executable": str(plugin_envs["bcf_exe"]), "detection_process": request.param}


def _members(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n) for n in z.namelist()}


def _go(
    env: ClashEnv, settings: dict[str, Any], **extra: Any
) -> tuple[dict[str, Any], dict[str, Any]]:
    env.place("cinq_gaines.ifc")
    row, res = env.run({**BASE, **extra}, settings=settings)
    assert row.status == "succeeded", row.error_message
    return res, res["summary"]


def _detail(summary: dict[str, Any], code: str) -> str:
    (msg,) = [d["message"] for d in summary["warning_details"] if d["code"] == code]
    return msg


def _skipped(env: ClashEnv) -> dict[str, Any]:
    return json.loads((env.work_dir / "snapshots-skipped.json").read_text(encoding="utf-8"))


def _pngs(env: ClashEnv) -> list[str]:
    return sorted(n for n in _members(env.work_dir / "conflits.bcf") if n.endswith("snapshot.png"))


def test_plafond_n_images(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    res, s = _go(clash_env, settings, max_snapshots=2)
    assert s["snapshots"] == {
        "requested": 5,
        "rendered": 2,
        "no_geometry": 0,
        "failed": 0,
        "capped": 3,
        "over_budget": 0,
    }
    groups = res["data"]["groups"]
    clashes = json.loads((clash_env.work_dir / "clashes.json").read_text(encoding="utf-8"))
    ranked = sorted(
        clashes["groups"], key=lambda g: (-max(c["distance"] for c in g["clashes"]), g["id"])
    )
    attendus = {g["id"] for g in ranked[:2]}
    assert len(groups) == 5
    pngs = _pngs(clash_env)
    assert len(pngs) == 2
    assert {n.split("/", 1)[0] for n in pngs} == attendus
    assert "snapshots_capped" in s["warnings"]
    assert "3 sujet(s)" in _detail(s, "snapshots_capped")
    assert {"kind": "snapshots_skipped"}.items() <= next(
        a for a in res["artifacts"] if a["kind"] == "snapshots_skipped"
    ).items()
    assert len(_skipped(clash_env)["capped"]) == 3


def test_budget_fusible(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    res, s = _go(clash_env, settings, snapshot_budget_s=1e-9)
    assert s["snapshots"]["rendered"] == 0
    assert s["snapshots"]["over_budget"] == 5
    assert "snapshots_budget_exceeded" in s["warnings"]
    gids = [g["id"] for g in res["data"]["groups"]]
    assert any(g in _detail(s, "snapshots_budget_exceeded") for g in gids)
    membres = _members(clash_env.work_dir / "conflits.bcf")
    assert sum(1 for n in membres if n.endswith("viewpoint.bcfv")) == 5
    assert _pngs(clash_env) == []
    assert (clash_env.work_dir / "clashes.json").is_file()


def test_budget_desactive(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    res, s = _go(clash_env, settings, snapshot_budget_s=None)
    assert s["snapshots"]["rendered"] == 5
    assert not [w for w in s["warnings"] if w.startswith("snapshots_")]
    assert all(a["kind"] != "snapshots_skipped" for a in res["artifacts"])


def test_echeance_de_la_tache_borne_les_images(
    clash_env: ClashEnv, settings: dict[str, Any]
) -> None:
    clash_env.place("cinq_gaines.ifc")
    row, res = clash_env.run(BASE, settings=settings, timeout_s=60)
    assert row.status == "succeeded", row.error_message
    s = res["summary"]
    assert s["snapshots"]["requested"] > 0
    assert s["snapshots"]["over_budget"] == s["snapshots"]["requested"]
    assert s["snapshots"]["rendered"] == 0
    assert (clash_env.work_dir / "conflits.bcf").is_file()
    assert "Échéance de la tâche" in _detail(s, "snapshots_budget_exceeded")


def test_echeance_sans_budget_d_images(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    clash_env.place("cinq_gaines.ifc")
    row, res = clash_env.run({**BASE, "snapshot_budget_s": None}, settings=settings, timeout_s=60)
    assert row.status == "succeeded", row.error_message
    s = res["summary"]
    assert s["snapshots"]["rendered"] == 0
    assert "Échéance de la tâche" in _detail(s, "snapshots_budget_exceeded")


def test_budget_inchange_loin_de_l_echeance(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    clash_env.place("cinq_gaines.ifc")
    row, res = clash_env.run(BASE, settings=settings, timeout_s=3600)
    assert row.status == "succeeded", row.error_message
    s = res["summary"]
    assert s["snapshots"]["rendered"] == s["snapshots"]["requested"] > 0
    assert "snapshots_budget_exceeded" not in s["warnings"]


def test_erreur_image_non_fatale(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    clash_env.place("cinq_gaines.ifc")
    row, res = clash_env.run(BASE, settings={**settings, "snapshot_size": [0, 0]})
    assert row.status == "succeeded", row.error_message
    s = res["summary"]
    assert s["snapshots"]["failed"] == 5 and s["snapshots"]["rendered"] == 0
    assert "snapshots_unavailable" in s["warnings"]
    kinds = {a["kind"] for a in res["artifacts"]}
    assert {"clashes", "bcf"} <= kinds
    failed = _skipped(clash_env)["failed"]
    assert len(failed) == 5 and {f["reason"] for f in failed} == {"ValueError"}


def test_params_obsoletes(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    _, s = _go(clash_env, settings, context_radius=5, max_context=0)
    assert "params_obsolete" in s["warnings"]


def test_ordre_deterministe_sous_budget(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    _go(clash_env, settings, max_snapshots=3)
    first = _members(clash_env.work_dir / "conflits.bcf")
    _go(clash_env, settings, max_snapshots=3)
    second = _members(clash_env.work_dir / "conflits.bcf")
    assert first.keys() == second.keys()
    assert first == second


def test_processus_memes_png(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    import io

    from PIL import Image

    runs: list[dict[str, bytes]] = []
    for n in (1, 2):
        _, s = _go(clash_env, {**settings, "render_engine": "zbuffer", "render_workers": n})
        assert s["snapshots"]["requested"] >= 4
        assert s["timings"]["counters"]["images_workers"] == n
        members = _members(clash_env.work_dir / "conflits.bcf")
        runs.append({k: v for k, v in members.items() if k.endswith("snapshot.png")})
    assert runs[0].keys() == runs[1].keys() and runs[0]
    assert runs[0] == runs[1]
    for data in runs[1].values():
        assert Image.open(io.BytesIO(data)).mode == "P"


def test_processus_pool_casse(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    _, s = _go(clash_env, {**settings, "render_workers": 2, "render_test_fault": "exit_in_worker"})
    assert (clash_env.work_dir / "conflits.bcf").is_file()
    skipped = json.dumps(_skipped(clash_env), ensure_ascii=False)
    assert "processus de rendu" in skipped
    c = s["snapshots"]
    assert c["requested"] == sum(c[k] for k in COUNTS[1:])
    _detail(s, "snapshots_unavailable")
    assert s["timings"]["counters"]["images_pool_broken"] == 2


def test_paquet_plante_ignore_par_le_pool(
    clash_env: ClashEnv, settings: dict[str, Any], tmp_path: Path
) -> None:
    marker = tmp_path / "temoin-pool.txt"
    clash_env.place("cinq_gaines.ifc")
    row, res = clash_env.run(
        {**BASE},
        settings={**settings, "render_engine": "zbuffer", "render_workers": 2},
        launcher=planting_launcher(marker),
    )
    assert row.status == "succeeded", row.error_message
    assert not marker.exists()
    s = res["summary"]
    counters = s["timings"]["counters"]
    assert counters["images_workers"] == 2
    assert counters.get("images_pool_broken", 0) == 0
    assert s["snapshots"]["rendered"] == s["snapshots"]["requested"] > 0
