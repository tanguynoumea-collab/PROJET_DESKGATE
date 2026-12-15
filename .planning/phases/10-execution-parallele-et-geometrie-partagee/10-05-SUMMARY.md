---
phase: 10-execution-parallele-et-geometrie-partagee
plan: 05
subsystem: bim-plugin
tags: [cache, geometrie, memmap, numpy, eviction]
requires: []
provides:
  - "deskgate_bim.geomcache : cache disque de géométrie (clé, CacheWriter, CacheReader, evict)"
affects: [10-07, 10-08, 10-09]
tech-stack:
  added: []
  patterns: ["segments immuables publiés par os.rename", "écriture .npy au fil de l'eau", "éviction LRU avec fenêtre RECENT_S"]
key-files:
  created:
    - plugins/bim/src/deskgate_bim/geomcache.py
    - plugins/bim/tests/test_geomcache.py
    - plugins/bim/tests/envside/geomcache_writer.py
  modified: []
key-decisions:
  - "Cache disque retenu malgré l'écart au conseil llm-council-2 : la prémisse « l'arbre ne se nourrit que de l'itérateur » est réfutée par le prototype de la recherche (arbre reconstruit depuis des tableaux, conflits identiques au bit près, 5 à 27 fois plus rapide). Règle de décision fixée avant la mesure en 10-09. Le regroupement pairs[] reste écarté."
  - "RECENT_S = 14400 s (4 h), strictement supérieur au délai maximal d'un job (3 600 s)"
requirements-completed: [EXE-02]
duration: 20 min
completed: 2026-12-15
---

# Phase 10 Plan 05 : cache disque de géométrie Summary

Module pur (numpy + stdlib) : clé sha256 du contenu, segments immuables publiés par renommage atomique, lecture memmap, éviction LRU plafonnée, sans verrou entre processus.

## Tâches

1. `907e7e6` : clé, écrivain au fil de l'eau, lecteur memmap, segments invalides ignorés (8 tests).
2. `7b14b59` : éviction LRU, nettoyage des `tmp-*` anciens, écriture concurrente de deux processus (5 tests).

## Écart au conseil d'approche

llm-council-2 avait écarté le cache disque ; la recherche de la phase 10 a réfuté sa prémisse par prototype. Écart consigné ici, à reporter dans le rapport de fin de phase.

## Deviations from Plan

Aucune écart de fond. Les tests de segments (ordre de tri aléatoire des `seg-<uuid>`) forcent l'ordre par renommage ou par comptage, pour rester déterministes.

## Known Stubs

Aucun. Le branchement dans la détection et le rendu vient en 10-07 et 10-08.

## Self-Check: PASSED
