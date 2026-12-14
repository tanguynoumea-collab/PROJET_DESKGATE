---
phase: 09-rendu-rapide
plan: 02
subsystem: bench
tags: [mesure, moteur-de-rendu, regle-fixe, comparer]
requires: []
provides:
  - "comparer.moteur() : règle fixe du moteur de rendu (3 critères)"
  - "comparer.py --moteur ESSAI --banc <json>, decisions.moteur du JSON"
affects: [09-07, 09-08]
tech-stack:
  added: []
  patterns: ["décision produite par une règle écrite avant la mesure"]
key-files:
  created: []
  modified:
    - scripts/bench/comparer.py
    - tests/fs/test_bench_comparer.py
key-decisions:
  - "Moteur : exactitude contre l'oracle, puis temps de l'étape images (<= 50 % du témoin), puis pic du Job (<= témoin + 1 024 Mio et < memory_mb) ; premier critère en défaut = motif ; valeur absente = indéterminé"
  - "Le témoin de la règle est le rapport --avant ; le plafond memory_mb est lu sur le rapport de l'essai"
requirements-completed: []
duration: 15min
completed: 2026-12-14
---

# Phase 9 Plan 02 : Règle fixe du moteur de rendu Summary

Règle du moteur codée dans `comparer.py` avant toute mesure de la phase 9 : verdict z-buffer retenu, peintre retenu, z-buffer à corriger ou indéterminé, phrase et part de triangles écartés produites par le générateur.

## Tâches

1. 8 tests `test_moteur_*` (rouges) : commit df54296.
2. `moteur()`, `_verdict_moteur()`, options `--moteur` et `--banc`, section « Moteur de rendu (phase 9) », `decisions.moteur` : commit 52ef00a (25 tests verts dans le fichier, 290 verts dans `tests/fs`).

## Deviations from Plan

Aucune sur le fond. Précisions :
- Le vocabulaire fixe de `anonymat.py` n'a pas été étendu : il ne concerne que le gabarit de `rapport.py` (test de couverture), pas la sortie de `comparer.py`, qui passe par `check_denied`.
- `pyright` signale 2 erreurs déjà présentes dans `comparer.py` avant ce plan (`images_total`, `__doc__.split`), hors périmètre ; aucune erreur nouvelle.

## Known Stubs

Aucun.

## Self-Check: PASSED
