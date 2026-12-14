# Mesure intermédiaire phase 7, série A (group_radius = 2)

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
- Mémoire libre au départ : 10968 Mio ; minimale : 4959 Mio

## Jeu de paires mesurées

| paire | type | schémas | tailles (Mio) | sélection A | sélection B | conflits | groupes | sujets BCF | statut | durée totale (s) | pic du Job (Mio) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| paire-01 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 14967 | 8070 | 1114 | 152 | 152 | mesurée | 163.7 | 4274 |
| paire-02 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 23445 | 8070 | 2742 | 520 | 520 | mesurée | 259.8 | 4518 |
| paire-03 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 34628 | 8070 | 3690 | 526 | 526 | mesurée | 347.3 | 6168 |
| paire-04 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 8477 | 8070 | 1627 | 490 | 490 | mesurée | 166.3 | 3689 |

## Étapes par paire

### paire-01

Statut : mesurée.
Images : demandées 152, rendues 152, sans géométrie 0, en erreur 0, plafond 0, budget 0.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 26.54 | 0.94 | 2674 | 3146 | exact | 3148 |  |
| tree_init | 0.01 | 5.22 | 2675 | 2675 | minorant | - |  |
| select_a | 1.59 | 0.98 | 2684 | 2684 | minorant | 3148 |  |
| triangulate_a | 29.06 | 4.63 | 3834 | 3854 | exact | 3855 | aveugle |
| select_b | 0.27 | 1 | 3601 | 3601 | minorant | 3855 |  |
| triangulate_b | 28.1 | 4.6 | 3925 | 4273 | exact | 4274 | aveugle |
| detect | 0.77 | 7.84 | 3734 | 3734 | minorant | 4274 |  |
| release_detection | 0.04 | 1.18 | 3735 | 3735 | minorant | - |  |
| prepare | 0.05 | 0.94 | 3735 | 3735 | minorant | 4274 |  |
| write_clashes | 0.01 | 1.6 | 3735 | 3735 | minorant | - |  |
| titles | 0.26 | 0.97 | 3768 | 3768 | minorant | 4274 |  |
| bcf_doc | 0 | 0 | 3768 | 3768 | minorant | - |  |
| triangulate_conflicts | 44.41 | 4.1 | 3865 | 3885 | minorant | 4274 | aveugle |
| release_ifc | 1.36 | 0.99 | 3448 | 3865 | minorant | 4274 | aveugle |
| images | 28.06 | 0.98 | 3457 | 3555 | minorant | 4274 |  |
| bcf_write | 2.5 | 0.01 | 3450 | 3450 | minorant | 4274 |  |
| finalize | 0.01 | 1.33 | 3448 | 3450 | minorant | 4274 |  |

### paire-02

Statut : mesurée.
Images : demandées 520, rendues 520, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 21.53 | 0.98 | 2674 | 3145 | exact | 3147 |  |
| tree_init | 0.01 | 5.22 | 2676 | 2676 | minorant | 3147 |  |
| select_a | 1.68 | 0.96 | 2691 | 2691 | minorant | 3147 |  |
| triangulate_a | 51.26 | 4.74 | 4410 | 4423 | exact | 4425 | aveugle |
| select_b | 0.3 | 0.99 | 3896 | 3896 | minorant | 4425 |  |
| triangulate_b | 28.91 | 4.58 | 4157 | 4516 | exact | 4518 | aveugle |
| detect | 1.4 | 6.99 | 4163 | 4163 | minorant | 4518 | aveugle |
| release_detection | 0.03 | 1.15 | 4162 | 4163 | minorant | - |  |
| prepare | 0.1 | 0.94 | 4162 | 4162 | minorant | 4518 |  |
| write_clashes | 0.02 | 1.29 | 4162 | 4162 | minorant | - |  |
| titles | 0.5 | 0.96 | 4194 | 4194 | minorant | 4518 |  |
| bcf_doc | 0.01 | 2 | 4194 | 4194 | minorant | - |  |
| triangulate_conflicts | 65.32 | 3.8 | 4196 | 4233 | minorant | 4518 | aveugle |
| release_ifc | 1.3 | 0.99 | 3779 | 4196 | minorant | 4518 | aveugle |
| images | 79.3 | 0.98 | 3782 | 3879 | minorant | 4518 |  |
| bcf_write | 7.02 | 0.01 | 3781 | 3781 | minorant | 4518 |  |
| finalize | 0.03 | 0.62 | 3781 | 3781 | minorant | - |  |

### paire-03

