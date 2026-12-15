---
phase: 10-execution-parallele-et-geometrie-partagee
plan: 04
subsystem: tests
tags: [tests, parallele, job-object, redemarrage, e2e]
requires: ["10-03"]
provides:
  - "Fixture real_engine_parallele (N = 2, budget 2048 Mio) et fixture e2e jobs_runner_parallele"
  - "Tests obligatoires de CLAUDE.md rejoués avec deux tâches réelles simultanées"
affects: []
tech-stack:
  added: []
  patterns: ["write_config accepte execution= et memory_mb par capacité"]
key-files:
  created: []
  modified:
    - tests/proc/conftest.py
    - tests/proc/test_engine_timeout.py
    - tests/proc/test_engine_cancel.py
    - tests/proc/test_engine_memory.py
    - tests/fs/test_supervisor_restart.py
    - tests/e2e/conftest.py
    - tests/e2e/test_jobs_restart.py
key-decisions:
  - "Aucune modification du cœur : les six tests parallèles passent sans correction de l'engine"
requirements-completed: []
duration: 25min
completed: 2026-12-15
---

# Phase 10 Plan 04 : tests obligatoires avec deux tâches en parallèle Summary

Les tests obligatoires (arrêt de l'arbre au délai, annulation, plafond mémoire, `running` vers `interrupted`) tiennent avec deux tâches réelles simultanées, sans changement du cœur.

## Tâches

1. `bc7af04` test(10-04) : fixture `real_engine_parallele` ; `test_delai_tue_l_arbre_parallele` (A en délai, ses deux PID morts, B réussit, deux tâches vues running ensemble) ; `test_annulation_parallele` ; `test_memory_limit_parallele`.
2. `bd3c880` test(10-04) : `test_engine_mort_recree_parallele` (superviseur, deux tâches interrompues, rappels pending, deux Job terminés) ; e2e `test_running_devient_interrupted_apres_taskkill_parallele` (quatre PID morts, deux tâches `interrupted`, deux rappels `pending`) ; `write_config(execution=...)` et `memory_mb` par capacité.

## Écarts

Aucun : plan exécuté tel qu'écrit. Aucun défaut du cœur révélé ; `src/deskgate/engine.py` et ARCHITECTURE.md inchangés. Paramètre du faux plugin `sleep` : `n`.

## Vérification

`pytest -m "not e2e"` : 1487 verts, 2 ignorés (privilège de lien symbolique absent, préexistants) ; `pytest -m e2e`, ruff check, ruff format --check et pyright à 0 erreur.

## Known Stubs

Aucun.

## Self-Check: PASSED
