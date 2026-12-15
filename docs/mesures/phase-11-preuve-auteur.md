# Preuve PERF-06 : jeu de l'auteur, 3 modèles, sans sanitaire, sprinklers ni électricité ; pas les 18 paires du run du testeur

## Conditions

| série | commit | plafond (Mio) | délai (s) |
|---|---|---|---|
| avant | f218347c47 | 8192 | 3600 |
| jeu-auteur | f218347c47 | 8192 | 3600 |

## Conflits détectés

| paire | avant | jeu-auteur |
|---|---|---|
| paire-01 | 2742 | 2742 |
| paire-02 | 1627 | 1627 |
| paire-03 | 3690 | 3690 |
| paire-04 | 1114 | 1114 |
| paire-05 | 0 | 0 |
| paire-06 | 9 | 9 |
| paire-07 | 1454 | 1454 |
| paire-08 | 9 | 9 |
| paire-09 | 1080 | 1080 |
| paire-10 | 1696 | 1696 |

Conflits identiques à la référence : oui (10/10)

## Étapes par paire

### paire-01

| étape | durée avant (s) | durée jeu-auteur (s) | commit fin avant (Mio) | commit fin jeu-auteur (Mio) |
|---|---|---|---|---|
| open | 26.81 | 26.81 | 2676 | 2676 |
| tree_init | 0.01 | 0.01 | 2677 | 2677 |
| select_a | 1.89 | 1.89 | 2692 | 2692 |
| triangulate_a | 56.09 | 56.09 | 3950 | 3950 |
| select_b | 0.3 | 0.3 | 3948 | 3948 |
| triangulate_b | 29.23 | 29.23 | 4190 | 4190 |
| detect | 1.22 | 1.22 | 4196 | 4196 |
| release_detection | 0.04 | 0.04 | 4195 | 4195 |
| prepare | 0.05 | 0.05 | 4195 | 4195 |
| write_clashes | 0.03 | 0.03 | 4195 | 4195 |
| titles | 0.63 | 0.63 | 4223 | 4223 |
| bcf_doc | 0.05 | 0.05 | 4223 | 4223 |
| triangulate_conflicts | 62.81 | 62.81 | 4256 | 4256 |
| images | 103.85 | 103.85 | 56 | 56 |
| bcf_write | 39.25 | 39.25 | 54 | 54 |
| finalize | 0.03 | 0.03 | 55 | 55 |

### paire-02

| étape | durée avant (s) | durée jeu-auteur (s) | commit fin avant (Mio) | commit fin jeu-auteur (Mio) |
|---|---|---|---|---|
| open | 28.2 | 28.2 | 2675 | 2675 |
| tree_init | 0.01 | 0.01 | 2676 | 2676 |
| select_a | 1.88 | 1.88 | 2685 | 2685 |
| triangulate_a | 27.8 | 27.8 | 3064 | 3064 |
| select_b | 0.37 | 0.37 | 3065 | 3065 |
| triangulate_b | 32.32 | 32.32 | 3172 | 3172 |
| detect | 0.56 | 0.56 | 3185 | 3185 |
| release_detection | 0.02 | 0.02 | 3186 | 3186 |
| prepare | 0.04 | 0.04 | 3186 | 3186 |
| write_clashes | 0.02 | 0.02 | 3187 | 3187 |
| titles | 0.46 | 0.46 | 3217 | 3217 |
| bcf_doc | 0.02 | 0.02 | 3217 | 3217 |
| triangulate_conflicts | 25.33 | 25.33 | 3231 | 3231 |
| images | 56.69 | 56.69 | 51 | 51 |
| bcf_write | 14.21 | 14.21 | 51 | 51 |
| finalize | 0.02 | 0.02 | 52 | 52 |

### paire-03

| étape | durée avant (s) | durée jeu-auteur (s) | commit fin avant (Mio) | commit fin jeu-auteur (Mio) |
|---|---|---|---|---|
| open | 26.46 | 26.46 | 2676 | 2676 |
| tree_init | 0.01 | 0.01 | 2678 | 2678 |
| select_a | 0.51 | 0.51 | 2694 | 2694 |
| triangulate_a | 175.38 | 175.38 | 4356 | 4356 |
| select_b | 0.14 | 0.14 | 4354 | 4354 |
| triangulate_b | 33.37 | 33.37 | 4603 | 4603 |
| detect | 1.71 | 1.71 | 4622 | 4622 |
| release_detection | 0.05 | 0.05 | 4618 | 4618 |
| prepare | 0.07 | 0.07 | 4618 | 4618 |
| write_clashes | 0.05 | 0.05 | 4619 | 4619 |
| titles | 0.73 | 0.73 | 4647 | 4647 |
| bcf_doc | 0.05 | 0.05 | 4647 | 4647 |
| triangulate_conflicts | 77.58 | 77.58 | 4710 | 4710 |
| images | 88.03 | 88.03 | 59 | 59 |
| bcf_write | 21.17 | 21.17 | 59 | 59 |
| finalize | 0.03 | 0.03 | 59 | 59 |

