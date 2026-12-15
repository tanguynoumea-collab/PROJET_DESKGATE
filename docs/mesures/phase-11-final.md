# Mesure finale de la phase 11 contre la référence v0.1.0

## Conditions

| série | commit | plafond (Mio) | délai (s) |
|---|---|---|---|
| avant | 172a558ec6 | 24576 | 10800 |
| serie-h2 | 3a2225337e | 8192 | 3600 |
| serie-h0 | 3a2225337e | 8192 | 3600 |

## Conflits détectés

| paire | avant | serie-h2 | serie-h0 |
|---|---|---|---|
| paire-01 | 1114 | 1114 | 1114 |
| paire-02 | 2742 | 2742 | 2742 |
| paire-03 | 3690 | 3690 | 3690 |
| paire-04 | 1627 | 1627 | 1627 |

Conflits identiques à la référence : oui (8/8)

## Étapes par paire

### paire-01

| étape | durée avant (s) | durée serie-h2 (s) | durée serie-h0 (s) | commit fin avant (Mio) | commit fin serie-h2 (Mio) | commit fin serie-h0 (Mio) |
|---|---|---|---|---|---|---|
| open | 32.42 | 18.96 | 18.8 | 2674 | 2675 | 2675 |
| tree_init | 0.31 | 0.01 | 0.01 | 2675 | 2676 | 2676 |
| select_a | 3.85 | 1.45 | 1.47 | 2683 | 2685 | 2685 |
| triangulate_a | 45.72 | 28.23 | 30.62 | 3834 | 3607 | 3600 |
| select_b | 0.38 | 0.26 | 0.26 | 3596 | 3609 | 3603 |
| triangulate_b | 35.71 | 28.54 | 30.28 | 3920 | 3721 | 3922 |
| detect | 0.85 | 0.66 | 0.62 | 3735 | 3756 | 3921 |
| prepare | 0.03 | 0.04 | 0.02 | 3735 | 3756 | 3921 |
| write_clashes | 0.01 | 0.01 | 0.01 | 3737 | 3757 | 3921 |
| context (supprimée) | 165.23 | - | - | 7115 | - | - |
| titles | 0.32 | 0.23 | 0.23 | 7147 | 3787 | 3750 |
| bcf_doc | 0.01 | 0.01 | 0.01 | 7147 | 3787 | 3750 |
| triangulate_conflicts | 180.12 | 46.12 | 45.27 | 7511 | 3916 | 3920 |
| images | 257.61 | 5.98 | 23.51 | 7531 | 45 | 48 |
| bcf_write | 8.74 | 1.77 | 6.79 | 7530 | 45 | 47 |
| finalize | 0.02 | 0.01 | 0.02 | 7530 | 45 | 47 |
| release_detection (ajoutée) | - | 0.02 | 0.01 | - | 3756 | 3921 |

### paire-02

| étape | durée avant (s) | durée serie-h2 (s) | durée serie-h0 (s) | commit fin avant (Mio) | commit fin serie-h2 (Mio) | commit fin serie-h0 (Mio) |
|---|---|---|---|---|---|---|
| open | 32.38 | 18.47 | 27.02 | 2674 | 2676 | 2671 |
| tree_init | 0.02 | 0.01 | 0.01 | 2675 | 2677 | 2672 |
| select_a | 2.44 | 1.49 | 2.16 | 2690 | 2692 | 2687 |
| triangulate_a | 66.84 | 63.2 | 64.39 | 4416 | 3885 | 3955 |
| select_b | 0.45 | 0.26 | 0.33 | 3885 | 3884 | 3953 |
| triangulate_b | 34.11 | 32.24 | 33.45 | 4165 | 4152 | 4188 |
| detect | 1.23 | 0.94 | 1.06 | 4176 | 3939 | 4191 |
| prepare | 0.11 | 0.08 | 0.05 | 4178 | 3939 | 4190 |
| write_clashes | 0.03 | 0.02 | 0.04 | 4178 | 3940 | 4190 |
| context (supprimée) | 321.6 | - | - | 7302 | - | - |
| titles | 0.8 | 0.4 | 0.82 | 7334 | 3968 | 4218 |
| bcf_doc | 0.02 | 0.01 | 0.03 | 7335 | 3968 | 4218 |
| triangulate_conflicts | 259.45 | 73.06 | 74.55 | 7500 | 4153 | 4244 |
| images | 766.62 | 16.77 | 56.17 | 7540 | 49 | 55 |
| bcf_write | 26.46 | 3.33 | 14.86 | 7545 | 49 | 54 |
| finalize | 0.02 | 0.01 | 0.02 | 7546 | 49 | 56 |
| release_detection (ajoutée) | - | 0.02 | 0.02 | - | 3939 | 4190 |

