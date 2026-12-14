---
phase: 09-rendu-rapide
plan: 06
subsystem: banc
tags: [bench, oracle, render_workers, anonymat]
requires: ["09-04"]
provides:
  - "plugins/bim/bench/render_bench.py : banc de rendu seul (modes rendu et références)"
  - "scripts/bench/banc_rendu.py : rapport anonyme, règle du défaut de render_workers, JSON lu par comparer.py --banc"
affects: [09-07]
tech-stack:
  added: []
  patterns:
    - "règle de décision écrite avant la mesure (plus petit N à 10 % du meilleur temps)"
key-files:
  created:
    - plugins/bim/bench/render_bench.py
    - plugins/bim/tests/test_bench_render.py
    - scripts/bench/banc_rendu.py
    - tests/fs/test_bench_banc_rendu.py
  modified: []
key-decisions:
  - "Règle des sujets de référence : 5 plus divergents puis 5 à pas fixe (ceil(K/2) puis le reste si K < 10)"
  - "Le rapport ne recopie aucun GUID : seules les sommes par moteur et par étiquette de paire"
requirements-completed: [PERF-04]
metrics:
  duration: "environ 30 min"
  completed: 2026-12-14
---

# Phase 9 Plan 06 : outillage du banc de rendu Summary

Deux scripts prêts pour la mesure de fin de phase (09-07) : `render_bench.py` rejoue l'étape images depuis les magasins gardés avec N processus (empreinte des PNG, temps, images par paire) ou mesure les sujets de référence contre l'oracle ; `banc_rendu.py` agrège le balayage, vérifie l'identité des octets, fixe le défaut de `render_workers` et consigne l'écart à H5.

## Tâches

| Tâche | Commit | Contenu |
|---|---|---|
| 1 | a1be39b | banc de rendu seul, 3 tests sur un vrai job `cinq_gaines` (octets identiques pour 1 et 2 processus, références sans erreur du z-buffer, `--out` non vide refusé) |
| 2 | d15bc41 | rapport anonyme, règle du défaut, 7 tests sur dossiers synthétiques |

## Vérifications

- `test_bench_render.py` 3 verts, `test_bench_banc_rendu.py` 7 verts, `tests/architecture` vert.
- `ruff check`, `ruff format --check`, `pyright` à 0 erreur.
- La campagne réelle n'a pas été lancée (09-07).

## Deviations from Plan

None - plan executed as written. Le scénario du test utilise `group_radius: 0` pour obtenir cinq sujets.

## Known Stubs

Aucun.

## Self-Check: PASSED

- Les 4 fichiers existent ; commits a1be39b et d15bc41 présents.
