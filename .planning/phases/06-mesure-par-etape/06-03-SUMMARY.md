---
phase: 06-mesure-par-etape
plan: 03
subsystem: scripts/bench
tags: [banc, bcf, job-object, cprofile, mesure]
requires: []
provides:
  - "scripts/bench/bcf_scaling.py : coût d'écriture BCF par sujet (médiane, t(N)=a+b·N, exposant, profil)"
affects: [06-06, 06-07]
tech-stack:
  added: []
  patterns: ["duplication de sujets à GUID uuid5 déterministes", "cProfile en sous-processus, lecture pstats"]
key-files:
  created:
    - scripts/bench/bcf_scaling.py
    - plugins/bim/tests/test_bench_bcf.py
  modified: []
key-decisions:
  - "Frontière GPL tenue : aucun import de bcf, deskgate_bcf ni deskgate_bim ; le profil passe par python.exe voisin de deskgate-bcf.exe"
  - "La taille profilée est ajoutée à la suite des tailles si absente, pour disposer de son input"
metrics:
  tasks: 2
  files: 2
  completed: 2026-12-14
---

# Phase 6 Plan 03 : Banc du coût d'écriture BCF Summary

`scripts/bench/bcf_scaling.py` mesure durée et pic mémoire de `deskgate-bcf write` pour une suite de N sujets
(Job Object par exécution, médiane de passes), ajuste `t(N) = a + b·N`, calcule l'exposant de croissance et
profile une taille par cProfile en sous-processus.

## Réalisation

- Banc : `make_doc` (troncature, duplication à GUID `uuid5`), `run_once`, `fit`, `profile`, sortie
  `bcf-scaling.json` sans chemin ni NaN.
- Test `bim` (2) sur un `bcf-input.json` réel de 5 sujets (scène synthétique) : tailles 10, 80, 320,
  profil à 80, variante sans images. 2 tests verts, `tests/architecture` vert (29), ruff vert.
- Commit : a97daf9 (les deux tâches, message prévu par le plan).

## Deviations from Plan

Aucune : plan exécuté tel qu'écrit (les deux tâches dans un seul commit, car le test valide le banc).

## Known Stubs

Aucun.

## Self-Check: PASSED

Fichiers présents, commit a97daf9 présent.