### paire-03

| étape | durée avant (s) | durée serie-h2 (s) | durée serie-h0 (s) | commit fin avant (Mio) | commit fin serie-h2 (Mio) | commit fin serie-h0 (Mio) |
|---|---|---|---|---|---|---|
| open | 25.93 | 18.54 | 18.62 | 2675 | 2675 | 2676 |
| tree_init | 0.27 | 0.01 | 0.01 | 2676 | 2677 | 2677 |
| select_a | 0.51 | 0.4 | 0.4 | 2693 | 2693 | 2693 |
| triangulate_a | 199.9 | 168.84 | 193.91 | 6163 | 4285 | 4327 |
| select_b | 0.13 | 0.1 | 0.1 | 4366 | 4282 | 4325 |
| triangulate_b | 35.44 | 30.48 | 31.87 | 4606 | 4510 | 4533 |
| detect | 1.59 | 1.11 | 1.14 | 4622 | 4529 | 4548 |
| prepare | 0.17 | 0.1 | 0.05 | 4625 | 4525 | 4544 |
| write_clashes | 0.05 | 0.03 | 0.03 | 4627 | 4527 | 4546 |
| context (supprimée) | 289.5 | - | - | 7767 | - | - |
| titles | 0.74 | 0.42 | 0.59 | 7800 | 4554 | 4574 |
| bcf_doc | 0.02 | 0.01 | 0.04 | 7800 | 4554 | 4574 |
| triangulate_conflicts | 247.18 | 69.08 | 74.53 | 7699 | 4556 | 4621 |
| images | 421.17 | 2.31 | 5.99 | 7751 | 50 | 59 |
| bcf_write | 21 | 3.03 | 13.87 | 7757 | 49 | 59 |
| finalize | 0.02 | 0.02 | 0.03 | 7757 | 49 | 59 |
| release_detection (ajoutée) | - | 0.02 | 0.02 | - | 4525 | 4544 |

### paire-04

| étape | durée avant (s) | durée serie-h2 (s) | durée serie-h0 (s) | commit fin avant (Mio) | commit fin serie-h2 (Mio) | commit fin serie-h0 (Mio) |
|---|---|---|---|---|---|---|
| open | 27.21 | 18.52 | 18.63 | 2674 | 2676 | 2675 |
| tree_init | 0.01 | 0.01 | 0.01 | 2675 | 2677 | 2676 |
| select_a | 2.14 | 1.35 | 1.36 | 2684 | 2686 | 2685 |
| triangulate_a | 26.85 | 24.52 | 26.08 | 3231 | 3072 | 3040 |
| select_b | 0.41 | 0.25 | 0.25 | 3050 | 3072 | 3040 |
| triangulate_b | 30.82 | 29.69 | 31.75 | 3345 | 3343 | 3170 |
| detect | 0.47 | 0.43 | 0.35 | 3187 | 3345 | 3177 |
| prepare | 0.08 | 0.06 | 0.02 | 3188 | 3345 | 3177 |
| write_clashes | 0.01 | 0.01 | 0.02 | 3189 | 3345 | 3177 |
| context (supprimée) | 173.09 | - | - | 6581 | - | - |
| titles | 0.28 | 0.38 | 0.35 | 6614 | 3377 | 3209 |
| bcf_doc | 0.02 | 0.01 | 0.02 | 6614 | 3377 | 3209 |
| triangulate_conflicts | 186.81 | 23.65 | 24.12 | 6685 | 3377 | 3250 |
| images | 540.62 | 15.92 | 34.6 | 6725 | 48 | 51 |
| bcf_write | 19.29 | 3.15 | 8.62 | 6727 | 48 | 50 |
| finalize | 0.02 | 0.02 | 0.02 | 6726 | 47 | 52 |
| release_detection (ajoutée) | - | 0.02 | 0.01 | - | 3345 | 3177 |

## Totaux

| paire | série | durée totale (s) | pic du Job (Mio) | sujets BCF |
|---|---|---|---|---|
| paire-01 | avant | 733.6 | 8276 | 152 |
| paire-01 | serie-h2 | 133.4 | 4319 | 152 |
| paire-01 | serie-h0 | 159.1 | 4321 | 1114 |
| paire-02 | avant | 1515 | 8483 | 520 |
| paire-02 | serie-h2 | 211.5 | 4555 | 520 |
| paire-02 | serie-h0 | 276.2 | 4581 | 2742 |
| paire-03 | avant | 1249.9 | 8715 | 526 |
| paire-03 | serie-h2 | 295.6 | 6214 | 526 |
| paire-03 | serie-h0 | 342.4 | 6224 | 3690 |
| paire-04 | avant | 1009.8 | 7677 | 490 |
| paire-04 | serie-h2 | 119.1 | 3738 | 490 |
| paire-04 | serie-h0 | 147.3 | 3741 | 1627 |

