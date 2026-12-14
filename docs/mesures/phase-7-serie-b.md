# Mesure intermédiaire phase 7, série B (group_radius = 0, un sujet par conflit)

Date : 2026-12-14

## Environnement

- Commit : 5bdd2d8dc93ed70e1197a744602854bc1a27cb6b (v0.1-71-g5bdd2d8)
- Empreinte uv.lock : 14daf2703a83ff9705bc46f9f762fe81bf01c3dc4279d3e5945ffd2acab1ec91
- Processeur : AMD64 Family 25 Model 33 Stepping 2, AuthenticAMD, 24 cœurs logiques
- RAM : 32681 Mio ; Windows 10.0.26300 ; Python Python 3.14.4
- IfcOpenShell : 0.9.0.post1

## Protocole

- Plafond du Job : 8192 Mio ; délai : 3600.0 s
- Passes par paire : 1 (médiane des passes de rejeu : 0)
- Échantillonnage : pilote 10.0 Hz, plugin 10.0 Hz
- Mémoire libre au départ : 11515 Mio ; minimale : 6174 Mio

## Jeu de paires mesurées

| paire | type | schémas | tailles (Mio) | sélection A | sélection B | conflits | groupes | sujets BCF | statut | durée totale (s) | pic du Job (Mio) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| paire-01 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 14967 | 8070 | 1114 | 1114 | 1114 | mesurée | 278.2 | 4271 |
| paire-02 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 23445 | 8070 | 2742 | 2742 | 2742 | mesurée | 485.9 | 4519 |
| paire-03 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 34628 | 8070 | 3690 | 3690 | 3690 | mesurée | 305 | 6180 |
| paire-04 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 8477 | 8070 | 1627 | 1627 | 1627 | mesurée | 263.3 | 3693 |

## Étapes par paire

### paire-01

Statut : mesurée.
Images : demandées 1114, rendues 1114, sans géométrie 0, en erreur 0, plafond 0, budget 0.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 21.05 | 0.98 | 2673 | 3145 | exact | 3147 |  |
| tree_init | 0.31 | 0.15 | 2674 | 2674 | minorant | 3147 |  |
| select_a | 1.5 | 0.98 | 2682 | 2683 | minorant | 3147 |  |
| triangulate_a | 24.85 | 4.87 | 3831 | 3850 | exact | 3852 | aveugle |
| select_b | 0.28 | 1 | 3606 | 3606 | minorant | 3852 |  |
| triangulate_b | 26.22 | 4.66 | 3920 | 4269 | exact | 4271 | aveugle |
| detect | 0.73 | 7.43 | 3922 | 3922 | minorant | 4271 |  |
| release_detection | 0.02 | 0.84 | 3922 | 3922 | minorant | - |  |
| prepare | 0.02 | 0.84 | 3922 | 3922 | minorant | - |  |
| write_clashes | 0.01 | 1.45 | 3922 | 3922 | minorant | - |  |
| titles | 0.21 | 1.02 | 3954 | 3954 | minorant | 4271 |  |
| bcf_doc | 0.01 | 0 | 3954 | 3954 | minorant | - |  |
| triangulate_conflicts | 46.08 | 4.19 | 3955 | 3985 | minorant | 4271 | aveugle |
| release_ifc | 1.17 | 1.01 | 3538 | 3955 | minorant | 4271 | aveugle |
| images | 146.75 | 0.96 | 3542 | 3637 | minorant | 4271 |  |
| bcf_write | 8.46 | 0 | 3540 | 3540 | minorant | 4271 |  |
| finalize | 0.01 | 1.14 | 3540 | 3540 | minorant | - |  |

### paire-02

Statut : mesurée.
Images : demandées 2742, rendues 2742, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 19.06 | 1 | 2672 | 3144 | exact | 3145 |  |
| tree_init | 0.01 | 3.92 | 2673 | 2673 | minorant | - |  |
| select_a | 1.43 | 0.99 | 2688 | 2688 | minorant | 3145 |  |
| triangulate_a | 39.77 | 4.99 | 4417 | 4428 | exact | 4430 | aveugle |
| select_b | 0.26 | 0.97 | 3893 | 3893 | minorant | 4430 |  |
| triangulate_b | 20.92 | 4.88 | 4162 | 4518 | exact | 4519 |  |
| detect | 0.95 | 9.43 | 3985 | 3985 | minorant | 4519 |  |
| release_detection | 0.02 | 1.63 | 3984 | 3985 | minorant | - |  |
| prepare | 0.04 | 0.84 | 3985 | 3985 | minorant | - |  |
| write_clashes | 0.03 | 1.24 | 3986 | 3989 | minorant | - |  |
| titles | 0.52 | 0.99 | 4018 | 4018 | minorant | 4519 |  |
| bcf_doc | 0.03 | 1.15 | 4021 | 4021 | minorant | - |  |
| triangulate_conflicts | 52.63 | 4.01 | 4111 | 4139 | minorant | 4519 | aveugle |
| release_ifc | 0.94 | 1 | 3694 | 4111 | minorant | 4519 |  |
| images | 329.02 | 0.98 | 3701 | 3796 | minorant | 4519 |  |
| bcf_write | 19.36 | 0.01 | 3700 | 3700 | minorant | 4519 |  |
| finalize | 0.02 | 1.35 | 3702 | 3702 | minorant | - |  |

