# SPDX-License-Identifier: MIT
"""Replis globaux des images de ifc.clash : monkeypatch et fichiers synthétiques (sonde)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from _support.plugin_envs import run_json

pytestmark = [pytest.mark.bim]

PROBE = Path(__file__).resolve().parent / "envside" / "fallback_probe.py"
ABORTED = ["snapshots_unavailable", "snapshots_aborted"]


@pytest.fixture(scope="module")
def probe(plugin_envs: dict[str, Any]) -> dict[str, Any]:
    out = run_json(plugin_envs["bim"], PROBE)
    assert isinstance(out, dict)
    return out


def test_harvest_en_erreur(probe: dict[str, Any]) -> None:
    r = probe["harvest_en_erreur"]
    assert r["counts"] == {
        "requested": 3,
        "rendered": 0,
        "no_geometry": 0,
        "failed": 2,
        "capped": 1,
        "over_budget": 0,
    }
    assert r["warnings"] == ABORTED


def test_rendu_qui_leve(probe: dict[str, Any]) -> None:
    r = probe["rendu_qui_leve"]
    assert r["counts"]["failed"] == 3
    assert r["counts"]["rendered"] == 0
    assert r["warnings"] == ABORTED
    assert r["pngs"] == 0


def test_triangulation_inline_qui_leve(probe: dict[str, Any]) -> None:
    r = probe["triangulation_inline"]
    assert r["release_calls"] == 1
    assert r["counts"]["failed"] == 3
    assert r["warnings"] == ABORTED


@pytest.mark.parametrize("variant", ["harvest", "progress"])
def test_panne_apres_reprise_ne_reecrit_pas_le_resultat(
    probe: dict[str, Any], variant: str
) -> None:
    r = probe[f"apres_reprise_{variant}"]
    assert r["exit_code"] == 0
    assert r["result_ok"] is True
    assert r["harvest_error"] == "OSError"
    assert r["counts"]["rendered"] == 0
    assert r["counts"]["failed"] == 3
    assert r["warnings"] == ABORTED
