---
phase: 11-chaine-a-l-echelle-et-preuve-sur-jeu-de-reference
plan: 01
subsystem: bench
tags: [comparer, regles-fixes, perf-05, perf-06, mes-03]
requires: []
provides:
  - "comparer.py --echelle SERIE : règle fixe PERF-05 (deux critères)"
  - "comparer.py --preuve SERIE : règle fixe PERF-06 (plafonds 8 192 Mio / 3 600 s)"
  - "comparer.py --final : bilan MES-03, ligne de parallélisme, --sorties et --parallele"
affects: [11-06, 11-07]
tech-stack:
  added: []
  patterns: ["règle de décision fixée et testée avant toute mesure, phrase produite par le générateur"]
key-files:
  created: []
  modified:
    - scripts/bench/comparer.py
    - tests/fs/test_bench_comparer.py
    - .planning/STATE.md
    - .planning/ROADMAP.md
key-decisions:
  - "Défaut render_workers = 12 (la ligne « 4 » de la phase 09 est périmée)"
  - "Cache de géométrie à froid hors phase 11, au backlog 999.12"
requirements-completed: []
duration: 40min
completed: 2026-12-15
---

# Phase 11 Plan 01 : règles fixes PERF-05, PERF-06 et bilan MES-03 Summary

`comparer.py` porte désormais, avant toute mesure de la phase 11, les trois règles de décision de la phase (`--echelle`, `--preuve`, `--final`), testées sur des rapports JSON synthétiques ; l'état GSD est corrigé.

PERF-05, PERF-06, MES-03 : règles prêtes, exigences non cochées (11-06, 11-07).

## Tâches

1. `3c3ac97` feat(11-01) : règle PERF-05 `--echelle` (8 tests).
2. `961c025` feat(11-01) : règle PERF-06 `--preuve`, option répétable (10 tests).
3. `5fb2da4` feat(11-01) : bilan final `--final`, `--parallele`, `--sorties` accepté avec `--final` (10 tests).
4. `6dda6c1` docs(11-01) : décision `render_workers = 12` et item de backlog 999.12 (cache à froid), par gsd-tools.

## Écarts

- Aucun écart de fond. Séparateur de la ligne de parallélisme : « = 1; nombre recommandé… » (remplacement littéral du point final, sans espace avant le point-virgule).
- `uv run pyright scripts/bench/comparer.py` pris seul signale 2 erreurs déjà présentes avant le plan (`images_total`, `__doc__.split`) ; `uv run pyright` du projet reste à 0 erreur.

## Known Stubs

Aucun.
