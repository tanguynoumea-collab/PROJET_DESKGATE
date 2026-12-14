---
phase: 07-bcf-allege-et-garde-fous
plan: 06
subsystem: bim-clash
tags: [garde-fous, images, bcf, budget, plafond]
requires: ["07-02", "07-04"]
provides:
  - garde-fous d'images branchés dans postprocess (priorité, plafond, échéance, capture d'erreur)
  - summary.snapshots et artefact snapshots-skipped.json
  - paramètres context_radius et max_context obsolètes (avertissement params_obsolete)
affects: [07-07, 07-08]
tech-stack:
  added: []
  patterns: [helper _render_snapshots sous try/except Exception, libération des maillages avant le BCF]
key-files:
  created:
    - plugins/bim/tests/test_clash_snapshots.py
  modified:
    - plugins/bim/src/deskgate_bim/clash.py
    - plugins/bim/src/deskgate_bim/params.py
    - plugins/bim/tests/test_params.py
    - plugins/bim/tests/test_clash_timings.py
key-decisions:
  - "Les garde-fous vivent dans un helper `_render_snapshots` ; `postprocess` reçoit seulement l'argument nommé facultatif `report` (le banc de rejeu reste compatible)"
  - "Le filet de sécurité attrape toute Exception (MemoryError comprise) : le BCF est écrit sans image, le job réussit"
requirements-completed: []
metrics:
  completed: 2026-12-14
---

# Phase 7 Plan 06 : garde-fous d'images Summary

Dans `ifc.clash`, plus aucune erreur d'image ne fait échouer un job : ordre de priorité (pénétration décroissante puis GUID), plafond `max_snapshots`, échéance commune préparation + rendu (`snapshot_budget_s`), capture par lot et par sujet, disjoncteur, maillages libérés avant l'écriture du BCF. Un sujet dont un objet manque n'est jamais rendu.

## Tâches

1. Paramètres obsolètes du contexte (`params_obsolete`) : `e13632e`
2. Garde-fous branchés dans `postprocess`, `summary.snapshots`, `snapshots-skipped.json` : `7672000`
3. Tests de bout en bout (6 tests) et `test_compat_v010` adapté : `0276fb2`

## Vérification

- `test_params.py` : 19 réussis ; `test_clash_snapshots.py` + `test_clash_timings.py` : 14 réussis.
- COMP-01 : seule la clé `summary.snapshots` est ajoutée, aucune clé de `summary` ni de `data` retirée ou renommée.
- GARD-01 sur `MemoryError` : prouvé par `test_snapshots.py` (07-02) ; l'injection d'une `MemoryError` dans le job réel (autre processus) n'est pas possible, l'erreur d'image est prouvée de bout en bout par `snapshot_size: [0, 0]` (`ValueError`).
- Suite complète : 1199 réussis, 2 ignorés (liens symboliques, préexistant).

## Deviations from Plan

Aucune règle 1-4 déclenchée. Détail d'implémentation : `del files` retiré (la lambda capture `files`, ruff F821) ; le commentaire `# release_ifc (07-07)` est en place.

## Known Stubs

Aucun.

## Self-Check: PASSED
