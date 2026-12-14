---
phase: 07-bcf-allege-et-garde-fous
plan: 03
subsystem: mesure
tags: [bench, campagne, rapport, comparateur, anonymat]
requires:
  - phase: 06-mesure-par-etape
    provides: campagne.py, rapport.py, anonymat.py, reference-v0.1.0
provides:
  - "campagne.py mesurer --param CLE=VALEUR et --bcf-exe"
  - "comptes d'images et codes d'avertissement par paire dans le rapport"
  - "comparer.py : comparatif avant/après par étape et décisions des phases 8 et 9"
affects: [07-08, phase-11]
tech-stack:
  added: []
  patterns: ["comparaison de rapports JSON anonymes, refus code 3 via anonymat.check_denied"]
key-files:
  created:
    - scripts/bench/comparer.py
    - tests/fs/test_bench_comparer.py
  modified:
    - scripts/bench/campagne.py
    - scripts/bench/rapport.py
    - scripts/bench/README.md
    - scripts/bench/equivalence_v010.py
    - tests/fs/test_bench_campagne.py
    - tests/fs/test_bench_rapport.py
key-decisions:
  - "Les décisions des phases 8 et 9 sont des règles fixes : recul mémoire >= 256 Mio, seuil EXE-02 40 %, part dominante des images"
  - "equivalence_v010.py reste en place, marqué obsolète"
requirements-completed: []
duration: 25min
completed: 2026-12-14
---

# Phase 7 Plan 03 : outillage de la mesure intermédiaire

La campagne impose des paramètres (`--param group_radius=0`) et l'exécutable `deskgate-bcf` sans toucher `jeu.json`, le rapport chiffre images et avertissements par paire, et `comparer.py` produit le comparatif par étape avec les décisions proposées pour les phases 8 et 9.

## Tâches

1. Campagne à paramètres imposés et comptes d'images dans le rapport : commit `2045800`.
2. Comparateur, protocole documenté, équivalence v0.1.0 marquée obsolète : commit `1144cad`.

## Vérifications

- Tests ciblés : campagne et rapport (25), comparateur et anonymat (11), verts.
- ruff check, ruff format et pyright sur le nouveau test : sans erreur.
- Comparatif de la référence contre elle-même : « Conflits identiques à la référence : oui (4/4) ».

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None.

## Self-Check: PASSED
