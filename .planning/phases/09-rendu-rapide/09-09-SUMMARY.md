---
phase: 09-rendu-rapide
plan: 09
subsystem: rendu
tags: [defaut, verrou, README, PERF-03, PERF-04]
requires: ["09-08"]
provides:
  - "DEFAULT_RENDER_ENGINE verrouillé sur le verdict commité de docs/mesures/phase-9-vs-phase-8.json"
  - "Paragraphe « Mesure de la phase 9 » du README du plugin"
affects: [verify-work]
key-files:
  modified:
    - plugins/bim/src/deskgate_bim/render.py
    - plugins/bim/tests/test_render_default.py
    - plugins/bim/README.md
key-decisions:
  - "[Phase 9]: défaut render_engine = zbuffer (verdict « z-buffer retenu (3 critères tenus) »), verrouillé par test"
requirements-completed: [PERF-03, PERF-04]
metrics:
  completed: 2026-12-15
---

# Phase 9 Plan 09 : Défauts mesurés et README

Le défaut du moteur (`zbuffer`) est fixé par la règle fixe de `comparer.py`, relié par trois tests au comparatif commité, et le README donne les chiffres mesurés de l'étape images.

## Tâches

| Tâche | Contenu | Commit |
|---|---|---|
| 1 | Commentaire de décision sur `DEFAULT_RENDER_ENGINE`, 3 tests de verrou (code = verdict, appartenance à `ENGINES`, ligne README), ligne README `render_engine` | c6d9f16 |
| 2 | Paragraphe « Mesure de la phase 9 » du README, gate complet | f890044 |

## Défauts livrés

- `render_engine` : `"zbuffer"` (verdict du comparatif : « Moteur de rendu : z-buffer retenu (3 critères tenus). »).
- `render_workers` : `12` (banc de la phase 9 rejoué après le contour 4 fois plus rapide, quick 261214-wex).
- `png_mode` : `"palette"`.

## Gate

`uv run pytest -m "not e2e" -q`, `ruff check`, `ruff format --check`, `pyright` : verts : 1383 tests passés, 2 ignorés (privilège de lien symbolique absent), 33 désélectionnés (e2e).

## Écarts par rapport au plan

Aucun. Aucun gap bloquant (verdict `zbuffer`, ni « à corriger » ni « indéterminé »).

## Différables en file

- 09-D1 : images z-buffer, peintre, série D et phase 7 côte à côte (le verdict clôt aussi 08-D1).
- 09-D2 : BCF de la série E ouvert dans BIMcollab Zoom (palette, A rouge, B bleu).
- 09-D3 : aucune fenêtre de console sous la tâche planifiée pendant le rendu en processus.
- 09-D4 : relecture des rapports `phase-9-*` (anonymat, défaut de `render_workers`, décision du moteur).

## Self-Check: PASSED
