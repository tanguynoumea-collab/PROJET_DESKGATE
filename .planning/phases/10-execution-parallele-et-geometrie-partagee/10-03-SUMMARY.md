---
phase: 10-execution-parallele-et-geometrie-partagee
plan: 03
subsystem: runner
tags: [engine, doctor, cpu-share, memoire, documentation]
requires: ["10-02"]
provides:
  - "DESKGATE_CPU_SHARE dans l'environnement de chaque worker (cœurs logiques / max_parallel_jobs, au moins 1)"
  - "doctor.check_execution et doctor.physical_memory_mb"
affects: [10-04]
tech-stack:
  added: []
  patterns: ["variable explicite ajoutée par extra_env, liste blanche inchangée", "mémoire physique injectée dans les tests"]
key-files:
  created: []
  modified:
    - src/deskgate/engine.py
    - tests/fs/test_engine_launch_params.py
    - src/deskgate/doctor.py
    - tests/unit/test_doctor.py
    - ARCHITECTURE.md
    - tests/unit/test_architecture_doc.py
key-decisions:
  - "Part de cœurs statique (cœurs // N), transmise par DESKGATE_CPU_SHARE ; OMP_NUM_THREADS reste une cible"
  - "doctor avertit (sans échec) quand memory_budget_mb dépasse la mémoire physique ; mémoire illisible = ok"
requirements-completed: []
duration: 20min
completed: 2026-12-15
---

# Phase 10 Plan 03 : part de cœurs et diagnostic du budget mémoire Summary

Chaque worker reçoit `DESKGATE_CPU_SHARE` (cœurs logiques divisés par `max_parallel_jobs`), et `deskgate doctor` prévient d'un budget mémoire supérieur à la mémoire physique.

## Tâches

1. `15569fa` feat(10-03) : `CPU_SHARE_VAR` ajouté à `extra_env` dans `_launch_inner` (branches python et mcp), quatre tests `test_cpu_share_*`, références d'ARCHITECTURE.md recalées (+4 lignes).
2. `11ba7a1` feat(10-03) : `physical_memory_mb` (`GlobalMemoryStatusEx`), `check_execution`, appelé par `run_all` après `check_token`, quatre tests `test_execution_*`.
3. `52b6d81` docs(10-03) : partie livrée (puce de part de cœurs), § 2 et § 3 mis à jour ; `ABSENTS_V01` remplace l'entrée threads par `OMP_NUM_THREADS` ; test `test_livre_mentionne_execution`.

## Écarts

- **[Rule 3 - blocage]** Les références `engine.py:479` et `:583` d'ARCHITECTURE.md étaient décalées de 4 lignes par l'ajout ; recalées dans le commit de la tâche 1 (prévu par le plan).
- **[Rule 1]** Un `noqa: SLF001` inutile dans un test, retiré (RUF100).

- **[Rule 3 - blocage]** `test_ctypes_seulement_dans_jobobject` refusait `ctypes` dans `doctor.py` ; `doctor.py` ajouté à la liste autorisée (précédent : `scheduler.py`), commit `f8c90ca`.

Aucun autre écart de fond.

## Vérification

`pytest -m "not e2e"` : 1476 verts, un seul échec (test d'architecture ctypes) corrigé ensuite, `tests/architecture` vert ; `ruff check`, `ruff format --check` et `pyright` à 0 erreur.

## Known Stubs

Aucun.
