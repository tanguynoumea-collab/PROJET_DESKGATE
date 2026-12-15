---
phase: 10-execution-parallele-et-geometrie-partagee
plan: 08
subsystem: bim-plugin
tags: [cache, geometrie, rendu, compat]
requires: ["10-07"]
provides:
  - "ifc.clash : usage render du cache de géométrie (triangulate_batch(render_cache=...))"
  - "README du plugin : réglages geometry_cache*, DESKGATE_CPU_SHARE, suppression manuelle du cache"
affects: [10-09, 10-12]
tech-stack:
  added: []
  patterns: ["maillages use-world-coords relus du cache, mêmes octets float64 que l'itérateur", "lecteurs et écrivains render séparés des detect (clés distinctes)"]
key-files:
  modified:
    - plugins/bim/src/deskgate_bim/triangulate.py
    - plugins/bim/src/deskgate_bim/clash.py
    - plugins/bim/src/deskgate_bim/detection.py
    - plugins/bim/tests/test_clash_cache.py
    - plugins/bim/tests/test_clash_timings.py
    - plugins/bim/README.md
key-decisions:
  - "Défaut geometry_cache_render = false conservé : bascule par la mesure en 10-12"
  - "Les éléments sans géométrie rendue sont notés vides (add_empty) seulement après une itération complète ; une échéance dépassée n'écrit aucune fausse absence"
requirements-completed: [EXE-02]
duration: 45 min
completed: 2026-12-15
---

# Phase 10 Plan 08 : cache de géométrie, usage render Summary

Avec `geometry_cache_render = true`, les objets en conflit déjà maillés pour un fichier sont relus du cache au lieu d'être retriangulés ; PNG et `bcf-input.json` sont identiques octet pour octet cache de rendu désactivé, froid et chaud.

## Base de départ

`uv run pytest -m "not e2e" -q` avant toute modification : 1477 passés, 2 ignorés (privilège de lien symbolique), 34 désélectionnés. Réserve : la suite a tourné en arrière-plan et j'ai commencé à modifier les sources pendant son exécution ; elle est donc une base indicative, la suite finale fait foi.

## Commits

- `feat(10-08): maillages des conflits servis par le cache` : `triangulate_batch(..., render_cache=...)` (relecture, repli sur l'itérateur, écriture des absents, `add_empty` après itération complète), `JobCache.render_maps` et `close_render` (publication même en cas d'échéance), `triangulate_phase(..., cache=)`, `postprocess(..., cache=)`, `detection._triangulate` transmet `det.cache` ; compteurs `render_cache_hits` et `render_cache_misses`.
- `test(10-08): résumé compatible avec le cache actif` : `test_compat_cache_actif`.
- `docs(10-08): réglages du cache de géométrie` : quatre lignes de réglages, section « Cache de géométrie », `DESKGATE_CPU_SHARE`.

## Tests

- `test_clash_cache.py` : 12 tests verts (7 de 10-07 + `png_identiques`, `compteurs`, `mode_child`, `premier_fichier_gagnant`, et `desactive_inchange` en plus).
- `test_compat_cache_actif` : clés de la v0.1 conservées, seuls `timings` et `snapshots` ajoutés, étapes `geometry_cache_key` avant `open` et `geometry_cache_write` après `detect`, tous les compteurs attendus présents.
- Suite finale `pytest -m "not e2e"` : 1483 passés, 2 ignorés ; ruff check, ruff format --check et pyright à 0 erreur.

## Deviations from Plan

**1. [Rule 1 - Bug] `geometry_cache_errors` absent sans erreur** — `JobCache` ne comptait le compteur que s'il était non nul, donc `test_compat_cache_actif` (qui exige sa présence) échouait. Il est maintenant toujours compté (0 inclus) quand le cache est actif ; rien n'est ajouté cache désactivé. Fichier : `clash.py`. Commit : `test(10-08)`. Refactorisation de `close_detect` en `_close` partagé avec `close_render`.

**2. Test supplémentaire** — `test_cache_render_desactive_inchange` (aucun compteur ni dossier de cache créé). Les tests utilisent `cinq_gaines.ifc` (et une copie pour le premier fichier gagnant) plutôt que `mille_conflits.ifc`, pour tenir le temps de la suite ; les PNG sont comparés sur 5 conflits.

## Known Stubs

Aucun.

## Self-Check: PASSED
