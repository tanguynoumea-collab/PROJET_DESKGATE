---
phase: 09-rendu-rapide
plan: 04
subsystem: rendu
tags: [processpool, spawn, job-object, deadline, breaker]
requires: ["09-03"]
provides:
  - "renderpool.py : render_subjects (série ou pool spawn), resolve_workers, batch_size, make_batches, RenderResult"
affects: [09-05, 09-07]
tech-stack:
  added: []
  patterns:
    - "consommation des lots dans l'ordre de soumission : agrégat déterministe, disjoncteur dans l'ordre de priorité"
    - "bris de pool : rejeu de tous les lots non consommés dans un seul nouveau pool"
key-files:
  created:
    - plugins/bim/src/deskgate_bim/renderpool.py
    - plugins/bim/tests/envside/render_pool_probe.py
    - plugins/bim/tests/test_render_pool.py
  modified:
    - tests/architecture/test_import_boundaries.py
key-decisions:
  - "DEFAULT_RENDER_WORKERS = 8, provisoire (recherche 09), fixé par le banc en 09-07"
  - "Après un bris de pool, tous les lots non consommés sont rejoués (même ceux déjà terminés) pour garder la consommation strictement dans l'ordre"
metrics:
  duration: "environ 25 min"
  completed: 2026-12-14
---

# Phase 9 Plan 04 : rendu par lots en processus spawn Summary

`renderpool.render_subjects` rend les images par lots dans un `ProcessPoolExecutor` `spawn` (nombre de processus réglable, `max_tasks_per_child=64`), ou en série sous 2 x N sujets, avec le même `snapshots.Outcome` que `render_all`. Pas encore branché dans le job (09-05).

## Tâches

| Tâche | Commit | Contenu |
|---|---|---|
| 1 | 7d96a08 | sonde du pool sur magasin synthétique de 14 sujets et 9 tests |
| 2 | 50f57ed | `renderpool.py` et test d'architecture `test_renderpool_sans_ifcopenshell` |

## Résultats

- 9 tests de `test_render_pool.py` verts du premier coup : octets identiques pour 1 et 3 processus et entre deux exécutions, petit job en série, échéance (un seul lot soumis, horloge lue une fois par soumission), pool cassé (`pool_broken == 2`, sujets en « processus de rendu », aucune exception), disjoncteur (3 en `mémoire`, 11 en `mémoire (disjoncteur)`, aucun PNG restant), magasin sans manifeste ou dict ordinaire (chemin série).
- `test_enfants_dans_le_job` a réellement tourné sur Windows : la sonde lancée dans un Job créé par le test donne `TotalProcesses >= 1 + 3` puis `ActiveProcesses == 0` (aucun processus survivant).
- Greps du plan : un seul `clock()`, aucun `ThreadPoolExecutor`, `shell=True` ni breakaway.

## Deviations from Plan

None - plan executed as written.

## Known Stubs

Aucun.

## Items différés

Aucun item nouveau (la console masquée sous la tâche planifiée reste déclarée en 09-08, source 09-04/T2).

## Self-Check: PASSED

- renderpool.py, render_pool_probe.py, test_render_pool.py présents ; commits 7d96a08 et 50f57ed présents.
