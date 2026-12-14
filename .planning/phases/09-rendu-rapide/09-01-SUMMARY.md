---
phase: 09-rendu-rapide
plan: 01
subsystem: rendu
tags: [numpy, z-buffer, raster, oracle, palette]
requires: []
provides:
  - "raster.py : z-buffer numpy par segments, élimination sans perte, règle des segments, palette fixe, contour"
  - "oracle.py : oracle par lancer de rayons float64 indépendant du rastériseur"
affects: [09-02, 09-03]
tech-stack:
  added: []
  patterns:
    - "clé uint64 (profondeur float32 << 32 | indice global) réduite par np.minimum.at : résultat indépendant de l'ordre et des blocs"
    - "indice global de triangle attribué avant toute élimination : l'élimination ne change aucun départage"
key-files:
  created:
    - plugins/bim/src/deskgate_bim/raster.py
    - plugins/bim/src/deskgate_bim/oracle.py
    - plugins/bim/tests/envside/raster_probe.py
    - plugins/bim/tests/test_raster.py
  modified:
    - tests/architecture/test_import_boundaries.py
key-decisions:
  - "Pas de quantification de la profondeur : aucun mouchetage constaté sur la scène de faces coplanaires, A gagne sur 1 846 pixels sur 1 846"
  - "Palette calculée en entiers (c * (3465 + 45 k) // 6300) pour que le niveau 63 rende exactement la couleur"
  - "Région de travail du tampon avec une marge d'un pixel, pour que le résultat ne dépende pas du mode d'élimination"
metrics:
  duration: "environ 40 min"
  completed: 2026-12-14
---

# Phase 9 Plan 01 : moteur z-buffer et oracle Summary

Z-buffer numpy déterministe (clé profondeur float32 plus indice, `np.minimum.at`, blocs de 65 536 fragments, tampons réutilisés) avec élimination conservatrice, règle des segments pour les triangles sans centre de pixel, palette fixe de 130 entrées et contour, validé contre un oracle par lancer de rayons.

## Tâches

| Tâche | Commit | Contenu |
|---|---|---|
| 1 | f8f23b1 | `oracle.py`, sonde `raster_probe.py`, 8 tests en rouge |
| 2 | e60b1a0 | `raster.py`, test d'architecture `test_rastre_et_oracle_numpy_et_stdlib` |

## Résultats mesurés (scènes synthétiques, 800x450)

- Invariance de l'élimination : rendu identique avec et sans élimination sur `hors_champ`, `plan_proche`, `derriere`, `boites` (jusqu'à 288 891 pixels d'objet).
- Compteurs : `hors_champ` et `derriere` écartent 1 objet et 12 triangles ; 0 objet sans élimination.
- Réseau fin (5 tuyaux de 1 cm à 80 m) : 50 lignes touchées sur 50 attendues par tuyau ; 0 pixel sans la règle des segments.
- Oracle : 2 000 échantillons par scène (`boites`, `dalle`, `coplanaires`), 0 erreur de côté.
- Faces coplanaires : 1 846 pixels en égalité, A gagne sur 1 846.
- Bruit de 1e-7 m sur les sommets de la dalle : 0 pixel changé sur 44 068 pixels d'objet.
- Blocs 65 536 et 1 000 : indices identiques ; tampons réutilisés 800x450, 3840x2160, 800x450 : octets identiques à des tampons neufs.

## Deviations from Plan

None - plan executed as written. Écarts de détail sans effet sur le contrat : la sonde ajoute les clés `pixels` (non-vacuité des scènes d'invariance) et `contour.vertical_2` (contour sur colonne) ; `Frame.thin` compte les triangles tracés en segment qui ont au moins un échantillon dans l'image.

## Known Stubs

Aucun. Rien n'est branché dans le job (`render.py` et `clash.py` inchangés), comme prévu.

## Items différés

Aucun item manuel dans ce plan (code et tests seulement).

## Self-Check: PASSED

- raster.py, oracle.py, raster_probe.py, test_raster.py présents ; commits f8f23b1 et e60b1a0 présents.
- `pytest plugins/bim/tests/test_raster.py tests/architecture`, `ruff check`, `ruff format --check`, `pyright` verts.