### paire-04

| étape | durée avant (s) | durée jeu-auteur (s) | commit fin avant (Mio) | commit fin jeu-auteur (Mio) |
|---|---|---|---|---|
| open | 20.9 | 20.9 | 2676 | 2676 |
| tree_init | 0.01 | 0.01 | 2677 | 2677 |
| select_a | 1.58 | 1.58 | 2685 | 2685 |
| triangulate_a | 34.88 | 34.88 | 3592 | 3592 |
| select_b | 0.33 | 0.33 | 3594 | 3594 |
| triangulate_b | 28.63 | 28.63 | 3718 | 3718 |
| detect | 0.69 | 0.69 | 3735 | 3735 |
| release_detection | 0.02 | 0.02 | 3735 | 3735 |
| prepare | 0.02 | 0.02 | 3735 | 3735 |
| write_clashes | 0.01 | 0.01 | 3735 | 3735 |
| titles | 0.22 | 0.22 | 3766 | 3766 |
| bcf_doc | 0.01 | 0.01 | 3766 | 3766 |
| triangulate_conflicts | 38.77 | 38.77 | 3914 | 3914 |
| images | 32.8 | 32.8 | 48 | 48 |
| bcf_write | 10.67 | 10.67 | 47 | 47 |
| finalize | 0.02 | 0.02 | 47 | 47 |

### paire-05

| étape | durée avant (s) | durée jeu-auteur (s) | commit fin avant (Mio) | commit fin jeu-auteur (Mio) |
|---|---|---|---|---|
| open | 25.1 | 25.1 | 2505 | 2505 |
| tree_init | 0.01 | 0.01 | 2506 | 2506 |
| select_a | 1.9 | 1.9 | 2513 | 2513 |
| triangulate_a | 33.83 | 33.83 | 3380 | 3380 |
| select_b | 0.02 | 0.02 | 3380 | 3380 |
| triangulate_b | 1.77 | 1.77 | 3383 | 3383 |
| detect | 0.07 | 0.07 | 3383 | 3383 |
| release_detection | 0.03 | 0.03 | 3383 | 3383 |
| prepare | 0 | 0 | 3383 | 3383 |
| write_clashes | 0 | 0 | 3383 | 3383 |
| finalize | 0 | 0 | 43 | 43 |

### paire-06

| étape | durée avant (s) | durée jeu-auteur (s) | commit fin avant (Mio) | commit fin jeu-auteur (Mio) |
|---|---|---|---|---|
| open | 23.11 | 23.11 | 2504 | 2504 |
| tree_init | 0.01 | 0.01 | 2505 | 2505 |
| select_a | 1.54 | 1.54 | 2512 | 2512 |
| triangulate_a | 24.5 | 24.5 | 2861 | 2861 |
| select_b | 0.02 | 0.02 | 2860 | 2860 |
| triangulate_b | 1.45 | 1.45 | 2863 | 2863 |
| detect | 0.05 | 0.05 | 2864 | 2864 |
| release_detection | 0.02 | 0.02 | 2864 | 2864 |
| prepare | 0 | 0 | 2864 | 2864 |
| write_clashes | 0 | 0 | 2864 | 2864 |
| titles | 0.03 | 0.03 | 2896 | 2896 |
| bcf_doc | 0 | 0 | 2896 | 2896 |
| triangulate_conflicts | 0.29 | 0.29 | 2896 | 2896 |
| images | 2.74 | 2.74 | 96 | 96 |
| bcf_write | 0.95 | 0.95 | 96 | 96 |
| finalize | 0 | 0 | 96 | 96 |

### paire-07

