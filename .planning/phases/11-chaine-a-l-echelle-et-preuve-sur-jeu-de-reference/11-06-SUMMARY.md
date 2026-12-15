---
phase: 11-chaine-a-l-echelle-et-preuve-sur-jeu-de-reference
plan: 06
subsystem: bench
tags: [mesure, perf-05, perf-06, comp-01, mes-03, bilan-final]
requires: ["11-01", "11-02", "11-03", "11-04", "11-05"]
provides:
  - "Séries H2 et H0 des 4 paires rejouables, banc BCF jusqu'à 29 520 sujets"
  - "Rapports docs/mesures/phase-11-{serie-h2,serie-h0,sorties,final}"
affects: [11-07]
tech-stack:
  added: []
  patterns: ["verdicts produits par les règles fixes de comparer.py, aucune relance"]
key-files:
  created:
    - docs/mesures/phase-11-serie-h2.md
    - docs/mesures/phase-11-serie-h2.json
    - docs/mesures/phase-11-serie-h0.md
    - docs/mesures/phase-11-serie-h0.json
    - docs/mesures/phase-11-sorties.md
    - docs/mesures/phase-11-sorties.json
    - docs/mesures/phase-11-final.md
    - docs/mesures/phase-11-final.json
  modified:
    - scripts/bench/README.md
key-decisions:
  - "[Phase 11]: Échelle PERF-05 (serie-h0) : tenu (2 critères tenus (2 paire(s) d'au moins 2 000 sujets ; étape la plus longue : triangulate_conflicts ; exposant du banc BCF 0.92)) — règle fixe de comparer.py, docs/mesures/phase-11-final.md"
  - "[Phase 11]: Preuve PERF-06 sur le jeu rejouable (serie-h0 et serie-h2) : tenu, 4 paires sous 8 192 Mio et 3 600 s (H2 : pic 6214 Mio, 295.6 s ; H0 : pic 6224 Mio, 342.4 s) — PERF-06 reste ouverte jusqu'à 11-07"
  - "[Phase 11]: Bilan final (serie-h2) : durée du jeu 4508.2 s → 759.6 s (83.2 %), pic maximal 8715 → 6214 Mio, paires au-delà de 8 192 Mio : 3 avant, 0 après"
  - "[Phase 11]: Bilan final (serie-h0) : durée du jeu 4508.2 s → 924.9 s (79.5 %), pic maximal 8715 → 6224 Mio, paires au-delà de 8 192 Mio : 3 avant, 0 après"
  - "[Phase 11]: parallélisme non rejoué (mémoire libre insuffisante, 10-D1) ; preuve valable pour max_parallel_jobs = 1"
metrics:
  completed: 2026-12-15
---

# Phase 11 Plan 06 : mesure finale sur le jeu rejouable

Les 4 paires rejouables sont mesurées avec le code livré (défauts, sans `--setting`) en H2 (rayon 2) et H0 (rayon 0, défaut livré) sous 8 192 Mio et 3 600 s ; tous les verdicts produits par les règles fixes sont favorables et aucun gap bloquant n'est ouvert.

## Commits

- 3a22253 : docs(11-06) protocole de mesure de la phase 11 (tâche 1)
- d0e830b : docs(11-06) mesure finale et bilan contre la référence v0.1.0 (tâche 3)

## Tâche 1 : pré-vol

- Code mesuré : HEAD f5f580712eda366c2c85610e54e981e840041b02 ; trois commits `feat(11-01)` et `perf(11-03)` présents avant la mesure.
- Gate avant mesure : 1572 réussis, 2 ignorés (9 min 37 s) ; ruff et pyright à 0.
- Contrôles « code éditable mesuré » : `deskgate_bim` chargé depuis `plugins/bim/src`, `deskgate_bcf` depuis `plugins/bim/bcf/src` : OK.
- Mémoire libre : 10 673 936 Kio au départ, 10 354 640 Kio juste avant la tâche 2 (seuil 9 437 184 respecté).

## Tâche 2 : séries (jouées par l'orchestrateur, trois étapes, code 0 chacune)

- Début 07:34:33 ; H2 fini 07:47:18 (12 min 45 s) ; H0 fini 08:02:48 (15 min 30 s) ; banc BCF fini 08:07:42 (4 min 54 s). Total environ 33 min.
- Vérifié sur disque : `params_imposes` `{"group_radius": 2}` (H2) et `{"group_radius": 0}` (H0), `reglages_imposes` vide, `non_mesuree` vide ; 8 runs `ok` avec `stages.jsonl` non vide.
- Sujets BCF par paire (H0) : 1114 / 2742 / 3690 / 1627 ; `paire-03` est bien la plus grande, le banc a tourné sur son entrée.
- Banc BCF (5 points, tous `ok`) : ms par sujet 2.11 (1 000), 1.729 (3 690), 1.664 (7 380), 1.634 (14 760), 1.623 (29 520) ; exposant 0.9235, non superlinéaire.

