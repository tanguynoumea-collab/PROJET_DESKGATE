# Preuve PERF-06 : jeu de l'auteur, 3 modèles, sans sanitaire, sprinklers ni électricité ; pas les 18 paires du run du testeur

Date : 2026-12-15

## Environnement

- Commit : f218347c4709afec354299b16e5d970dde3d306d (v0.1-224-gf218347)
- Empreinte uv.lock : 14daf2703a83ff9705bc46f9f762fe81bf01c3dc4279d3e5945ffd2acab1ec91
- Processeur : AMD64 Family 25 Model 33 Stepping 2, AuthenticAMD, 24 cœurs logiques
- RAM : 32681 Mio ; Windows 10.0.26300 ; Python Python 3.14.4
- IfcOpenShell : 0.9.0.post1

## Protocole

- Plafond du Job : 8192 Mio ; délai : 3600.0 s
- Passes par paire : 1 (médiane des passes de rejeu : 0)
- Échantillonnage : pilote 10.0 Hz, plugin 10.0 Hz
- Mémoire libre au départ : 9381 Mio ; minimale : 4933 Mio

## Jeu de paires mesurées

| paire | type | schémas | tailles (Mio) | sélection A | sélection B | conflits | groupes | sujets BCF | statut | durée totale (s) | pic du Job (Mio) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| paire-01 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 23445 | 8070 | 2742 | 2742 | 2742 | mesurée | 324.1 | 4591 |
| paire-02 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 8477 | 8070 | 1627 | 1627 | 1627 | mesurée | 189.6 | 3743 |
| paire-03 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 34628 | 8070 | 3690 | 3690 | 3690 | mesurée | 427 | 6227 |
| paire-04 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 14967 | 8070 | 1114 | 1114 | 1114 | mesurée | 170.9 | 4319 |
| paire-05 | deux_fichiers | IFC2X3 | 507.2, 2.8 | 14967 | 1163 | 0 | 0 | 0 | mesurée | 64.2 | 3686 |
| paire-06 | deux_fichiers | IFC2X3 | 507.2, 2.8 | 8477 | 1163 | 9 | 9 | 9 | mesurée | 56.2 | 3193 |
| paire-07 | un_fichier | IFC2X3 | 507.2 | 14967 | 14967 | 1454 | 1454 | 1454 | mesurée | 230.8 | 3941 |
| paire-08 | auto | IFC2X3 | 507.2 | 14967 | 8477 | 9 | 9 | 9 | mesurée | 80.3 | 3874 |
| paire-09 | un_fichier | IFC2X3 | 507.2 | 8477 | 8477 | 1080 | 1080 | 1080 | mesurée | 84.1 | 3193 |
| paire-10 | deux_fichiers | IFC2X3 | 48.7, 2.8 | 8070 | 1163 | 1696 | 1696 | 1696 | mesurée | 129 | 1865 |

## Étapes par paire

### paire-01

Statut : mesurée.
Images : demandées 2742, rendues 2742, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 3277 maillage(s) pour 3277 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 25 Mio.
Frontière de processus : surcoût 1.545 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 26.81 | 0.99 | 2676 | 3147 | exact | 3193 |  |
| tree_init | 0.01 | 0 | 2677 | 2677 | minorant | - |  |
| select_a | 1.89 | 1.01 | 2692 | 2692 | minorant | 3193 |  |
| triangulate_a | 56.09 | 4.62 | 3950 | 4427 | exact | 4473 | aveugle |
| select_b | 0.3 | 1.04 | 3948 | 3948 | minorant | 4473 |  |
| triangulate_b | 29.23 | 4.56 | 4190 | 4546 | exact | 4591 | aveugle |
| detect | 1.22 | 7.61 | 4196 | 4196 | minorant | 4591 | aveugle |
| release_detection | 0.04 | 0.86 | 4195 | 4196 | minorant | - |  |
| prepare | 0.05 | 0.96 | 4195 | 4195 | minorant | 4591 |  |
| write_clashes | 0.03 | 1.07 | 4195 | 4195 | minorant | - |  |
| titles | 0.63 | 0.99 | 4223 | 4223 | minorant | 4591 |  |
| bcf_doc | 0.05 | 0.66 | 4223 | 4223 | minorant | - |  |
| triangulate_conflicts | 62.81 | 4.35 | 4256 | 4281 | minorant | 4591 | aveugle |
| images | 103.85 | 0 | 56 | 57 | exact | 4591 |  |
| bcf_write | 39.25 | 0 | 54 | 55 | minorant | 4591 |  |
| finalize | 0.03 | 1.15 | 55 | 62 | exact | 4591 |  |

