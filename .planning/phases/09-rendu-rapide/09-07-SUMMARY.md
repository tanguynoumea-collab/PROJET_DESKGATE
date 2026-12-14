---
phase: 09-rendu-rapide
plan: 07
subsystem: mesure
tags: [bench, render_workers, oracle, H5]
requires: ["09-02", "09-05", "09-06"]
provides:
  - "docs/mesures/phase-9-banc-rendu.{md,json} : balayage du nombre de processus, identité des octets, oracle"
  - "DEFAULT_RENDER_WORKERS = 4, verrouillé par test_render_default.py"
affects: [09-08]
key-files:
  created:
    - docs/mesures/phase-9-banc-rendu.md
    - docs/mesures/phase-9-banc-rendu.json
    - plugins/bim/tests/test_render_default.py
  modified:
    - plugins/bim/src/deskgate_bim/renderpool.py
    - plugins/bim/README.md
    - scripts/bench/README.md
key-decisions:
  - "Défaut de render_workers : 4 (plus petit nombre de processus à 10 % du meilleur temps)."
requirements-completed: [PERF-04, PERF-03]
metrics:
  duration: "environ 1 h 15 (banc 61 min)"
  completed: 2026-12-14
---

# Phase 9 Plan 07 : mesure du banc de rendu Summary

Le banc de rendu a été joué sur les magasins de la série D : le défaut de `render_workers` passe de 8 (provisoire) à 4, fixé par la règle du banc et verrouillé par test ; l'oracle donne 0 erreur d'objet pour le z-buffer.

## Tâches

| Tâche | Commit | Contenu |
|---|---|---|
| 1 | 113ba42 | Pré-vol (HEAD mesuré bd5f7b6, arbre propre, gate 458 verts en 283,6 s, code mesuré lu sous `plugins/bim/src`, 4 magasins présents, mémoire physique libre ≈ 12,4 Go) et protocole « Mesure de la phase 9 » |
| 2 | aucun commit | Banc joué hors dépôt par l'orchestrateur : 22:15:26 → 23:16:31 (≈ 61 min, budget 1 h 30), code de sortie 0, six `run.json` au statut `ok` |
| 3 | 081307b, a041573 | Rapport anonyme (docs/mesures), puis défaut, verrou et README |

## Mesures (série D, 9 173 images)

| N | temps (s) | ms par image | pic du Job (Mio) |
|---|---|---|---|
| 1 | 941,2 | 102,6 | 229 |
| 2 | 682,2 | 74,4 | 454 |
| 4 | 485,9 | 53,0 | 840 |
| 8 | 461,7 | 50,3 | 1 575 |
| 12 | 461,1 | 50,3 | 2 301 |

- Octets identiques pour N = 1, 2, 4, 8, 12 : oui (PERF-04 tenu).
- Défaut de render_workers : 4 (plus petit nombre de processus à 10 % du meilleur temps).
- H5 : tous les cœurs moins un donneraient 23 processus ; défaut mesuré 4. Le gain s'arrête après 4 à 8 processus et la mémoire du Job croît avec N ; l'hypothèse H5 est donc infirmée à la baisse.
- Oracle (10 sujets, 20 000 échantillons par moteur, 0 exclu) : z-buffer 0 erreur d'objet ; peintre 1 424 erreurs d'objet. Critère 1 de la règle du moteur satisfait. Images de référence : hors dépôt, voir `references.json` du banc.
- Remarque : les ms par image (50 à 103) sont au-dessus des 74 ms de la phase 8 à N = 1 ; l'interprétation (peintre contre z-buffer) revient à 09-08.

## Deviations from Plan

Aucune. Un dépassement E501 du commentaire de constante a été corrigé en le plaçant sur la ligne au-dessus.

## Gaps bloquants

Aucun : octets identiques, verdict « fixé », 0 erreur du z-buffer.

## Known Stubs

Aucun.

## Self-Check: PASSED

- Rapports, test et SUMMARY présents ; commits 113ba42, 081307b, a041573 présents.
- ruff check, ruff format --check, pyright à 0 erreur ; test_render_default (3), test_render_pool, test_clash_snapshots et test_mesures_anonymes verts.

## Rejeu du banc après la tâche rapide 261214-wex

**Raison.** Le profilage du rendu a montré que le contour d'image coûtait 101 ms sur 179 ms par image. La tâche rapide 261214-wex a rendu `raster.apply_outline` environ 4 fois plus rapide, à octets identiques. Les six commandes de la tâche 2 ont été rejouées dans un nouveau dossier de banc (HEAD a7ab0df), du 2026-12-14 23:31:06 au 2026-12-15 00:04:55 (environ 34 min), sortie 0, six `run.json` à `ok`.

| N | temps (s) | ms par image | pic du Job (Mio) |
|---|---|---|---|
| 1 | 512,7 | 55,9 | 207 |
| 2 | 384,9 | 42,0 | 386 |
| 4 | 204,3 | 22,3 | 685 |
| 8 | 132,2 | 14,4 | 1 263 |
| 12 | 120,1 | 13,1 | 1 847 |

- Octets identiques pour N = 1, 2, 4, 8, 12 : oui ; empreintes des PNG identiques à celles du premier banc.
- Défaut de render_workers : 4 -> 12. Phrase du générateur : « Défaut de render_workers : 12 (plus petit nombre de processus à 10 % du meilleur temps). » N = 8 (132,2 s) dépasse de peu le seuil de 132,1 s (120,1 x 1,1) : la règle est appliquée telle quelle, sans arrondi.
- Écart à H5 : « tous les cœurs moins un donneraient 23 processus ; défaut mesuré 12 ».
- Oracle inchangé : z-buffer 10 sujets, 20 000 échantillons, 0 exclu, 0 erreur d'objet ; peintre 1 424 erreurs d'objet.
- Constante, ligne `render_workers` du README du plugin et phrase H5 de « Déterminisme et limites » alignées (la phrase ne cite aucun nombre propre à la machine) ; test_render_default, test_render_pool et test_mesures_anonymes verts (30 tests), ruff et pyright à 0 erreur.
- Commits : 519f6c0 (rapports), 9d083e2 (défaut).
