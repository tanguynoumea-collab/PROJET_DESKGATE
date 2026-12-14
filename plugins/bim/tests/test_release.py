# SPDX-License-Identifier: MIT
"""PERF-02 structurel : l'arbre et les fichiers IFC sont libérés (références faibles)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from _support.plugin_envs import run_json

pytestmark = [pytest.mark.bim]

PROBE = Path(__file__).resolve().parent / "envside" / "release_probe.py"


@pytest.fixture(scope="module")
def probe(
    plugin_envs: dict[str, Any], scenes: tuple[Path, dict[str, dict[str, str]]]
) -> dict[str, Any]:
    out = run_json(plugin_envs["bim"], PROBE, str(scenes[0] / "mur_gaine.ifc"))
    assert isinstance(out, dict)
    assert "weakref_unsupported" not in out, out["weakref_unsupported"]
    return out


def test_arbre_libere(probe: dict[str, Any]) -> None:
    assert probe["tree_alive"] is False


def test_ifc_garde_jusqu_aux_titres(probe: dict[str, Any]) -> None:
    assert probe["file_alive_after_detection"] is True


def test_ifc_libere(probe: dict[str, Any]) -> None:
    assert probe["file_alive"] is False, f"référents : {probe['referrers']}"


def test_conflits_conserves(probe: dict[str, Any]) -> None:
    assert probe["clashes"] == 1
    assert probe["clashes_after"] == 1
