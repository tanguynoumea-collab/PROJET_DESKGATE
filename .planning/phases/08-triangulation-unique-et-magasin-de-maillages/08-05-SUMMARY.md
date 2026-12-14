---
phase: 08-triangulation-unique-et-magasin-de-maillages
plan: 05
subsystem: bim-plugin
tags: [sous-processus, panne, job-object, readme, detection-test-fault]
requires:
  - "08-04 : detection.py, _run_child, detect-pid.json, point de reprise detect-result.json"
provides:
  - "réglage de test detection_test_fault (valeurs fermées, mode child seulement)"
  - "dégradé après point de reprise : BCF livré, sujets sans image (REASON_INTERRUPTED)"
  - "tests de panne de l'enfant et d'arrêt de l'arbre au délai"
  - "README du plugin à jour pour la phase 8"
affects: [08-06, 08-07]
key-files:
  modified:
    - plugins/bim/src/deskgate_bim/clash.py
    - plugins/bim/src/deskgate_bim/detection.py
    - plugins/bim/tests/test_detection_child.py
    - plugins/bim/README.md
key-decisions:
  - "Enfant mort après le point de reprise : le job réussit, tous les sujets partent sans image (raison « préparation : processus interrompu »)"
requirements-completed: []
completed: 2026-12-14
---

# Phase 8 Plan 05 : Pannes de l'enfant et README Summary

Une panne de l'enfant de détection est classée `detection_failed` avant le point de reprise, dégradée en BCF sans images après, et le délai tue tout l'arbre (test obligatoire de CLAUDE.md) ; le README documente réglages, étapes, compteurs, magasin et erreurs.

## Tâches

1. Injection de panne `detection_test_fault` (`exit_before_result`, `exit_after_result`, `hang`), dégradé après reprise via `render_phase` avec un `Prepared` vide, 5 tests (dont `wait_dead` sur `pid` et `parent_pid`) : commit 0a8e724.
2. README : section « Réglages de capacité », étapes par mode, nouveaux compteurs, portée du pic mémoire, magasin, limites, erreurs `invalid_settings` et `detection_failed` : commit bc6b079.

## Vérifications

- `test_detection_child.py` : 17 passés. ruff, ruff format, pyright (projet) verts.
- Suite complète `uv run pytest -m "not e2e" -q` : 1295 passés, 2 ignorés.

## Deviations from Plan

Aucune de fond. `_child_snapshots` reçoit le code de sortie `rc` en paramètre pour le message de log.

## Known Stubs

Aucun.

## Self-Check: PASSED
