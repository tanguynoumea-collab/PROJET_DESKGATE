---
phase: 09-rendu-rapide
plan: 08
subsystem: mesure
tags: [bench, rendu, z-buffer, PERF-03, PERF-04]
requires: ["09-07"]
provides:
  - "docs/mesures/phase-9-serie-{e,e2}.{md,json}, phase-9-sorties.{md,json}, phase-9-vs-phase-8.{md,json}"
  - "Décision du moteur de rendu par la règle fixe de comparer.py"
affects: [publication]
key-files:
  created:
    - docs/mesures/phase-9-serie-e.md
    - docs/mesures/phase-9-serie-e.json
    - docs/mesures/phase-9-serie-e2.md
    - docs/mesures/phase-9-serie-e2.json
    - docs/mesures/phase-9-sorties.md
    - docs/mesures/phase-9-sorties.json
    - docs/mesures/phase-9-vs-phase-8.md
    - docs/mesures/phase-9-vs-phase-8.json
key-decisions:
  - "[Phase 9]: Moteur de rendu z-buffer retenu (3 critères tenus) — règle fixe de comparer.py, docs/mesures/phase-9-vs-phase-8.md"
requirements-completed: [PERF-03, PERF-04]
metrics:
  completed: 2026-12-15
---

# Phase 9 Plan 08 : Mesure de la phase 9 et décision du moteur

Séries E (défaut de `render_workers`, 12 processus) et E2 (3 processus) mesurées sur les 4 paires : l'étape `images` passe de 139,8 / 315,1 / 36,8 / 188,9 s à 23,2 / 59,7 / 6,2 / 40,4 s, conflits identiques, E et E2 identiques octet pour octet, z-buffer retenu par la règle fixe.

## Tâches

| Tâche | Contenu | Commit |
|---|---|---|
| 1 | Pré-vol (HEAD mesuré 8a8b5dd, arbre propre, mémoire libre ≈ 11,9 Go). Campagne E puis E2 jouée par l'orchestrateur, 00:06:17 → 00:36:04 (≈ 30 min : E ≈ 14 min, E2 ≈ 16 min ; budget 2 h), sortie 0, 4/4 paires `ok` par série, sous 8 192 Mio et 3 600 s. Données hors dépôt : **aucun commit** | (aucun) |
| 2 | Rapports anonymes, sorties, comparatif, décision | 62d0f9b |

Contexte : entre 09-07 et 09-08, la tâche rapide 261214-wex a rendu le contour d'image environ 4 fois plus rapide (octets identiques) et le banc de 09-07 a été rejoué (défaut de `render_workers` 4 → 12, voir « Rejeu du banc » de 09-07-SUMMARY). La série E tourne donc avec 12 processus de rendu.

## Résultats

Conflits identiques à la référence : oui (8/8) ; 1 114 / 2 742 / 3 690 / 1 627.

| paire | images D (s) | images E (s) | images E2 (s) | ms/image E | ms/image E2 | workers E / E2 | écartés E (%) | minces | pic Job D → E (Mio) |
|---|---|---|---|---|---|---|---|---|---|
| paire-01 | 139,8 | 23,2 | 44,3 | 20,8 | 39,7 | 12 / 3 | 2,3 | 234 514 / 833 540 | 4 321 → 4 318 |
| paire-02 | 315,1 | 59,7 | 113,5 | 21,8 | 41,4 | 12 / 3 | 3,3 | 349 444 / 1 586 322 | 4 601 → 4 569 |
| paire-03 | 36,8 | 6,2 | 12,0 | 1,7 | 3,3 | 12 / 3 | 3,7 | 963 776 / 1 727 569 | 6 228 → 6 226 |
| paire-04 | 188,9 | 40,4 | 69,8 | 24,8 | 42,9 | 12 / 3 | 4,4 | 114 888 / 751 532 | 3 736 → 3 737 |

Durée totale par paire D → E : 246,9 → 152,0 / 465,5 → 234,9 / 338,9 → 306,9 / 280,7 → 147,3 s. 9 173 images demandées et rendues en E comme en E2, aucune en erreur, aucun plafond ni budget atteint.

`Triangles écartés avant dessin : 2.3 % à 4.4 % selon la paire.` Note honnête : l'élimination retire peu de triangles ; le gain vient du PNG en palette, du contour plus rapide et du parallélisme (E2 à 3 processus est environ 2 fois plus lent que E à 12).

Sorties :
- E contre E2 : `Sorties identiques : oui` (conflits, `bcf-input.json` et PNG : 1 114 / 2 742 / 3 690 / 1 627, 0 pixel d'écart).
- D contre E : `clashes.json` et `bcf-input.json` identiques ; PNG tous différents (attendu : palette et z-buffer), la phrase du rapport est donc « Sorties identiques : non » pour ce couple, sans gap.
- `bcf_check` (hors dépôt) sur les 4 BCF de la série E, tailles 3840x2160 (paires 01, 02, 04) et 800x450 (paire 03) : 4 verdicts vrais, sujets = groupes = conflits.

Moteur : `Moteur de rendu : z-buffer retenu (3 critères tenus).` Ratios images essai/témoin 0,17 / 0,19 / 0,17 / 0,21 ; oracle : z-buffer 0 erreur sur 20 000 échantillons (10 sujets), peintre 1 424 erreurs.

Anonymat : `rapport.py --check` à 0 sur les 8 fichiers, `tests/fs/test_mesures_anonymes.py` 26 verts, aucun chemin ni nom de fichier dans `docs/mesures/phase-9-*`.

## Écarts par rapport au plan

Aucun. Aucun gap bloquant : conflits identiques, E = E2, `clashes.json` et `bcf-input.json` de E = D, verdict z-buffer retenu, aucun job en échec.

## Éléments manuels

- 09-D1 (verify, bloque la publication) : images z-buffer, peintre, série D et phase 7 des 10 sujets de référence côte à côte, dont le dessus de dalle ; vaut aussi pour 08-D1.
- 09-D2 (verify, bloque la publication) : BCF de la série E (paire 01 et paire 03 en 800x450) ouvert dans BIMcollab Zoom, images en palette, A rouge et B bleu.
- 09-D3 (verify, bloque la publication) : aucune fenêtre de console sous la tâche planifiée pendant le rendu en processus, `images_workers` > 1.
- 09-D4 (verify, bloque la publication) : relecture des rapports `phase-9-*` (anonymat, défaut de `render_workers`, décision du moteur).

## Self-Check: PASSED

Huit fichiers `docs/mesures/phase-9-*` présents, commit 62d0f9b présent.
