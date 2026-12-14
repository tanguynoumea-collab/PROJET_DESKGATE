# Mesure de référence v0.1.0 (phase 6)

Date : 2026-12-14

## Environnement

- Commit : 172a558ec62f002122a794f34be3248b0e636169 (v0.1-40-g172a558)
- Empreinte uv.lock : 14daf2703a83ff9705bc46f9f762fe81bf01c3dc4279d3e5945ffd2acab1ec91
- Processeur : AMD64 Family 25 Model 33 Stepping 2, AuthenticAMD, 24 cœurs logiques
- RAM : 32681 Mio ; Windows 10.0.26300 ; Python Python 3.14.4
- IfcOpenShell : 0.9.0.post1

## Protocole

- Plafond du Job : 24576 Mio ; délai : 10800.0 s
- Passes par paire : 1 (médiane des passes de rejeu : 3)
- Échantillonnage : pilote 10.0 Hz, plugin 10.0 Hz
- Mémoire libre au départ : 11061 Mio ; minimale : 950 Mio

## Jeu de paires mesurées

| paire | type | schémas | tailles (Mio) | sélection A | sélection B | conflits | groupes | sujets BCF | statut | durée totale (s) | pic du Job (Mio) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| paire-01 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 14967 | 8070 | 1114 | 152 | 152 | mesurée | 733.6 | 8276 |
| paire-02 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 23445 | 8070 | 2742 | 520 | 520 | mesurée | 1515 | 8483 |
| paire-03 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 34628 | 8070 | 3690 | 526 | 526 | mesurée | 1249.9 | 8715 |
| paire-04 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 8477 | 8070 | 1627 | 490 | 490 | mesurée | 1009.8 | 7677 |

## Étapes par paire

### paire-01

Statut : mesurée.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 32.42 | 0.87 | 2674 | 3145 | exact | 3146 |  |
| tree_init | 0.31 | 0.25 | 2675 | 2675 | minorant | 3146 |  |
| select_a | 3.85 | 0.83 | 2683 | 2685 | minorant | 3146 |  |
| triangulate_a | 45.72 | 4.1 | 3834 | 3852 | exact | 3854 | aveugle |
| select_b | 0.38 | 1.02 | 3596 | 3596 | minorant | 3854 |  |
| triangulate_b | 35.71 | 4.53 | 3920 | 4269 | exact | 4271 | aveugle |
| detect | 0.85 | 7.29 | 3735 | 3735 | minorant | 4271 |  |
| prepare | 0.03 | 0.94 | 3735 | 3735 | minorant | - |  |
| write_clashes | 0.01 | 0 | 3737 | 3737 | minorant | - |  |
| context | 165.23 | 3 | 7115 | 8275 | exact | 8276 | aveugle |
| titles | 0.32 | 0.89 | 7147 | 7147 | minorant | 8276 |  |
| bcf_doc | 0.01 | 2 | 7147 | 7147 | minorant | - |  |
| triangulate_conflicts | 180.12 | 4.14 | 7511 | 7560 | minorant | 8276 | aveugle |
| images | 257.61 | 0.94 | 7531 | 7661 | minorant | 8276 | aveugle |
| bcf_write | 8.74 | 0.01 | 7530 | 7530 | minorant | 8276 |  |
| finalize | 0.02 | 0.7 | 7530 | 7530 | minorant | - |  |

### paire-02