| étape | durée avant (s) | durée jeu-auteur (s) | commit fin avant (Mio) | commit fin jeu-auteur (Mio) |
|---|---|---|---|---|
| open | 21.84 | 21.84 | 2503 | 2503 |
| tree_init | 0.01 | 0.01 | 2504 | 2504 |
| select_a | 1.63 | 1.63 | 2512 | 2512 |
| triangulate_a | 30.52 | 30.52 | 3366 | 3366 |
| detect | 3.56 | 3.56 | 3396 | 3396 |
| release_detection | 0.03 | 0.03 | 3396 | 3396 |
| prepare | 0.03 | 0.03 | 3396 | 3396 |
| write_clashes | 0.02 | 0.02 | 3397 | 3397 |
| titles | 0.35 | 0.35 | 3429 | 3429 |
| bcf_doc | 0.02 | 0.02 | 3429 | 3429 |
| triangulate_conflicts | 149.07 | 149.07 | 3606 | 3606 |
| images | 12.16 | 12.16 | 50 | 50 |
| bcf_write | 10.14 | 10.14 | 49 | 49 |
| finalize | 0.02 | 0.02 | 51 | 51 |

### paire-08

| étape | durée avant (s) | durée jeu-auteur (s) | commit fin avant (Mio) | commit fin jeu-auteur (Mio) |
|---|---|---|---|---|
| open | 18.99 | 18.99 | 2501 | 2501 |
| tree_init | 0.01 | 0.01 | 2503 | 2503 |
| select_a | 1.54 | 1.54 | 2509 | 2509 |
| triangulate_a | 26.66 | 26.66 | 3363 | 3363 |
| select_b | 1.48 | 1.48 | 3372 | 3372 |
| triangulate_b | 23.14 | 23.14 | 3594 | 3594 |
| detect | 0.41 | 0.41 | 3612 | 3612 |
| release_detection | 0.02 | 0.02 | 3612 | 3612 |
| prepare | 0 | 0 | 3612 | 3612 |
| write_clashes | 0 | 0 | 3612 | 3612 |
| titles | 0.02 | 0.02 | 3642 | 3642 |
| bcf_doc | 0 | 0 | 3642 | 3642 |
| triangulate_conflicts | 5.19 | 5.19 | 3648 | 3648 |
| images | 0.71 | 0.71 | 92 | 92 |
| bcf_write | 0.85 | 0.85 | 93 | 93 |
| finalize | 0 | 0 | 93 | 93 |

### paire-09

| étape | durée avant (s) | durée jeu-auteur (s) | commit fin avant (Mio) | commit fin jeu-auteur (Mio) |
|---|---|---|---|---|
| open | 19.84 | 19.84 | 2502 | 2502 |
| tree_init | 0.01 | 0.01 | 2503 | 2503 |
| select_a | 1.45 | 1.45 | 2510 | 2510 |
| triangulate_a | 21.49 | 21.49 | 2848 | 2848 |
| detect | 0.78 | 0.78 | 2854 | 2854 |
| release_detection | 0.02 | 0.02 | 2854 | 2854 |
| prepare | 0.02 | 0.02 | 2854 | 2854 |
| write_clashes | 0.01 | 0.01 | 2854 | 2854 |
| titles | 0.31 | 0.31 | 2886 | 2886 |
| bcf_doc | 0.01 | 0.01 | 2886 | 2886 |
| triangulate_conflicts | 17.38 | 17.38 | 2892 | 2892 |
| images | 13.45 | 13.45 | 48 | 48 |
| bcf_write | 7.93 | 7.93 | 48 | 48 |
| finalize | 0.01 | 0.01 | 49 | 49 |

### paire-10

| étape | durée avant (s) | durée jeu-auteur (s) | commit fin avant (Mio) | commit fin jeu-auteur (Mio) |
|---|---|---|---|---|
| open | 2.17 | 2.17 | 311 | 311 |
| tree_init | 0.01 | 0.01 | 313 | 313 |
| select_a | 0.29 | 0.29 | 317 | 317 |
| triangulate_a | 24.63 | 24.63 | 518 | 518 |
| select_b | 0.02 | 0.02 | 518 | 518 |
| triangulate_b | 1.39 | 1.39 | 534 | 534 |
| detect | 0.13 | 0.13 | 543 | 543 |
| release_detection | 0.02 | 0.02 | 542 | 542 |
| prepare | 0.02 | 0.02 | 542 | 542 |
| write_clashes | 0.01 | 0.01 | 544 | 544 |
| titles | 0.23 | 0.23 | 576 | 576 |
| bcf_doc | 0.02 | 0.02 | 577 | 577 |
| triangulate_conflicts | 9.89 | 9.89 | 578 | 578 |
| images | 77.98 | 77.98 | 52 | 52 |
| bcf_write | 10.97 | 10.97 | 51 | 51 |
| finalize | 0.02 | 0.02 | 52 | 52 |

