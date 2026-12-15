---
phase: 11-chaine-a-l-echelle-et-preuve-sur-jeu-de-reference
plan: 02
subsystem: bench
tags: [bench, sorties, bcf, contrat-pipeline]
requires: []
provides:
  - "sorties.py : contenu du BCF comparé par entrée (--comparer)"
  - "sorties.py : contrôle --contrat des règles de lecture du pipeline"
affects: [11-06, 11-07]
tech-stack:
  added: []
  patterns: ["zipfile + xml.etree, aucun import de bcf", "sorties en comptes seulement"]
key-files:
  created: []
  modified:
    - scripts/bench/sorties.py
    - tests/fs/test_bench_sorties.py
key-decisions:
  - "Le BCF se compare par noms et octets des entrées, jamais à l'octet du zip"
  - "Règles du pipeline réécrites dans sorties.py, rien d'importé"
requirements-completed: []
duration: 25min
completed: 2026-12-15
---

# Phase 11 Plan 02 : Contenu BCF et contrat du pipeline Summary

`sorties.py` compare le contenu de `conflits.bcf` entrée par entrée et contrôle, avec `--contrat`, les règles de lecture du pipeline sur les sorties réelles, en comptes seulement.

## Réalisé

- Tâche 1 (a43bcbc) : `contenu_bcf()`, trois clés ajoutées par paire (`bcf_contenu_identique`, `bcf_entrees`, `bcf_entrees_differentes`), colonne « BCF identique (contenu) », `_pair_identique` étendu. Clés existantes inchangées. 3 tests.
- Tâche 2 (cd54628) : `controle_contrat()`, `contrat_campagne()`, option `--contrat` (utilisable sans `--comparer`), section « Contrat du pipeline », clé JSON `contrats`. 11 tests.

## Écarts au plan

- [Règle 1 - Bug] Erreur pyright préexistante (`__doc__` optionnel dans `main`), corrigée au passage.
- Contrôle sur la règle 1 : un drapeau de troncature absent (et non seulement vrai) compte comme écart.

## Intervention humaine

Aucune : pas de checkpoint, pas d'item différé.

## Vérification

22 tests de `tests/fs/test_bench_sorties.py` verts, `tests/architecture` vert, ruff (check et format) et pyright à 0 erreur. Aucun import `bcf` ni `deskgate_bcf` dans `sorties.py`. Exigences : aucune cochée (contribution à COMP-01 et PERF-05 tracée dans le plan).

## Known Stubs

Aucun.
