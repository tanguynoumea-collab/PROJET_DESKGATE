---
phase: 10-execution-parallele-et-geometrie-partagee
plan: 12
subsystem: bench
tags: [exe-01, exe-02, mesure, parallele, decision]
requires: ["10-04", "10-08", "10-10", "10-11"]
provides:
  - "docs/mesures/phase-10-parallele : scénarios parallèles et recommandation"
  - "Défauts du cache de géométrie verrouillés par la mesure"
  - "Recommandation du nombre de tâches commentée dans runner.example.toml et verrouillée"
affects: []
key-files:
  created:
    - plugins/bim/tests/test_geometry_cache_default.py
    - docs/mesures/phase-10-parallele.md
    - docs/mesures/phase-10-parallele.json
    - tests/unit/test_execution_default.py
  modified:
    - plugins/bim/src/deskgate_bim/clash.py
    - plugins/bim/README.md
    - src/deskgate/runner.example.toml
key-decisions:
  - "[Phase 10]: Nombre de tâches en parallèle recommandé : 1 (makespan 885 s contre 885 s pour N = 1). — règle fixe de parallele.py, docs/mesures/phase-10-parallele.md"
  - "[Phase 10]: H4 clos par la mesure ; défaut du code : max_parallel_jobs = 1"
  - "[Phase 10]: Défauts du cache de géométrie restent false (usages détection et rendu écartés par la règle fixe)"
requirements-completed: []
completed: 2026-12-15
---

# Phase 10 Plan 12 : défauts du cache, mesure parallèle et recommandation Summary

Les défauts du cache restent à false (verdicts « écarté »), le banc parallèle n'a pu mesurer que P1 sur ce PC, et la règle fixe recommande 1 tâche à la fois.

## Commits

- `ecb3338` feat(10-12): défauts du cache de géométrie fixés par la mesure (tâche 1)
- Tâche 2 : aucun commit (données hors dépôt)
- `9f2a1d0` docs(10-12): mesure de l'exécution parallèle (tâche 3, fichiers `docs/mesures/`)
- `1f7b483` feat(10-12): recommandation du nombre de tâches verrouillée (tâche 3)

## Mesure parallèle (tâche 2)

Commit mesuré : sources propres (`git status` vide sur src, plugins, scripts, tests). Mémoire physique libre avant départ : environ 10,9 Go. Durée totale : 04:31 à 05:01 (environ 30 min).

| Scénario | Statut | Makespan | Motif |
|---|---|---|---|
| P1 (livré) | mesuré | 885,0 s | hausse max du commit 6811 Mio pour un budget de 8192 ; mémoire physique dispo. min. 5432 Mio ; 4 tâches `succeeded` (141 à 345 s, pics 3692 à 6180 Mio) |
| P2 (livré) | non mesuré | n/d | budget mémoire (16384 Mio) au-delà de la mémoire physique disponible |
| P4 (livré) | non mesuré | n/d | budget mémoire (32768 Mio) au-delà de la mémoire physique disponible |
| P1 sans cache | mesuré | 887,8 s | information hors règle |
| P2 sans cache | non mesuré | n/d | même motif |

Les défauts du cache étant false, P1 livré et P1 sans cache sont la même configuration : c'est une réplication (écart de 0,3 %). Le chien de garde n'a jamais agi.

## Recommandation

« Nombre de tâches en parallèle recommandé : 1 (makespan 885 s contre 885 s pour N = 1). » Phrase produite par le générateur, non éditée. H4 clos par la mesure ; défaut du code : 1 (`max_parallel_jobs`), inchangé. Ligne de recommandation ajoutée en commentaire dans `runner.example.toml`, verrouillée par `tests/unit/test_execution_default.py`.

## Limites

- Sur ce PC, avec les applications habituelles ouvertes, deux tâches `ifc.clash` au plafond déclaré de 8 Gio ne tiennent pas dans la mémoire physique libre : le parallélisme EXE-01 est livré et testé (plans 02 à 04), mais son gain n'est pas mesuré ici. La recommandation 1 résulte de cette absence de scénario valide, pas d'un gain parallèle mesuré à zéro.
- La recommandation vaut pour la configuration livrée (cache désactivé).
- Le pipeline de coordination soumet encore les paires une par une : pour profiter d'EXE-01, il devra les soumettre ensemble (suite hors dépôt).

## Deviations from Plan

None - plan exécuté tel qu'écrit. Le JSON du rapport est à plat (`verdict`, `recommande` à la racine) : le test lit ces clés.

## Gate

Tous verts : `pytest -m "not e2e"` 1505 réussis, 2 ignorés (privilège de lien symbolique absent) ; `pytest -m e2e` 35 réussis ; `ruff check` et `ruff format --check` propres ; `pyright` (sans argument) 0 erreur ; tests obligatoires nommés et architecture : 138 réussis, 1 ignoré. Le `pyright plugins/bim` en argument (48 erreurs préexistantes) n'est pas la porte du dépôt.

## Éléments manuels

- 10-D2 (différé, ne bloque rien) : reporter `[execution]` et `memory_mb` dans la configuration de l'auteur (hors dépôt, depuis un PowerShell hors de l'application), avec le nombre recommandé et un budget mémoire sous la mémoire réellement libre ; lancer `deskgate doctor` ; relancer la tâche planifiée.
- 10-D3 (différé, bloque la publication) : relecture des rapports de `docs/mesures/` de la phase 10 (anonymat, décisions, écart au conseil, suite hors dépôt).
- Différés : 10-D1, 10-D2, 10-D3.

## Self-Check: PASSED