Statut : mesurée.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 32.38 | 0.96 | 2674 | 3146 | exact | 3147 |  |
| tree_init | 0.02 | 2.47 | 2675 | 2675 | minorant | - |  |
| select_a | 2.44 | 0.99 | 2690 | 2690 | minorant | 3147 |  |
| triangulate_a | 66.84 | 4.75 | 4416 | 4429 | exact | 4430 | aveugle |
| select_b | 0.45 | 1 | 3885 | 3885 | minorant | 4430 |  |
| triangulate_b | 34.11 | 4.68 | 4165 | 4521 | exact | 4523 | aveugle |
| detect | 1.23 | 8.05 | 4176 | 4176 | minorant | 4523 | aveugle |
| prepare | 0.11 | 0.88 | 4178 | 4178 | minorant | 4523 |  |
| write_clashes | 0.03 | 1.07 | 4178 | 4178 | minorant | 4523 |  |
| context | 321.6 | 2.22 | 7302 | 8482 | exact | 8483 | aveugle |
| titles | 0.8 | 0.82 | 7334 | 7334 | minorant | 8483 |  |
| bcf_doc | 0.02 | 0.89 | 7335 | 7335 | minorant | - |  |
| triangulate_conflicts | 259.45 | 4.44 | 7500 | 7967 | minorant | 8483 | aveugle |
| images | 766.62 | 0.98 | 7540 | 7669 | minorant | 8483 |  |
| bcf_write | 26.46 | 0.01 | 7545 | 7545 | minorant | 8483 |  |
| finalize | 0.02 | 0.89 | 7546 | 7546 | minorant | - |  |

### paire-03

Statut : mesurée.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 25.93 | 0.95 | 2675 | 3145 | exact | 3147 |  |
| tree_init | 0.27 | 0.06 | 2676 | 2676 | minorant | 3147 |  |
| select_a | 0.51 | 0.98 | 2693 | 2693 | minorant | 3147 |  |
| triangulate_a | 199.9 | 4.6 | 6163 | 6182 | exact | 6184 | aveugle |
| select_b | 0.13 | 0.94 | 4366 | 4366 | minorant | 6184 |  |
| triangulate_b | 35.44 | 4.63 | 4606 | 4939 | minorant | 6184 | aveugle |
| detect | 1.59 | 6.85 | 4622 | 4622 | minorant | 6184 | aveugle |
| prepare | 0.17 | 1.07 | 4625 | 4625 | minorant | 6184 |  |
| write_clashes | 0.05 | 0.6 | 4627 | 4627 | minorant | 6184 |  |
| context | 289.5 | 2.28 | 7767 | 8714 | exact | 8715 | aveugle |
| titles | 0.74 | 0.97 | 7800 | 7800 | minorant | 8715 |  |
| bcf_doc | 0.02 | 0.84 | 7800 | 7800 | minorant | - |  |
| triangulate_conflicts | 247.18 | 4.47 | 7699 | 8287 | minorant | 8715 | aveugle |
| images | 421.17 | 0.99 | 7751 | 7824 | minorant | 8715 |  |
| bcf_write | 21 | 0.01 | 7757 | 7757 | minorant | 8715 |  |
| finalize | 0.02 | 1.41 | 7757 | 7757 | minorant | 8715 |  |

### paire-04

Statut : mesurée.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 27.21 | 0.99 | 2674 | 3145 | exact | 3147 |  |
| tree_init | 0.01 | 0 | 2675 | 2675 | minorant | - |  |
| select_a | 2.14 | 1.01 | 2684 | 2685 | minorant | 3147 |  |
| triangulate_a | 26.85 | 4.91 | 3231 | 3264 | exact | 3266 |  |
| select_b | 0.41 | 0.99 | 3050 | 3050 | minorant | 3266 |  |
| triangulate_b | 30.82 | 4.81 | 3345 | 3693 | exact | 3694 | aveugle |
| detect | 0.47 | 7.11 | 3187 | 3187 | minorant | 3694 |  |
| prepare | 0.08 | 1.03 | 3188 | 3188 | minorant | 3694 |  |
| write_clashes | 0.01 | 1.14 | 3189 | 3189 | minorant | - |  |
| context | 173.09 | 3.02 | 6581 | 7675 | exact | 7677 | aveugle |
| titles | 0.28 | 0.96 | 6614 | 6614 | minorant | 7677 |  |
| bcf_doc | 0.02 | 0.84 | 6614 | 6614 | minorant | - |  |
| triangulate_conflicts | 186.81 | 4.58 | 6685 | 7109 | minorant | 7677 | aveugle |
| images | 540.62 | 0.99 | 6725 | 6853 | minorant | 7677 |  |
| bcf_write | 19.29 | 0.01 | 6727 | 6727 | minorant | 7677 |  |
| finalize | 0.02 | 0.84 | 6726 | 6726 | minorant | - |  |

