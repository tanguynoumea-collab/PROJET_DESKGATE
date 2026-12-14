"""Garde permanente : `docs/mesures/` ne contient ni chemin, ni nom de fichier IFC (06-06)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.fs

MESURES = Path(__file__).resolve().parents[2] / "docs" / "mesures"
PATTERNS = {
    "lecteur": re.compile(r"[A-Za-z]:[\\/]"),
    "fichier IFC": re.compile(r"\.ifc\b", re.IGNORECASE),
    "dossier de données": re.compile(r"/data/"),
    "dossier utilisateur": re.compile(r"\\Users\\"),
}
FILES = sorted(p for p in MESURES.glob("*") if p.is_file()) if MESURES.is_dir() else []


@pytest.mark.parametrize("path", FILES or [None], ids=lambda p: p.name if p else "vide")
def test_mesures_sans_chemin_ni_fichier(path: Path | None) -> None:
    if path is None:
        pytest.skip("docs/mesures absent ou vide")
    text = path.read_text(encoding="utf-8", errors="replace")
    found = [name for name, pat in PATTERNS.items() if pat.search(text)]
    assert not found, f"{path.name} : {found}"