### paire-02

Statut : mesurée.
Images : demandées 1627, rendues 1627, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 2172 maillage(s) pour 2172 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 11 Mio.
Frontière de processus : surcoût 1.529 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 28.2 | 0.98 | 2675 | 3148 | exact | 3194 |  |
| tree_init | 0.01 | 0 | 2676 | 2676 | minorant | - |  |
| select_a | 1.88 | 0.98 | 2685 | 2686 | minorant | 3194 |  |
| triangulate_a | 27.8 | 4.66 | 3064 | 3269 | exact | 3315 |  |
| select_b | 0.37 | 0.94 | 3065 | 3065 | minorant | 3315 |  |
| triangulate_b | 32.32 | 4.5 | 3172 | 3697 | exact | 3743 | aveugle |
| detect | 0.56 | 6.56 | 3185 | 3185 | minorant | 3743 |  |
| release_detection | 0.02 | 1.29 | 3186 | 3186 | minorant | 3743 |  |
| prepare | 0.04 | 0.79 | 3186 | 3186 | minorant | - |  |
| write_clashes | 0.02 | 0.84 | 3187 | 3189 | minorant | - |  |
| titles | 0.46 | 0.99 | 3217 | 3217 | minorant | 3743 |  |
| bcf_doc | 0.02 | 1.35 | 3217 | 3217 | minorant | 3743 |  |
| triangulate_conflicts | 25.33 | 3.91 | 3231 | 3256 | minorant | 3743 | aveugle |
| images | 56.69 | 0.01 | 51 | 52 | exact | 3743 |  |
| bcf_write | 14.21 | 0.01 | 51 | 51 | minorant | 3743 |  |
| finalize | 0.02 | 1.41 | 52 | 54 | exact | 3743 |  |

### paire-03

Statut : mesurée.
Images : demandées 3690, rendues 3690, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 4161 maillage(s) pour 4161 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 27 Mio.
Frontière de processus : surcoût 1.523 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 26.46 | 0.99 | 2676 | 3148 | exact | 3194 |  |
| tree_init | 0.01 | 2.58 | 2678 | 2678 | minorant | - |  |
| select_a | 0.51 | 1.02 | 2694 | 2694 | minorant | 3194 |  |
| triangulate_a | 175.38 | 4.47 | 4356 | 6181 | exact | 6227 | aveugle |
| select_b | 0.14 | 0.97 | 4354 | 4354 | minorant | 6227 |  |
| triangulate_b | 33.37 | 4.49 | 4603 | 4932 | minorant | 6227 | aveugle |
| detect | 1.71 | 6.42 | 4622 | 4622 | minorant | 6227 | aveugle |
| release_detection | 0.05 | 0.67 | 4618 | 4622 | minorant | 6227 |  |
| prepare | 0.07 | 0.89 | 4618 | 4618 | minorant | - |  |
| write_clashes | 0.05 | 0.98 | 4619 | 4627 | minorant | 6227 |  |
| titles | 0.73 | 0.94 | 4647 | 4647 | minorant | 6227 |  |
| bcf_doc | 0.05 | 0.94 | 4647 | 4647 | minorant | - |  |
| triangulate_conflicts | 77.58 | 4.43 | 4710 | 4733 | minorant | 6227 | aveugle |
| images | 88.03 | 0.01 | 59 | 61 | exact | 6227 |  |
| bcf_write | 21.17 | 0.01 | 59 | 59 | minorant | 6227 |  |
| finalize | 0.03 | 0.55 | 59 | 65 | exact | - |  |

### paire-04

