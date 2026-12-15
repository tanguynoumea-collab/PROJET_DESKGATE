---
phase: 11-chaine-a-l-echelle-et-preuve-sur-jeu-de-reference
plan: 04
subsystem: plugin-bim
tags: [compatibilite, mesure, contrat-consommateur, readme]
requires: []
provides:
  - compteur additif summary.timings.counters.titles_spatial_s
  - garde de compatibilité v0.1.0 sur les clés imbriquées
  - test de contrat consommateur (règles de lecture du pipeline, rappel n8n)
  - section README « Compatibilité v0.1.0 → v0.2 »
affects: [11-06, 12]
tech-stack:
  added: []
  patterns: [règles de lecture réécrites en test, jamais importées]
key-files:
  created:
    - plugins/bim/tests/test_contrat_consommateur.py
  modified:
    - plugins/bim/src/deskgate_bim/spatial.py
    - plugins/bim/src/deskgate_bim/clash.py
    - plugins/bim/tests/test_clash_timings.py
    - plugins/bim/README.md
key-decisions:
  - "titles_spatial_s existe dès que l'étape titles tourne (valeur 0.0 initiale), absent sans BCF"
  - "context_unavailable n'est plus produit depuis le BCF à un point de vue : documenté comme retrait d'un cas, code réservé"
requirements-completed: []
contributes_to: [COMP-01, PERF-05]
duration: ~35 min
completed: 2026-12-15
---

# Phase 11 Plan 04 : Compatibilité v0.1.0 et références spatiales mesurées

Compteur `titles_spatial_s` (étages, bâtiment, en-têtes de fichier), garde de compatibilité étendue aux clés imbriquées, contrat consommateur sur de vrais jobs et section README de compatibilité.

## Commits

- `3d0fb92` feat(11-04) : compteur `titles_spatial_s` (`topic_titles(..., on_spatial=)`, chronométrage de `project_refs` dans `prepare_post`)
- `458ed88` test(11-04) : contrat consommateur et compatibilité v0.1.0 imbriquée
- `9b2affc` docs(11-04) : section « Compatibilité v0.1.0 → v0.2 » et liste complète des compteurs

## Constantes v0.1.0 relevées (par `git show v0.1.0`)

- Groupe : `id`, `centre`, `count`, `clashes`.
- Conflit : `a_global_id`, `b_global_id`, `a_ifc_class`, `b_ifc_class`, `a_name`, `b_name`, `type`, `p1`, `p2`, `distance`.
- `counts` : `selection_a`, `selection_b`, `clashes`, `returned`, `groups`, `openings_excluded`.
- Codes d'avertissement : `clashes_truncated`, `data_pairs_omitted`, `data_groups_omitted`, `mapping_missing`, `naming_incomplete`, `naming_unavailable`, `snapshots_unavailable`, `selection_a_empty`, `selection_b_empty`, `context_unavailable`, `bcf_skipped_no_clash`.

## Tests

- Nouveaux : `test_compteur_spatial_enfant`, `test_compteur_spatial_sans_bcf`, `test_codes_avertissement_v010_documentes`, 5 tests de contrat (job réel, regroupé, data allégé, mode enfant, rappel n8n), `test_readme_compatibilite`.
- Étendus : `test_compteurs`, `test_compat_v010` (clés imbriquées sur `data` et `clashes.json`).

## Deviations from Plan

**1. [Rule 1 - Documentation] `context_unavailable` absent du README actuel**
- **Found during:** tâche 2 (`test_codes_avertissement_v010_documentes` rouge)
- **Issue:** le code est un code v0.1.0 que le plugin ne produit plus (point de vue « contexte » supprimé), donc retiré de la liste du README sans trace.
- **Fix:** ligne dédiée dans le tableau de compatibilité (« n'est plus produit ; le code reste réservé »), ce qui satisfait le test. Aucun champ retiré du résumé.
- **Files modified:** plugins/bim/README.md
- **Commit:** 9b2affc

**2. [Rule 3 - Lint] Analyse XML du test**
- `ET.fromstring` signalé S314 par ruff ; enveloppé dans `xml_local` avec `noqa` (BCF produit par le test lui-même).

Note : le commit de tâche 2 contient `test_readme_compatibilite`, rouge jusqu'au commit de tâche 3 (transitoire, état final vert).

## Known Stubs

Aucun.

## Self-Check: PASSED

Fichiers et commits présents ; `ruff check`, `ruff format --check`, `pyright` à 0 erreur ; suite complète vérifiée (voir rapport).
