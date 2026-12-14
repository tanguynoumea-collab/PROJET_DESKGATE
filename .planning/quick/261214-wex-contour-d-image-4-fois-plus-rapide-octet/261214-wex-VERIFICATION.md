---
quick: 261214-wex
verified: 2026-12-14
status: passed
score: 5/5 must-haves verified
---

# Quick 261214-wex : vérification

Objectif : contour d'image 4 fois plus rapide, octets identiques.

| # | Vérité | Statut | Preuve |
|---|--------|--------|--------|
| 1 | Équivalence octet à octet de `apply_outline` avec l'ancienne règle | VERIFIE | Test d'équivalence vert, il exige au moins 300 cas. La sonde recopie l'ancienne règle comme référence. |
| 2 | `sides()` identique sur les 256 valeurs uint8 | VERIFIE | `sides` renvoie `_SIDE_LUT[index]`. Le test des côtés est vert. |
| 3 | Contour 3840x2160 nettement plus rapide | VERIFIE | Mesure du vérificateur : 108,4 ms contre 25,9 ms, soit environ 4,2 fois. Le SUMMARY annonce 102,7 ms contre 24,9 ms. |
| 4 | Tests existants du contour et du rendu verts | VERIFIE | `test_raster.py` et `test_render.py` : 25 réussis. `tests/architecture` : 33 réussis. |
| 5 | Aucune dépendance, signature et écriture en place conservées | VERIFIE | Aucun fichier de dépendances modifié. La signature `apply_outline(index, width) -> None` est inchangée. `sub = index[...]` est une vue et `sub[lo < s] = OUTLINE` écrit en place. L'appel dans `render.py:134` est inchangé. |

## Artefacts

- `plugins/bim/src/deskgate_bim/raster.py` contient `_SIDE_LUT`, la réécriture de `apply_outline`, et la lecture des voisins dans `s` et non dans `lo`.
- `plugins/bim/tests/envside/outline_probe.py` est créé. Il existe, il est substantiel (207 lignes) et il est appelé par `test_raster.py`.
- Les deux commits (`27aedd9` pour les tests, `90975ea` pour `raster.py`) ne touchent que les fichiers prévus.

## Contrôles annexes

- Fins de ligne : 0 caractère `\r` dans les trois fichiers.
- Dépôt public : aucun chemin réel ni nom personnel dans la sonde, `raster.py` ni les documents du dossier de la tâche.
- Anti-patterns : aucun TODO ni stub.

## Limite

La mesure sur données réelles et le rejeu du banc 09-07 restent à la charge de l'orchestrateur, comme le plan le prévoit. Ils ne bloquent pas ce statut.
