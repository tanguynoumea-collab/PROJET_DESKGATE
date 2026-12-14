# SPDX-License-Identifier: MIT
"""Verrou : le défaut de detection_process suit le verdict de la mesure de la phase 8."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit

ROOT = Path(__file__).resolve().parents[3]
CLASH = ROOT / "plugins" / "bim" / "src" / "deskgate_bim" / "clash.py"
COMPARATIF = ROOT / "docs" / "mesures" / "phase-8-vs-v0.1.0.json"
README = ROOT / "plugins" / "bim" / "README.md"


def _constante(nom: str) -> object:
    arbre = ast.parse(CLASH.read_text(encoding="utf-8"))
    for noeud in arbre.body:
        if isinstance(noeud, ast.Assign):
            for cible in noeud.targets:
                if isinstance(cible, ast.Name) and cible.id == nom:
                    return ast.literal_eval(noeud.value)
    raise AssertionError(f"constante {nom} introuvable dans clash.py")


def test_defaut_suit_la_mesure() -> None:
    decisions = json.loads(COMPARATIF.read_text(encoding="utf-8"))["decisions"]
    verdict = decisions["frontiere"]["verdict"]
    attendu = "child" if verdict == "retenue" else "inline"
    assert _constante("DEFAULT_DETECTION_PROCESS") == attendu


def test_defaut_dans_les_valeurs() -> None:
    assert _constante("DEFAULT_DETECTION_PROCESS") in _constante("DETECTION_PROCESSES")  # type: ignore[operator]


def test_readme_cite_le_defaut() -> None:
    defaut = _constante("DEFAULT_DETECTION_PROCESS")
    lignes = [
        ligne
        for ligne in README.read_text(encoding="utf-8").splitlines()
        if ligne.startswith("| `detection_process`")
    ]
    assert len(lignes) == 1
    assert f'`"{defaut}"`' in lignes[0].split("|")[3]
    assert "phase-8-vs-v0.1.0.md" in lignes[0]
