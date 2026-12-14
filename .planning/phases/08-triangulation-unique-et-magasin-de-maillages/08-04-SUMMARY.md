---
phase: 08-triangulation-unique-et-magasin-de-maillages
plan: 04
subsystem: bim-plugin
tags: [sous-processus, job-object, detection-process, openblas, mesure-par-etape]
requires:
  - "08-03 : triangulate_phase, render_phase, Prepared, read_settings"
provides:
  - "Recorder.absorb, line_extra, close(write_close=False)"
  - "clash.detect_phase / prepare_post / finish / _run_inline / _run_child / child_env"
  - "deskgate_bim.detection : enfant de détection (os._exit(0))"
  - "réglage de capacité detection_process = child | inline (défaut inline)"
affects: [08-05, 08-06, 08-07]
tech-stack:
  added: []
  patterns: ["sous-processus par liste fixe dans le Job, sans breakaway", "point de reprise detect-result.json (atomique)", "mesure unique par absorption des étapes de l'enfant"]
key-files:
  created:
    - plugins/bim/src/deskgate_bim/detection.py
    - plugins/bim/tests/test_detection_child.py
    - plugins/bim/tests/envside/openblas_probe.py
  modified:
    - plugins/bim/src/deskgate_bim/stages.py
    - plugins/bim/src/deskgate_bim/clash.py
    - plugins/bim/tests/test_stages.py
    - plugins/bim/tests/test_clash_timings.py
    - plugins/bim/tests/test_clash_snapshots.py
    - plugins/bim/tests/test_clash_limits.py
    - plugins/bim/tests/test_clash_bcf.py
key-decisions:
  - "Défaut detection_process = inline jusqu'à la décision mesurée de 08-07"
  - "write_json vit dans clash.py (detection.py le ré-exporte) pour éviter un import circulaire"
  - "finish reçoit aussi progress et rec (progression 100 % et étape finalize)"
requirements-completed: []
duration: 75min
completed: 2026-12-14
---

# Phase 8 Plan 04 : Frontière de processus de détection Summary

Derrière `detection_process = "child"`, ouverture, détection, titres, document BCF et triangulation tournent dans un sous-processus (`python -m deskgate_bim.detection`) qui sort par `os._exit(0)` ; le worker rend les images depuis le magasin et écrit le BCF. Les sorties sont identiques à l'octet à celles du mode inline, qui reste le défaut.

## Tâches

1. `Recorder.absorb`, `line_extra`, `close(write_close=False)` + 6 tests : commit cb611b4.
2. Découpage de `clash.py` (`detect_phase`, `prepare_post`, `finish`, `_run_inline`, `_run_child`, `child_env`, `_snapshots_fallback`), enfant `detection.py`, réglage `detection_process`, tests de la frontière (12) et sonde OPENBLAS : commit ae2ecff.
3. Mode explicite dans les tests dépendants (timings, limites, BCF en inline ; garde-fous d'images et rendu impossible dans les deux modes) : commit a28b906.

## Vérifications

- Identité child/inline : `clashes.json`, `bcf-input.json`, chaque PNG à l'octet, `data` et `summary` hors `timings`.
- Ordre des étapes en child : liste d'inline sans `release_ifc`, lignes de l'enfant marquées `"proc": "detection"`, une seule ligne `close` ; compteurs `detection_process_s`, `detection_overhead_s`.
- Codes `invalid_selector`, `ifc_unreadable`, `ifc_not_found`, `invalid_settings` relevés tels quels ; progression non décroissante jusqu'à 100.
- `OPENBLAS_NUM_THREADS` = 1 dans le worker (après import) et dans l'enfant (`detect-pid.json`) ; valeur de l'administrateur conservée par `child_env`.
- Suite complète `uv run pytest -m "not e2e" -q` : 1290 passés, 2 ignorés ; ruff, ruff format et pyright verts. Aucun `shell=True` ni breakaway ; `replay_post.py` non modifié.

## Deviations from Plan

- Les tests de la tâche 3 propres à la frontière (et la sonde OPENBLAS) ont été écrits avec le fichier `test_detection_child.py` complet et committés avec la tâche 2 ; la tâche 3 ne contient que le mode explicite des tests existants.
- `finish` prend deux paramètres de plus (`progress`, `rec`) que la signature du plan.
- `read_settings` est appelé dans le `try` de `run` (pas avant le `Recorder`) pour que `stages.jsonl` et les timings existent aussi en cas de réglage invalide.

## Known Stubs

Aucun.

## Self-Check: PASSED
