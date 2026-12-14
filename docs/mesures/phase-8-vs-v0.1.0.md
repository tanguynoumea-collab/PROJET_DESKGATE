# Phase 8 contre la référence v0.1.0

## Conditions

| série | commit | plafond (Mio) | délai (s) |
|---|---|---|---|
| avant | 172a558ec6 | 24576 | 10800 |
| serie-b | 5bdd2d8dc9 | 8192 | 3600 |
| serie-c | 53206f36bc | 8192 | 3600 |
| serie-d | 53206f36bc | 8192 | 3600 |

## Conflits détectés

| paire | avant | serie-b | serie-c | serie-d |
|---|---|---|---|---|
| paire-01 | 1114 | 1114 | 1114 | 1114 |
| paire-02 | 2742 | 2742 | 2742 | 2742 |
| paire-03 | 3690 | 3690 | 3690 | 3690 |
| paire-04 | 1627 | 1627 | 1627 | 1627 |

Conflits identiques à la référence : oui (12/12)

## Étapes par paire

### paire-01

| étape | durée avant (s) | durée serie-b (s) | durée serie-c (s) | durée serie-d (s) | commit fin avant (Mio) | commit fin serie-b (Mio) | commit fin serie-c (Mio) | commit fin serie-d (Mio) |
|---|---|---|---|---|---|---|---|---|
| open | 32.42 | 21.05 | 18.86 | 19.61 | 2674 | 2673 | 2674 | 2675 |
| tree_init | 0.31 | 0.31 | 0.01 | 0.01 | 2675 | 2674 | 2675 | 2676 |
| select_a | 3.85 | 1.5 | 1.36 | 1.44 | 2683 | 2682 | 2683 | 2685 |
| triangulate_a | 45.72 | 24.85 | 20.86 | 22.27 | 3834 | 3831 | 3832 | 3837 |
| select_b | 0.38 | 0.28 | 0.24 | 0.26 | 3596 | 3606 | 3594 | 3635 |
| triangulate_b | 35.71 | 26.22 | 20.4 | 21.73 | 3920 | 3920 | 3921 | 3929 |
| detect | 0.85 | 0.73 | 0.6 | 0.64 | 3735 | 3922 | 3915 | 3930 |
| prepare | 0.03 | 0.02 | 0.02 | 0.02 | 3735 | 3922 | 3915 | 3930 |
| write_clashes | 0.01 | 0.01 | 0.01 | 0.01 | 3737 | 3922 | 3914 | 3930 |
| context (supprimée) | 165.23 | - | - | - | 7115 | - | - | - |
| titles | 0.32 | 0.21 | 0.2 | 0.21 | 7147 | 3954 | 3943 | 3960 |
| bcf_doc | 0.01 | 0.01 | 0.01 | 0.01 | 7147 | 3954 | 3943 | 3960 |
| triangulate_conflicts | 180.12 | 46.08 | 28.72 | 30.86 | 7511 | 3955 | 3944 | 3962 |
| images | 257.61 | 146.75 | 138.67 | 139.83 | 7531 | 3542 | 3343 | 86 |
| bcf_write | 8.74 | 8.46 | 8.16 | 8.5 | 7530 | 3540 | 3343 | 84 |
| finalize | 0.02 | 0.01 | 0.02 | 0.01 | 7530 | 3540 | 3345 | 85 |
| release_detection (ajoutée) | - | 0.02 | 0.01 | 0.02 | - | 3922 | 3915 | 3930 |
| release_ifc (ajoutée) | - | 1.17 | 0.96 | - | - | 3538 | 3326 | - |

### paire-02

| étape | durée avant (s) | durée serie-b (s) | durée serie-c (s) | durée serie-d (s) | commit fin avant (Mio) | commit fin serie-b (Mio) | commit fin serie-c (Mio) | commit fin serie-d (Mio) |
|---|---|---|---|---|---|---|---|---|
| open | 32.38 | 19.06 | 18.19 | 19.33 | 2674 | 2672 | 2674 | 2675 |
| tree_init | 0.02 | 0.01 | 0.01 | 0.01 | 2675 | 2673 | 2675 | 2676 |
| select_a | 2.44 | 1.43 | 1.37 | 1.45 | 2690 | 2688 | 2691 | 2691 |
| triangulate_a | 66.84 | 39.77 | 38.31 | 40.6 | 4416 | 4417 | 4409 | 4416 |
| select_b | 0.45 | 0.26 | 0.24 | 0.26 | 3885 | 3893 | 3946 | 3945 |
| triangulate_b | 34.11 | 20.92 | 20.32 | 21.51 | 4165 | 4162 | 4187 | 4199 |
| detect | 1.23 | 0.95 | 0.9 | 0.98 | 4176 | 3985 | 4190 | 4201 |
| prepare | 0.11 | 0.04 | 0.04 | 0.04 | 4178 | 3985 | 4189 | 4199 |
| write_clashes | 0.03 | 0.03 | 0.02 | 0.03 | 4178 | 3986 | 4189 | 4199 |
| context (supprimée) | 321.6 | - | - | - | 7302 | - | - | - |
| titles | 0.8 | 0.52 | 0.5 | 0.54 | 7334 | 4018 | 4217 | 4227 |
| bcf_doc | 0.02 | 0.03 | 0.03 | 0.03 | 7335 | 4021 | 4217 | 4227 |
| triangulate_conflicts | 259.45 | 52.63 | 43.23 | 44.48 | 7500 | 4111 | 4263 | 4259 |
| images | 766.62 | 329.02 | 308.36 | 315.14 | 7540 | 3701 | 3846 | 95 |
| bcf_write | 26.46 | 19.36 | 18.62 | 19.19 | 7545 | 3700 | 3845 | 91 |
| finalize | 0.02 | 0.02 | 0.02 | 0.02 | 7546 | 3702 | 3845 | 93 |
| release_detection (ajoutée) | - | 0.02 | 0.02 | 0.02 | - | 3984 | 4189 | 4199 |
| release_ifc (ajoutée) | - | 0.94 | 0.93 | - | - | 3694 | 3846 | - |

