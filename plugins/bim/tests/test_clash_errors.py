# SPDX-License-Identifier: MIT
"""Erreurs classées de ifc.clash : le code devient `plugin_error`, le message débute par le code."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from _support.clash_env import ClashEnv

pytestmark = [pytest.mark.bim, pytest.mark.proc]

OK: dict[str, Any] = {
    "ifc_a": "/data/depot/mur_gaine.ifc",
    "selector_a": "IfcWall",
    "selector_b": "IfcDuctSegment",
    "mode": "hard",
    "tolerance": 0.002,
}


def failed(env: ClashEnv, params: dict[str, Any]) -> str:
    env.place("mur_gaine.ifc", "pas_un_ifc.ifc")
    row, _ = env.run(params)
    assert row.status == "failed", row.result_json
    assert row.error_code == "plugin_error"
    assert row.error_message is not None
    return row.error_message


def test_selecteur_invalide(clash_env: ClashEnv) -> None:
    msg = failed(clash_env, {**OK, "selector_a": "IfcWall, Name=/[/"})
    assert msg.startswith("invalid_selector : ")


def test_fichier_illisible(clash_env: ClashEnv) -> None:
    msg = failed(clash_env, {**OK, "ifc_a": "/data/depot/pas_un_ifc.ifc"})
    assert msg.startswith("ifc_unreadable : ")


def test_fichier_absent(clash_env: ClashEnv) -> None:
    msg = failed(clash_env, {**OK, "ifc_a": "/data/depot/absent.ifc"})
    assert msg.startswith("ifc_not_found : ")


def test_mode_inconnu(clash_env: ClashEnv) -> None:
    assert failed(clash_env, {**OK, "mode": "touch"}).startswith("invalid_params : ")


def test_hard_sans_tolerance(clash_env: ClashEnv) -> None:
    params = {k: v for k, v in OK.items() if k != "tolerance"}
    msg = failed(clash_env, params)
    assert msg.startswith("invalid_params : ") and "tolerance" in msg


def test_parametre_inconnu(clash_env: ClashEnv) -> None:
    msg = failed(clash_env, {**OK, "foo": 1})
    assert msg.startswith("invalid_params : ") and "foo" in msg


def test_chemin_hors_racine(clash_env: ClashEnv) -> None:
    clash_env.place("mur_gaine.ifc")
    row, _ = clash_env.run({**OK, "ifc_a": "/data/../hors.ifc"})
    assert row.status == "failed"
    assert row.error_code in {"path_outside_roots", "path_invalid"}
    assert not (clash_env.work_dir / "job.log").exists()


@pytest.mark.parametrize(
    "bad",
    [
        {"render_workers": 0},
        {"render_workers": 65},
        {"render_workers": "8"},
        {"render_workers": True},
        {"render_engine": "opengl"},
        {"png_mode": "jpeg"},
        {"render_test_fault": "autre", "render_workers": 2},
        {"render_test_fault": "exit_in_worker", "render_workers": 1},
    ],
)
def test_render_reglages_invalides(
    clash_env: ClashEnv, plugin_envs: dict[str, Any], bad: dict[str, Any]
) -> None:
    clash_env.place("mur_gaine.ifc")
    row, _ = clash_env.run(OK, settings={"bcf_executable": str(plugin_envs["bcf_exe"]), **bad})
    assert row.status == "failed"
    assert (row.error_message or "").startswith("invalid_settings : ")


def test_render_reglages_valides(clash_env: ClashEnv, plugin_envs: dict[str, Any]) -> None:
    clash_env.place("mur_gaine.ifc")
    good = {"render_workers": 1, "render_engine": "painter", "png_mode": "rgb"}
    row, _ = clash_env.run(OK, settings={"bcf_executable": str(plugin_envs["bcf_exe"]), **good})
    assert row.status == "succeeded", row.error_message


@pytest.mark.parametrize(
    "bad",
    [
        {"geometry_cache": "oui"},
        {"geometry_cache_render": 1},
        {"geometry_cache_dir": "relatif/cache"},
        {"geometry_cache_dir": 3},
        {"geometry_cache_max_mb": 0},
        {"geometry_cache_max_mb": True},
    ],
)
def test_cache_reglages_invalides(
    clash_env: ClashEnv, plugin_envs: dict[str, Any], bad: dict[str, Any]
) -> None:
    clash_env.place("mur_gaine.ifc")
    row, _ = clash_env.run(OK, settings={"bcf_executable": str(plugin_envs["bcf_exe"]), **bad})
    assert row.status == "failed"
    assert (row.error_message or "").startswith("invalid_settings : ")
    assert "relatif" not in (row.error_message or "")


def test_cache_reglages_valides(
    clash_env: ClashEnv, plugin_envs: dict[str, Any], tmp_path: Path
) -> None:
    clash_env.place("mur_gaine.ifc")
    good = {
        "geometry_cache": True,
        "geometry_cache_dir": str(tmp_path / "cache"),
        "geometry_cache_max_mb": 64,
    }
    row, _ = clash_env.run(OK, settings={"bcf_executable": str(plugin_envs["bcf_exe"]), **good})
    assert row.status == "succeeded", row.error_message
