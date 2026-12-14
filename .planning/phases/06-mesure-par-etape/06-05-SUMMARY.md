---
phase: 06-mesure-par-etape
plan: 05
subsystem: plugins/bim, scripts/bench
tags: [rejeu, equivalence, mesure, v0.1.0]
requires: ["06-02", "06-04"]
provides:
  - "plugins/bim/bench/replay_post.py : rejeu du seul post-traitement, mesuré, rayon de regroupement imposable"
  - "scripts/bench/equivalence_v010.py : preuve d'équivalence HEAD contre le tag v0.1.0"
affects: [06-07]
tech-stack:
  added: []
  patterns: ["banc non packagé exécuté par l'interpréteur de l'env du plugin", "masquage du paquet installé par sys_path"]
key-files:
  created:
    - plugins/bim/bench/replay_post.py
    - plugins/bim/tests/test_bench_replay.py
    - scripts/bench/equivalence_v010.py
  modified: []
key-decisions:
  - "Le rejeu appelle clash.postprocess (même fonction que le job) : aucun code de détection ni de post-traitement recopié"
metrics:
  tasks: 2
  files: 3
  completed: 2026-12-14
---

# Phase 6 Plan 05 : Banc de rejeu et équivalence avec v0.1.0 Summary

Un banc rejoue le seul post-traitement d'un job depuis son dossier (`input.json`, `clashes.json`) et les IFC, avec
la même fonction `postprocess` que le job réel ; une preuve montre que le code mesuré se comporte comme v0.1.0.

## Réalisation

- `replay_post.py` (fa30e8d) : étapes `open`, `regroup`, puis celles de `postprocess` ; `--group-radius`
  imposable (0 = un sujet par conflit) ; `timings.json` écrit même en cas d'erreur ; `--out` vide ou absent
  (code 2 sinon) ; dossier source jamais modifié.
- `test_bench_replay.py` : 4 tests passés (fidélité octet à octet de `bcf-input.json` et des PNG, étapes sans
  détection, `cinq_gaines` 1 sujet puis 5 avec rayon 0, `--out` non vide refusé).
- `equivalence_v010.py` (502d8fc) : extraction du tag par `git archive`, quatre scènes, deux runs par cas sous le
  pilote (`head` et `tag` via `--sys-path`), comparaison de `clashes.json`, `bcf-input.json`, images, membres du
  BCF, `data` et `summary` (seul écart permis : `timings`).

## Résultat de l'équivalence (exécution réelle, code 0)

Tag v0.1.0, HEAD fa30e8d. Les quatre cas sont `identique: true`, sans différence :

| Cas | Conflits | Sujets BCF |
|-----|----------|------------|
| mur_gaine | 1 | 1 |
| cinq_gaines_r3 | 5 | 3 |
| contexte | 1 | 1 |
| mille_r4 | 1024 | 47 |

Le run `tag` ne porte aucune clé `timings` : les sources du tag ont bien masqué le paquet installé.

## Vérification

Suite BIM (`-m "bim or unit"`) : 159 passés ; architecture : 29 passés ; ruff check et format, pyright propres.
`plugins/bim/pyproject.toml` inchangé.

## Deviations from Plan

None - plan exécuté tel qu'écrit.

## Known Stubs

Aucun.

## Self-Check: PASSED

Fichiers présents, commits fa30e8d et 502d8fc présents.