### paire-03

| étape | durée avant (s) | durée serie-b (s) | durée serie-c (s) | durée serie-d (s) | commit fin avant (Mio) | commit fin serie-b (Mio) | commit fin serie-c (Mio) | commit fin serie-d (Mio) |
|---|---|---|---|---|---|---|---|---|
| open | 25.93 | 19.02 | 18.37 | 19.37 | 2675 | 2675 | 2674 | 2676 |
| tree_init | 0.27 | 0.01 | 0.01 | 0.01 | 2676 | 2676 | 2675 | 2678 |
| select_a | 0.51 | 0.41 | 0.39 | 0.41 | 2693 | 2692 | 2691 | 2693 |
| triangulate_a | 199.9 | 137.34 | 127.87 | 180.75 | 6163 | 6160 | 6158 | 6164 |
| select_b | 0.13 | 0.1 | 0.1 | 0.11 | 4366 | 4362 | 4358 | 4364 |
| triangulate_b | 35.44 | 23.14 | 23.45 | 25.25 | 4606 | 4611 | 4603 | 4614 |
| detect | 1.59 | 1.16 | 1.2 | 1.24 | 4622 | 4628 | 4623 | 4637 |
| prepare | 0.17 | 0.05 | 0.05 | 0.05 | 4625 | 4623 | 4618 | 4634 |
| write_clashes | 0.05 | 0.03 | 0.04 | 0.03 | 4627 | 4625 | 4619 | 4634 |
| context (supprimée) | 289.5 | - | - | - | 7767 | - | - | - |
| titles | 0.74 | 0.59 | 0.58 | 0.59 | 7800 | 4660 | 4647 | 4661 |
| bcf_doc | 0.02 | 0.04 | 0.04 | 0.04 | 7800 | 4664 | 4647 | 4661 |
| triangulate_conflicts | 247.18 | 62.4 | 56.72 | 55.22 | 7699 | 4692 | 4704 | 4726 |
| images | 421.17 | 38.95 | 39.19 | 36.79 | 7751 | 4282 | 4293 | 99 |
| bcf_write | 21 | 18.5 | 19.47 | 15.33 | 7757 | 4281 | 4292 | 97 |
| finalize | 0.02 | 0.03 | 0.04 | 0.03 | 7757 | 4279 | 4293 | 99 |
| release_detection (ajoutée) | - | 0.02 | 0.02 | 0.02 | - | 4623 | 4618 | 4634 |
| release_ifc (ajoutée) | - | 0.94 | 1.18 | - | - | 4274 | 4287 | - |

### paire-04

| étape | durée avant (s) | durée serie-b (s) | durée serie-c (s) | durée serie-d (s) | commit fin avant (Mio) | commit fin serie-b (Mio) | commit fin serie-c (Mio) | commit fin serie-d (Mio) |
|---|---|---|---|---|---|---|---|---|
| open | 27.21 | 18.41 | 20.08 | 18.62 | 2674 | 2675 | 2673 | 2673 |
| tree_init | 0.01 | 0.01 | 0.01 | 0.01 | 2675 | 2676 | 2675 | 2674 |
| select_a | 2.14 | 1.31 | 1.36 | 1.3 | 2684 | 2685 | 2684 | 2683 |
| triangulate_a | 26.85 | 18.28 | 19.34 | 18.47 | 3231 | 3231 | 3231 | 3230 |
| select_b | 0.41 | 0.24 | 0.25 | 0.25 | 3050 | 3040 | 3040 | 3034 |
| triangulate_b | 30.82 | 20.54 | 21.7 | 20.79 | 3345 | 3346 | 3339 | 3338 |
| detect | 0.47 | 0.36 | 0.38 | 0.36 | 3187 | 3192 | 3175 | 3173 |
| prepare | 0.08 | 0.02 | 0.03 | 0.02 | 3188 | 3192 | 3175 | 3173 |
| write_clashes | 0.01 | 0.01 | 0.02 | 0.01 | 3189 | 3193 | 3176 | 3174 |
| context (supprimée) | 173.09 | - | - | - | 6581 | - | - | - |
| titles | 0.28 | 0.32 | 0.33 | 0.32 | 6614 | 3225 | 3208 | 3205 |
| bcf_doc | 0.02 | 0.02 | 0.02 | 0.02 | 6614 | 3227 | 3208 | 3205 |
| triangulate_conflicts | 186.81 | 18.32 | 16.76 | 17.37 | 6685 | 3261 | 3237 | 3223 |
| images | 540.62 | 173.3 | 180.48 | 188.85 | 6725 | 2848 | 2824 | 86 |
| bcf_write | 19.29 | 10.65 | 10.74 | 12.82 | 6727 | 2848 | 2824 | 86 |
| finalize | 0.02 | 0.02 | 0.03 | 0.02 | 6726 | 2849 | 2824 | 86 |
| release_detection (ajoutée) | - | 0.01 | 0.02 | 0.01 | - | 3192 | 3175 | 3173 |
| release_ifc (ajoutée) | - | 0.98 | 1.02 | - | - | 2844 | 2820 | - |

