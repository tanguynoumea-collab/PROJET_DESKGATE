---
phase: 09-rendu-rapide
plan: 03
subsystem: rendu
tags: [z-buffer, painter, png-palette, outline, counters]
requires: ["09-01"]
provides:
  - "render.py : une interface (maillages et caméra vers PNG), moteurs zbuffer et painter, sortie palette ou RVB, render_frame"
  - "compteurs images_triangles, images_triangles_culled, images_triangles_thin, images_objects_culled"
affects: [09-04, 09-05, 09-09]
tech-stack:
  added: []
  patterns:
    - "palette de 130 entrées appliquée par putpalette sur l'image d'indices, aucune quantification"
    - "tampons du z-buffer réutilisés par processus (_BUFFERS)"
key-files:
  created: []
  modified:
    - plugins/bim/src/deskgate_bim/render.py
    - plugins/bim/tests/envside/render_probe.py
    - plugins/bim/tests/test_render.py
key-decisions:
  - "Défaut DEFAULT_RENDER_ENGINE = zbuffer et DEFAULT_PNG_MODE = palette ; verrouillage sur la mesure en 09-09"
  - "Le peintre réutilise la préparation et la palette du z-buffer (repli à iso-contrat)"
metrics:
  duration: "environ 20 min"
  completed: 2026-12-14
---

# Phase 9 Plan 03 : rendu branché sur raster Summary

`render.py` est réécrit autour de `raster` : moteur au choix (`zbuffer` par défaut, `painter` en repli sur la même préparation), PNG en palette (mode P, `compress_level=6`) produit depuis l'image d'indices, repli `rgb` aux pixels identiques, contour gris foncé sur l'image d'indices, compteurs d'élimination.

## Tâches

| Tâche | Commit | Contenu |
|---|---|---|
| 1 | a90e1d8 | sonde et tests : moteur et mode explicites, 6 nouveaux tests (rouge) |
| 2 | 64d27d7 | `render.py` : `render_frame`, `_painter`, `_sides`, `ENGINES`, `PNG_MODES` (vert) |

## Résultats

- Sur boîtes interpénétrées (1 280 x 720, au moins 2 000 échantillons) : z-buffer 0 erreur contre l'oracle, peintre au moins 1 erreur (témoin).
- Suite ciblée (render, raster, snapshots, clash_snapshots, clash_timings, architecture) : 108 tests verts ; `ruff check`, `ruff format --check`, `pyright` : 0 erreur.
- COMP-01 : aucune clé de `summary` retirée ; `clash.render_phase` inchangé (les nouveaux arguments ont des défauts).

## Deviations from Plan

None - plan executed as written. `_clip_near`, `_project` et `_layer` supprimés (la version de `raster` fait foi).

## Known Stubs

Aucun.

## Items différés

différé : 09-D (aspect des images en palette dans BIMcollab Zoom), déclaré en 09-08 (source 09-03/T2).

## Self-Check: PASSED

- render.py, render_probe.py, test_render.py modifiés ; commits a90e1d8 et 64d27d7 présents.
