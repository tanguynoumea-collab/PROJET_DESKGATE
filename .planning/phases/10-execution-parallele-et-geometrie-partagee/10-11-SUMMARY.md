---
phase: 10-execution-parallele-et-geometrie-partagee
plan: 11
subsystem: bench
tags: [exe-02, cache-geometrie, mesure, decision]
requires: ["10-04", "10-08", "10-09", "10-10"]
provides:
  - "docs/mesures/phase-10-serie-{f,g,g2} : séries témoin, cache froid, cache chaud"
  - "docs/mesures/phase-10-sorties : identité des sorties F/G, F/G2, E/F"
  - "docs/mesures/phase-10-vs-phase-9 : comparatif et décision du cache par usage"
affects: [10-12]
key-files:
  created:
    - docs/mesures/phase-10-serie-f.md
    - docs/mesures/phase-10-serie-g.md
    - docs/mesures/phase-10-serie-g2.md
    - docs/mesures/phase-10-sorties.md
    - docs/mesures/phase-10-vs-phase-9.md
  modified:
    - scripts/bench/README.md
key-decisions:
  - "[Phase 10]: Cache de géométrie, usage détection écarté (critère 3 : surcoût à froid supérieur à 5 % + 2 s (paire-01 : 68.5 s contre 55.3 s)) — règle fixe de comparer.py, docs/mesures/phase-10-vs-phase-9.md"
  - "[Phase 10]: Cache de géométrie, usage rendu écarté (critère 3 : surcoût à froid supérieur à 5 % + 2 s (paire-01 : 49.3 s contre 38.9 s)) — règle fixe de comparer.py, docs/mesures/phase-10-vs-phase-9.md"
requirements-completed: []
duration: campagne 22 min 30 s (03:58 à 04:26) plus rapports
completed: 2026-12-15
---

# Phase 10 Plan 11 : mesure de la phase 10 et décision du cache Summary

Les 4 paires de référence ont été mesurées en séries F (cache désactivé), G (cache activé, dossier vide) et G2 (second passage) ; les sorties sont identiques partout, mais la règle fixe écarte le cache pour les deux usages sur le critère 3 (surcoût à froid de la première paire).

## Commits

- `042d27b` docs(10-11): protocole de mesure de la phase 10 (tâche 1)
- Tâche 2 : aucun commit (données hors dépôt)
- `5b18cc4` docs(10-11): mesure de la phase 10 et décision du cache (tâche 3, dix fichiers de `docs/mesures/`)

## Pré-vol et campagne

- Code mesuré : `4b560d5` (le commit du README ne change aucun code). Gate : 499 réussis en 334 s. L'interpréteur bim importe `deskgate_bim.geomcache` depuis le dépôt. Mémoire physique libre au départ ≈ 12,9 Go, disque libre ≈ 654 Go. Le dossier de cache de G n'existait pas (départ à froid).
- Règles commitées avant la mesure : `b3d8ceb`, `c5d1961` (EXE-02), `67e3a1b`, `2f91ba9` (EXE-01).
- Durées (orchestrateur en arrière-plan, 03:58:13 à 04:26:38, code 0) : F ≈ 14 min 21 s, G ≈ 9 min 19 s, G2 ≈ 4 min 45 s. 4 paires sur 4 en statut `ok` dans chaque série. Dossier de cache ≈ 380 Mo après G et G2.

## Résultats par paire (s) : F → G → G2

| paire | triangulate_a | triangulate_b | detect | triangulate_conflicts | geometry_cache_key | geometry_cache_write | total |
|---|---|---|---|---|---|---|---|
| 01 | 27,25 → 34,81 → 5,71 | 27,40 → 32,26 → 1,49 | 0,63 → 0,63 → 0,77 | 38,92 → 49,31 → 0,11 | - → 0,32 → 0,33 | - → 0,47 → 0,10 | 146,5 → 166,8 → 57,4 |
| 02 | 62,25 → 30,61 → 7,52 | 32,06 → 1,36 → 1,31 | 0,93 → 0,93 → 0,89 | 71,66 → 19,64 → 0,23 | - → 0,33 → 0,33 | - → 0,13 → 0,08 | 259,2 → 142,1 → 99,7 |
| 03 | 163,83 → 125,91 → 9,32 | 30,70 → 1,34 → 1,30 | 1,13 → 1,12 → 1,15 | 68,20 → 5,07 → 0,27 | - → 0,34 → 0,34 | - → 0,18 → 0,08 | 308,0 → 174,7 → 53,3 |
| 04 | 24,70 → 2,08 → 1,86 | 28,26 → 1,35 → 1,33 | 0,35 → 0,36 → 0,36 | 22,17 → 0,14 → 0,14 | - → 0,33 → 0,33 | - → 0,04 → 0,04 | 142,5 → 70,3 → 70,6 |

