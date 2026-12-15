# Phase 10 contre la série E de la phase 9

## Conditions

| série | commit | plafond (Mio) | délai (s) |
|---|---|---|---|
| avant | 8a8b5dd1a3 | 8192 | 3600 |
| serie-f | 042d27bbd7 | 8192 | 3600 |
| serie-g | 042d27bbd7 | 8192 | 3600 |
| serie-g2 | 042d27bbd7 | 8192 | 3600 |

## Conflits détectés

| paire | avant | serie-f | serie-g | serie-g2 |
|---|---|---|---|---|
| paire-01 | 1114 | 1114 | 1114 | 1114 |
| paire-02 | 2742 | 2742 | 2742 | 2742 |
| paire-03 | 3690 | 3690 | 3690 | 3690 |
| paire-04 | 1627 | 1627 | 1627 | 1627 |

Conflits identiques à la référence : oui (12/12)

## Étapes par paire

### paire-01

| étape | durée avant (s) | durée serie-f (s) | durée serie-g (s) | durée serie-g2 (s) | commit fin avant (Mio) | commit fin serie-f (Mio) | commit fin serie-g (Mio) | commit fin serie-g2 (Mio) |
|---|---|---|---|---|---|---|---|---|
| open | 19.89 | 18.45 | 18.71 | 18.74 | 2675 | 2676 | 2676 | 2674 |
| tree_init | 0.01 | 0.01 | 0.01 | 0.01 | 2677 | 2677 | 2677 | 2675 |
| select_a | 1.43 | 1.4 | 1.43 | 1.6 | 2684 | 2685 | 2686 | 2684 |
| triangulate_a | 27.02 | 27.25 | 34.81 | 5.71 | 3833 | 3599 | 3632 | 3480 |
| select_b | 0.24 | 0.25 | 0.25 | 0.27 | 3603 | 3602 | 3635 | 3482 |
| triangulate_b | 28.09 | 27.4 | 32.26 | 1.49 | 3924 | 3922 | 3771 | 3615 |
| detect | 0.63 | 0.63 | 0.63 | 0.77 | 3739 | 3744 | 3785 | 3668 |
| release_detection | 0.01 | 0.01 | 0.01 | 0.01 | 3739 | 3744 | 3788 | 3647 |
| prepare | 0.01 | 0.01 | 0.02 | 0.02 | 3739 | 3744 | 3788 | 3647 |
| write_clashes | 0.01 | 0.01 | 0.01 | 0.01 | 3740 | 3744 | 3789 | 3647 |
| titles | 0.2 | 0.21 | 0.22 | 0.31 | 3769 | 3775 | 3786 | 3676 |
| bcf_doc | 0.01 | 0.01 | 0.01 | 0.01 | 3769 | 3775 | 3786 | 3676 |
| triangulate_conflicts | 43.05 | 38.92 | 49.31 | 0.11 | 3899 | 3919 | 3905 | 3676 |
| images | 23.2 | 24.08 | 20.07 | 20.01 | 49 | 48 | 48 | 47 |
| bcf_write | 6.85 | 6.84 | 7.2 | 6.93 | 47 | 48 | 48 | 47 |
| finalize | 0.01 | 0.01 | 0.01 | 0.01 | 49 | 48 | 48 | 47 |
| geometry_cache_key (ajoutée) | - | - | 0.32 | 0.33 | - | - | 43 | 43 |
| geometry_cache_write (ajoutée) | - | - | 0.47 | 0.1 | - | - | 3788 | 3647 |

### paire-02

