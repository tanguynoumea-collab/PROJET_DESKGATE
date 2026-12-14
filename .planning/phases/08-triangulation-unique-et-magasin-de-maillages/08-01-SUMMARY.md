---
phase: 08-triangulation-unique-et-magasin-de-maillages
plan: 01
subsystem: bim-plugin
tags: [numpy, memmap, npy, contrat, maillages]
requires: []
provides:
  - "MeshStoreWriter, MeshStore, remove_store, store_bytes, contract_constants (deskgate_bim.meshstore)"
  - "Contrat docs/contrats/deskgate-meshes-v1.md verrouillé par test"
affects: [08-03, 08-04, phase 9]
tech-stack:
  added: []
  patterns: ["en-tête .npy réécrit après les données", "index trié en mémoire, verts/faces en memmap", "constantes du contrat comparées au bloc JSON du document"]
key-files:
  created:
    - plugins/bim/src/deskgate_bim/meshstore.py
    - plugins/bim/tests/test_meshstore.py
    - docs/contrats/deskgate-meshes-v1.md
  modified:
    - docs/contrats/README.md
    - tests/architecture/test_import_boundaries.py
key-decisions:
  - "Lecteur : un magasin sans sommet ne crée aucun memmap (tableau vide), index chargé en mémoire"
  - "Écrivain : compteurs et index mis à jour après les deux écritures ; première OSError = écrivain cassé"
requirements-completed: []
duration: 25min
completed: 2026-12-14
---

# Phase 8 Plan 01 : Magasin de maillages deskgate-meshes v1 Summary

Magasin de maillages écrit au fil de l'eau (sommets float32 relatifs à une origine float64, faces int32, index trié par GUID, manifeste en dernier), relu en memmap lecture seule, avec contrat documenté dont les constantes sont verrouillées par test.

## Tâches

1. Écrivain et lecteur `meshstore.py` (numpy + stdlib seuls), 18 tests `fs` : commit ee24b07.
2. Contrat `deskgate-meshes-v1.md`, section du README des contrats, tests de verrou, frontières d'architecture (`test_aucun_shell_true` couvre `plugins/bim/src`, `test_magasin_numpy_et_stdlib`) : commit 550253a.

## Deviations from Plan

None - plan exécuté tel qu'écrit. Précision : `requirements-completed` laissé vide (consigne de l'orchestrateur : PERF-01 non marqué ici).

## Known Stubs

Aucun.

## Self-Check: PASSED
