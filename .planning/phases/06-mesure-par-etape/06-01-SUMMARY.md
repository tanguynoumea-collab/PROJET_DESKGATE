---
phase: 06-mesure-par-etape
plan: 01
subsystem: plugins/bim
tags: [mesure, memoire-engagee, job-object, ctypes, tdd]
requires: []
provides:
  - "deskgate_bim.stages.Recorder (durée, CPU, mémoire engagée, pic d'étape exact ou minorant)"
  - "lecteurs ctypes process_commit / process_peak_commit / job_peak / job_cpu_seconds"
  - "journal incrémental stages.jsonl et résumé timings schéma 1"
affects: [06-04, 06-05]
tech-stack:
  added: []
  patterns: ["module stdlib + ctypes chargé par chemin dans les tests", "lecteurs et horloge injectables"]
key-files:
  created:
    - plugins/bim/src/deskgate_bim/stages.py
    - plugins/bim/tests/test_stages.py
    - plugins/bim/tests/test_stages_windows.py
    - plugins/bim/tests/envside/stages_child.py
  modified: []
key-decisions:
  - "Surcoût (overhead_s) mesuré par time.perf_counter réel, pas par l'horloge injectée, pour garder l'horloge factice déterministe"
  - "Pic exact seulement si PeakJobMemoryUsed a monté pendant l'étape ; sinon minorant max(commit début, fin, échantillons)"
metrics:
  tasks: 2
  files: 4
  completed: 2026-12-14
---

# Phase 6 Plan 01 : Enregistreur d'étapes Summary

`deskgate_bim/stages.py` : enregistreur d'étapes autonome (stdlib + ctypes) qui mesure durée `perf_counter`,
temps processeur, mémoire engagée (`PrivateUsage`, `PeakJobMemoryUsed` du Job immédiat) et pic d'étape marqué
exact ou minorant, avec journal `stages.jsonl` vidé à chaque ligne et résumé JSON strict.

## Réalisation

- RED (42dbcd8) : 17 tests unitaires, 2 tests Windows sur processus réel dans un Job, enfant `stages_child.py` ;
  échec constaté à la collecte (module absent).
- GREEN (47a1728) : implémentation ; 19 tests verts (17 + 2 Windows), `tests/architecture` vert, ruff vert,
  aucune dépendance ajoutée.

## Deviations from Plan

**1. [Rule 1 - Coquille de test] Lecture de `commit0` au constructeur**
- Le plan impose la lecture de `commit0` au constructeur ; le lecteur factice `seq([50, 40])` de
  `test_pic_minorant_sinon` consommait donc sa première valeur. Remplacé par `seq([50, 50, 40])`.
- Fichier : plugins/bim/tests/test_stages.py. Commit : 47a1728.

**2. [Précision] Surcoût mesuré en temps réel**
- `overhead_s` utilise `time.perf_counter` et non l'horloge injectée, sinon les lectures de surcoût
  consomment les valeurs de l'horloge factice (`0 -> 1,5 -> 4` donnerait un autre résultat que 2,5 s).
- Un test supplémentaire `test_duree_exacte_horloge_a_pas_fixe` a été ajouté.

## Known Stubs

Aucun.

## Self-Check: PASSED

Fichiers présents, commits 42dbcd8 et 47a1728 présents.
