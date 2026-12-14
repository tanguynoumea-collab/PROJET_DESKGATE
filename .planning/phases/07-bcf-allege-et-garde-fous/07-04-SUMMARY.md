---
phase: 07-bcf-allege-et-garde-fous
plan: 04
subsystem: bim
tags: [bcf, image-unique, contrat-v3, rendu]
requires: ["07-01", "07-02"]
provides:
  - bcfdoc.py en bcf-write-v3 (sans contexte)
  - render_topic (un PNG par sujet, garde check_png)
  - ifc.clash sans calcul de contexte gris
affects: [07-06]
tech-stack:
  added: []
  patterns: [une image par sujet, objets du conflit seuls]
key-files:
  modified:
    - plugins/bim/src/deskgate_bim/bcfdoc.py
    - plugins/bim/src/deskgate_bim/render.py
    - plugins/bim/src/deskgate_bim/clash.py
    - plugins/bim/tests/test_bcfdoc.py
    - plugins/bim/tests/test_render.py
    - plugins/bim/tests/envside/render_probe.py
    - plugins/bim/tests/test_clash_bcf.py
    - plugins/bim/tests/test_clash_timings.py
    - plugins/bim/tests/test_bench_replay.py
  deleted:
    - plugins/bim/src/deskgate_bim/context.py
key-decisions:
  - "params.py garde context_radius et max_context (déclarés, non lus) : traités en 07-06"
requirements-completed: []
metrics:
  completed: 2026-12-14
---

# Phase 7 Plan 04 : image unique et document v3 Summary

`ifc.clash` produit un BCF v3 : un point de vue et une image `snapshot.png` par sujet (A rouge, B bleu), sans aucun calcul de contexte gris ; `context.py` et l'étape `context` sont supprimés.

## Tâches

1. Document bcf-write-v3 sans contexte : `5af044f`
2. Rendu d'une seule image (`render_topic`, `check_png` avant écriture) : `047c103`
3. `clash.py` sans contexte, `context.py` supprimé, tests de bout en bout : `dd7405b`

## Vérification

- H2 : `sha_1` de l'image « objets du conflit » avant et après modification identique : `c572566ee16629eae5d324a96d5df5266c4fddf676faf35c6ca021126c662623` (sha_1 avant == après).
- Tests ciblés : bcfdoc 13, render 8, clash_bcf + timings + bench_replay 22, verts. ruff propre.
- Suite complète : 1179 réussis, 2 ignorés (liens symboliques, préexistant).

## Deviations from Plan

Aucune règle 1-3 déclenchée. Notes : `bcfdoc.py`, `clash.py`, `test_bcfdoc.py` et `test_clash_bcf.py` sont en CRLF (conservé) ; le test de contenu du dossier de sujet ignore l'entrée de dossier vide du zip.

## Known Stubs

Aucun.

## Self-Check: PASSED