## Totaux

| paire | série | durée totale (s) | pic du Job (Mio) | sujets BCF |
|---|---|---|---|---|
| paire-01 | avant | 733.6 | 8276 | 152 |
| paire-01 | serie-b | 278.2 | 4271 | 1114 |
| paire-01 | serie-c | 239.6 | 4272 | 1114 |
| paire-01 | serie-d | 246.9 | 4321 | 1114 |
| paire-02 | avant | 1515 | 8483 | 520 |
| paire-02 | serie-b | 485.9 | 4519 | 2742 |
| paire-02 | serie-c | 451.9 | 4526 | 2742 |
| paire-02 | serie-d | 465.5 | 4601 | 2742 |
| paire-03 | avant | 1249.9 | 8715 | 526 |
| paire-03 | serie-b | 305 | 6180 | 3690 |
| paire-03 | serie-c | 291 | 6181 | 3690 |
| paire-03 | serie-d | 338.9 | 6228 | 3690 |
| paire-04 | avant | 1009.8 | 7677 | 490 |
| paire-04 | serie-b | 263.3 | 3693 | 1627 |
| paire-04 | serie-c | 273.1 | 3692 | 1627 |
| paire-04 | serie-d | 280.7 | 3736 | 1627 |

Images (serie-b) : demandées 9173, rendues 9173, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Images (serie-c) : demandées 9173, rendues 9173, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Images (serie-d) : demandées 9173, rendues 9173, sans géométrie 0, en erreur 0, plafond 0, budget 0.

## Libération mémoire

| paire | série | recul après détection (Mio) | recul après libération des IFC (Mio) |
|---|---|---|---|
| paire-01 | serie-b | 0 | 417 |
| paire-01 | serie-c | 0 | 618 |
| paire-01 | serie-d | 0 | - |
| paire-02 | serie-b | 1 | 417 |
| paire-02 | serie-c | 1 | 417 |
| paire-02 | serie-d | 2 | - |
| paire-03 | serie-b | 5 | 418 |
| paire-03 | serie-c | 5 | 417 |
| paire-03 | serie-d | 3 | - |
| paire-04 | serie-b | 0 | 417 |
| paire-04 | serie-c | 0 | 417 |
| paire-04 | serie-d | 0 | - |

## Décisions proposées pour les phases 8 et 9

- mémoire partielle : phase 8 : détection en sous-processus à retenir (protection n°6 du conseil) (recul minimal 256 Mio).
- serie-b : part ouverture + triangulation 43.1 % : EXE-02 candidat.
- serie-b : 75 ms par image, projection 3 %, dessin 4.1 %, PNG 71 % ; phase 9 : cible prioritaire = PNG.
- serie-b : fusible déclenché : 0 paire(s), 0 image(s) hors budget.
- serie-c : part ouverture + triangulation 41.3 % : EXE-02 candidat.
- serie-c : 72.68 ms par image, projection 3.2 %, dessin 4.3 %, PNG 72.4 % ; phase 9 : cible prioritaire = PNG.
- serie-c : fusible déclenché : 0 paire(s), 0 image(s) hors budget.
- serie-d : part ouverture + triangulation 43.7 % : EXE-02 candidat.
- serie-d : 74.2 ms par image, projection 3.1 %, dessin 4.3 %, PNG 71.6 % ; phase 9 : cible prioritaire = PNG.
- serie-d : fusible déclenché : 0 paire(s), 0 image(s) hors budget.

## Frontière de processus de détection (phase 8)

Frontière de processus : retenue (4 critères tenus).

| paire | gain mémoire pendant images (Mio) | surcoût (s) | pic du Job témoin (Mio) | pic du Job essai (Mio) |
|---|---|---|---|---|
| paire-01 | 3257 | 1.4 | 4272 | 4321 |
| paire-02 | 3751 | 1.7 | 4526 | 4601 |
| paire-03 | 4194 | 3.5 | 6181 | 6228 |
| paire-04 | 2738 | 1.4 | 3692 | 3736 |

Seuils : gain ≥ 256 Mio, surcoût ≤ 5 s, pic ≤ témoin + 256 Mio, sorties identiques.
