---
phase: 08-triangulation-unique-et-magasin-de-maillages
plan: 07
subsystem: ifc.clash
tags: [detection_process, frontiere-de-processus, PERF-01]
requires: [08-06]
provides:
  - Défaut detection_process = "child", fixé par la décision mesurée
  - Test verrou entre le défaut du code et docs/mesures/phase-8-vs-v0.1.0.json
affects: [09]
key-files:
  created:
    - plugins/bim/tests/test_detection_default.py
  modified:
    - plugins/bim/src/deskgate_bim/clash.py
    - plugins/bim/README.md
key-decisions:
  - "[Phase 8]: Défaut detection_process = \"child\" (frontière retenue : 4 critères tenus)"
metrics:
  completed: 2026-12-14
---

# Phase 8 Plan 07 : Défaut de detection_process fixé par la mesure

`DEFAULT_DETECTION_PROCESS` passe à `"child"` : la règle fixe de `comparer.py` a retenu la frontière de processus (4 critères tenus, `decisions.frontiere.verdict == "retenue"`). Un test lit le comparatif commité (AST de `clash.py` contre le JSON) et échoue si l'un change sans l'autre.

## Tâches

| Tâche | Contenu | Commit |
|---|---|---|
| 1 | Test verrou (RED : 2 échecs), constante et commentaire, ligne du README | 089b036 |
| 2 | Gate complet, aucun correctif nécessaire | (aucun) |

## Gate

- `ruff check`, `ruff format --check` (238 fichiers), `pyright` (0 erreur) : verts.
- `pytest -m "not e2e"` : 1 306 passés, 2 ignorés (privilège de lien symbolique absent), 33 désélectionnés, 406,6 s.
- `tests/architecture` : 30 verts (cœur sans BIM, sans `shell=True`, frontière GPL).
- `git log --format=%s -- src/deskgate` : 0 sujet contenant `(08-` (le cœur n'est pas touché).
- `uv build --all-packages` : vert.
- `docs/mesures/` non modifié.

## Observation à examiner (orchestrateur)

Les plus grands écarts de PNG contre la phase 7 (jusqu'à environ 210 000 pixels en 3840x2160) viennent de l'ombrage des faces latérales minces (la tranche d'une dalle dessinée avec l'ombrage de la face du dessus), non du cadrage ni d'objets absents. À examiner en phase 9 (moteur de rendu) et par l'élément manuel 08-D1. Consigné aussi dans la section « Déterminisme et limites » du README du plugin.

## Écarts

Aucun écart de fond. Le nom du comparatif est `phase-8-vs-v0.1.0.json` (comme dans le plan), non `phase-8-vs-phase-7`. Aucun test existant modifié : la suite passe avec le nouveau défaut.

## Éléments manuels

Différés : 08-D1 (comparaison visuelle des images), 08-D2 (relecture des rapports de mesure, dont cette décision). Aucun checkpoint.

## Self-Check: PASSED

Fichiers présents, commit 089b036 présent.