Statut : mesurée.
Images : demandées 1114, rendues 1114, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 1187 maillage(s) pour 1187 objet(s) en conflit, 0 doublon(s), 4 itérateur(s), magasin 14 Mio.
Frontière de processus : surcoût 1.183 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 20.9 | 0.99 | 2676 | 3147 | exact | 3193 |  |
| tree_init | 0.01 | 5.22 | 2677 | 2677 | minorant | 3193 |  |
| select_a | 1.58 | 0.97 | 2685 | 2686 | minorant | 3193 |  |
| triangulate_a | 34.88 | 4.52 | 3592 | 3855 | exact | 3901 | aveugle |
| select_b | 0.33 | 1.01 | 3594 | 3594 | minorant | 3901 |  |
| triangulate_b | 28.63 | 4.55 | 3718 | 4273 | exact | 4319 | aveugle |
| detect | 0.69 | 7.94 | 3735 | 3735 | minorant | 4319 |  |
| release_detection | 0.02 | 0.84 | 3735 | 3735 | minorant | - |  |
| prepare | 0.02 | 0.84 | 3735 | 3735 | minorant | - |  |
| write_clashes | 0.01 | 1.33 | 3735 | 3735 | minorant | - |  |
| titles | 0.22 | 1 | 3766 | 3766 | minorant | 4319 |  |
| bcf_doc | 0.01 | 1.33 | 3766 | 3766 | minorant | 4319 |  |
| triangulate_conflicts | 38.77 | 4.42 | 3914 | 3938 | minorant | 4319 | aveugle |
| images | 32.8 | 0.01 | 48 | 48 | minorant | 4319 |  |
| bcf_write | 10.67 | 0.01 | 47 | 47 | minorant | 4319 |  |
| finalize | 0.02 | 0.89 | 47 | 50 | exact | - |  |

### paire-05

Statut : mesurée.
Images : demandées 0, rendues 0, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : bcf_skipped_no_clash.
Frontière de processus : surcoût 1.455 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 25.1 | 0.99 | 2505 | 3147 | exact | 3194 |  |
| tree_init | 0.01 | 1.6 | 2506 | 2506 | minorant | - |  |
| select_a | 1.9 | 1 | 2513 | 2515 | minorant | 3194 |  |
| triangulate_a | 33.83 | 4.48 | 3380 | 3639 | exact | 3686 | aveugle |
| select_b | 0.02 | 0 | 3380 | 3380 | minorant | - |  |
| triangulate_b | 1.77 | 4.05 | 3383 | 3403 | minorant | 3686 |  |
| detect | 0.07 | 1.04 | 3383 | 3383 | minorant | 3686 |  |
| release_detection | 0.03 | 1.15 | 3383 | 3383 | minorant | - |  |
| prepare | 0 | - | 3383 | 3383 | minorant | - |  |
| write_clashes | 0 | 0 | 3383 | 3383 | minorant | - |  |
| finalize | 0 | 0 | 43 | 43 | minorant | - |  |

### paire-06

Statut : mesurée.
Images : demandées 9, rendues 9, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : mapping_missing.
Triangulation des conflits : 1 passe, 13 maillage(s) pour 13 objet(s) en conflit, 0 doublon(s), 2 itérateur(s), magasin 0 Mio.
Frontière de processus : surcoût 1.381 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 23.11 | 0.98 | 2504 | 3146 | exact | 3193 |  |
| tree_init | 0.01 | 0 | 2505 | 2505 | minorant | - |  |
| select_a | 1.54 | 0.99 | 2512 | 2513 | minorant | 3193 |  |
| triangulate_a | 24.5 | 4.84 | 2861 | 3034 | minorant | 3193 |  |
| select_b | 0.02 | 0.8 | 2860 | 2860 | minorant | 3193 |  |
| triangulate_b | 1.45 | 4.51 | 2863 | 2876 | minorant | 3193 |  |
| detect | 0.05 | 0.92 | 2864 | 2864 | minorant | - |  |
| release_detection | 0.02 | 1.55 | 2864 | 2864 | minorant | 3193 |  |
| prepare | 0 | - | 2864 | 2864 | minorant | - |  |
| write_clashes | 0 | 0 | 2864 | 2864 | minorant | - |  |
| titles | 0.03 | 1.03 | 2896 | 2896 | minorant | - |  |
| bcf_doc | 0 | - | 2896 | 2896 | minorant | - |  |
| triangulate_conflicts | 0.29 | 0.92 | 2896 | 2896 | minorant | 3193 |  |
| images | 2.74 | 0.97 | 96 | 128 | exact | 3193 |  |
| bcf_write | 0.95 | 0 | 96 | 96 | minorant | 3193 |  |
| finalize | 0 | - | 96 | 96 | minorant | - |  |

### paire-07

