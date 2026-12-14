---
phase: 07-bcf-allege-et-garde-fous
plan: 02
subsystem: bim
tags: [bcf, garde-fous, snapshots, params]
requires: []
provides:
  - snapshots.py (stdlib seule) : priorité, plafond, échéance, disjoncteur, garde PNG 2 Mio, comptes, rapport
  - group_radius 0 par défaut, max_snapshots, snapshot_budget_s
affects: [07-06]
tech-stack:
  added: []
  patterns: [logique pure testable, horloge et rendu injectés]
key-files:
  created:
    - plugins/bim/src/deskgate_bim/snapshots.py
    - plugins/bim/tests/test_snapshots.py
  modified:
    - plugins/bim/src/deskgate_bim/params.py
    - plugins/bim/tests/test_params.py
    - plugins/bim/tests/test_clash_limits.py
key-decisions:
  - "Un sujet dont un objet manque (lot en échec, même élément partagé, ou maillage partiel) n'est jamais rendu : failed, raison du lot ou « géométrie incomplète »"
  - "clearance : priorité à la plus grande violation (seuil - distance), départage par GUID"
requirements-completed: []
metrics:
  duration: ~25 min
  completed: 2026-12-14
---

# Phase 7 Plan 02 : garde-fous des images Summary

Module pur `snapshots.py` (priorité stable, plafond, échéance à horloge injectée, capture d'erreur par sujet et par lot, disjoncteur à 3 MemoryError, garde de 2 Mio) et paramètres `group_radius=0`, `max_snapshots`, `snapshot_budget_s=1200`. Le branchement dans `clash.py` reste pour 07-06.

## Tâches

1. et 2. `snapshots.py` et 27 tests unitaires : `29d59ea` (les tâches 1 et 2 partagent les mêmes fichiers, un seul commit)
3. Paramètres et test de bout en bout `test_un_sujet_par_conflit_par_defaut` : `33be2f5`

## Vérification

- `test_snapshots.py` : 27 verts, dont `test_element_partage_lot_en_echec` et `test_geometrie_incomplete`.
- `test_params.py` : 16 verts ; `test_clash_limits.py` et `test_clash_bcf.py` : 23 verts.
- ruff check et format propres. Suite complète : 1159 réussis, 2 ignorés (liens symboliques, préexistant).

## Deviations from Plan

Aucune règle 1-3 déclenchée. Écart de forme : tâches 1 et 2 en un seul commit. Le scénario du test de comptes a été corrigé à 10 sujets (erreur d'arithmétique de mon test, pas du module).

## Known Stubs

Aucun.

## Self-Check: PASSED
