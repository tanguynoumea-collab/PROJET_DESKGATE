# SPDX-License-Identifier: MIT
"""Verrou : le défaut de render_workers suit la décision du banc de la phase 9."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit

ROOT = Path(__file__).resolve().parents[3]
POOL = ROOT / "plugins" / "bim" / "src" / "deskgate_bim" / "renderpool.py"
RAPPORT = ROOT / "docs" / "mesures" / "phase-9-banc-rendu.json"
README = ROOT / "plugins" / "bim" / "README.md"


def _constante(nom: str) -> object:
    arbre = ast.parse(POOL.read_text(encoding="utf-8"))
    for noeud in arbre.body:
        if isinstance(noeud, ast.Assign):
            for cible in noeud.targets:
                if isinstance(cible, ast.Name) and cible.id == nom:
                    return ast.literal_eval(noeud.value)
    raise AssertionError(f"constante {nom} introuvable dans renderpool.py")


def test_workers_suit_le_banc() -> None:
    decision = json.loads(RAPPORT.read_text(encoding="utf-8"))["decisions"]["render_workers"]
    assert decision["verdict"] == "fixé"
    assert _constante("DEFAULT_RENDER_WORKERS") == decision["defaut"]


def test_workers_dans_les_bornes() -> None:
    defaut = _constante("DEFAULT_RENDER_WORKERS")
    maximum = _constante("MAX_RENDER_WORKERS")
    assert isinstance(defaut, int) and isinstance(maximum, int)
    assert 1 <= defaut <= maximum


def test_readme_cite_workers() -> None:
    defaut = _constante("DEFAULT_RENDER_WORKERS")
    lignes = [
        ligne
        for ligne in README.read_text(encoding="utf-8").splitlines()
        if ligne.startswith("| `render_workers`")
    ]
    assert len(lignes) == 1
    assert f"`{defaut}`" in lignes[0].split("|")[3]
    assert "phase-9-banc-rendu.md" in lignes[0]