## Banc de rejeu

| étape | médiane des passes (s) | un sujet par conflit (s) |
|---|---|---|
| open | 20.72 | 22.6 |
| regroup | 0.08 | 0.03 |
| context | 194.05 | 381.43 |
| titles | 0.42 | 0.96 |
| bcf_doc | 0.01 | 0.09 |
| triangulate_conflicts | 181.07 | 279.49 |
| images | 327.41 | 3031.45 |
| bcf_write | 18.59 | 130.03 |

## Écriture du BCF

| N | durée (s) | ms/sujet | pic du Job (Mio) | BCF (Ko) |
|---|---|---|---|---|
| 50 | 1.97 | 39.41 | 793 | 1260 |
| 100 | 3.47 | 34.68 | 807 | 2666 |
| 200 | 6.2 | 30.98 | 831 | 4919 |
| 400 | 10.95 | 27.37 | 877 | 9059 |
| 800 | 20.67 | 25.83 | 976 | 18387 |
| 1600 | 40.89 | 25.55 | 1172 | 35496 |
| 3200 | 83.08 | 25.96 | 1567 | 71023 |

Ajustement t(N) = a + b·N : a = 0.649 s, b = 25.618 ms/sujet, exposant = 0.91 (linéaire).

Profil à N = 400 :

| fonction | fichier | cumul (s) |
|---|---|---|
| <built-in method builtins.exec> | ~ | 34.07 |
| run_module | <frozen runpy> | 34.07 |
| _run_code | <frozen runpy> | 34.07 |
| <module> | cli.py | 34.07 |
| main | cli.py | 33.85 |
| write | writer.py | 23.87 |
| _build | writer.py | 23.85 |
| save | bcfxml.py | 23.33 |
| _save_topics | bcfxml.py | 23.32 |
| save | topic.py | 23.32 |
| serialize | xml_parser.py | 22.84 |
| render | xml.py | 22.84 |
| write | xml.py | 22.83 |
| write | mixins.py | 22.8 |
| _save_viewpoints | topic.py | 22.72 |

## Indicateurs pour les phases 7 à 10

- Part ouverture + sélection + triangulation (seuil de référence EXE-02 : 40 %) :
  - paire-01 : 40.7 %
  - paire-02 : 26.1 %
  - paire-03 : 40.8 %
  - paire-04 : 27.2 %
  - global : 32.8 %
- Images : 3376 ; 588.28 ms par image ; dessin 33.2 %, PNG 18 %, projection 41.6 %
- BCF par sujet (ms) : paire-01 57.51, paire-02 50.88, paire-03 39.91, paire-04 39.37 ; banc : 25.62
- Étapes où l'échantillonneur est aveugle : context, detect, images, triangulate_a, triangulate_b, triangulate_conflicts
- Mémoire engagée de fin par étape (Mio) : open 2675, tree_init 2676, select_a 2693, triangulate_a 6163, select_b 4366, triangulate_b 4606, detect 4622, prepare 4625, write_clashes 4627, context 7767, titles 7800, bcf_doc 7800, triangulate_conflicts 7699, images 7751, bcf_write 7757, finalize 7757

## Paires non rejouables sur ce PC

0 paire(s), à mesurer chez le testeur.

## Limites

- Le pic mémoire d'une étape est monotone : quand « minorant » est indiqué, le pic réel peut être plus haut (`peak_exact` faux).
- L'échantillonneur du plugin est aveugle pendant les appels longs de détection (`clash_*_many`) : le pic pilote complète la lecture.
- Le Job est immédiat : les processus enfants sont comptés.
