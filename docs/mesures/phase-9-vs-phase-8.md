# Phase 9 contre la série D de la phase 8

## Conditions

| série | commit | plafond (Mio) | délai (s) |
|---|---|---|---|
| avant | 53206f36bc | 8192 | 3600 |
| serie-e | 8a8b5dd1a3 | 8192 | 3600 |
| serie-e2 | 8a8b5dd1a3 | 8192 | 3600 |

## Conflits détectés

| paire | avant | serie-e | serie-e2 |
|---|---|---|---|
| paire-01 | 1114 | 1114 | 1114 |
| paire-02 | 2742 | 2742 | 2742 |
| paire-03 | 3690 | 3690 | 3690 |
| paire-04 | 1627 | 1627 | 1627 |

Conflits identiques à la référence : oui (8/8)

## Étapes par paire

### paire-01

| étape | durée avant (s) | durée serie-e (s) | durée serie-e2 (s) | commit fin avant (Mio) | commit fin serie-e (Mio) | commit fin serie-e2 (Mio) |
|---|---|---|---|---|---|---|
| open | 19.61 | 19.89 | 18.41 | 2675 | 2675 | 2675 |
| tree_init | 0.01 | 0.01 | 0.01 | 2676 | 2677 | 2676 |
| select_a | 1.44 | 1.43 | 1.41 | 2685 | 2684 | 2684 |
| triangulate_a | 22.27 | 27.02 | 26.84 | 3837 | 3833 | 3835 |
| select_b | 0.26 | 0.24 | 0.24 | 3635 | 3603 | 3613 |
| triangulate_b | 21.73 | 28.09 | 27.34 | 3929 | 3924 | 3928 |
| detect | 0.64 | 0.63 | 0.65 | 3930 | 3739 | 3750 |
| release_detection | 0.02 | 0.01 | 0.01 | 3930 | 3739 | 3751 |
| prepare | 0.02 | 0.01 | 0.01 | 3930 | 3739 | 3751 |
| write_clashes | 0.01 | 0.01 | 0.01 | 3930 | 3740 | 3751 |
| titles | 0.21 | 0.2 | 0.29 | 3960 | 3769 | 3781 |
| bcf_doc | 0.01 | 0.01 | 0.01 | 3960 | 3769 | 3781 |
| triangulate_conflicts | 30.86 | 43.05 | 38.12 | 3962 | 3899 | 3932 |
| images | 139.83 | 23.2 | 44.28 | 86 | 49 | 48 |
| bcf_write | 8.5 | 6.85 | 6.9 | 84 | 47 | 48 |
| finalize | 0.01 | 0.01 | 0.01 | 85 | 49 | 48 |

### paire-02

| étape | durée avant (s) | durée serie-e (s) | durée serie-e2 (s) | commit fin avant (Mio) | commit fin serie-e (Mio) | commit fin serie-e2 (Mio) |
|---|---|---|---|---|---|---|
| open | 19.33 | 18.33 | 18.23 | 2675 | 2675 | 2676 |
| tree_init | 0.01 | 0.01 | 0.01 | 2676 | 2676 | 2677 |
| select_a | 1.45 | 1.42 | 1.41 | 2691 | 2691 | 2693 |
| triangulate_a | 40.6 | 51.09 | 51.31 | 4416 | 4415 | 4410 |
| select_b | 0.26 | 0.24 | 0.24 | 3945 | 3898 | 3951 |
| triangulate_b | 21.51 | 27.83 | 29.29 | 4199 | 4169 | 4194 |
| detect | 0.98 | 0.9 | 0.91 | 4201 | 4172 | 4198 |
| release_detection | 0.02 | 0.02 | 0.02 | 4199 | 4169 | 4197 |
| prepare | 0.04 | 0.03 | 0.03 | 4199 | 4169 | 4197 |
| write_clashes | 0.03 | 0.02 | 0.02 | 4199 | 4169 | 4197 |
| titles | 0.54 | 0.54 | 0.53 | 4227 | 4197 | 4225 |
| bcf_doc | 0.03 | 0.03 | 0.03 | 4227 | 4197 | 4225 |
| triangulate_conflicts | 44.48 | 57.02 | 64.54 | 4259 | 4217 | 4276 |
| images | 315.14 | 59.66 | 113.5 | 95 | 55 | 55 |
| bcf_write | 19.19 | 16.04 | 16.32 | 91 | 54 | 54 |
| finalize | 0.02 | 0.02 | 0.02 | 93 | 56 | 56 |

