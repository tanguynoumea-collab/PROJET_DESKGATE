---
phase: 06-mesure-par-etape
plan: 02
subsystem: scripts/bench
tags: [banc, job-object, ctypes, echantillonneur, mesure]
requires: []
provides:
  - "scripts/bench/run_in_job.py : pilote worker et script en Job Object, plafond et délai en arguments"
  - "échantillonneur de Job à 10 Hz (pic du Job, somme des PrivateUsage, mémoire physique libre)"
  - "run.json anonyme schéma 1 et jobsamples.jsonl"
affects: [06-06, 06-07]
tech-stack:
  added: []
  patterns: ["pilote hors cœur important deskgate.jobobject", "classement ok / error / timeout / crash"]
key-files:
  created:
    - scripts/bench/run_in_job.py
    - scripts/bench/README.md
    - tests/proc/test_bench_driver.py
  modified:
    - tests/architecture/test_import_boundaries.py
key-decisions:
  - "Plafond (24 576 Mo) et délai (10 800 s) portés par les arguments, jamais par runner.toml"
  - "Un seul commit pour les deux tâches (pilote et tests), conforme au message prévu par le plan"
metrics:
  tasks: 2
  files: 4
  completed: 2026-12-14
---

# Phase 6 Plan 02 : Pilote de banc en Job Object Summary

`scripts/bench/run_in_job.py` lance le worker réel du SDK ou un script dans un Job Object à plafond mémoire et
délai passés en arguments, échantillonne le Job à 10 Hz depuis son propre processus et écrit un `run.json`
anonyme plus `jobsamples.jsonl`.

## Réalisation

- Pilote : sous-commandes `worker` et `script`, structures ctypes `JOBOBJECT_BASIC_PROCESS_ID_LIST`,
  `PROCESS_MEMORY_COUNTERS_EX`, `MEMORYSTATUSEX`, tuerie du Job au délai, classement du run.
- Tests `proc` (6) : délai, pic, plafond (`MemoryError`), mode script, anonymat, dossier `work` non vide.
- `test_aucun_shell_true` parcourt aussi `scripts/bench` et `plugins/bim/bench`.
- Vérifications : 35 tests verts (6 pilote et architecture), ruff et pyright propres, `src/` inchangé.
- Commit : 3a44e84.

## Deviations from Plan

**1. [Rule 1 - Bug] Racine du dépôt dans le test d'architecture**
- `SRC.parent` désignait `src/` et non le dépôt ; corrigé en `SRC.parents[1]` avant commit.
- Fichier : tests/architecture/test_import_boundaries.py. Commit : 3a44e84.

Sinon : plan exécuté tel qu'écrit. Les deux tâches sont dans un seul commit.

## Known Stubs

Aucun.

## Self-Check: PASSED

Fichiers présents, commit 3a44e84 présent.