### paire-03

Statut : mesurée.
Images : demandées 3690, rendues 3690, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 19.02 | 0.99 | 2675 | 3146 | exact | 3148 |  |
| tree_init | 0.01 | 0 | 2676 | 2676 | minorant | - |  |
| select_a | 0.41 | 0.95 | 2692 | 2692 | minorant | 3148 |  |
| triangulate_a | 137.34 | 4.57 | 6160 | 6179 | exact | 6180 | aveugle |
| select_b | 0.1 | 0.92 | 4362 | 4362 | minorant | 6180 |  |
| triangulate_b | 23.14 | 4.6 | 4611 | 4941 | minorant | 6180 |  |
| detect | 1.16 | 8.91 | 4628 | 4628 | minorant | 6180 | aveugle |
| release_detection | 0.02 | 1.29 | 4623 | 4628 | minorant | - |  |
| prepare | 0.05 | 0.87 | 4623 | 4623 | minorant | 6180 |  |
| write_clashes | 0.03 | 1.38 | 4625 | 4625 | minorant | - |  |
| titles | 0.59 | 0.96 | 4660 | 4660 | minorant | 6180 |  |
| bcf_doc | 0.04 | 1.31 | 4664 | 4664 | minorant | 6180 |  |
| triangulate_conflicts | 62.4 | 3.82 | 4692 | 4722 | minorant | 6180 | aveugle |
| release_ifc | 0.94 | 1 | 4274 | 4692 | minorant | 6180 |  |
| images | 38.95 | 0.91 | 4282 | 4285 | minorant | 6180 |  |
| bcf_write | 18.5 | 0.01 | 4281 | 4281 | minorant | 6180 |  |
| finalize | 0.03 | 1 | 4279 | 4279 | minorant | - |  |

### paire-04

Statut : mesurée.
Images : demandées 1627, rendues 1627, sans géométrie 0, en erreur 0, plafond 0, budget 0.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.41 | 0.99 | 2675 | 3145 | exact | 3147 |  |
| tree_init | 0.01 | 3.88 | 2676 | 2676 | minorant | 3147 |  |
| select_a | 1.31 | 0.98 | 2685 | 2686 | minorant | 3147 |  |
| triangulate_a | 18.28 | 4.93 | 3231 | 3261 | exact | 3263 |  |
| select_b | 0.24 | 1.03 | 3040 | 3040 | minorant | 3263 |  |
| triangulate_b | 20.54 | 4.91 | 3346 | 3692 | exact | 3693 |  |
| detect | 0.36 | 9.08 | 3192 | 3192 | minorant | 3693 |  |
| release_detection | 0.01 | 1.23 | 3192 | 3192 | minorant | - |  |
| prepare | 0.02 | 0.7 | 3192 | 3192 | minorant | - |  |
| write_clashes | 0.01 | 1.07 | 3193 | 3193 | minorant | - |  |
| titles | 0.32 | 0.97 | 3225 | 3225 | minorant | 3693 |  |
| bcf_doc | 0.02 | 1 | 3227 | 3227 | minorant | 3693 |  |
| triangulate_conflicts | 18.32 | 3.69 | 3261 | 3287 | minorant | 3693 | aveugle |
| release_ifc | 0.98 | 0.97 | 2844 | 3261 | minorant | 3693 |  |
| images | 173.3 | 0.99 | 2848 | 2943 | minorant | 3693 |  |
| bcf_write | 10.65 | 0 | 2848 | 2848 | minorant | 3693 |  |
| finalize | 0.02 | 0.76 | 2849 | 2849 | minorant | - |  |

## Banc de rejeu

Banc non mesuré.

## Écriture du BCF

Banc non mesuré.

## Indicateurs pour les phases 7 à 10

- Part ouverture + sélection + triangulation (seuil de référence EXE-02 : 40 %) :
  - paire-01 : 43.2 %
  - paire-02 : 27.6 %
  - paire-03 : 79.5 %
  - paire-04 : 29.3 %
  - global : 43.1 %
- Images : 9173 ; 75 ms par image ; dessin 4.1 %, PNG 71 %, projection 3 %
- BCF par sujet (ms) : paire-01 7.59, paire-02 7.06, paire-03 5.01, paire-04 6.55 ; banc : -
- Étapes où l'échantillonneur est aveugle : detect, release_ifc, triangulate_a, triangulate_b, triangulate_conflicts
- Mémoire engagée de fin par étape (Mio) : open 2675, tree_init 2676, select_a 2692, triangulate_a 6160, select_b 4362, triangulate_b 4611, detect 4628, release_detection 4623, prepare 4623, write_clashes 4625, titles 4660, bcf_doc 4664, triangulate_conflicts 4692, release_ifc 4274, images 4282, bcf_write 4281, finalize 4279

## Paires non rejouables sur ce PC

0 paire(s), à mesurer chez le testeur.

## Limites

- Le pic mémoire d'une étape est monotone : quand « minorant » est indiqué, le pic réel peut être plus haut (`peak_exact` faux).
- L'échantillonneur du plugin est aveugle pendant les appels longs de détection (`clash_*_many`) : le pic pilote complète la lecture.
- Le Job est immédiat : les processus enfants sont comptés.