Images (serie-h2) : demandées 1688, rendues 1688, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Images (serie-h0) : demandées 9173, rendues 9173, sans géométrie 0, en erreur 0, plafond 0, budget 0.

## Libération mémoire

| paire | série | recul après détection (Mio) | recul après libération des IFC (Mio) |
|---|---|---|---|
| paire-01 | serie-h2 | 0 | - |
| paire-01 | serie-h0 | 0 | - |
| paire-02 | serie-h2 | 0 | - |
| paire-02 | serie-h0 | 1 | - |
| paire-03 | serie-h2 | 4 | - |
| paire-03 | serie-h0 | 4 | - |
| paire-04 | serie-h2 | 0 | - |
| paire-04 | serie-h0 | 0 | - |

## Décisions proposées pour les phases 8 et 9

- mémoire partielle : phase 8 : détection en sous-processus à retenir (protection n°6 du conseil) (recul minimal 256 Mio).
- serie-h2 : part ouverture + triangulation 91.9 % : EXE-02 candidat.
- serie-h2 : 24.28 ms par image, projection 20.2 %, dessin 874 %, PNG 26.1 % ; phase 9 : cible prioritaire = dessin.
- serie-h2 : fusible déclenché : 0 paire(s), 0 image(s) hors budget.
- serie-h0 : part ouverture + triangulation 81.1 % : EXE-02 candidat.
- serie-h0 : 13.11 ms par image, projection 11.8 %, dessin 922.1 %, PNG 33 % ; phase 9 : cible prioritaire = dessin.
- serie-h0 : fusible déclenché : 0 paire(s), 0 image(s) hors budget.

## Échelle (PERF-05)

