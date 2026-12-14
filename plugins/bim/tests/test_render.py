# SPDX-License-Identifier: MIT
"""Rendu logiciel des points de vue : couleurs, découpage au plan proche, déterminisme."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from _support.plugin_envs import run_json

pytestmark = [pytest.mark.bim]

PROBE = Path(__file__).resolve().parent / "envside" / "render_probe.py"


@pytest.fixture(scope="module")
def probe(plugin_envs: dict[str, Any]) -> dict[str, Any]:
    out = run_json(plugin_envs["bim"], PROBE)
    assert isinstance(out, dict)
    return out


def test_png_et_taille(probe: dict[str, Any]) -> None:
    assert probe["sig"] == "89504e470d0a1a0a"
    assert probe["size"] == [800, 450]


def test_vue_objets_rouge_et_bleu(probe: dict[str, Any]) -> None:
    assert probe["red"] > 0 and probe["blue"] > 0


def test_render_topic_un_png(probe: dict[str, Any]) -> None:
    assert probe["topic_rel"] == "snaps/T1.png"
    assert probe["topic_same_bytes"] is True


def test_render_topic_sans_geometrie(probe: dict[str, Any]) -> None:
    assert probe["topic_none"] is True


def test_render_topic_trop_gros(probe: dict[str, Any]) -> None:
    assert probe["topic_too_large_raised"] is True
    assert probe["topic_too_large_file"] is False


def test_plancher_decoupe_au_plan_proche(probe: dict[str, Any]) -> None:
    assert probe["floor_ratio"] > 0.10


def test_deterministe(probe: dict[str, Any]) -> None:
    assert probe["sha_1"] == probe["sha_1_bis"]


def test_taille_invalide(probe: dict[str, Any]) -> None:
    assert probe["bad_size_error"] is True
