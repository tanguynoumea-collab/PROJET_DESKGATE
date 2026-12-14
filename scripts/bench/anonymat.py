# SPDX-License-Identifier: MIT
"""Règle d'anonymat unique du banc : termes interdits, comparaison par mot entier.

Partagée par `campagne.py` (écriture de `interdits.txt`) et `rapport.py` (contrôle avant écriture).
Un terme interdit est refusé comme mot entier, sans tenir compte de la casse, jamais comme simple
sous-chaîne. Les termes de moins de `MIN_LEN` caractères, les jetons purement numériques, les mots
génériques et le vocabulaire fixe du rapport ne sont jamais des termes interdits : ils produiraient
des faux positifs.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path

MIN_LEN = 4

GENERIQUES = frozenset(
    {
        "ifc",
        "ifc2x3",
        "ifc4",
        "ifc4x3",
        "bcf",
        "cvc",
        "arc",
        "hyd",
        "san",
        "ven",
        "spk",
        "ele",
        "exe",
        "rev",
        "bim",
        "depot",
        "travail",
        "users",
        "documents",
    }
)

# Mots fixes du gabarit du rapport (minuscules) : titres, en-têtes, étapes, statuts.
VOCABULAIRE_RAPPORT = frozenset(
    {
        "ajustement",
        "appels",
        "atteint",
        "avec",
        "aveugle",
        "banc",
        "bcf",
        "budget",
        "calls",
        "chez",
        "clash",
        "clashes",
        "commit",
        "complète",
        "comptés",
        "conflicts",
        "conflit",
        "conflits",
        "context",
        "cumul",
        "cœurs",
        "dans",
        "date",
        "des",
        "dessin",
        "detect",
        "deux",
        "durée",
        "délai",
        "départ",
        "détection",
        "empreinte",
        "enfants",
        "engagée",
        "environnement",
        "exact",
        "exposant",
        "fatale",
        "faux",
        "fichier",
        "fichiers",
        "finalize",
        "fonction",
        "global",
        "groupes",
        "haut",
        "ifcopenshell",
        "image",
        "images",
        "immédiat",
        "inconnu",
        "indicateurs",
        "indiqué",
        "init",
        "interdits",
        "interrompue",
        "lecture",
        "les",
        "libre",
        "limites",
        "linéaire",
        "lock",
        "logiques",
        "longs",
        "many",
        "mesure",
        "mesurer",
        "mesuré",
        "mesurée",
        "mesurées",
        "mesurés",
        "minimale",
        "minorant",
        "monotone",
        "médiane",
        "mémoire",
        "open",
        "ouverture",
        "paire",
        "paires",
        "par",
        "part",
        "partiel",
        "passes",
        "peak",
        "pendant",
        "peut",
        "phases",
        "pilote",
        "plafond",
        "plugin",
        "plus",
        "pour",
        "prepare",
        "processeur",
        "processus",
        "profil",
        "projection",
        "protocole",
        "python",
        "quand",
        "rapport",
        "rejeu",
        "rejouables",
        "réel",
        "référence",
        "sans",
        "schémas",
        "select",
        "seuil",
        "sont",
        "statut",
        "sujet",
        "sujets",
        "sur",
        "sélection",
        "tailles",
        "testeur",
        "titles",
        "totale",
        "tree",
        "triangulate",
        "triangulation",
        "type",
        "une",
        "windows",
        "write",
        "échantillonnage",
        "échantillonneur",
        "échec",
        "écriture",
        "étape",
        "étapes",
        "doublon",
        "frontière",
        "itérateur",
        "magasin",
        "maillage",
        "objet",
        "passe",
        "surcoût",
        "être",
    }
)

_PATTERNS = (re.compile(r"[A-Za-z]:[\\/]"), re.compile(r"\.ifc\b", re.IGNORECASE))


def _keep(term: str) -> bool:
    return (
        len(term) >= MIN_LEN
        and any(c.isalpha() for c in term)
        and term not in GENERIQUES
        and term not in VOCABULAIRE_RAPPORT
    )


def clean_terms(terms: Iterable[str]) -> list[str]:
    """Termes minuscules, filtrés (longueur, numériques, génériques, vocabulaire), triés."""
    out = {t.strip().lower() for t in terms}
    return sorted(t for t in out if t and _keep(t))


def load_terms(path: str | Path) -> set[str]:
    """Lit `interdits.txt` : une ligne par terme, mêmes filtres que `clean_terms`."""
    text = Path(path).read_text(encoding="utf-8")
    return set(clean_terms(text.splitlines()))


def check_denied(text: str, terms: Iterable[str]) -> int:
    """Nombre de violations : termes interdits (mot entier), chemins et noms de fichier IFC."""
    count = 0
    for term in clean_terms(terms):
        if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text, re.IGNORECASE):
            count += 1
    for pattern in _PATTERNS:
        if pattern.search(text):
            count += 1
    return count