Statut : mesurée.
Images : demandées 1454, rendues 1454, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 1887 maillage(s) pour 1887 objet(s) en conflit, 0 doublon(s), 3 itérateur(s), magasin 42 Mio.
Frontière de processus : surcoût 1.3 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 21.84 | 0.98 | 2503 | 3148 | exact | 3194 |  |
| tree_init | 0.01 | 4.27 | 2504 | 2504 | minorant | - |  |
| select_a | 1.63 | 0.97 | 2512 | 2514 | minorant | 3194 |  |
| triangulate_a | 30.52 | 4.53 | 3366 | 3627 | exact | 3673 | aveugle |
| detect | 3.56 | 14.29 | 3396 | 3396 | minorant | 3673 | aveugle |
| release_detection | 0.03 | 1.11 | 3396 | 3396 | minorant | - |  |
| prepare | 0.03 | 1 | 3396 | 3396 | minorant | - |  |
| write_clashes | 0.02 | 0.84 | 3397 | 3397 | minorant | - |  |
| titles | 0.35 | 1.02 | 3429 | 3429 | minorant | 3673 |  |
| bcf_doc | 0.02 | 0.94 | 3429 | 3429 | minorant | - |  |
| triangulate_conflicts | 149.07 | 4.43 | 3606 | 3895 | exact | 3941 | aveugle |
| images | 12.16 | 0.01 | 50 | 50 | exact | 3941 |  |
| bcf_write | 10.14 | 0.01 | 49 | 49 | minorant | 3941 |  |
| finalize | 0.02 | 0.84 | 51 | 53 | exact | - |  |

### paire-08

Statut : mesurée.
Images : demandées 9, rendues 9, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 18 maillage(s) pour 18 objet(s) en conflit, 0 doublon(s), 1 itérateur(s), magasin 1 Mio.
Frontière de processus : surcoût 1.229 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.99 | 0.97 | 2501 | 3146 | exact | 3192 |  |
| tree_init | 0.01 | 4.27 | 2503 | 2503 | minorant | - |  |
| select_a | 1.54 | 0.99 | 2509 | 2511 | minorant | 3192 |  |
| triangulate_a | 26.66 | 4.7 | 3363 | 3628 | exact | 3674 | aveugle |
| select_b | 1.48 | 0.98 | 3372 | 3373 | minorant | 3674 |  |
| triangulate_b | 23.14 | 4.69 | 3594 | 3828 | exact | 3874 |  |
| detect | 0.41 | 8.23 | 3612 | 3612 | minorant | 3874 |  |
| release_detection | 0.02 | 1.55 | 3612 | 3612 | minorant | - |  |
| prepare | 0 | - | 3612 | 3612 | minorant | - |  |
| write_clashes | 0 | 0 | 3612 | 3612 | minorant | - |  |
| titles | 0.02 | 0.8 | 3642 | 3642 | minorant | - |  |
| bcf_doc | 0 | - | 3642 | 3642 | minorant | - |  |
| triangulate_conflicts | 5.19 | 4.06 | 3648 | 3661 | minorant | 3874 | aveugle |
| images | 0.71 | 0.98 | 92 | 110 | exact | 3874 |  |
| bcf_write | 0.85 | 0 | 93 | 93 | minorant | 3874 |  |
| finalize | 0 | - | 93 | 93 | minorant | - |  |

### paire-09

Statut : mesurée.
Images : demandées 1080, rendues 1080, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 1819 maillage(s) pour 1819 objet(s) en conflit, 0 doublon(s), 3 itérateur(s), magasin 11 Mio.
Frontière de processus : surcoût 1.23 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 19.84 | 0.98 | 2502 | 3147 | exact | 3193 |  |
| tree_init | 0.01 | 2.82 | 2503 | 2503 | minorant | - |  |
| select_a | 1.45 | 1 | 2510 | 2511 | minorant | 3193 |  |
| triangulate_a | 21.49 | 4.82 | 2848 | 3018 | minorant | 3193 |  |
| detect | 0.78 | 13.2 | 2854 | 2854 | minorant | 3193 |  |
| release_detection | 0.02 | 1 | 2854 | 2854 | minorant | - |  |
| prepare | 0.02 | 1.82 | 2854 | 2854 | minorant | 3193 |  |
| write_clashes | 0.01 | 0 | 2854 | 2854 | minorant | - |  |
| titles | 0.31 | 1 | 2886 | 2886 | minorant | 3193 |  |
| bcf_doc | 0.01 | 1.33 | 2886 | 2886 | minorant | - |  |
| triangulate_conflicts | 17.38 | 4.69 | 2892 | 2929 | minorant | 3193 |  |
| images | 13.45 | 0.01 | 48 | 49 | exact | 3193 |  |
| bcf_write | 7.93 | 0.01 | 48 | 49 | minorant | 3193 |  |
| finalize | 0.01 | 0 | 49 | 49 | exact | - |  |

