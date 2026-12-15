---
phase: 10-execution-parallele-et-geometrie-partagee
plan: 10
subsystem: bench
tags: [exe-01, execution-parallele, regle-fixe, banc]
requires: [10-01]
provides:
  - "parallele.regle : règle fixe EXE-01 (critères a à d, tolérance de makespan 1,10), phrases générées"
  - "parallele.py mesurer : pilote d'un vrai runner isolé par scénario P<N>, soumission simultanée"
  - "parallele.py rapport : rapport anonyme .md/.json, série témoin sans cache hors règle"
affects: [10-11]
tech-stack:
  added: []
  patterns: ["règle de décision commitée avant la mesure", "gardes machine : pré-vol, chien de garde par PID, budget de temps"]
key-files:
  created:
    - scripts/bench/parallele.py
    - tests/fs/test_bench_parallele.py
    - tests/e2e/test_bench_parallele_e2e.py
key-decisions:
  - "Règle EXE-01 figée avant toute mesure : plus petit N valide dont le makespan est au plus 1,10 fois le meilleur valide"
  - "Le banc a son propre dossier de données, nom d'instance, port et jeton, sous --out : rien de l'auteur n'est lu"
  - "Pic par tâche lu dans les étapes de summary.timings (le runner n'expose pas le pic du Job)"
requirements-completed: [EXE-01]
duration: 40 min
completed: 2026-12-15
---

# Phase 10 Plan 10 : règle EXE-01 et banc parallèle Summary

La règle du nombre de tâches en parallèle (validité a à d, P1 de référence, plus petit N dans 10 % du meilleur makespan) est commitée dans `scripts/bench/parallele.py` avant toute mesure, avec le pilote `mesurer` (vrai `deskgate serve` isolé, paires soumises ensemble, rappels reçus localement, mémoire machine à 2 Hz) et le rapport anonyme.

## Commits

- `67e3a1b` feat(10-10): règle fixe du nombre de tâches en parallèle
- `2f91ba9` feat(10-10): pilote des scénarios parallèles

## Tests

- 15 tests `fs` : règle (plus petit N, mémoire physique, memory_limit, conflits, commit, P1 invalide, non mesuré et interrompu), `runner_toml` validé par `parse_config`, conversion des chemins, rapport anonyme (code 3 sur terme interdit), série sans cache, pré-vol, chien de garde, `taskkill`, budget de temps.
- 1 test e2e : deux scénarios (N = 1 et 2) avec un faux plugin sur un vrai runner ; deux tâches `succeeded`, deux rappels, aucun runner vivant après coup, rapport code 0.
- Aucune mesure réelle lancée.

## Deviations from Plan

- [Rule 1 - Bug] pyright signalait `__doc__` possiblement `None` dans le parseur : `(__doc__ or "")`.
- Nom de mutex du banc préfixé `Local\` (`Local\DeskgateBanc-p<N>-<pid>`), comme les tests e2e du dépôt.

## Known Stubs

Aucun.
