---
phase: 07-bcf-allege-et-garde-fous
plan: 07
subsystem: plugins/bim
tags: [perf, memoire, ifc.clash, documentation]
requires: [07-06]
provides:
  - release_detection et release_ifc (étapes mesurées)
  - sonde weakref de libération
  - documentation du plugin et de l'architecture pour la phase 7
affects: [07-08]
key-files:
  created:
    - plugins/bim/tests/envside/release_probe.py
    - plugins/bim/tests/test_release.py
  modified:
    - plugins/bim/src/deskgate_bim/clash.py
    - plugins/bim/tests/test_clash_timings.py
    - plugins/bim/tests/test_bench_replay.py
    - plugins/bim/README.md
    - ARCHITECTURE.md
requirements-completed: []
completed: 2026-12-14
---

# Phase 7 Plan 07 : libération mémoire et documentation

Arbre de détection et fichiers IFC libérés dans deux étapes mesurées (`release_detection`, `release_ifc`), libération prouvée par références faibles, documentation à jour pour la phase.

## Réalisé

- `release_detection(clasher, clash_set)` : `tree = None`, groupes vidés, `ifc` retiré du clash_set ; `del results, a, b` dans `process_clash_set`.
- `release_ifc(opened)` : `opened.clear()` puis `gc.collect()`. Une seule fois par job : après `triangulate_conflicts` (dans `_render_snapshots`), après `bcf_doc` si `snapshots: false`, après `write_clashes` sans `postprocess`. En cas d'erreur d'image avant la libération, l'étape est exécutée dans le repli.
- Aucun référent oublié : la sonde (tree et fichier morts après libération) passe du premier coup. La liste locale `files` de la récolte a été remplacée par un `list(opened.values())` dans la fonction de récolte pour ne pas retenir les fichiers.
- Tests : `test_release.py` (4), ORDRE/POST/étapes absentes de `test_clash_timings.py`, ETAPES de `test_bench_replay.py`.
- README du plugin et `ARCHITECTURE.md` mis à jour (paramètres, sortie, étapes, avertissements, déterminisme, conventions BCF `bcf-write-v3`).

## Commits

- 38eaecc feat(07-07): libération de l'arbre et des IFC en étapes mesurées
- 6ec564b docs(07-07): README du plugin et architecture pour la phase 7

## Deviations

Aucune de fond. Le retour effectif de la mémoire au système n'est pas promis : à lire sur `commit_end_mb` à la mesure 07-08.

## Self-Check: PASSED
