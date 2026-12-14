---
phase: 06-mesure-par-etape
plan: 07
subsystem: docs/mesures
tags: [mesure, reference, rapport, anonymat]
requires: ["06-04", "06-05", "06-06"]
provides:
  - "docs/mesures/reference-v0.1.0.md et .json : référence par étape consommée par les phases 7 et 11"
affects: [07]
tech-stack:
  added: []
  patterns: ["mesure pilotée hors dépôt, rapport généré et vérifié par le générateur"]
key-files:
  created:
    - docs/mesures/reference-v0.1.0.md
    - docs/mesures/reference-v0.1.0.json
  modified: []
key-decisions:
  - "Aucun correctif du générateur nécessaire : rapport.py a rendu le code 0 du premier coup"
metrics:
  tasks: 3
  files: 2
  completed: 2026-12-14
---

# Phase 6 Plan 07 : Mesure de référence v0.1.0 Summary

Mesure de référence prise sur le code du commit 172a558 (prouvé équivalent à v0.1.0), sous plafond relevé de
24 576 Mio et délai de 10 800 s, sur les 4 paires rejouables de ce PC ; rapport anonymisé commité.

## Réalisation

- Tâche 1 (pré-vol) : `equivalence_v010.py` code 0, 4 cas identiques ; inventaire : 4 paires, 0 non rejouable ;
  arbre propre. Mémoire physique libre au lancement : 10,9 Go sur 32 Go (11 061 Mio dans le rapport), minimale
  observée 950 Mio : la pagination a pu gonfler les durées de la paire la plus lourde.
- Tâche 2 (campagne) : lancée le 2026-12-14 à 11:50:32 (+01:00), terminée à 15:00:40, soit environ 3 h 10, code 0.
  Estimation au plan : pire cas 4 x 10 800 s = 12 h pour `mesurer` plus les bancs ; budget 6 h + 2 h ; réel
  environ 3 h 10. `mesurer` : fait 4, non_mesuree 0, coupe_par_budget 0 ; les 4 paires en statut `ok`. `banc` :
  partiel faux (BCF 7 points, replay-1 à 3 et replay-r0 ok). Campagne complète, pas de rapport partiel.
- Tâche 3 : `rapport.py` code 0 ; `--check` sur le .md et le .json code 0 ; `tests/fs/test_mesures_anonymes.py`
  2 passés ; aucun chemin ni `.ifc` dans `docs/mesures`. Rapport : 4 sections de paire (= `jeu.json`), indicateurs
  phases 7 à 10, section des paires non rejouables.
- Commit de la tâche 3 : d8d9acb.

## Indicateurs clés

- Durée totale : paire-01 733,6 s ; paire-02 1515 s ; paire-03 1249,9 s ; paire-04 1009,8 s.
- Part ouverture + sélection + triangulation (seuil 40 %) : 40,7 / 26,1 / 40,8 / 27,2 % ; global 32,8 %.
- Images : 3376 ; 588,28 ms par image (dessin 33,2 %, PNG 18 %, projection 41,6 %).
- BCF par sujet : 57,5 / 50,9 / 39,9 / 39,4 ms selon la paire ; banc 25,6 ms/sujet (linéaire, exposant 0,91).
- Banc de rejeu : un sujet par conflit fait passer `images` de 327 s à 3031 s et `bcf_write` de 18,6 s à 130 s.

## Deviations from Plan

Aucune : plan exécuté tel qu'écrit.

## Différable

06-D1 (relecture humaine du rapport, kind verify, bloque la publication seulement) : à inscrire dans la file
`06-HUMAN-UAT.md` par le mod `argos` (non écrite ici).

## Known Stubs

Aucun.

## Self-Check: PASSED

Rapport .md et .json présents, commit d8d9acb présent.
