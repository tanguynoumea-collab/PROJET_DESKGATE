# SPDX-License-Identifier: MIT
"""Verrou : les défauts du cache de géométrie suivent les verdicts de la mesure de la phase 10."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit

ROOT = Path(__file__).resolve().parents[3]
CLASH = ROOT / "plugins" / "bim" / "src" / "deskgate_bim" / "clash.py"
COMPARATIF = ROOT / "docs" / "mesures" / "phase-10-vs-phase-9.json"
README = ROOT / "plugins" / "bim" / "README.md"


def _constante(nom: str) -> object:
    arbre = ast.parse(CLASH.read_text(encoding="utf-8"))
    for noeud in arbre.body:
        if isinstance(noeud, ast.Assign):
            for cible in noeud.targets:
                if isinstance(cible, ast.Name) and cible.id == nom:
                    return ast.literal_eval(noeud.value)
    raise AssertionError(f"constante {nom} introuvable dans clash.py")


def _verdict(usage: str) -> str:
    decisions = json.loads(COMPARATIF.read_text(encoding="utf-8"))["decisions"]
    return decisions["cache"][usage]["verdict"]


def test_defaut_detection_suit_la_mesure() -> None:
    assert _constante("DEFAULT_GEOMETRY_CACHE") == (_verdict("detection") == "retenu")


def test_defaut_rendu_suit_la_mesure() -> None:
    assert _constante("DEFAULT_GEOMETRY_CACHE_RENDER") == (_verdict("rendu") == "retenu")


@pytest.mark.parametrize(
    ("reglage", "constante"),
    [
        ("geometry_cache", "DEFAULT_GEOMETRY_CACHE"),
        ("geometry_cache_render", "DEFAULT_GEOMETRY_CACHE_RENDER"),
    ],
)
def test_readme_cite_les_defauts(reglage: str, constante: str) -> None:
    lignes = [
        ligne
        for ligne in README.read_text(encoding="utf-8").splitlines()
        if ligne.startswith(f"| `{reglage}` ")
    ]
    assert len(lignes) == 1
    defaut = "true" if _constante(constante) else "false"
    assert f"`{defaut}`" in lignes[0].split("|")[3]
    assert "phase-10-vs-phase-9.md" in lignes[0]
