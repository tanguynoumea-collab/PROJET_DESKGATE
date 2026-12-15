"""Garde permanente : aucun nom réel du projet de l'auteur dans les fichiers suivis (SEC-012).

Les motifs sont écrits avec des classes de caractères : ce fichier, lui aussi suivi, ne contient
donc aucun des noms qu'il recherche. L'échec liste `chemin:ligne : motif`, jamais le texte trouvé.
`.planning/` et `.arthemis/` sont hors périmètre (traités par l'orchestrateur et le cycle GSD).
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.fs

RACINE = Path(__file__).resolve().parents[2]
EXCLUS = (".planning/", ".arthemis/")

MOTIFS: dict[str, re.Pattern[str]] = {
    "préfixe projet": re.compile(r"(?<![A-Za-z0-9])PI[C][-_]"),
    "trigramme": re.compile(r"\bBa[JT]\b"),
    "bâtiment": re.compile(r"\bJur[a]\b"),
    "sigle de société": re.compile(r"(?<![A-Za-z])H[R]S(?![A-Za-z])"),
    "code de maquette": re.compile(r"(?<![A-Za-z])M[N]Q(?![A-Za-z])"),
    "run terrain": re.compile(r"001-BA[J]"),
    "lecteur G": re.compile(r"\bG:[\\/]"),
    "étage réel": re.compile(r"\bJ_1[0-8]_P0[0-8]\b"),
    "chemin utilisateur": re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+(?!moi\b|<|%)[A-Za-z0-9._-]+"),
    "tâche réelle": re.compile(r"travail[\\/](?!a1b2c3d4e5f6)[0-9a-f]{12}\b"),
}


def motifs_trouves(texte: str) -> list[str]:
    """Noms des motifs qui correspondent au texte."""
    return [nom for nom, motif in MOTIFS.items() if motif.search(texte)]


def _fichiers_suivis() -> list[str]:
    git = shutil.which("git")
    if git is None:
        pytest.fail("git introuvable : la garde d'anonymat ne peut pas lister les fichiers suivis")
    sortie = subprocess.run(
        [git, "ls-files", "-z"], cwd=RACINE, capture_output=True, check=True
    ).stdout
    chemins = sortie.decode("utf-8").split("\0")
    return [c for c in chemins if c and not c.startswith(EXCLUS)]


def test_depot_sans_nom_reel() -> None:
    trouvailles: list[str] = []
    for chemin in _fichiers_suivis():
        fichier = RACINE / chemin
        if not fichier.is_file():
            continue
        brut = fichier.read_bytes()
        if b"\0" in brut:
            continue
        texte = brut.decode("utf-8", errors="ignore")
        for numero, ligne in enumerate(texte.splitlines(), start=1):
            trouvailles.extend(f"{chemin}:{numero} : {nom}" for nom in motifs_trouves(ligne))
    assert not trouvailles, "noms réels dans des fichiers suivis :\n" + "\n".join(trouvailles)


@pytest.mark.unit
@pytest.mark.parametrize(
    "reel",
    [
        "Ba" + "J",
        "Ba" + "T",
        "Ju" + "ra",
        "PI" + "C-EXE",
        "PI" + "C_REV",
        "H" + "RS",
        "M" + "NQ",
        "001-BA" + "J",
        "G:" + "\\" + "Mon Drive",
        "C:\\" + "Users\\" + "quelquun\\x",
        "travail/" + "0123456789ab",
        "J_1" + "1_P01",
    ],
    ids=[f"nom-{i}" for i in range(12)],
)
def test_motifs_reconnaissent_les_noms(reel: str) -> None:
    assert motifs_trouves(f"avant {reel} après"), "aucun motif ne reconnaît ce nom"


@pytest.mark.unit
@pytest.mark.parametrize(
    "fictif",
    [
        "PRJ-EXE-CVC-BaN-IFC4",
        "BaN",
        "BaS",
        "Nord",
        "N_11_P01",
        "RUN-T1",
        "C:/Users/moi/AppData",
        "travail/a1b2c3d4e5f6",
        "BCF_RESERVE_S_PER_TOPIC",
        "PEAK_MARGIN_MB",
        "pic_marge_mb",
    ],
)
def test_motifs_ignorent_le_fictif(fictif: str) -> None:
    assert motifs_trouves(f"avant {fictif} après") == []
