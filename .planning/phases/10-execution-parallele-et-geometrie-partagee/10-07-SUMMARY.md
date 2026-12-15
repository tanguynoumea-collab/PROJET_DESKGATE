---
phase: 10-execution-parallele-et-geometrie-partagee
plan: 07
subsystem: bim-plugin
tags: [cache, geometrie, detection, cpu-share]
requires: ["10-05", "10-06"]
provides:
  - "ifc.clash : usage detect du cache de géométrie (JobCache, _tree_element)"
  - "réglages geometry_cache, geometry_cache_render, geometry_cache_dir, geometry_cache_max_mb"
affects: [10-08, 10-09, 10-12]
tech-stack:
  added: []
  patterns: ["arbre trianglebvh reconstruit depuis des tableaux", "repli sur l'itérateur à toute erreur de cache"]
key-files:
  modified:
    - plugins/bim/src/deskgate_bim/clash.py
    - plugins/bim/tests/test_clash_errors.py
    - plugins/bim/tests/test_clash_timings.py
  created:
    - plugins/bim/tests/test_clash_cache.py
key-decisions:
  - "Défaut geometry_cache = false (et render false) : bascule par la mesure en 10-12"
  - "Un élément en échec de lecture du cache repasse par l'itérateur ; le job n'échoue jamais pour le cache"
requirements-completed: [EXE-02, EXE-01]
duration: 40 min
completed: 2026-12-15
---

# Phase 10 Plan 07 : cache de géométrie dans la détection Summary

Avec `geometry_cache = true`, les éléments déjà vus sont relus du cache et l'arbre de détection est reconstruit depuis des tableaux ; les autres passent par l'itérateur et sont écrits dans un segment publié après `detect`. `clashes.json` est identique octet pour octet cache désactivé, froid et chaud.

## Commits

- `feat(10-07): réglages du cache de géométrie et empreintes` : réglages validés, `JobCache`, étape `geometry_cache_key` (avant `open`), threads bornés par `DESKGATE_CPU_SHARE`, `Detected.cache`.
- `feat(10-07): arbre de détection nourri par le cache` : `_from_cache`, `_iterate`, `_tree_element`, étape `geometry_cache_write`, compteurs `geometry_cache_hits_*`, `_misses_*`, `_bytes_written`, `_errors`, `_evicted` (additifs, absents cache désactivé).

## Tests

- 7 tests `test_clash_cache.py` (identité 3 modes sur 1 024 conflits, compteurs et ordre des étapes, même fichier avec recouvrement, mode child, cache corrompu, dossier inutilisable, désactivé inchangé) ; 7 tests de réglages dans `test_clash_errors.py`.
- Suite `uv run pytest -m "not e2e"` : 1453 passés, 2 ignorés. ruff check, ruff format --check, pyright : 0 erreur.

## Deviations from Plan

- Les deux tâches partagent `clash.py` : le code des deux est dans le premier commit, le second ne porte que les tests de la tâche 2.
- Le plan évoquait `PRJ-CVC-etages.ifc` ou `cinq_gaines.ifc` pour le recouvrement : `cinq_gaines.ifc` retenu (A = murs + gaines, B = gaines), car il produit de vrais conflits ; l'identité n'est donc pas triviale.

## Known Stubs

Aucun.

## Self-Check: PASSED
