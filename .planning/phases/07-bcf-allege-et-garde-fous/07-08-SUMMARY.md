---
phase: 07-bcf-allege-et-garde-fous
plan: 08
subsystem: mesure
tags: [mesure, campagne, comparatif, bcf_check, anonymat]
requires:
  - phase: 07-bcf-allege-et-garde-fous
    provides: campagne.py --param, comparer.py, bcf_check, libération mémoire
provides:
  - "docs/mesures/phase-7-serie-a, phase-7-serie-b, phase-7-vs-v0.1.0 (.md et .json), anonymes"
  - "décisions proposées pour les phases 8 et 9"
affects: [phase-8, phase-9, phase-11]
key-files:
  created:
    - docs/mesures/phase-7-serie-a.md
    - docs/mesures/phase-7-serie-a.json
    - docs/mesures/phase-7-serie-b.md
    - docs/mesures/phase-7-serie-b.json
    - docs/mesures/phase-7-vs-v0.1.0.md
    - docs/mesures/phase-7-vs-v0.1.0.json
  modified:
    - scripts/bench/comparer.py
key-decisions:
  - "Décisions phases 8 et 9 : celles produites par comparer.py (voir ci-dessous), non modifiées à la main"
requirements-completed: []
duration: 1h10
completed: 2026-12-14
---

# Phase 7 Plan 08 : mesure intermédiaire de la phase 7

Les 4 paires de référence, mesurées sur le code de la phase 7 sous 8 192 Mio et 3 600 s, donnent des conflits identiques à la référence v0.1.0 (8/8), un pic du Job divisé par 1,3 à 2,2 en série A et un temps total divisé par 2 à 5.

## Tâches

1. Pré-vol (sans commit, hors dépôt) : arbre propre, commit mesuré 5bdd2d8, gate 303 passés, environnement bim sous `plugins\bim\src`, bcf accepte la version 3, dossiers de campagne préparés, mémoire physique libre au départ environ 10 Go.
2. Campagne (sans commit, données hors dépôt) : lancée à 16:48:11, terminée vers 17:26 (environ 38 min, budget 4 h), code 0. Séries A (group_radius = 2) et B (group_radius = 0) : 4/4 paires en statut `ok` chacune, sous 8 192 Mio et 3 600 s ; aucune paire non mesurée ni coupée par le budget. Aucune paire en échec : le cas « non concluante pour l'identité des conflits » ne s'applique pas.
3. Rapports, comparatif, contrôle des BCF : commit `72def56` (six fichiers de `docs/mesures/`), plus le correctif de générateur `18c346a`.

## Chiffres clés

Conflits : 1114 / 2742 / 3690 / 1627, identiques à la référence en série A et en série B. Ligne du comparatif : « Conflits identiques à la référence : oui (8/8) ».

| paire | durée avant (s) | série A (s) | série B (s) | pic Job avant (Mio) | série A | série B |
|---|---|---|---|---|---|---|
| 01 | 733,6 | 163,7 | 278,2 | 8276 | 4274 | 4271 |
| 02 | 1515 | 259,8 | 485,9 | 8483 | 4518 | 4519 |
| 03 | 1249,9 | 347,3 | 305 | 8715 | 6168 | 6180 |
| 04 | 1009,8 | 166,3 | 263,3 | 7677 | 3689 | 3693 |

- Série B : un sujet par conflit (1114 / 2742 / 3690 / 1627 sujets). Images : 9173 demandées, 9173 rendues, 0 sans géométrie, 0 en erreur ; fusible déclenché sur 0 paire, 0 image hors budget. Série A : 1688 images, aucune perdue.
- Libération mémoire (PERF-02) : recul après `release_detection` de -1 à 5 Mio (la détection ne rend rien de mesurable), recul après `release_ifc` d'environ 417 Mio sur les 4 paires, dans les deux séries. L'étape `context` a disparu (165 à 322 s dans la référence) ; la mémoire engagée en fin de parcours passe de 6,6 à 7,8 Gio à 2,8 à 4,3 Gio.
- Part ouverture + triangulation : 76,1 % en série A, 43,1 % en série B.
- Temps par image : 112 ms en série A (PNG 61,5 %, dessin 10,8 %, projection 9,7 %), 75 ms en série B (PNG 71 %, dessin 4,1 %, projection 3 %). Référence : 588 ms par image.

## Décisions proposées pour les phases 8 et 9 (recopiées du comparatif)

- Mémoire partielle : phase 8 : détection en sous-processus à retenir (protection n°6 du conseil), recul minimal 256 Mio non atteint après détection.
- Série A : part ouverture + triangulation 76,1 % : EXE-02 candidat.
- Série A : 112,07 ms par image, projection 9,7 %, dessin 10,8 %, PNG 61,5 % ; phase 9 : cible prioritaire = PNG.
- Série A : fusible déclenché : 0 paire, 0 image hors budget.
- Série B : part ouverture + triangulation 43,1 % : EXE-02 candidat.
- Série B : 75 ms par image, projection 3 %, dessin 4,1 %, PNG 71 % ; phase 9 : cible prioritaire = PNG.
- Série B : fusible déclenché : 0 paire, 0 image hors budget.

## Contrôle bcf_check sur BCF réels (hors dépôt)

8 BCF contrôlés (4 paires x 2 séries), forme PNG présente pour tous les sujets : 8 verdicts vrais, quand la taille d'image attendue est celle de la paire (3 840 x 2 160 pour les paires 01, 02, 04 ; 800 x 450 pour la paire 03). Avec la taille par défaut de l'outil (800 x 450), les paires 01, 02 et 04 donnent un faux sur le seul critère « taille de l'image » : ce n'est pas un défaut des BCF mais un paramètre `--snapshot-size` à passer à l'outil. Seul avertissement relevé : `data_pairs_omitted` (paires 02 et 03), pas de `snapshots_unavailable`, aucun autre défaut de forme.

## Deviations from Plan

**1. [Rule 1 - Bug] Formule du générateur contenant un mot du lexique interdit**
- **Trouvé pendant :** tâche 3, `comparer.py` code 3 (2 termes interdits).
- **Problème :** la phrase de décision de la phase 8 contenait un mot présent dans `interdits.txt` (mot d'usage courant, trouvé en tant que mot entier).
- **Correctif :** formule reformulée dans `scripts/bench/comparer.py` (générateur, jamais le rapport à la main), tests `test_bench_comparer.py` et `test_mesures_anonymes.py` verts (17), `rapport.py --check` code 0 sur les six fichiers.
- **Commit :** 18c346a.

**2. [Précision d'outil] `bcf_check` lancé avec `--snapshot-size` propre à chaque paire** (voir plus haut), sans modification de code.

Les tâches 1 et 2 n'ont pas de commit propre (données hors dépôt).

## Différables

- 07-D1 (verify, bloque la publication) : relecture du BCF v3 de la série B dans BIMcollab Zoom (une image cadrée par sujet, A rouge, B bleu, pas de contexte gris, pas de second point de vue). À inscrire dans la file par le mod `argos`.
- 07-D2 (verify, bloque la publication) : relecture de `phase-7-vs-v0.1.0.md`, `phase-7-serie-a.md`, `phase-7-serie-b.md` (anonymat, décisions des phases 8 et 9 cohérentes avec les chiffres). À inscrire dans la file par le mod `argos`.

## Known Stubs

None.

## Self-Check: PASSED

Six fichiers `docs/mesures/phase-7-*` présents ; commits 18c346a et 72def56 présents.
