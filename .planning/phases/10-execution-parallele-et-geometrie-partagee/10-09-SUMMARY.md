---
phase: 10-execution-parallele-et-geometrie-partagee
plan: 09
subsystem: bench
tags: [exe-02, cache-geometrie, regle-fixe, comparatif]
requires: []
provides:
  - "comparer.cache_geometrie : règle fixe EXE-02 à deux verdicts (détection, rendu)"
  - "option --cache TEMOIN:ESSAI du comparatif, section « Cache de géométrie (phase 10) »"
affects: [10-11]
tech-stack:
  added: []
  patterns: ["règle de décision commitée avant la mesure, phrases générées"]
key-files:
  modified:
    - scripts/bench/comparer.py
    - tests/fs/test_bench_comparer.py
key-decisions:
  - "Règle EXE-02 figée avant toute mesure : quatre critères dans l'ordre, un verdict par usage"
  - "Étape absente d'une paire mesurée = 0 s ; valeur manquante = indéterminé"
requirements-completed: [EXE-02]
duration: 15 min
completed: 2026-12-15
---

# Phase 10 Plan 09 : règle de décision du cache de géométrie Summary

La règle EXE-02 (sorties identiques, gain d'au moins 20 %, surcoût à froid borné, pic du Job) est commitée dans `comparer.py` avant les séries F, G et G2, avec un verdict séparé par usage (détection, rendu) et des phrases produites par le générateur.

## Commits

- `b3d8ceb` feat(10-09): règle fixe du cache de géométrie
- `c5d1961` feat(10-09): option --cache du comparatif

## Tests

- 7 tests `test_cache_*` sur rapports synthétiques (retenu, PNG différents, conflits différents, gain, surcoût à froid, pic, indéterminé) ; 3 tests CLI (`--cache`, options invalides, `--sorties` seul).
- Tests existants de `test_bench_comparer.py` (phases 8 et 9) inchangés et verts.

## Deviations from Plan

- [Rule 3 - Blocage] Le gabarit de seuils du Markdown a remplacé « × » par « fois » (ruff RUF001). Aucun effet sur la règle.
- Suite complète `pytest -m "not e2e"` : 1427 réussis, 2 ignorés ; ruff et pyright à 0 erreur.

## Known Stubs

Aucun.
