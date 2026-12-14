---
phase: 07-bcf-allege-et-garde-fous
plan: 05
subsystem: recette
tags: [bcf, recette, proxy-zoom, contrat-v3]
requires: ["07-01"]
provides:
  - bcf_check.py pour un point de vue par sujet (preuve automatique du critère 1)
affects: [07-08]
tech-stack:
  added: []
  patterns: [contrôle stdlib du BCF v3, sujets exemptés via snapshots-skipped.json]
key-files:
  modified:
    - scripts/recette/bcf_check.py
    - tests/unit/test_bcf_check.py
    - scripts/recette/README.md
key-decisions:
  - "Un sujet exempté d'image est lu dans snapshots-skipped.json (capped, over_budget, no_geometry, failed[].guid)"
requirements-completed: []
metrics:
  completed: 2026-12-14
---

# Phase 7 Plan 05 : contrôle BCF v3 Summary

`bcf_check.py` contrôle la forme v3 complète d'un BCF réel : un point de vue par sujet, objets A (`FFE53935`) et B (`FF1E88E5`) seuls, aucune couleur grise ni sélection, image à la taille attendue ou sujet listé sans image, un sujet par groupe de `clashes.json`, comptes de `summary.snapshots` cohérents. Options `--skip-titles` et `--snapshot-size`.

## Tâches

1. bcf_check pour un point de vue par sujet (27 tests) : `dba21ab`
2. README de recette à jour : `aa4f8e5`

## Vérification

- `tests/unit/test_bcf_check.py` : 27 réussis ; ruff et pyright propres.
- Suite complète : 1190 réussis, 2 ignorés (liens symboliques, préexistant).

## Deviations from Plan

Aucune règle 1-3 déclenchée. Fichiers en CRLF conservés.

## Known Stubs

Aucun.

## Self-Check: PASSED