Pic du Job F → G (Mio) : paire-01 4323 → 4368 ; paire-02 4584 → 4139 ; paire-03 6224 → 5468 ; paire-04 3743 → 3194.

Totaux des 4 paires : E 841 s ; F 856,2 s (+15 s, +1,8 % contre E) ; G 553,9 s (-302 s contre F, -35 %) ; G2 281,0 s (-575 s contre F, -67 %, gain plafond, hors règle).

Compteurs du cache (série G, paires 01 à 04) :
- détection, accès : hits A/B 0/0, 14967/8070, 23445/8070, 8477/8070 ; défauts A/B 14967/8070, 8478/0, 11183/0, 0/0.
- rendu : hits 0, 1187, 3277, 2172 ; défauts 1187, 2090, 884, 0.
- écritures : 274, 68, 47 Mo puis aucune pour la paire-04 ; erreurs du cache : 0.
- Série G2 : 0 défaut partout (détection et rendu) ; hits rendu 1187, 3277, 4161, 2172 ; erreurs 0.

## Sorties

- F/G : `Sorties identiques : oui (4 paire(s) comparée(s))`
- F/G2 : `Sorties identiques : oui (4 paire(s) comparée(s))`
- E/F : `Sorties identiques : oui (4 paire(s) comparée(s))` (conflits, bcf-input et 1114, 2742, 3690, 1627 PNG identiques, 0 différent, 0 absent)
- Conflits : 1114, 2742, 3690, 1627, identiques dans E, F, G et G2.

## Décision EXE-02 (phrases du générateur, non retouchées)

- Cache de géométrie, usage détection : écarté (critère 3 : surcoût à froid supérieur à 5 % + 2 s (paire-01 : 68.5 s contre 55.3 s)).
- Cache de géométrie, usage rendu : écarté (critère 3 : surcoût à froid supérieur à 5 % + 2 s (paire-01 : 49.3 s contre 38.9 s)).

Constats chiffrés, sans interprétation : les critères 1 (sorties identiques) tiennent ; la règle s'arrête au critère 3 sur la première paire (ratio 1,24 en détection, 1,27 en rendu, à froid) ; les paires 02 à 04 ont des ratios de 0,35, 0,66, 0,08 (détection) et 0,27, 0,07, 0,01 (rendu), et le pic du Job de l'essai est inférieur au témoin pour les paires 02 à 04 (+45 Mio pour la paire 01, sous le seuil de 256 Mio).

Écart au conseil d'approche : la prémisse « l'arbre ne se nourrit que de l'itérateur » est réfutée (arbre reconstruit depuis des tableaux, conflits identiques au bit près) ; le regroupement `pairs[]` reste écarté (changement de contrat COMP-01, travail sérialisé) ; l'ouverture du fichier (≈ 9 % du temps) reste l'écart résiduel.

## Deviations from Plan

None - plan exécuté tel qu'écrit. Remarque : la chaîne de 64 caractères hexadécimaux présente dans les rapports de série F, G et G2 est l'empreinte de `uv.lock` (même ligne que dans les rapports de la phase 9), pas une empreinte de cache ; le critère « 0 occurrence » du plan la compte à tort.

## Gaps

- Verdict « écarté » pour les deux usages (critère 3, surcoût à froid de la première paire). Ce n'est pas « indéterminé » : pas de gap bloquant au sens du plan, mais la décision du cache par défaut revient à 10-12 (non tranchée ici).
- Aucun écart de sorties, aucun job en échec.
- Relecture des rapports : différable 10-D3 (10-12).

## Known Stubs

None.