| étape | durée avant (s) | durée serie-f (s) | durée serie-g (s) | durée serie-g2 (s) | commit fin avant (Mio) | commit fin serie-f (Mio) | commit fin serie-g (Mio) | commit fin serie-g2 (Mio) |
|---|---|---|---|---|---|---|---|---|
| open | 18.33 | 20.41 | 18.68 | 18.7 | 2675 | 2678 | 2674 | 2677 |
| tree_init | 0.01 | 0.01 | 0.01 | 0.01 | 2676 | 2679 | 2675 | 2678 |
| select_a | 1.42 | 1.66 | 1.41 | 1.48 | 2691 | 2694 | 2690 | 2693 |
| triangulate_a | 51.09 | 62.25 | 30.61 | 7.52 | 4415 | 3899 | 3858 | 3699 |
| select_b | 0.24 | 0.26 | 0.25 | 0.28 | 3898 | 3896 | 3856 | 3695 |
| triangulate_b | 27.83 | 32.06 | 1.36 | 1.31 | 4169 | 4186 | 3994 | 3828 |
| detect | 0.9 | 0.93 | 0.93 | 0.89 | 4172 | 4189 | 4030 | 3910 |
| release_detection | 0.02 | 0.02 | 0.01 | 0.01 | 4169 | 4188 | 4021 | 3886 |
| prepare | 0.03 | 0.04 | 0.04 | 0.04 | 4169 | 4188 | 4021 | 3886 |
| write_clashes | 0.02 | 0.03 | 0.02 | 0.03 | 4169 | 4188 | 4021 | 3886 |
| titles | 0.54 | 0.54 | 0.52 | 0.56 | 4197 | 4216 | 4016 | 3914 |
| bcf_doc | 0.03 | 0.03 | 0.03 | 0.03 | 4197 | 4216 | 4016 | 3914 |
| triangulate_conflicts | 57.02 | 71.66 | 19.64 | 0.23 | 4217 | 4245 | 4033 | 3914 |
| images | 59.66 | 51.96 | 50.87 | 50.76 | 55 | 57 | 57 | 57 |
| bcf_write | 16.04 | 16.38 | 16.29 | 16.4 | 54 | 54 | 55 | 55 |
| finalize | 0.02 | 0.02 | 0.02 | 0.02 | 56 | 56 | 56 | 55 |
| geometry_cache_key (ajoutée) | - | - | 0.33 | 0.33 | - | - | 43 | 43 |
| geometry_cache_write (ajoutée) | - | - | 0.13 | 0.08 | - | - | 4023 | 3889 |

### paire-03

| étape | durée avant (s) | durée serie-f (s) | durée serie-g (s) | durée serie-g2 (s) | commit fin avant (Mio) | commit fin serie-f (Mio) | commit fin serie-g (Mio) | commit fin serie-g2 (Mio) |
|---|---|---|---|---|---|---|---|---|
| open | 18.26 | 18.77 | 18.8 | 18.83 | 2675 | 2676 | 2674 | 2676 |
| tree_init | 0.01 | 0.01 | 0.01 | 0.01 | 2676 | 2677 | 2676 | 2677 |
| select_a | 0.38 | 0.4 | 0.38 | 0.38 | 2693 | 2693 | 2692 | 2694 |
| triangulate_a | 166.54 | 163.83 | 125.91 | 9.32 | 6159 | 4125 | 4279 | 3886 |
| select_b | 0.1 | 0.1 | 0.09 | 0.09 | 4366 | 4123 | 4278 | 3883 |
| triangulate_b | 30.67 | 30.7 | 1.34 | 1.3 | 4613 | 4434 | 4371 | 4017 |
| detect | 1.16 | 1.13 | 1.12 | 1.15 | 4634 | 4481 | 4462 | 4126 |
| release_detection | 0.02 | 0.02 | 0.02 | 0.02 | 4629 | 4477 | 4441 | 4100 |
| prepare | 0.05 | 0.05 | 0.05 | 0.05 | 4629 | 4477 | 4441 | 4100 |
| write_clashes | 0.04 | 0.03 | 0.03 | 0.03 | 4630 | 4479 | 4441 | 4100 |
| titles | 0.56 | 0.66 | 0.59 | 0.59 | 4658 | 4507 | 4436 | 4127 |
| bcf_doc | 0.04 | 0.04 | 0.04 | 0.04 | 4658 | 4507 | 4436 | 4127 |
| triangulate_conflicts | 66.68 | 68.2 | 5.07 | 0.27 | 4686 | 4569 | 4438 | 4127 |
| images | 6.18 | 5.79 | 5.83 | 5.88 | 60 | 59 | 59 | 60 |
| bcf_write | 13.11 | 17.23 | 13.8 | 13.83 | 59 | 58 | 58 | 59 |
| finalize | 0.03 | 0.03 | 0.03 | 0.03 | 59 | 59 | 59 | 60 |
| geometry_cache_key (ajoutée) | - | - | 0.34 | 0.34 | - | - | 43 | 43 |
| geometry_cache_write (ajoutée) | - | - | 0.18 | 0.08 | - | - | 4445 | 4105 |

