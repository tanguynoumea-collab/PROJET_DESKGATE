---
phase: 10-execution-parallele-et-geometrie-partagee
plan: 01
subsystem: core
tags: [config, admission, execution, memoire]
requires: []
provides:
  - "ExecutionConfig (max_parallel_jobs, memory_budget_mb) dans RunnerConfig"
  - "core/admission.py : admissible() et cpu_share()"
affects: [10-02]
tech-stack:
  added: []
  patterns: ["validation croisée au chargement, messages sans valeur"]
key-files:
  created:
    - src/deskgate/core/admission.py
    - tests/unit/test_admission.py
    - tests/unit/test_config_execution.py
  modified:
    - src/deskgate/core/config.py
    - src/deskgate/runner.example.toml
    - tests/_support/jobs.py
    - tests/unit/test_runner_example.py
    - ARCHITECTURE.md
key-decisions:
  - "Défaut max_parallel_jobs = 1 pour toujours (H4)"
  - "Capacité sans memory_mb refusée au chargement dès que max_parallel_jobs > 1"
  - "Aucune concurrence par ressource dans cette phase"
requirements-completed: []
duration: 15min
completed: 2026-12-15
---

# Phase 10 Plan 01 : réglage [execution] et admission pure Summary

Table `[execution]` de `runner.toml` validée au chargement (budget et `memory_mb` obligatoires au-delà d'un job) et règle d'admission par places et budget mémoire, pure, dans le noyau.

## Tâches

1. `e3829f4` feat(10-01) : table [execution] validée au chargement (`ExecutionConfig`, validateur `_execution_budget`, `make_config(execution=...)`, références d'ARCHITECTURE.md recalées, 8 tests).
2. `7c1fec1` feat(10-01) : admission par budget mémoire et part de cœurs (`admissible`, `cpu_share`, exemple commenté, test d'exemple).

## Écarts

- Aucun écart de fond. Les noms de capacités des tests du plan ont dû être mis entre guillemets en TOML (`[capabilities."demo.sleep"]`) ; le test de dépassement est paramétré sur N = 1 et 2.
- `_format_errors` : une erreur de modèle sans `loc` s'écrit `- texte`.

## Vérification

Tests unitaires et d'architecture verts, ruff check et format propres, pyright à 0 erreur. Aucun stub.

## Self-Check: PASSED
