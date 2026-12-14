# Phase 7 contre la référence v0.1.0

## Conditions

| série | commit | plafond (Mio) | délai (s) |
|---|---|---|---|
| avant | 172a558ec6 | 24576 | 10800 |
| serie-a | 5bdd2d8dc9 | 8192 | 3600 |
| serie-b | 5bdd2d8dc9 | 8192 | 3600 |

## Conflits détectés

| paire | avant | serie-a | serie-b |
|---|---|---|---|
| paire-01 | 1114 | 1114 | 1114 |
| paire-02 | 2742 | 2742 | 2742 |
| paire-03 | 3690 | 3690 | 3690 |
| paire-04 | 1627 | 1627 | 1627 |

Conflits identiques à la référence : oui (8/8)

## Étapes par paire

### paire-01

| étape | durée avant (s) | durée serie-a (s) | durée serie-b (s) | commit fin avant (Mio) | commit fin serie-a (Mio) | commit fin serie-b (Mio) |
|---|---|---|---|---|---|---|
| open | 32.42 | 26.54 | 21.05 | 2674 | 2674 | 2673 |
| tree_init | 0.31 | 0.01 | 0.31 | 2675 | 2675 | 2674 |
| select_a | 3.85 | 1.59 | 1.5 | 2683 | 2684 | 2682 |
| triangulate_a | 45.72 | 29.06 | 24.85 | 3834 | 3834 | 3831 |
| select_b | 0.38 | 0.27 | 0.28 | 3596 | 3601 | 3606 |
| triangulate_b | 35.71 | 28.1 | 26.22 | 3920 | 3925 | 3920 |
| detect | 0.85 | 0.77 | 0.73 | 3735 | 3734 | 3922 |
| prepare | 0.03 | 0.05 | 0.02 | 3735 | 3735 | 3922 |
| write_clashes | 0.01 | 0.01 | 0.01 | 3737 | 3735 | 3922 |
| context (supprimée) | 165.23 | - | - | 7115 | - | - |
| titles | 0.32 | 0.26 | 0.21 | 7147 | 3768 | 3954 |
| bcf_doc | 0.01 | 0 | 0.01 | 7147 | 3768 | 3954 |
| triangulate_conflicts | 180.12 | 44.41 | 46.08 | 7511 | 3865 | 3955 |
| images | 257.61 | 28.06 | 146.75 | 7531 | 3457 | 3542 |
| bcf_write | 8.74 | 2.5 | 8.46 | 7530 | 3450 | 3540 |
| finalize | 0.02 | 0.01 | 0.01 | 7530 | 3448 | 3540 |
| release_detection (ajoutée) | - | 0.04 | 0.02 | - | 3735 | 3922 |
| release_ifc (ajoutée) | - | 1.36 | 1.17 | - | 3448 | 3538 |

### paire-02

| étape | durée avant (s) | durée serie-a (s) | durée serie-b (s) | commit fin avant (Mio) | commit fin serie-a (Mio) | commit fin serie-b (Mio) |
|---|---|---|---|---|---|---|
| open | 32.38 | 21.53 | 19.06 | 2674 | 2674 | 2672 |
| tree_init | 0.02 | 0.01 | 0.01 | 2675 | 2676 | 2673 |
| select_a | 2.44 | 1.68 | 1.43 | 2690 | 2691 | 2688 |
| triangulate_a | 66.84 | 51.26 | 39.77 | 4416 | 4410 | 4417 |
| select_b | 0.45 | 0.3 | 0.26 | 3885 | 3896 | 3893 |
| triangulate_b | 34.11 | 28.91 | 20.92 | 4165 | 4157 | 4162 |
| detect | 1.23 | 1.4 | 0.95 | 4176 | 4163 | 3985 |
| prepare | 0.11 | 0.1 | 0.04 | 4178 | 4162 | 3985 |
| write_clashes | 0.03 | 0.02 | 0.03 | 4178 | 4162 | 3986 |
| context (supprimée) | 321.6 | - | - | 7302 | - | - |
| titles | 0.8 | 0.5 | 0.52 | 7334 | 4194 | 4018 |
| bcf_doc | 0.02 | 0.01 | 0.03 | 7335 | 4194 | 4021 |
| triangulate_conflicts | 259.45 | 65.32 | 52.63 | 7500 | 4196 | 4111 |
| images | 766.62 | 79.3 | 329.02 | 7540 | 3782 | 3701 |
| bcf_write | 26.46 | 7.02 | 19.36 | 7545 | 3781 | 3700 |
| finalize | 0.02 | 0.03 | 0.02 | 7546 | 3781 | 3702 |
| release_detection (ajoutée) | - | 0.03 | 0.02 | - | 4162 | 3984 |
| release_ifc (ajoutée) | - | 1.3 | 0.94 | - | 3779 | 3694 |

### paire-03

