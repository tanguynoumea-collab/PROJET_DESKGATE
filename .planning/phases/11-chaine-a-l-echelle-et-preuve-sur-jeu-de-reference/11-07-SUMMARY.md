---
phase: 11-chaine-a-l-echelle-et-preuve-sur-jeu-de-reference
plan: 07
subsystem: bench
tags: [preuve, perf-06, un_fichier, jeu-auteur]
requires: ["11-01", "11-02", "11-05", "11-06"]
provides:
  - "Paires à un seul fichier rejouables dans le banc (kind un_fichier)"
  - "Rapports docs/mesures/phase-11-{jeu,contrat,preuve}-auteur"
affects: []
tech-stack:
  added: []
  patterns: ["verdict produit par la règle fixe de comparer.py, aucune relance"]
key-files:
  created:
    - docs/mesures/phase-11-jeu-auteur.md
    - docs/mesures/phase-11-jeu-auteur.json
    - docs/mesures/phase-11-contrat-auteur.md
    - docs/mesures/phase-11-contrat-auteur.json
    - docs/mesures/phase-11-preuve-auteur.md
    - docs/mesures/phase-11-preuve-auteur.json
  modified:
    - scripts/bench/campagne.py
    - scripts/bench/README.md
    - tests/fs/test_bench_campagne.py
    - tests/fs/test_bench_rapport.py
    - tests/fs/test_bench_sorties.py
    - tests/fs/test_bench_comparer.py
key-decisions:
  - "[Phase 11]: Preuve PERF-06 (jeu-auteur) : tenu (10 paire(s) mesurée(s) sous 8 192 Mio et 3 600 s ; pic maximal 6227 Mio ; durée maximale 427 s) — portée : cas B : jeu de l'auteur, 10 paires sur 3 maquettes (CVC multi-lots, ARC, façade), pas les 18 paires du run terrain ; lots SAN, SPK, ELE non couverts ; preuve valable pour max_parallel_jobs = 1 — règle fixe de comparer.py, docs/mesures/phase-11-preuve-auteur.md"
  - "[Phase 11]: Contrat du pipeline (jeu-auteur) : respecté (10 paire(s) contrôlée(s))"
metrics:
  completed: 2026-12-15
---

# Phase 11 Plan 07 : preuve PERF-06 sur le jeu de l'auteur

Les fichiers du testeur étant indisponibles, la preuve PERF-06 est faite sur 10 paires des maquettes de l'auteur (cas B) : verdict « tenu », contrat « respecté ». Ce n'est pas le jeu des 18 paires du run terrain.

## Commits

- f218347 : feat(11-07) paires à un seul fichier rejouables dans le banc (tâche 1)
- 9a9448a : docs(11-07) preuve PERF-06 sur le jeu de l'auteur (tâche 4)

## Tâche 1

Une tâche sans `ifc_b` est rejouable (kind `un_fichier`) en `--travail` et en `--source` ; la clé de dédoublonnage porte `include_openings`. Gate : 1591 réussis, 2 ignorés ; ruff et pyright à 0. Plugin et `src/deskgate` inchangés.

## Tâche 2 : cas et inventaire

