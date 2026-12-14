---
phase: 08-triangulation-unique-et-magasin-de-maillages
plan: 03
subsystem: bim-plugin
tags: [ifcopenshell, triangulation, memmap, lots-croissants, compteurs]
requires:
  - "08-01 : meshstore (MeshStoreWriter, MeshStore, remove_store, store_bytes)"
provides:
  - "triangulate.triangulate_batch / geometry_settings / GEOMETRY_SETTINGS"
  - "snapshots.batches(growth), HARVEST_GROWTH, OverBudget"
  - "clash.triangulate_phase, render_phase, read_settings (keep_meshes), Prepared"
affects: [08-04, 08-06, phase 9]
tech-stack:
  added: []
  patterns: ["un itérateur IfcOpenShell par lot et par fichier", "tampons verts_buffer / faces_buffer lus par numpy", "échéance vérifiée après chaque élément", "rendu depuis le magasin memmap"]
key-files:
  created:
    - plugins/bim/src/deskgate_bim/triangulate.py
    - plugins/bim/tests/envside/triangulate_probe.py
    - plugins/bim/tests/test_triangulate.py
  modified:
    - plugins/bim/src/deskgate_bim/snapshots.py
    - plugins/bim/src/deskgate_bim/clash.py
    - plugins/bim/src/deskgate_bim/render.py
    - plugins/bim/tests/test_snapshots.py
    - plugins/bim/tests/test_clash_timings.py
key-decisions:
  - "Fermeture du magasin à l'intérieur de l'étape triangulate_conflicts (l'index fait partie du coût)"
  - "Sonde d'échéance : horloge constante au-delà de l'échéance, le dépassement tombe après le premier élément"
  - "Repli d'erreur : le plafond est recalculé (_plan) pour garder les comptes cohérents"
requirements-completed: []
duration: 40min
completed: 2026-12-14
---

# Phase 8 Plan 03 : Triangulation unique vers le magasin Summary

Les objets en conflit sont triangulés une seule fois, dédoublonnés, par lots croissants (256, 1 024, 4 096 GUID), écrits au fil de l'eau dans le magasin `deskgate-meshes`, puis les images sont rendues depuis le magasin ; `render.py` ne dépend plus d'IfcOpenShell.

## Tâches

1. Lots croissants et `OverBudget` dans `snapshots.py`, 5 tests : commit 58063ec.
2. `triangulate.py`, sonde d'environnement et 5 tests (1/4 threads, lots contre appel unique, un GUID écrit une fois, échéance par élément, compteurs) : commit 6263067.
3. `clash.py` (`triangulate_phase`, `render_phase`, `read_settings`/`keep_meshes`, compteurs `conflict_elements`, `mesh_duplicates`, `mesh_vertices`, `mesh_triangles`, `mesh_store_bytes`, `triangulate_iterators` sous `timings.counters`), `render.py` sans `harvest`, tests étendus (PNG identiques à l'octet, `keep_meshes`, `invalid_settings`, rendu sans IfcOpenShell) : commit 8a03553.

## Vérifications

- Étape `triangulate_conflicts` : `calls == 1`, `meshes == conflict_elements`, `mesh_duplicates == 0`, dossier `meshes` absent en fin de job sauf `keep_meshes`.
- `test_compat_v010` inchangé : aucune clé de `summary` ou `data` ajoutée ni retirée (tout est sous `timings`).
- GARD-01, GARD-02, GARD-03 (`test_clash_snapshots.py`) et le rejeu octet à octet (`test_bench_replay.py`) verts.
- Suite complète `uv run pytest -m "not e2e" -q`, ruff et pyright : voir fin de ce document.

## Deviations from Plan

None - plan exécuté tel qu'écrit. Précisions : `requirements-completed` laissé vide (consigne de l'orchestrateur) ; `clash.py` est en CRLF dans la copie de travail, les fins de ligne ont été préservées.

## Known Stubs

Aucun.

## Self-Check: PASSED