### paire-04

| étape | durée avant (s) | durée serie-f (s) | durée serie-g (s) | durée serie-g2 (s) | commit fin avant (Mio) | commit fin serie-f (Mio) | commit fin serie-g (Mio) | commit fin serie-g2 (Mio) |
|---|---|---|---|---|---|---|---|---|
| open | 18.76 | 18.5 | 18.63 | 18.79 | 2676 | 2676 | 2674 | 2675 |
| tree_init | 0.01 | 0.01 | 0.01 | 0.01 | 2677 | 2677 | 2676 | 2676 |
| select_a | 1.33 | 1.39 | 1.37 | 1.38 | 2685 | 2686 | 2684 | 2685 |
| triangulate_a | 24.27 | 24.7 | 2.08 | 1.86 | 3233 | 3048 | 2903 | 2904 |
| select_b | 0.24 | 0.27 | 0.26 | 0.26 | 3062 | 3049 | 2905 | 2906 |
| triangulate_b | 28.57 | 28.26 | 1.35 | 1.33 | 3346 | 3175 | 3038 | 3039 |
| detect | 0.41 | 0.35 | 0.36 | 0.36 | 3348 | 3184 | 3073 | 3074 |
| release_detection | 0.02 | 0.01 | 0.01 | 0.01 | 3348 | 3184 | 3055 | 3057 |
| prepare | 0.03 | 0.02 | 0.02 | 0.02 | 3348 | 3184 | 3055 | 3057 |
| write_clashes | 0.02 | 0.01 | 0.01 | 0.01 | 3348 | 3185 | 3055 | 3057 |
| titles | 0.41 | 0.35 | 0.36 | 0.34 | 3380 | 3216 | 3087 | 3089 |
| bcf_doc | 0.02 | 0.02 | 0.02 | 0.02 | 3380 | 3216 | 3087 | 3089 |
| triangulate_conflicts | 21.73 | 22.17 | 0.14 | 0.14 | 3380 | 3250 | 3087 | 3089 |
| images | 40.41 | 35.63 | 34.5 | 34.83 | 51 | 51 | 51 | 52 |
| bcf_write | 9.7 | 9.87 | 9.84 | 9.88 | 51 | 51 | 51 | 51 |
| finalize | 0.02 | 0.02 | 0.02 | 0.02 | 52 | 52 | 53 | 52 |
| geometry_cache_key (ajoutée) | - | - | 0.33 | 0.33 | - | - | 43 | 43 |
| geometry_cache_write (ajoutée) | - | - | 0.04 | 0.04 | - | - | 3055 | 3057 |

## Totaux

| paire | série | durée totale (s) | pic du Job (Mio) | sujets BCF |
|---|---|---|---|---|
| paire-01 | avant | 152 | 4318 | 1114 |
| paire-01 | serie-f | 146.5 | 4323 | 1114 |
| paire-01 | serie-g | 166.8 | 4368 | 1114 |
| paire-01 | serie-g2 | 57.4 | 3724 | 1114 |
| paire-02 | avant | 234.9 | 4569 | 2742 |
| paire-02 | serie-f | 259.2 | 4584 | 2742 |
| paire-02 | serie-g | 142.1 | 4139 | 2742 |
| paire-02 | serie-g2 | 99.7 | 3965 | 2742 |
| paire-03 | avant | 306.9 | 6226 | 3690 |
| paire-03 | serie-f | 308 | 6224 | 3690 |
| paire-03 | serie-g | 174.7 | 5468 | 3690 |
| paire-03 | serie-g2 | 53.3 | 4187 | 3690 |
| paire-04 | avant | 147.3 | 3737 | 1627 |
| paire-04 | serie-f | 142.5 | 3743 | 1627 |
| paire-04 | serie-g | 70.3 | 3194 | 1627 |
| paire-04 | serie-g2 | 70.6 | 3193 | 1627 |