- Cas B (réponse de l'auteur : téléchargement refusé), `cas.json` = B. 3 maquettes (CVC multi-lots, ARC, ancienne façade).
- 10 fichiers de tâche écrits, 0 doublon, `jeu.json` : 10 paires, 0 non rejouable.
- Par kind : 7 `deux_fichiers`, 2 `un_fichier`, 1 `auto`.
- `snapshot_size` et `threads` hérités du jeu (settings de la paire de référence de 11-06), aucun `--setting`.

| Paire | Lots et type |
|---|---|
| paire-01 | CVC (isolants) × ARC |
| paire-02 | VEN × ARC |
| paire-03 | CVC × ARC |
| paire-04 | HYD × ARC |
| paire-05 | HYD × façade |
| paire-06 | VEN × façade |
| paire-07 | HYD × HYD (un_fichier) |
| paire-08 | HYD × VEN (auto) |
| paire-09 | VEN × VEN (un_fichier) |
| paire-10 | ARC × façade |

## Tâche 3 : mesure (jouée par l'orchestrateur)

- Mémoire libre au départ : 9 626 144 Kio (après attente du seuil 9 437 184 ; première lecture 8 699 060).
- Début 09:22:07, fin 09:51:41 (environ 29 min 34 s), code de sortie 0, aucune relance.
- `params_imposes` = `{group_radius: 0}`, `reglages_imposes` vide, `non_mesuree` et `coupe_par_budget` vides. 10 runs `ok`.

| Paire | Statut | total_s | peak_job_mb | bcf_topics | Étape la plus longue |
|---|---|---|---|---|---|
| paire-01 | mesurée | 324.1 | 4591 | 2742 | images (103.9 s) |
| paire-02 | mesurée | 189.6 | 3743 | 1627 | images (56.7 s) |
| paire-03 | mesurée | 427.0 | 6227 | 3690 | triangulate_a (175.4 s) |
| paire-04 | mesurée | 170.9 | 4319 | 1114 | triangulate_conflicts (38.8 s) |
| paire-05 | mesurée | 64.2 | 3686 | 0 | triangulate_a (33.8 s) |
| paire-06 | mesurée | 56.2 | 3193 | 9 | triangulate_a (24.5 s) |
| paire-07 | mesurée | 230.8 | 3941 | 1454 | triangulate_conflicts (149.1 s) |
| paire-08 | mesurée | 80.3 | 3874 | 9 | triangulate_a (26.7 s) |
| paire-09 | mesurée | 84.1 | 3193 | 1080 | triangulate_a (21.5 s) |
| paire-10 | mesurée | 129.0 | 1865 | 1696 | images (78.0 s) |

Donnée : paire-05 (HYD × façade) n'a aucun sujet ; la façade est une version plus ancienne du même bâtiment.

## Tâche 4 : rapports et verdicts

- Preuve : « Preuve PERF-06 (jeu-auteur) : tenu (10 paire(s) mesurée(s) sous 8 192 Mio et 3 600 s ; pic maximal 6227 Mio ; durée maximale 427 s). »
- Contrat : « Contrat du pipeline (jeu-auteur) : respecté (10 paire(s) contrôlée(s)). »
- Anonymat : `--check` à 0 sur les six fichiers, aucun chemin ni `.ifc` ni `/data/`, `test_mesures_anonymes.py` : 52 réussis.

## Deviations from Plan

**1. [Décision de l'orchestrateur] `--param group_radius=0` à la mesure.** Une paire = un sujet par conflit (défaut livré de la v0.2, cible du pipeline) ; les tâches du jeu portaient l'ancienne valeur 2. C'est la configuration la plus exigeante ; elle sort donc de « aucun `--param` » prévu à la tâche 3.

**2. [Rule 3 - Blocage] Titre des rapports.** Le titre prévu (portée T) contenait deux mots génériques (noms de dossiers du PC) qui sont des termes interdits : le générateur a refusé (code 3, 4 termes). Le titre a été reformulé (« modèles », « run du testeur » au lieu des deux mots) ; générateurs, règle et rapports intacts. Rapports relancés une fois avec le titre corrigé (aucune mesure relancée).

## Exigences

- PERF-06 : à cocher (verdict « tenu », portée consignée : cas B, 10 paires sur 3 maquettes, pas les 18 paires du run terrain ; lots SAN, SPK, ELE non couverts ; valable pour `max_parallel_jobs = 1`).

## Différé

- 11-D2 : preuve PERF-06 sur les lots SAN, SPK et ELE si leurs maquettes arrivent un jour (`blocks: none`).
- 11-D1 couvre désormais `phase-11-*-auteur.*` à la place des rapports `*-18` prévus.

## Self-Check: PASSED

Six rapports présents, commits f218347 et 9a9448a présents.
