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
    assert probe["topic_rel"] == f"snaps/{probe['topic_guid']}.png"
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


def test_mode_palette(probe: dict[str, Any]) -> None:
    assert probe["mode_defaut"] == "P"
    assert probe["mode_rgb"] == "RGB"
    assert probe["pixels_egaux_rgb_palette"] is True


def test_peintre_meme_contrat(probe: dict[str, Any]) -> None:
    peintre = probe["peintre"]
    assert peintre["mode"] == "P"
    assert peintre["size"] == [800, 450]
    assert peintre["red"] > 0 and peintre["blue"] > 0


def test_temoin_peintre_oracle(probe: dict[str, Any]) -> None:
    oracle = probe["oracle"]
    assert oracle["zbuffer"]["echantillons"] >= 2000
    assert oracle["zbuffer"]["erreurs"] == 0
    assert oracle["painter"]["erreurs"] >= 1


def test_contour_present(probe: dict[str, Any]) -> None:
    assert probe["contour_gris"] > 0


def test_compteurs_rendu_unitaires(probe: dict[str, Any]) -> None:
    attendus = {
        "images_triangles",
        "images_triangles_culled",
        "images_triangles_thin",
        "images_objects_culled",
        "images_project_s",
        "images_draw_s",
        "images_png_s",
        "images",
    }
    assert attendus <= set(probe["compteurs"])
    assert probe["images"] == 1


def test_moteur_ou_mode_invalide(probe: dict[str, Any]) -> None:
    assert probe["erreurs"] == {"engine": True, "png_mode": True}