## Tâche 3 : chiffres par paire (secondes, issus des rapports)

| série / paire | statut | total | pic Job (Mio) | sujets BCF | titles | titles_spatial_s | bcf_doc | triangulate_conflicts | images | bcf_write | étape la plus longue post-traitement |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H2 paire-01 | ok | 134.3 | n/c (max 6214) | 152 | 0.23 | n/c | 0.01 | 46.12 | 5.98 | 1.77 | triangulate_conflicts |
| H2 paire-02 | ok | 212.3 | n/c | 520 | 0.40 | n/c | 0.01 | 73.06 | 16.77 | 3.33 | triangulate_conflicts |
| H2 paire-03 | ok | 296.5 | n/c | 526 | 0.42 | n/c | 0.01 | 69.08 | 2.31 | 3.03 | triangulate_conflicts |
| H2 paire-04 | ok | 119.9 | n/c | 490 | 0.38 | n/c | 0.01 | 23.65 | 15.92 | 3.15 | images |
| H0 paire-01 | ok | 159.1 | 4321 | 1114 | 0.23 | 0 | 0.01 | 45.27 | 23.51 | 6.79 | triangulate_conflicts |
| H0 paire-02 | ok | 276.2 | 4581 | 2742 | 0.82 | 0.2 | 0.03 | 74.55 | 56.17 | 14.86 | triangulate_conflicts |
| H0 paire-03 | ok | 342.4 | 6224 | 3690 | 0.59 | 0.1 | 0.04 | 74.53 | 5.99 | 13.87 | triangulate_conflicts |
| H0 paire-04 | ok | 147.3 | 3741 | 1627 | 0.35 | 0.1 | 0.02 | 24.12 | 34.60 | 8.62 | images |

(n/c : non recopié ici ; H2 est dans `phase-11-serie-h2.md`. Les durées d'étapes sont celles des rapports ; les durées de run de la tâche 2 incluent le surcoût hors étapes.)

Sorties (`sorties.py`) : « Sorties identiques : oui (4 paire(s) comparée(s)) » pour F → H0 (conflits, `bcf-input.json`, contenu BCF identiques ; PNG 1114 / 2742 / 3690 / 1627 identiques, 0 différent). « Contrat du pipeline (serie-h0) : respecté (4 paire(s) contrôlée(s)). » et « Contrat du pipeline (serie-h2) : respecté (4 paire(s) contrôlée(s)). »

Verdicts :
- Échelle PERF-05 (serie-h0) : tenu.
- Preuve PERF-06 (serie-h2) : tenu ; (serie-h0) : tenu.
- Parallélisme : non mesuré dans cette mesure ; preuve valable pour `max_parallel_jobs = 1`.

Gate complet : 1580 réussis / 2 ignorés (hors e2e, 9 min 23 s) ; e2e 35 réussis ; ruff check, ruff format et pyright sans erreur ; tests obligatoires nommés 138 réussis / 1 ignoré (lien symbolique sans privilège, déjà connu).

## Deviations from Plan

Aucune écart de code. Notes :
- Le rapport indique le commit 3a22253 (HEAD au lancement du rapport, qui n'ajoute que le README) ; le code mesuré est inchangé depuis f5f5807.
- Le garde `grep -cE "[0-9a-f]{64}"` trouve 1 occurrence dans chaque rapport de série : l'empreinte de `uv.lock` (même ligne que dans le rapport de la phase 10), pas une fuite ; `rapport.py --check` et `test_mesures_anonymes.py` (46 réussis) sont verts.
- Un « Aucun chemin absolu » : le SUMMARY n'en contient aucun.

## Gaps bloquants

Aucun : PERF-05 tenu, contrat respecté, sorties H0 = F, PERF-06 tenu sur le jeu rejouable.

## Exigences

- PERF-05 : à cocher
- COMP-01 : à cocher (deux contrats respectés ; tests de 11-04 verts dans le gate complet)
- MES-03 : à cocher (`phase-11-final.md` porte le bilan des deux séries)
- PERF-06 : verdict du jeu rejouable consigné (tenu en H2 et H0), fermeture en 11-07

Aucun `requirements mark-complete` lancé.

## Différé

- 11-D1 : relecture des rapports de la phase 11 (anonymat, verdicts, bilan) ; retient la publication.

## Self-Check: PASSED

Huit fichiers `docs/mesures/phase-11-*` présents, commits 3a22253 et d0e830b présents.
