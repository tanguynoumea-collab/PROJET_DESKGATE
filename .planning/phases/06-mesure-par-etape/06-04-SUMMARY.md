---
phase: 06-mesure-par-etape
plan: 04
subsystem: plugins/bim
tags: [mesure, ifc.clash, timings, refactor]
requires: ["06-01"]
provides:
  - "summary.timings d'ifc.clash (16 étapes, compteurs images et BCF, dérivés)"
  - "stages.jsonl écrit pendant le job, conservé en cas d'échec"
  - "clash.postprocess et clash.resolve_threads partagés avec le banc de rejeu (06-05)"
affects: [06-05]
tech-stack:
  added: []
  patterns: ["protocole local _Stats (render, bcfjob) sans import de stages", "enregistreur muet par défaut"]
key-files:
  created:
    - plugins/bim/tests/test_clash_timings.py
  modified:
    - plugins/bim/src/deskgate_bim/clash.py
    - plugins/bim/src/deskgate_bim/render.py
    - plugins/bim/src/deskgate_bim/bcfjob.py
    - plugins/bim/README.md
key-decisions:
  - "timings_sampler_hz lu dans les réglages de la capacité, borné à [0, 50], valeur invalide = 10"
metrics:
  tasks: 3
  files: 5
  completed: 2026-12-14
---

# Phase 6 Plan 04 : ifc.clash mesuré par étape Summary

`ifc.clash` produit `summary.timings` (schéma 1) avec les étapes open, tree_init, select/triangulate A et B, detect,
prepare, write_clashes, context, titles, bcf_doc, triangulate_conflicts, images, bcf_write, finalize ; `data`,
`clashes.json` et le BCF restent identiques octet à octet.

## Réalisation

- RED (7d53bbf) : 6 tests de bout en bout (9 cas), échec constaté (`KeyError: 'timings'`).
- GREEN (dcedd34) : instrumentation de clash.py, extraction de `postprocess(p, ctx, opened, threads, groups,
  warnings, details, progress, rec)`, `resolve_threads`, `run()` avec `Recorder`, journal `timings:` dans
  `job.log` ; sous-compteurs `images_project_s`, `images_draw_s`, `images_png_s`, `meshes`, `images`
  (render.py) et `bcf_serialize_s`, `bcf_subprocess_s` (bcfjob.py).
- Documentation (d5cf06a) : README, section Sortie.
- Vérification : suite BIM complète 155 passés (tests existants sans modification), architecture 29 passés,
  ruff check et format verts.

## Deviations from Plan

**1. [Regroupement de commits] Tâches 2 et 3 : code dans un seul commit**
- clash.py appelle `render.harvest(stats=)` et `write_bcf(stats=)` : séparer les commits aurait laissé un commit
  intermédiaire cassé. Les trois fichiers source sont dans dcedd34 ; la tâche 3 se réduit au README (d5cf06a).

**2. [Forme] `finally` + `suppress`**
- `_log_timings` utilise `contextlib.suppress(Exception)` au lieu de `try/except/pass` (règle ruff S110).

## Known Stubs

Aucun.

## Self-Check: PASSED

Fichiers présents, commits 7d53bbf, dcedd34, d5cf06a présents.