### paire-03

| étape | durée avant (s) | durée serie-e (s) | durée serie-e2 (s) | commit fin avant (Mio) | commit fin serie-e (Mio) | commit fin serie-e2 (Mio) |
|---|---|---|---|---|---|---|
| open | 19.37 | 18.26 | 18.34 | 2676 | 2675 | 2677 |
| tree_init | 0.01 | 0.01 | 0.01 | 2678 | 2676 | 2678 |
| select_a | 0.41 | 0.38 | 0.39 | 2693 | 2693 | 2694 |
| triangulate_a | 180.75 | 166.54 | 152.02 | 6164 | 6159 | 6159 |
| select_b | 0.11 | 0.1 | 0.11 | 4364 | 4366 | 4358 |
| triangulate_b | 25.25 | 30.67 | 30.8 | 4614 | 4613 | 4603 |
| detect | 1.24 | 1.16 | 1.16 | 4637 | 4634 | 4623 |
| release_detection | 0.02 | 0.02 | 0.03 | 4634 | 4629 | 4618 |
| prepare | 0.05 | 0.05 | 0.05 | 4634 | 4629 | 4618 |
| write_clashes | 0.03 | 0.04 | 0.04 | 4634 | 4630 | 4620 |
| titles | 0.59 | 0.56 | 0.58 | 4661 | 4658 | 4648 |
| bcf_doc | 0.04 | 0.04 | 0.03 | 4661 | 4658 | 4648 |
| triangulate_conflicts | 55.22 | 66.68 | 67.19 | 4726 | 4686 | 4696 |
| images | 36.79 | 6.18 | 12.02 | 99 | 60 | 59 |
| bcf_write | 15.33 | 13.11 | 13.59 | 97 | 59 | 58 |
| finalize | 0.03 | 0.03 | 0.03 | 99 | 59 | 59 |

### paire-04

| étape | durée avant (s) | durée serie-e (s) | durée serie-e2 (s) | commit fin avant (Mio) | commit fin serie-e (Mio) | commit fin serie-e2 (Mio) |
|---|---|---|---|---|---|---|
| open | 18.62 | 18.76 | 18.3 | 2673 | 2676 | 2676 |
| tree_init | 0.01 | 0.01 | 0.01 | 2674 | 2677 | 2677 |
| select_a | 1.3 | 1.33 | 1.29 | 2683 | 2685 | 2685 |
| triangulate_a | 18.47 | 24.27 | 24.35 | 3230 | 3233 | 3234 |
| select_b | 0.25 | 0.24 | 0.24 | 3034 | 3062 | 3045 |
| triangulate_b | 20.79 | 28.57 | 27.67 | 3338 | 3346 | 3340 |
| detect | 0.36 | 0.41 | 0.37 | 3173 | 3348 | 3172 |
| release_detection | 0.01 | 0.02 | 0.01 | 3173 | 3348 | 3172 |
| prepare | 0.02 | 0.03 | 0.02 | 3173 | 3348 | 3172 |
| write_clashes | 0.01 | 0.02 | 0.02 | 3174 | 3348 | 3172 |
| titles | 0.32 | 0.41 | 0.33 | 3205 | 3380 | 3203 |
| bcf_doc | 0.02 | 0.02 | 0.02 | 3205 | 3380 | 3203 |
| triangulate_conflicts | 17.37 | 21.73 | 19.83 | 3223 | 3380 | 3243 |
| images | 188.85 | 40.41 | 69.75 | 86 | 51 | 50 |
| bcf_write | 12.82 | 9.7 | 9.68 | 86 | 51 | 49 |
| finalize | 0.02 | 0.02 | 0.02 | 86 | 52 | 51 |

