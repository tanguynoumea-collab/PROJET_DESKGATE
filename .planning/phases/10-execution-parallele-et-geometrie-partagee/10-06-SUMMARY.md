---
phase: 10-execution-parallele-et-geometrie-partagee
plan: 06
subsystem: plugin-bim
tags: [determinisme, rendu, cpu-share]
requires: []
provides:
  - "prepare canonique entre doublons inverses"
  - "renderpool.cpu_share() et resolve_workers(..., share)"
affects: [10-03, 10-07]
tech-stack:
  added: []
  patterns: ["choix du minimum canonique (json trié) entre candidats"]
key-files:
  modified:
    - plugins/bim/src/deskgate_bim/grouping.py
    - plugins/bim/src/deskgate_bim/renderpool.py
    - plugins/bim/tests/test_grouping.py
    - plugins/bim/tests/test_render_pool.py
    - plugins/bim/tests/envside/render_pool_probe.py
key-decisions:
  - "Entre doublons inverses, on garde le plus petit json.dumps(sort_keys) après normalisation et arrondi"
  - "Sans DESKGATE_CPU_SHARE (ou valeur invalide), le comportement de la phase 9 est inchangé"
requirements-completed: [EXE-02, EXE-01]
duration: 20 min
completed: 2026-12-15
---

# Phase 10 Plan 06 : correctifs déterminisme et part de cœurs Summary

`prepare` choisit désormais de façon canonique entre doublons inverses (indépendant de l'ordre brut), et le pool de rendu est borné par `DESKGATE_CPU_SHARE`.

## Commits

- `1b333de` fix(10-06): doublons inverses choisis de façon canonique
- `28bb547` feat(10-06): pool de rendu borné par la part de cœurs

## Tests

- 3 tests `test_prepare_canonique_*` (inverses, minimum, permutations) ; `test_resolve_share`, `test_cpu_share_env` ; `test_resolve_et_lots` inchangé.
- Suite `uv run pytest -m "not e2e"` : 1417 passés, 2 ignorés (liens symboliques). ruff check, ruff format --check, pyright : 0 erreur.

## Deviations from Plan

None - plan executé tel qu'écrit.

## Known Stubs

Aucun.

## Self-Check: PASSED
