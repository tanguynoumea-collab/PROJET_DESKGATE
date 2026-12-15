---
phase: 10-execution-parallele-et-geometrie-partagee
plan: 02
subsystem: runner
tags: [engine, store, concurrence, admission, memoire]
requires: ["10-01"]
provides:
  - "store.peek_next et store.claim_job (garde count(*) < N en base)"
  - "Engine multi-tâches (_running, _fill FIFO strict, verdicts différés en liste)"
affects: [10-03]
tech-stack:
  added: []
  patterns: ["réclamation par identifiant gardée en base", "suivi de toutes les tâches même si l'une rencontre une base occupée"]
key-files:
  created: []
  modified:
    - src/deskgate/store.py
    - src/deskgate/engine.py
    - tests/fs/test_store_queue.py
    - tests/fs/test_engine_tick.py
    - tests/fs/test_engine_db_transient.py
    - ARCHITECTURE.md
key-decisions:
  - "Défaut max_parallel_jobs = 1 : une seule tâche running, comportement v0.1"
  - "Une tête qui ne tient pas dans le budget bloque les plus récentes (FIFO strict)"
requirements-completed: []
duration: 25min
completed: 2026-12-15
---

# Phase 10 Plan 02 : engine multi-tâches Summary

L'engine lance jusqu'à `max_parallel_jobs` tâches, chacune dans son Job Object, admises dans l'ordre d'arrivée par budget mémoire. La base garde l'invariant du nombre de lignes `running`.

## Tâches

1. `bf07029` feat(10-02) : `peek_next` et `claim_job` gardé par `count(*) < N`, cinq tests (dont six threads concurrents), références d'ARCHITECTURE.md recalées.
2. `2574c79` feat(10-02) : `Engine` multi-tâches (`_running`, `_fill`, `_settle_all`, `running_job_ids`, `stop` tue tous les Job), sept tests `parallele`, ARCHITECTURE.md décrit la concurrence réglable.

## Écarts

- **[Rule 1 - cohérence] Suivi de toutes les tâches malgré une base occupée.** Le plan ne le précisait pas : sans cela, deux verdicts ne pouvaient pas rester non écrits dans le même tour. `tick()` observe chaque tâche, retient la première `OperationalError` et la relève à la fin (back-off de `run()` inchangé).
- **Test existant adapté** (`test_echec_de_lancement_puis_suivante`) : avec la boucle `_fill` du plan, la tâche suivante est lancée dans le même tour que l'échec de lancement de la précédente (avant : au tour suivant). Seul écart observable avec le défaut 1.

## Éléments manuels différés

- 10-D1 : deux jobs réels `ifc.clash` en parallèle depuis n8n (après 10-D2).

## Vérification

`pytest -m "not e2e"` et `pytest -m e2e` verts, ruff check et format propres, pyright à 0 erreur. Aucun stub.

## Self-Check: PASSED