## Totaux

| paire | série | durée totale (s) | pic du Job (Mio) | sujets BCF |
|---|---|---|---|---|
| paire-01 | avant | 246.9 | 4321 | 1114 |
| paire-01 | serie-e | 152 | 4318 | 1114 |
| paire-01 | serie-e2 | 166 | 4317 | 1114 |
| paire-02 | avant | 465.5 | 4601 | 2742 |
| paire-02 | serie-e | 234.9 | 4569 | 2742 |
| paire-02 | serie-e2 | 298.2 | 4579 | 2742 |
| paire-03 | avant | 338.9 | 6228 | 3690 |
| paire-03 | serie-e | 306.9 | 6226 | 3690 |
| paire-03 | serie-e2 | 299.5 | 6226 | 3690 |
| paire-04 | avant | 280.7 | 3736 | 1627 |
| paire-04 | serie-e | 147.3 | 3737 | 1627 |
| paire-04 | serie-e2 | 173.3 | 3736 | 1627 |

Images (serie-e) : demandées 9173, rendues 9173, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Images (serie-e2) : demandées 9173, rendues 9173, sans géométrie 0, en erreur 0, plafond 0, budget 0.

## Libération mémoire

| paire | série | recul après détection (Mio) | recul après libération des IFC (Mio) |
|---|---|---|---|
| paire-01 | serie-e | 0 | - |
| paire-01 | serie-e2 | -1 | - |
| paire-02 | serie-e | 3 | - |
| paire-02 | serie-e2 | 1 | - |
| paire-03 | serie-e | 5 | - |
| paire-03 | serie-e2 | 5 | - |
| paire-04 | serie-e | 0 | - |
| paire-04 | serie-e2 | 0 | - |

## Décisions proposées pour les phases 8 et 9

- mémoire partielle : phase 8 : détection en sous-processus à retenir (protection n°6 du conseil) (recul minimal 256 Mio).
- serie-e : part ouverture + triangulation 77.7 % : EXE-02 candidat.
- serie-e : 14.11 ms par image, projection 11.4 %, dessin 926.4 %, PNG 31.7 % ; phase 9 : cible prioritaire = dessin.
- serie-e : fusible déclenché : 0 paire(s), 0 image(s) hors budget.
- serie-e2 : part ouverture + triangulation 68.1 % : EXE-02 candidat.
- serie-e2 : 26.11 ms par image, projection 3.9 %, dessin 272.5 %, PNG 11 % ; phase 9 : cible prioritaire = dessin.
- serie-e2 : fusible déclenché : 0 paire(s), 0 image(s) hors budget.

## Moteur de rendu (phase 9)

Moteur de rendu : z-buffer retenu (3 critères tenus).

| paire | images témoin (s) | images essai (s) | ratio | pic témoin (Mio) | pic essai (Mio) | triangles écartés (%) |
|---|---|---|---|---|---|---|
| paire-01 | 139.8 | 23.2 | 0.17 | 4321 | 4318 | 2.3 |
| paire-02 | 315.1 | 59.7 | 0.19 | 4601 | 4569 | 3.3 |
| paire-03 | 36.8 | 6.2 | 0.17 | 6228 | 6226 | 3.7 |
| paire-04 | 188.9 | 40.4 | 0.21 | 3736 | 3737 | 4.4 |

Oracle : z-buffer 0 erreur(s) sur 20000 échantillons (10 sujets, 0 exclus) ; peintre 1424 erreur(s).
Triangles écartés avant dessin : 2.3 % à 4.4 % selon la paire.