Échelle PERF-05 (serie-h0) : tenu (2 critères tenus (2 paire(s) d'au moins 2 000 sujets ; étape la plus longue : triangulate_conflicts ; exposant du banc BCF 0.92)).

| paire | sujets | étape la plus longue | durée (s) | titles (s) | dont références spatiales (s) | bcf_write (s) | titres (ms/sujet) | BCF (ms/sujet) |
|---|---|---|---|---|---|---|---|---|
| paire-01 | 1114 | triangulate_conflicts | 45.3 | 0.2 | 0 | 6.8 | 0.2 | 6.1 |
| paire-02 | 2742 | triangulate_conflicts | 74.6 | 0.8 | 0.2 | 14.9 | 0.3 | 5.42 |
| paire-03 | 3690 | triangulate_conflicts | 74.5 | 0.6 | 0.1 | 13.9 | 0.16 | 3.76 |
| paire-04 | 1627 | images | 34.6 | 0.3 | 0.1 | 8.6 | 0.22 | 5.3 |

Seuils : paires d'au moins 2 000 sujets, étape la plus longue hors titles, bcf_doc et bcf_write, ms/sujet à l'échelle ≤ 1,5 fois la plus petite paire d'au moins 1 000 sujets, exposant du banc BCF ≤ 1,15.

## Preuve (PERF-06)

Preuve PERF-06 (serie-h2) : tenu (4 paire(s) mesurée(s) sous 8 192 Mio et 3 600 s ; pic maximal 6214 Mio ; durée maximale 295.6 s).
Preuve PERF-06 (serie-h0) : tenu (4 paire(s) mesurée(s) sous 8 192 Mio et 3 600 s ; pic maximal 6224 Mio ; durée maximale 342.4 s).

### serie-h2

| paire | statut | durée totale (s) | pic du Job (Mio) | sujets BCF |
|---|---|---|---|---|
| paire-01 | mesurée | 133.4 | 4319 | 152 |
| paire-02 | mesurée | 211.5 | 4555 | 520 |
| paire-03 | mesurée | 295.6 | 6214 | 526 |
| paire-04 | mesurée | 119.1 | 3738 | 490 |

### serie-h0

| paire | statut | durée totale (s) | pic du Job (Mio) | sujets BCF |
|---|---|---|---|---|
| paire-01 | mesurée | 159.1 | 4321 | 1114 |
| paire-02 | mesurée | 276.2 | 4581 | 2742 |
| paire-03 | mesurée | 342.4 | 6224 | 3690 |
| paire-04 | mesurée | 147.3 | 3741 | 1627 |

Seuils : plafonds 8 192 Mio et 3 600 s exigés ; chaque paire mesurée, sans erreur, pic < 8 192 Mio, durée < 3 600 s ; aucune paire non mesurée ni non rejouable.

## Bilan final

### serie-h2

Plafonds : référence 24576 Mio / 10800 s ; serie-h2 8192 Mio / 3600 s (plafonds différents : les durées et pics ne se comparent qu'à titre indicatif).

Sujets BCF par paire : référence 152 à 526 ; serie-h2 152 à 526.

| paire | durée avant (s) | durée après (s) | gain (%) | pic avant (Mio) | pic après (Mio) | sujets avant | sujets après |
|---|---|---|---|---|---|---|---|
| paire-01 | 733.6 | 133.4 | 81.8 | 8276 | 4319 | 152 | 152 |
| paire-02 | 1515 | 211.5 | 86 | 8483 | 4555 | 520 | 520 |
| paire-03 | 1249.9 | 295.6 | 76.3 | 8715 | 6214 | 526 | 526 |
| paire-04 | 1009.8 | 119.1 | 88.2 | 7677 | 3738 | 490 | 490 |

| étape | somme avant (s) | somme après (s) | statut |
|---|---|---|---|
| open | 117.95 | 74.48 |  |
| tree_init | 0.61 | 0.04 |  |
| select_a | 8.94 | 4.69 |  |
| triangulate_a | 339.31 | 284.79 |  |
| select_b | 1.38 | 0.87 |  |
| triangulate_b | 136.07 | 120.95 |  |
| detect | 4.13 | 3.13 |  |
| prepare | 0.39 | 0.26 |  |
| write_clashes | 0.11 | 0.07 |  |
| context | 949.42 | - | supprimée |
| titles | 2.13 | 1.43 |  |
| bcf_doc | 0.06 | 0.03 |  |
| triangulate_conflicts | 873.56 | 211.91 |  |
| images | 1986.02 | 40.98 |  |
| bcf_write | 75.48 | 11.28 |  |
| finalize | 0.08 | 0.06 |  |
| release_detection | - | 0.07 | ajoutée |

Bilan final (serie-h2) : durée du jeu 4508.2 s → 759.6 s (83.2 %), pic maximal 8715 → 6214 Mio, paires au-delà de 8 192 Mio : 3 avant, 0 après.

### serie-h0

Plafonds : référence 24576 Mio / 10800 s ; serie-h0 8192 Mio / 3600 s (plafonds différents : les durées et pics ne se comparent qu'à titre indicatif).

Sujets BCF par paire : référence 152 à 526 ; serie-h0 1114 à 3690.

| paire | durée avant (s) | durée après (s) | gain (%) | pic avant (Mio) | pic après (Mio) | sujets avant | sujets après |
|---|---|---|---|---|---|---|---|
| paire-01 | 733.6 | 159.1 | 78.3 | 8276 | 4321 | 152 | 1114 |
| paire-02 | 1515 | 276.2 | 81.8 | 8483 | 4581 | 520 | 2742 |
| paire-03 | 1249.9 | 342.4 | 72.6 | 8715 | 6224 | 526 | 3690 |
| paire-04 | 1009.8 | 147.3 | 85.4 | 7677 | 3741 | 490 | 1627 |

| étape | somme avant (s) | somme après (s) | statut |
|---|---|---|---|
| open | 117.95 | 83.07 |  |
| tree_init | 0.61 | 0.03 |  |
| select_a | 8.94 | 5.39 |  |
| triangulate_a | 339.31 | 315 |  |
| select_b | 1.38 | 0.94 |  |
| triangulate_b | 136.07 | 127.34 |  |
| detect | 4.13 | 3.17 |  |
| prepare | 0.39 | 0.14 |  |
| write_clashes | 0.11 | 0.1 |  |
| context | 949.42 | - | supprimée |
| titles | 2.13 | 1.99 |  |
| bcf_doc | 0.06 | 0.1 |  |
| triangulate_conflicts | 873.56 | 218.46 |  |
| images | 1986.02 | 120.27 |  |
| bcf_write | 75.48 | 44.14 |  |
| finalize | 0.08 | 0.09 |  |
| release_detection | - | 0.07 | ajoutée |

Bilan final (serie-h0) : durée du jeu 4508.2 s → 924.9 s (79.5 %), pic maximal 8715 → 6224 Mio, paires au-delà de 8 192 Mio : 3 avant, 0 après.

### Sorties et contrat du pipeline

serie-f -> serie-h0 : Sorties identiques : oui (4 paire(s) comparée(s))
Contrat du pipeline (serie-h0) : respecté (4 paire(s) contrôlée(s)).
Contrat du pipeline (serie-h2) : respecté (4 paire(s) contrôlée(s)).

Parallélisme : non mesuré dans cette mesure ; preuve valable pour max_parallel_jobs = 1; nombre recommandé par la mesure de la phase 10 : 1.
