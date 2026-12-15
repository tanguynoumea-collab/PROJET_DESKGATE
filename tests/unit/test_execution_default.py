"""Défaut du parallélisme et recommandation de la mesure de la phase 10."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from deskgate.core.config import ExecutionConfig

pytestmark = pytest.mark.unit

ROOT = Path(__file__).resolve().parents[2]
RAPPORT = ROOT / "docs" / "mesures" / "phase-10-parallele.json"
EXEMPLE = ROOT / "src" / "deskgate" / "runner.example.toml"
LIGNE = re.compile(
    r"^# # Nombre recommandé par la mesure de la phase 10 sur le PC de mesure : "
    r"(\d+) \(docs/mesures/phase-10-parallele\.md\)\.$"
)


def test_defaut_reste_un() -> None:
    cfg = ExecutionConfig()
    assert cfg.max_parallel_jobs == 1
    assert cfg.memory_budget_mb is None


def test_recommandation_commentee() -> None:
    rapport = json.loads(RAPPORT.read_text(encoding="utf-8"))
    lignes = [
        m for ligne in EXEMPLE.read_text(encoding="utf-8").splitlines() if (m := LIGNE.match(ligne))
    ]
    if rapport["verdict"] == "fixé":
        assert len(lignes) == 1
        assert int(lignes[0].group(1)) == rapport["recommande"]
    else:
        assert lignes == []