Images (serie-f) : demandées 9173, rendues 9173, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Images (serie-g) : demandées 9173, rendues 9173, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Images (serie-g2) : demandées 9173, rendues 9173, sans géométrie 0, en erreur 0, plafond 0, budget 0.

## Libération mémoire

| paire | série | recul après détection (Mio) | recul après libération des IFC (Mio) |
|---|---|---|---|
| paire-01 | serie-f | 0 | - |
| paire-01 | serie-g | -3 | - |
| paire-01 | serie-g2 | 21 | - |
| paire-02 | serie-f | 1 | - |
| paire-02 | serie-g | 9 | - |
| paire-02 | serie-g2 | 24 | - |
| paire-03 | serie-f | 4 | - |
| paire-03 | serie-g | 21 | - |
| paire-03 | serie-g2 | 26 | - |
| paire-04 | serie-f | 0 | - |
| paire-04 | serie-g | 18 | - |
| paire-04 | serie-g2 | 17 | - |

## Décisions proposées pour les phases 8 et 9

- mémoire partielle : phase 8 : détection en sous-processus à retenir (protection n°6 du conseil) (recul minimal 256 Mio).
- serie-f : part ouverture + triangulation 79.3 % : EXE-02 candidat.
- serie-f : 12.8 ms par image, projection 11.8 %, dessin 921.7 %, PNG 32.5 % ; phase 9 : cible prioritaire = dessin.
- serie-f : fusible déclenché : 0 paire(s), 0 image(s) hors budget.
- serie-g : part ouverture + triangulation 69.4 % : EXE-02 candidat.
- serie-g : 12.13 ms par image, projection 12.1 %, dessin 915.6 %, PNG 33 % ; phase 9 : cible prioritaire = dessin.
- serie-g : fusible déclenché : 0 paire(s), 0 image(s) hors budget.
- serie-g2 : part ouverture + triangulation 39.7 % : EXE-02 à écarter sauf nouvelle mesure.
- serie-g2 : 12.15 ms par image, projection 12.3 %, dessin 918.2 %, PNG 32.9 % ; phase 9 : cible prioritaire = dessin.
- serie-g2 : fusible déclenché : 0 paire(s), 0 image(s) hors budget.

## Cache de géométrie (phase 10)

Cache de géométrie, usage détection : écarté (critère 3 : surcoût à froid supérieur à 5 % + 2 s (paire-01 : 68.5 s contre 55.3 s)).
Cache de géométrie, usage rendu : écarté (critère 3 : surcoût à froid supérieur à 5 % + 2 s (paire-01 : 49.3 s contre 38.9 s)).

### Usage détection

| paire | étapes témoin (s) | étapes essai (s) | ratio | pic témoin (Mio) | pic essai (Mio) |
|---|---|---|---|---|---|
| paire-01 | 55.3 | 68.5 | 1.24 | 4323 | 4368 |
| paire-02 | 95.2 | 33.4 | 0.35 | 4584 | 4139 |
| paire-03 | 195.7 | 128.9 | 0.66 | 6224 | 5468 |
| paire-04 | 53.3 | 4.2 | 0.08 | 3743 | 3194 |

### Usage rendu

| paire | étapes témoin (s) | étapes essai (s) | ratio | pic témoin (Mio) | pic essai (Mio) |
|---|---|---|---|---|---|
| paire-01 | 38.9 | 49.3 | 1.27 | 4323 | 4368 |
| paire-02 | 71.7 | 19.6 | 0.27 | 4584 | 4139 |
| paire-03 | 68.2 | 5.1 | 0.07 | 6224 | 5468 |
| paire-04 | 22.2 | 0.1 | 0.01 | 3743 | 3194 |

Seuils : sorties identiques, étapes de l'essai ≤ 0,80 fois le témoin, première paire de l'essai ≤ 1,05 fois le témoin + 2 s, pic du Job ≤ témoin + 256 Mio et sous le plafond.

Écart au conseil d'approche : le cache disque avait été écarté sur la prémisse que l'arbre ne se nourrit que de l'itérateur ; prémisse réfutée par la recherche de la phase 10 (arbre reconstruit depuis des tableaux, conflits identiques au bit près). Regroupement `pairs[]` écarté : changement de contrat (COMP-01) et travail sérialisé.
