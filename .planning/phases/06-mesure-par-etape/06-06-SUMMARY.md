---
phase: 06-mesure-par-etape
plan: 06
subsystem: scripts/bench
tags: [campagne, rapport, anonymat, mesure]
requires: ["06-01", "06-02", "06-03"]
provides:
  - "scripts/bench/campagne.py : inventaire, mesurer (budget, reprise), banc (BCF, rejeu 3 passes, rayon nul)"
  - "scripts/bench/anonymat.py : règle d'anonymat unique (mot entier, vocabulaire du rapport)"
  - "scripts/bench/rapport.py : rapport Markdown et JSON anonymisé, mode --check, refus code 3"
  - "tests/fs/test_mesures_anonymes.py : garde permanente de docs/mesures"
affects: [06-07]
tech-stack:
  added: []
  patterns: ["règle d'anonymat chargée par importlib, partagée par deux scripts", "reprise par run.json"]
key-files:
  created:
    - scripts/bench/anonymat.py
    - scripts/bench/campagne.py
    - scripts/bench/rapport.py
    - tests/fs/test_bench_campagne.py
    - tests/fs/test_bench_rapport.py
    - tests/fs/test_mesures_anonymes.py
  modified:
    - scripts/bench/README.md
key-decisions:
  - "Comparaison des interdits par mot entier (lookarounds \\w), jamais par sous-chaîne ; filtre unique clean_terms appliqué aussi dans check_denied"
  - "Tri des paires sur la taille en octets (pas sur size_mb arrondi) pour un ordre stable"
  - "Étape fatale d'un run tué : dernier begin sans end, durée partielle jusqu'à t_wall_end de run.json"
metrics:
  tasks: 2
  files: 7
  completed: 2026-12-14
---

# Phase 6 Plan 06 : Campagne de référence et rapport anonymisé Summary

Outillage de la mesure de référence : inventaire des paires rejouables relues dans les `input.json` existants,
mesure sous plafond relevé avec budget et reprise, bancs, et rapport Markdown/JSON anonymisé par construction qui
refuse de s'écrire si un terme interdit ou un chemin y apparaît.

## Réalisation

- `anonymat.py` : `GENERIQUES`, `VOCABULAIRE_RAPPORT`, `MIN_LEN = 4`, `load_terms`, `clean_terms`, `check_denied`.
- `campagne.py` : `inventaire` (déterministe, `jeu.json` + `interdits.txt` dérivés de l'en-tête IFC, des
  paramètres et des sélecteurs), `mesurer` (24 576 Mio, 10 800 s, budget, `campagne-etat.json`,
  `coupe_par_budget`), `banc` (BCF, rejeu 3 passes, passe rayon nul, `choix.json`).
- `rapport.py` : tableau du jeu, étapes par paire (CPU/durée, commit de fin, pic, exact/minorant, pic pilote,
  aveugle), étape fatale nommée, banc de rejeu (médianes), coût BCF, indicateurs du conseil (seuil 40 %), bandeau
  partiel ; le message d'erreur d'un résultat n'est jamais recopié.
- Tests : 5 (campagne), 13 (rapport, dont 3 cas de chemin), garde `docs/mesures` (saute à vide). Suite
  fs + architecture : 47 passés, ruff et pyright propres sur tout le dépôt.
- Commits : 52a7f48 (tâche 1), b4afcb0 (tâche 2).

## Deviations from Plan

**1. [Rule 1 - Bug] Séparateurs de jetons et jetons numériques**
- `SEPARATORS` initial ne coupait pas sur `_` et `2026-01-01` passait pour un terme ; corrigé (découpe sur tout
  non alphanumérique, un terme doit contenir une lettre).

**2. [Rule 1 - Bug] Tri des paires**
- Le tri sur `size_mb` arrondi donnait des égalités ; tri sur la taille en octets.

**3. [Rule 1 - Bug] Part des images**
- Une étape `images` interrompue (sans compteurs) faussait le temps par image ; comptée seulement si les
  compteurs existent.

Sinon : plan exécuté tel qu'écrit. `replay_post.py` et `equivalence_v010.py` (plan 06-05) ne sont pas encore
livrés : la campagne les appelle par chemin, le README les documente.

## Known Stubs

Aucun.

## Self-Check: PASSED

Fichiers présents, commits 52a7f48 et b4afcb0 présents.