### paire-10

Statut : mesurée.
Images : demandées 1696, rendues 1696, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : mapping_missing.
Triangulation des conflits : 1 passe, 1219 maillage(s) pour 1219 objet(s) en conflit, 0 doublon(s), 4 itérateur(s), magasin 1 Mio.
Frontière de processus : surcoût 1.059 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 2.17 | 0.97 | 311 | 366 | exact | 412 |  |
| tree_init | 0.01 | 5.22 | 313 | 313 | minorant | - |  |
| select_a | 0.29 | 0.97 | 317 | 317 | minorant | 412 |  |
| triangulate_a | 24.63 | 4.72 | 518 | 1173 | exact | 1219 |  |
| select_b | 0.02 | 0.8 | 518 | 518 | minorant | - |  |
| triangulate_b | 1.39 | 4.35 | 534 | 537 | minorant | 1219 |  |
| detect | 0.13 | 5.29 | 543 | 543 | minorant | 1219 |  |
| release_detection | 0.02 | 1.72 | 542 | 543 | minorant | 1219 |  |
| prepare | 0.02 | 0.7 | 542 | 542 | minorant | - |  |
| write_clashes | 0.01 | 1.07 | 544 | 544 | minorant | - |  |
| titles | 0.23 | 1.02 | 576 | 576 | minorant | 1219 |  |
| bcf_doc | 0.02 | 0.94 | 577 | 577 | minorant | - |  |
| triangulate_conflicts | 9.89 | 3.47 | 578 | 663 | minorant | 1219 | aveugle |
| images | 77.98 | 0.01 | 52 | 52 | exact | 1865 |  |
| bcf_write | 10.97 | 0.01 | 51 | 51 | minorant | 1865 |  |
| finalize | 0.02 | 0.89 | 52 | 53 | exact | - |  |

## Banc de rejeu

Banc non mesuré.

## Écriture du BCF

Banc non mesuré.

## Indicateurs pour les phases 7 à 10

- Part ouverture + sélection + triangulation (seuil de référence EXE-02 : 40 %) :
  - paire-01 : 54.7 %
  - paire-02 : 61.1 %
  - paire-03 : 73.4 %
  - paire-04 : 73.2 %
  - paire-05 : 97.5 %
  - paire-06 : 90.6 %
  - paire-07 : 88 %
  - paire-08 : 95.9 %
  - paire-09 : 71.6 %
  - paire-10 : 29.8 %
  - global : 69.7 %
- Images : 13421 ; 28.94 ms par image ; dessin 937.8 %, PNG 28.7 %, projection 9.1 %
- BCF par sujet (ms) : paire-01 14.31, paire-02 8.73, paire-03 5.74, paire-04 9.58, paire-06 105.89, paire-07 6.97, paire-08 94.33, paire-09 7.34, paire-10 6.47 ; banc : -
- Étapes où l'échantillonneur est aveugle : detect, triangulate_a, triangulate_b, triangulate_conflicts
- Mémoire engagée de fin par étape (Mio) : open 2676, tree_init 2678, select_a 2694, triangulate_a 4356, select_b 4354, triangulate_b 4603, detect 4622, release_detection 4618, prepare 4618, write_clashes 4619, titles 4647, bcf_doc 4647, triangulate_conflicts 4710, images 96, bcf_write 96, finalize 96

## Paires non rejouables sur ce PC

0 paire(s), à mesurer chez le testeur.

## Limites

- Le pic mémoire d'une étape est monotone : quand « minorant » est indiqué, le pic réel peut être plus haut (`peak_exact` faux).
- L'échantillonneur du plugin est aveugle pendant les appels longs de détection (`clash_*_many`) : le pic pilote complète la lecture.
- Le Job est immédiat : les processus enfants sont comptés.
