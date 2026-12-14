# SPDX-License-Identifier: MIT
"""Z-buffer numpy : élimination sans perte, réseau fin, oracle, bruit, palette et contour."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from _support.plugin_envs import run_json

pytestmark = [pytest.mark.bim]

PROBE = Path(__file__).resolve().parent / "envside" / "raster_probe.py"
OUTLINE_PROBE = Path(__file__).resolve().parent / "envside" / "outline_probe.py"
SCENES_ELIMINATION = {"hors_champ", "plan_proche", "derriere", "boites"}


@pytest.fixture(scope="module")
def probe(plugin_envs: dict[str, Any]) -> dict[str, Any]:
    out = run_json(plugin_envs["bim"], PROBE, timeout=300)
    assert isinstance(out, dict)
    return out


@pytest.fixture(scope="module")
def outline_probe(plugin_envs: dict[str, Any]) -> dict[str, Any]:
    out = run_json(plugin_envs["bim"], OUTLINE_PROBE, timeout=300)
    assert isinstance(out, dict)
    return out


def test_invariance_elimination(probe: dict[str, Any]) -> None:
    assert set(probe["invariance"]) == SCENES_ELIMINATION
    assert all(probe["invariance"].values())
    assert all(probe["pixels"][name] > 0 for name in SCENES_ELIMINATION)


def test_compteurs_elimination(probe: dict[str, Any]) -> None:
    for name in ("hors_champ", "derriere"):
        assert probe["culled"][name]["objets"] >= 1
        assert probe["culled"][name]["triangles"] >= 12
        assert probe["culled"][name]["objets_sans"] == 0


def test_reseau_fin(probe: dict[str, Any]) -> None:
    net = probe["reseau_fin"]
    assert len(net["attendu"]) == len(net["touche"]) == 5
    for attendu, touche in zip(net["attendu"], net["touche"], strict=True):
        assert abs(touche - attendu) <= 1
    assert net["sans_regle_pixels"] == 0


def test_oracle_zbuffer(probe: dict[str, Any]) -> None:
    assert set(probe["oracle"]) == {"boites", "dalle", "coplanaires"}
    for name, res in probe["oracle"].items():
        assert res["echantillons"] >= 2000, name
        assert res["erreurs"] == 0, name


def test_coplanaires_a_gagne(probe: dict[str, Any]) -> None:
    cop = probe["coplanaires"]
    assert cop["pixels"] > 100
    assert cop["cote_a"] == cop["pixels"]


def test_bruit(probe: dict[str, Any]) -> None:
    noise = probe["bruit"]
    assert noise["pixels_objet"] > 2000
    assert noise["changes"] <= 0.0005 * noise["pixels_objet"]


def test_blocs_et_tampons(probe: dict[str, Any]) -> None:
    assert probe["blocs"] is True
    assert probe["tampons"] is True


def test_palette_et_contour(probe: dict[str, Any]) -> None:
    pal = probe["palette"]
    assert len(pal) == 390
    assert pal[0:3] == [255, 255, 255]
    assert pal[3 * 64 : 3 * 64 + 3] == [229, 57, 53]
    assert pal[3:6] == [int(c * 0.55) for c in (229, 57, 53)]
    assert pal[3 * 65 + 3 * 63 : 3 * 65 + 3 * 63 + 3] == [30, 136, 229]
    assert pal[3 * 129 : 3 * 129 + 3] == [64, 64, 64]
    contour = probe["contour"]
    assert contour["largeurs"] == [2, 1, 1]
    # A/B : le bord objet/fond est tracé côté objet, le bord A/B côté B seulement.
    assert contour["largeur_1"] == [0, 0, 129, 5, 5, 129, 70, 129, 0, 0]
    expected_2 = [0, 0, 0, 129, 129, 5, 5, 129, 129, 129, 129, 0, 0, 0]
    assert contour["largeur_2"] == expected_2
    assert contour["vertical_2"] == expected_2


def test_contour_equivalent_ancienne_regle(outline_probe: dict[str, Any]) -> None:
    eq = outline_probe["equivalence"]
    assert eq["cas"] >= 300
    assert eq["identiques"] is True, eq["premier_ecart"]
    assert eq["pixels_marques"] > 0


def test_cotes_table(outline_probe: dict[str, Any]) -> None:
    assert outline_probe["cotes"] == {"identiques": True, "dtype": "uint8"}


def test_contour_chrono_synthetique(outline_probe: dict[str, Any], record_property: Any) -> None:
    chrono = outline_probe["chrono"]
    assert chrono["identiques"] is True
    assert chrono["ancien_ms"] > 0 and chrono["nouveau_ms"] > 0
    record_property("contour_ancien_ms", chrono["ancien_ms"])
    record_property("contour_nouveau_ms", chrono["nouveau_ms"])
    print(f"contour 3840x2160 : ancien {chrono['ancien_ms']} ms, nouveau {chrono['nouveau_ms']} ms")