Statut : mesurée.
Images : demandées 526, rendues 526, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 25.91 | 0.97 | 2674 | 3145 | exact | 3147 |  |
| tree_init | 0.01 | 0 | 2676 | 2676 | minorant | - |  |
| select_a | 0.51 | 0.99 | 2692 | 2692 | minorant | 3147 |  |
| triangulate_a | 180.05 | 4.5 | 6147 | 6166 | exact | 6168 | aveugle |
| select_b | 0.11 | 0.96 | 4354 | 4354 | minorant | 6168 |  |
| triangulate_b | 28.38 | 4.58 | 4605 | 4943 | minorant | 6168 |  |
| detect | 1.74 | 6.09 | 4625 | 4625 | minorant | 6168 | aveugle |
| release_detection | 0.06 | 0.84 | 4621 | 4625 | minorant | - |  |
| prepare | 0.14 | 0.88 | 4621 | 4621 | minorant | 6168 |  |
| write_clashes | 0.04 | 0.42 | 4622 | 4622 | minorant | 6168 |  |
| titles | 0.56 | 0.93 | 4655 | 4655 | minorant | 6168 |  |
| bcf_doc | 0.01 | 1.45 | 4655 | 4655 | minorant | - |  |
| triangulate_conflicts | 85.92 | 3.54 | 4677 | 4703 | minorant | 6168 | aveugle |
| release_ifc | 1.11 | 0.98 | 4259 | 4677 | minorant | 6168 | aveugle |
| images | 15.57 | 0.99 | 4269 | 4274 | minorant | 6168 |  |
| bcf_write | 4.3 | 0.01 | 4267 | 4267 | minorant | 6168 |  |
| finalize | 0.02 | 0.76 | 4267 | 4267 | minorant | - |  |

### paire-04

Statut : mesurée.
Images : demandées 490, rendues 490, sans géométrie 0, en erreur 0, plafond 0, budget 0.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 21.41 | 0.99 | 2674 | 3145 | exact | 3147 |  |
| tree_init | 0.01 | 5.22 | 2675 | 2675 | minorant | - |  |
| select_a | 1.48 | 0.99 | 2684 | 2685 | minorant | 3147 |  |
| triangulate_a | 21.77 | 4.91 | 3234 | 3268 | exact | 3270 |  |
| select_b | 0.27 | 0.97 | 3054 | 3054 | minorant | 3270 |  |
| triangulate_b | 25.61 | 4.71 | 3336 | 3688 | exact | 3689 |  |
| detect | 0.41 | 8.21 | 3186 | 3186 | minorant | 3689 |  |
| release_detection | 0.02 | 0.94 | 3186 | 3186 | minorant | - |  |
| prepare | 0.05 | 1.24 | 3186 | 3186 | minorant | - |  |
| write_clashes | 0.01 | 0 | 3187 | 3187 | minorant | - |  |
| titles | 0.29 | 0.91 | 3219 | 3219 | minorant | 3689 |  |
| bcf_doc | 0.01 | 2 | 3219 | 3219 | minorant | - |  |
| triangulate_conflicts | 22.37 | 3.7 | 3239 | 3271 | minorant | 3689 | aveugle |
| release_ifc | 1.11 | 1 | 2821 | 3239 | minorant | 3689 | aveugle |
| images | 66.24 | 0.98 | 2830 | 2926 | minorant | 3689 |  |
| bcf_write | 4.64 | 0 | 2830 | 2830 | minorant | 3689 |  |
| finalize | 0.02 | 1.55 | 2831 | 2831 | minorant | - |  |

## Banc de rejeu

Banc non mesuré.

## Écriture du BCF

Banc non mesuré.

## Indicateurs pour les phases 7 à 10

- Part ouverture + sélection + triangulation (seuil de référence EXE-02 : 40 %) :
  - paire-01 : 79.4 %
  - paire-02 : 65.1 %
  - paire-03 : 92.4 %
  - paire-04 : 55.9 %
  - global : 76.1 %
- Images : 1688 ; 112.07 ms par image ; dessin 10.8 %, PNG 61.5 %, projection 9.7 %
- BCF par sujet (ms) : paire-01 16.41, paire-02 13.51, paire-03 8.18, paire-04 9.47 ; banc : -
- Étapes où l'échantillonneur est aveugle : detect, release_ifc, triangulate_a, triangulate_b, triangulate_conflicts
- Mémoire engagée de fin par étape (Mio) : open 2674, tree_init 2676, select_a 2692, triangulate_a 6147, select_b 4354, triangulate_b 4605, detect 4625, release_detection 4621, prepare 4621, write_clashes 4622, titles 4655, bcf_doc 4655, triangulate_conflicts 4677, release_ifc 4259, images 4269, bcf_write 4267, finalize 4267

## Paires non rejouables sur ce PC

0 paire(s), à mesurer chez le testeur.

## Limites

- Le pic mémoire d'une étape est monotone : quand « minorant » est indiqué, le pic réel peut être plus haut (`peak_exact` faux).
- L'échantillonneur du plugin est aveugle pendant les appels longs de détection (`clash_*_many`) : le pic pilote complète la lecture.
- Le Job est immédiat : les processus enfants sont comptés.
