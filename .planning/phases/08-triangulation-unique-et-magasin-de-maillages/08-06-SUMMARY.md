---
phase: 08-triangulation-unique-et-magasin-de-maillages
plan: 06
subsystem: mesure
tags: [bench, triangulation, frontiere-de-processus, PERF-01]
requires: [08-02, 08-05]
provides:
  - Mesure des séries C (en processus) et D (frontière de processus) sur les 4 paires de référence
  - Décision de la frontière de processus par la règle fixe de comparer.py
affects: [08-07, 09]
key-files:
  created:
    - docs/mesures/phase-8-serie-c.md
    - docs/mesures/phase-8-serie-c.json
    - docs/mesures/phase-8-serie-d.md
    - docs/mesures/phase-8-serie-d.json
    - docs/mesures/phase-8-sorties.md
    - docs/mesures/phase-8-sorties.json
    - docs/mesures/phase-8-vs-v0.1.0.md
    - docs/mesures/phase-8-vs-v0.1.0.json
  modified:
    - scripts/bench/README.md
key-decisions:
  - "[Phase 8]: Frontière de processus retenue (4 critères tenus) — règle fixe de comparer.py, docs/mesures/phase-8-vs-v0.1.0.md"
metrics:
  completed: 2026-12-14
---

# Phase 8 Plan 06 : Mesure de la phase 8 et décision de la frontière

Série C (en processus) et série D (détection en sous-processus, magasin gardé) mesurées sur les 4 paires : une seule passe de triangulation des conflits, zéro doublon, conflits identiques à la référence, frontière de processus retenue par la règle fixe.

## Tâches

| Tâche | Contenu | Commit |
|---|---|---|
| 1 | Pré-vol (commit mesuré f114a80, gate 394 verts, environnement bim sous plugins\bim\src, mémoire libre au départ ≈ 11,4 Go) et section « Mesure de la phase 8 » du README | 53206f3 |
| 2 | Campagne C et D, lancée 19:19:30, finie 20:02:48 (≈ 43 min, budget 2 h), sortie 0 ; 4/4 paires `ok` par série, sous 8 192 Mio et 3 600 s. Données hors dépôt : aucun commit | (aucun) |
| 3 | Rapports anonymes, sorties, comparatif, décision | d29f9f0 |

## Résultats

Conflits identiques à la référence : oui (12/12) ; 1 114 / 2 742 / 3 690 / 1 627.

| paire | durée C (s) | durée D (s) | pic Job C / D (Mio) | mémoire fin d'images C / D (Mio) | surcoût enfant (s) |
|---|---|---|---|---|---|
| paire-01 | 239,6 | 246,9 | 4 272 / 4 321 | 3 343 / 86 | 1,4 |
| paire-02 | 451,9 | 465,5 | 4 526 / 4 601 | 3 846 / 95 | 1,7 |
| paire-03 | 291,0 | 338,9 | 6 181 / 6 228 | 4 293 / 99 | 3,5 |
| paire-04 | 273,1 | 280,7 | 3 692 / 3 736 | 2 824 / 86 | 1,4 |

Triangulation des conflits (série D) : 1 passe par paire, maillages = objets en conflit (1 187 / 3 277 / 4 161 / 2 172), 0 doublon, 4 à 6 itérateurs, magasin 11 à 27 Mio. `start_commit_mb` ≈ 41 Mio pour les deux processus. `triangulate_conflicts` : 28,7 / 43,2 / 56,7 / 16,8 s (C) et 30,9 / 44,5 / 55,2 / 17,4 s (D), contre 46,1 / 52,6 / 62,4 / 18,3 s en série B de la phase 7.

Sorties : D identique à C (conflits, bcf-input et tous les PNG : 1 114 / 2 742 / 3 690 / 1 627, 0 pixel d'écart). D contre la série B de la phase 7 : `clashes.json` et `bcf-input.json` identiques ; PNG différents 317 / 410 / 446 / 93 (pixels max 136 927 / 210 156 / 9 425 / 210 156), consigné, non bloquant, voir 08-D1. `bcf_check` sur les 4 BCF de la série D (hors dépôt) : 4 verdicts vrais.

Frontière : `Frontière de processus : retenue (4 critères tenus).` Gain mémoire pendant `images` 2 738 à 4 194 Mio (≥ 256), surcoût ≤ 3,5 s (≤ 5), pic du Job ≤ témoin + 75 Mio (≤ 256), sorties identiques.

Anonymat : `rapport.py --check` à 0 sur les 8 fichiers, `tests/fs/test_mesures_anonymes.py` 16 verts.

## Écarts

Aucun par rapport au plan. Précision d'outil : `bcf_check` attend `--snapshot-size LxH` (3840x2160 ; 800x450 pour la paire 03). Aucun gap bloquant (conflits, bcf-input, doublons, passes conformes). Les magasins de la série D sont conservés pour la phase 9.

## Éléments manuels

- 08-D1 (verify, bloque la publication) : comparer à l'œil une dizaine d'images de même nom entre les snapshots de la série D et de la série B de la phase 7 (paire-01). À noter : l'écart de pixels contre la phase 7 est plus large que « un pixel de bord » (jusqu'à 210 156 pixels), alors que D est identique à C octet pour octet ; à juger en recette.
- 08-D2 (verify, bloque la publication) : relecture des 4 rapports de `docs/mesures/phase-8-*`.

## Self-Check: PASSED

Huit fichiers présents, commits 53206f3 et d29f9f0 présents.
