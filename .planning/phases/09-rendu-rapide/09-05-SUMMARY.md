---
phase: 09-rendu-rapide
plan: 05
subsystem: rendu
tags: [clash, settings, renderpool, readme]
requires: ["09-04"]
provides:
  - "clash.read_settings : render_engine, render_workers, png_mode, render_test_fault validés (invalid_settings)"
  - "clash.render_phase branché sur renderpool.render_subjects"
  - "compteurs images_triangles*, images_objects_culled, images_workers, images_batches, images_pool_broken"
affects: [09-07, 09-09]
tech-stack:
  added: []
  patterns:
    - "ajout seul de clés au résumé (COMP-01)"
key-files:
  modified:
    - plugins/bim/src/deskgate_bim/clash.py
    - plugins/bim/tests/test_clash_errors.py
    - plugins/bim/tests/test_clash_snapshots.py
    - plugins/bim/tests/test_clash_timings.py
    - plugins/bim/README.md
key-decisions:
  - "Aucun réglage de rendu ne porte de module, chemin ou commande"
metrics:
  duration: "environ 20 min"
  completed: 2026-12-14
---

# Phase 9 Plan 05 : rendu par lots branché dans le job Summary

Le job `ifc.clash` rend ses images par `renderpool.render_subjects` (série sous 2 x N sujets, sinon processus spawn), avec quatre réglages validés et sept compteurs ajoutés ; README du plugin à jour.

## Tâches

| Tâche | Commit | Contenu |
|---|---|---|
| 1 | 14bd160 | `read_settings` étendu, 9 cas de test (8 refus, 1 accepté) |
| 2 | 10a11e8 | `render_phase` sur `render_subjects`, compteurs, tests mêmes PNG (1 et 2 processus, inline et child), pool cassé non fatal, compteurs de rendu |
| 3 | 016744b | README : réglages, compteurs, déterminisme et limites, `render-subjects.json` |

## Résultats

- 48 tests des fichiers clash_snapshots, clash_timings, detection_child et bench_replay verts ; PNG identiques pour 1 et 2 processus, en mode P ; pool cassé : job `succeeded`, BCF livré, raison « processus de rendu », `images_pool_broken == 2`.
- Verrous de documentation (`test_detection_default`, `test_architecture_doc`) verts.

## Deviations from Plan

None - plan executed as written.

## Known Stubs

Aucun.

## Items différés

Aucun.
