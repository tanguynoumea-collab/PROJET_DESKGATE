# SPDX-License-Identifier: MIT
"""Triangulation unique vers le magasin : maillages identiques, échéance, rendu sans IFC."""

from __future__ import annotations

import ast
import sys
from pathlib import Path
from typing import Any

import pytest

from _support.plugin_envs import run_json

PROBE = Path(__file__).resolve().parent / "envside" / "triangulate_probe.py"
RENDER = Path(__file__).resolve().parents[1] / "src" / "deskgate_bim" / "render.py"


@pytest.fixture(scope="module")
def probe(
    plugin_envs: dict[str, Any],
    scenes: tuple[Path, dict[str, dict[str, str]]],
    tmp_path_factory: pytest.TempPathFactory,
) -> dict[str, Any]:
    out = tmp_path_factory.mktemp("triangulate")
    res = run_json(plugin_envs["bim"], PROBE, str(scenes[0] / "cinq_gaines.ifc"), str(out))
    assert isinstance(res, dict)
    return res


@pytest.mark.bim
def test_memes_maillages_1_et_4_threads(probe: dict[str, Any]) -> None:
    assert probe["guids"] >= 2 and probe["stored"] == probe["guids"]
    assert probe["same_threads"] is True


@pytest.mark.bim
def test_memes_maillages_lots_et_iterateur_unique(probe: dict[str, Any]) -> None:
    assert probe["same_batches"] is True
    assert probe["iterators_c"] >= 2


@pytest.mark.bim
def test_un_guid_ecrit_une_fois(probe: dict[str, Any]) -> None:
    assert probe["same_two_files"] is True
    assert probe["d_elements"] == probe["guids"]
    assert probe["d_duplicates"] == 0
    assert probe["d_iterators"] == 1


@pytest.mark.bim
def test_echeance_par_element(probe: dict[str, Any]) -> None:
    assert probe["e_raised"] is True
    assert probe["e_elements"] == 1


@pytest.mark.bim
def test_compteurs_sonde(probe: dict[str, Any]) -> None:
    assert probe["stats_meshes"] == probe["guids"]
    assert probe["stats_iterators"] == probe["iterators_c"] >= 2


@pytest.mark.unit
def test_rendu_sans_ifcopenshell() -> None:
    tree = ast.parse(RENDER.read_text(encoding="utf-8"))
    mods: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods.update(a.name.split(".")[0] for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
            mods.add(n.module.split(".")[0])
    stdlib = set(sys.stdlib_module_names) | {"__future__"}
    assert mods <= stdlib | {"numpy", "PIL"}
    assert "ifcopenshell" not in mods
