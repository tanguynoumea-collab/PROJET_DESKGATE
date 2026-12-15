---
phase: 11-chaine-a-l-echelle-et-preuve-sur-jeu-de-reference
plan: 05
subsystem: bench
tags: [campagne, inventaire, rattachement, bench]
requires: []
provides:
  - "campagne.py inventaire --source / --toutes-paires / --depot répétable"
affects: [11-07]
tech-stack:
  added: []
  patterns: ["rattachement des maquettes par nom de fichier, jamais deviné"]
key-files:
  created: []
  modified:
    - scripts/bench/campagne.py
    - tests/fs/test_bench_campagne.py
    - scripts/bench/README.md
key-decisions:
  - "Une maquette introuvable, ambiguë (même nom, tailles différentes) ou une tâche sans ifc_b = paire non rejouable"
  - "Sortie standard du mode --travail inchangée (sans clé ambigues) pour garder les tests existants intacts"
duration: court
completed: 2026-12-15
---

# Phase 11 Plan 05 : inventaire depuis des fichiers de tâche extérieurs

`campagne.py inventaire --source` transforme des fichiers de tâche `ifc.clash` d'un autre PC en `jeu.json` local, en rattachant chaque maquette par son nom dans un ou plusieurs `--depot` (ordre = priorité), avec `--toutes-paires` pour lever le filtre sur la maquette la plus lourde.

PERF-06 : préparée, non fermée (11-07). Aucune exigence cochée par ce plan.

## Commits

- d473d09 : feat(11-05) inventaire des paires depuis des fichiers de tâche extérieurs
- 0fdd7d4 : docs(11-05) inventaire --source dans le README des bancs

## Réalisé

- Options `--source` (exclusive avec `--travail`), `--toutes-paires`, `--depot` répétable ; `--bcf-exe` requis avec `--source` (code 2).
- `rattacher()`, `nom_de_base()`, index des dépôts construit une fois ; premier dépôt qui contient le nom l'emporte ; copies de même taille : chemin lexical minimal.
- `jeu.json` : `ambigues` et `chemins_origine` (mode `--source`) ; `interdits.txt` enrichi des noms et dossiers d'origine.
- 12 tests `-k source` (fichiers de tâche et dépôts factices), 26 tests dans le fichier, mode `--travail` inchangé.
- README : sous-section dédiée, gabarits sans chemin réel.

## Deviations from Plan

**1. [Écart mineur] stdout du mode --travail**
- Le plan demandait d'y ajouter `"ambigues": 0`, mais un test existant compare la sortie exacte et devait rester inchangé. La clé `ambigues` n'apparaît donc qu'en mode `--source`.

**2. [Ajout] test_source_trois_paires** : un test de plus que prévu (12 au lieu de 11) pour couvrir le cas des trois paires du plan (styles Windows et POSIX, auto).

**3. [Choix] tâche source sans ifc_b** : comptée non rejouable, comme dans le mode `--travail`.

## Known Stubs

Aucun.

## Self-Check: PASSED