| étape | durée avant (s) | durée serie-a (s) | durée serie-b (s) | commit fin avant (Mio) | commit fin serie-a (Mio) | commit fin serie-b (Mio) |
|---|---|---|---|---|---|---|
| open | 25.93 | 25.91 | 19.02 | 2675 | 2674 | 2675 |
| tree_init | 0.27 | 0.01 | 0.01 | 2676 | 2676 | 2676 |
| select_a | 0.51 | 0.51 | 0.41 | 2693 | 2692 | 2692 |
| triangulate_a | 199.9 | 180.05 | 137.34 | 6163 | 6147 | 6160 |
| select_b | 0.13 | 0.11 | 0.1 | 4366 | 4354 | 4362 |
| triangulate_b | 35.44 | 28.38 | 23.14 | 4606 | 4605 | 4611 |
| detect | 1.59 | 1.74 | 1.16 | 4622 | 4625 | 4628 |
| prepare | 0.17 | 0.14 | 0.05 | 4625 | 4621 | 4623 |
| write_clashes | 0.05 | 0.04 | 0.03 | 4627 | 4622 | 4625 |
| context (supprimée) | 289.5 | - | - | 7767 | - | - |
| titles | 0.74 | 0.56 | 0.59 | 7800 | 4655 | 4660 |
| bcf_doc | 0.02 | 0.01 | 0.04 | 7800 | 4655 | 4664 |
| triangulate_conflicts | 247.18 | 85.92 | 62.4 | 7699 | 4677 | 4692 |
| images | 421.17 | 15.57 | 38.95 | 7751 | 4269 | 4282 |
| bcf_write | 21 | 4.3 | 18.5 | 7757 | 4267 | 4281 |
| finalize | 0.02 | 0.02 | 0.03 | 7757 | 4267 | 4279 |
| release_detection (ajoutée) | - | 0.06 | 0.02 | - | 4621 | 4623 |
| release_ifc (ajoutée) | - | 1.11 | 0.94 | - | 4259 | 4274 |

### paire-04

| étape | durée avant (s) | durée serie-a (s) | durée serie-b (s) | commit fin avant (Mio) | commit fin serie-a (Mio) | commit fin serie-b (Mio) |
|---|---|---|---|---|---|---|
| open | 27.21 | 21.41 | 18.41 | 2674 | 2674 | 2675 |
| tree_init | 0.01 | 0.01 | 0.01 | 2675 | 2675 | 2676 |
| select_a | 2.14 | 1.48 | 1.31 | 2684 | 2684 | 2685 |
| triangulate_a | 26.85 | 21.77 | 18.28 | 3231 | 3234 | 3231 |
| select_b | 0.41 | 0.27 | 0.24 | 3050 | 3054 | 3040 |
| triangulate_b | 30.82 | 25.61 | 20.54 | 3345 | 3336 | 3346 |
| detect | 0.47 | 0.41 | 0.36 | 3187 | 3186 | 3192 |
| prepare | 0.08 | 0.05 | 0.02 | 3188 | 3186 | 3192 |
| write_clashes | 0.01 | 0.01 | 0.01 | 3189 | 3187 | 3193 |
| context (supprimée) | 173.09 | - | - | 6581 | - | - |
| titles | 0.28 | 0.29 | 0.32 | 6614 | 3219 | 3225 |
| bcf_doc | 0.02 | 0.01 | 0.02 | 6614 | 3219 | 3227 |
| triangulate_conflicts | 186.81 | 22.37 | 18.32 | 6685 | 3239 | 3261 |
| images | 540.62 | 66.24 | 173.3 | 6725 | 2830 | 2848 |
| bcf_write | 19.29 | 4.64 | 10.65 | 6727 | 2830 | 2848 |
| finalize | 0.02 | 0.02 | 0.02 | 6726 | 2831 | 2849 |
| release_detection (ajoutée) | - | 0.02 | 0.01 | - | 3186 | 3192 |
| release_ifc (ajoutée) | - | 1.11 | 0.98 | - | 2821 | 2844 |

## Totaux

| paire | série | durée totale (s) | pic du Job (Mio) | sujets BCF |
|---|---|---|---|---|
| paire-01 | avant | 733.6 | 8276 | 152 |
| paire-01 | serie-a | 163.7 | 4274 | 152 |
| paire-01 | serie-b | 278.2 | 4271 | 1114 |
| paire-02 | avant | 1515 | 8483 | 520 |
| paire-02 | serie-a | 259.8 | 4518 | 520 |
| paire-02 | serie-b | 485.9 | 4519 | 2742 |
| paire-03 | avant | 1249.9 | 8715 | 526 |
| paire-03 | serie-a | 347.3 | 6168 | 526 |
| paire-03 | serie-b | 305 | 6180 | 3690 |
| paire-04 | avant | 1009.8 | 7677 | 490 |
| paire-04 | serie-a | 166.3 | 3689 | 490 |
| paire-04 | serie-b | 263.3 | 3693 | 1627 |

Images (serie-a) : demandées 1688, rendues 1688, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Images (serie-b) : demandées 9173, rendues 9173, sans géométrie 0, en erreur 0, plafond 0, budget 0.

## Libération mémoire

| paire | série | recul après détection (Mio) | recul après libération des IFC (Mio) |
|---|---|---|---|
| paire-01 | serie-a | -1 | 417 |
| paire-01 | serie-b | 0 | 417 |
| paire-02 | serie-a | 1 | 417 |
| paire-02 | serie-b | 1 | 417 |
| paire-03 | serie-a | 4 | 418 |
| paire-03 | serie-b | 5 | 418 |
| paire-04 | serie-a | 0 | 418 |
| paire-04 | serie-b | 0 | 417 |

## Décisions proposées pour les phases 8 et 9

- mémoire partielle : phase 8 : détection en sous-processus à retenir (protection n°6 du conseil) (recul minimal 256 Mio).
- serie-a : part ouverture + triangulation 76.1 % : EXE-02 candidat.
- serie-a : 112.07 ms par image, projection 9.7 %, dessin 10.8 %, PNG 61.5 % ; phase 9 : cible prioritaire = PNG.
- serie-a : fusible déclenché : 0 paire(s), 0 image(s) hors budget.
- serie-b : part ouverture + triangulation 43.1 % : EXE-02 candidat.
- serie-b : 75 ms par image, projection 3 %, dessin 4.1 %, PNG 71 % ; phase 9 : cible prioritaire = PNG.
- serie-b : fusible déclenché : 0 paire(s), 0 image(s) hors budget.
