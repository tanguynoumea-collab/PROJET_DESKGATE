---
phase: 08-triangulation-unique-et-magasin-de-maillages
plan: 02
subsystem: bench
tags: [mesure, frontiere-de-processus, anonymat, campagne]
requires: []
provides:
  - "scripts/bench/sorties.py : comparaison anonyme des sorties de deux campagnes"
  - "comparer.frontiere() : règle fixe de la frontière de processus (4 critères)"
  - "campagne.py mesurer --setting CLE=VALEUR"
  - "rapport.py : preuve de la triangulation unique par paire"
affects: [08-03, 08-04, 08-05, 08-06, 08-07]
tech-stack:
  added: []
  patterns: ["décision produite par une règle écrite avant la mesure", "sorties anonymes : étiquettes et comptes seulement"]
key-files:
  created:
    - scripts/bench/sorties.py
    - tests/fs/test_bench_sorties.py
  modified:
    - scripts/bench/comparer.py
    - scripts/bench/campagne.py
    - scripts/bench/rapport.py
    - scripts/bench/anonymat.py
    - tests/fs/test_bench_comparer.py
    - tests/fs/test_bench_campagne.py
    - tests/fs/test_bench_rapport.py
key-decisions:
  - "Frontière : premier critère en défaut fixe verdict et motif ; valeur absente = indéterminée"
  - "--setting n'écrit que dans runs/<paire>/settings.json, jamais dans runner.toml"
requirements-completed: []
duration: 30min
completed: 2026-12-14
---

# Phase 8 Plan 02 : Outillage de mesure Summary

Outillage écrit avant la mesure : comparaison à l'octet et au pixel des sorties de deux campagnes, règle fixe de la frontière de processus (gain images >= 256 Mio, surcoût <= 5 s, pic <= témoin + 256 Mio, sorties identiques), réglages de capacité imposés par `--setting`, compteurs de la triangulation unique dans les rapports.

## Tâches

1. `sorties.py` + 8 tests `fs` : commit a6eeaf2.
2. `frontiere()`, options `--frontiere` et `--sorties`, section « Frontière de processus de détection (phase 8) » + 8 tests : commit 8743eee.
3. `--setting`, `reglages_imposes`, lignes de compteurs du rapport + 5 tests (dont un de vocabulaire) : commit ad09fd0.

## Deviations from Plan

**1. [Rule 3 - Blocage] Vocabulaire fixe du rapport étendu**
- Les deux nouvelles lignes du rapport emploient 8 mots absents de `VOCABULAIRE_RAPPORT` (doublon, frontière, itérateur, magasin, maillage, objet, passe, surcoût). Sans eux, un rapport de phase 8 ne passerait pas le test de couverture du gabarit.
- Fichier ajouté au périmètre : `scripts/bench/anonymat.py` ; test ajouté `test_vocabulaire_couvre_les_lignes_phase_8`.
- Commit : ad09fd0.

Sinon : plan exécuté tel qu'écrit. Aucun checkpoint, aucun item différé. `src/` et `plugins/` non touchés.

## Known Stubs

Aucun.

## Self-Check: PASSED