## Totaux

| paire | série | durée totale (s) | pic du Job (Mio) | sujets BCF |
|---|---|---|---|---|
| paire-01 | avant | 324.1 | 4591 | 2742 |
| paire-01 | jeu-auteur | 324.1 | 4591 | 2742 |
| paire-02 | avant | 189.6 | 3743 | 1627 |
| paire-02 | jeu-auteur | 189.6 | 3743 | 1627 |
| paire-03 | avant | 427 | 6227 | 3690 |
| paire-03 | jeu-auteur | 427 | 6227 | 3690 |
| paire-04 | avant | 170.9 | 4319 | 1114 |
| paire-04 | jeu-auteur | 170.9 | 4319 | 1114 |
| paire-05 | avant | 64.2 | 3686 | 0 |
| paire-05 | jeu-auteur | 64.2 | 3686 | 0 |
| paire-06 | avant | 56.2 | 3193 | 9 |
| paire-06 | jeu-auteur | 56.2 | 3193 | 9 |
| paire-07 | avant | 230.8 | 3941 | 1454 |
| paire-07 | jeu-auteur | 230.8 | 3941 | 1454 |
| paire-08 | avant | 80.3 | 3874 | 9 |
| paire-08 | jeu-auteur | 80.3 | 3874 | 9 |
| paire-09 | avant | 84.1 | 3193 | 1080 |
| paire-09 | jeu-auteur | 84.1 | 3193 | 1080 |
| paire-10 | avant | 129 | 1865 | 1696 |
| paire-10 | jeu-auteur | 129 | 1865 | 1696 |

Images (jeu-auteur) : demandées 13421, rendues 13421, sans géométrie 0, en erreur 0, plafond 0, budget 0.

## Libération mémoire

| paire | série | recul après détection (Mio) | recul après libération des IFC (Mio) |
|---|---|---|---|
| paire-01 | jeu-auteur | 1 | - |
| paire-02 | jeu-auteur | -1 | - |
| paire-03 | jeu-auteur | 4 | - |
| paire-04 | jeu-auteur | 0 | - |
| paire-05 | jeu-auteur | 0 | - |
| paire-06 | jeu-auteur | 0 | - |
| paire-07 | jeu-auteur | 0 | - |
| paire-08 | jeu-auteur | 0 | - |
| paire-09 | jeu-auteur | 0 | - |
| paire-10 | jeu-auteur | 1 | - |

## Décisions proposées pour les phases 8 et 9

- mémoire partielle : phase 8 : détection en sous-processus à retenir (protection n°6 du conseil) (recul minimal 256 Mio).
- jeu-auteur : part ouverture + triangulation 69.7 % : EXE-02 candidat.
- jeu-auteur : 28.94 ms par image, projection 9.1 %, dessin 937.8 %, PNG 28.7 % ; phase 9 : cible prioritaire = dessin.
- jeu-auteur : fusible déclenché : 0 paire(s), 0 image(s) hors budget.

## Preuve (PERF-06)

Preuve PERF-06 (jeu-auteur) : tenu (10 paire(s) mesurée(s) sous 8 192 Mio et 3 600 s ; pic maximal 6227 Mio ; durée maximale 427 s).

### jeu-auteur

| paire | statut | durée totale (s) | pic du Job (Mio) | sujets BCF |
|---|---|---|---|---|
| paire-01 | mesurée | 324.1 | 4591 | 2742 |
| paire-02 | mesurée | 189.6 | 3743 | 1627 |
| paire-03 | mesurée | 427 | 6227 | 3690 |
| paire-04 | mesurée | 170.9 | 4319 | 1114 |
| paire-05 | mesurée | 64.2 | 3686 | 0 |
| paire-06 | mesurée | 56.2 | 3193 | 9 |
| paire-07 | mesurée | 230.8 | 3941 | 1454 |
| paire-08 | mesurée | 80.3 | 3874 | 9 |
| paire-09 | mesurée | 84.1 | 3193 | 1080 |
| paire-10 | mesurée | 129 | 1865 | 1696 |

Seuils : plafonds 8 192 Mio et 3 600 s exigés ; chaque paire mesurée, sans erreur, pic < 8 192 Mio, durée < 3 600 s ; aucune paire non mesurée ni non rejouable.
