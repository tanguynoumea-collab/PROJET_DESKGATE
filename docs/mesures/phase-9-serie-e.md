# Mesure de la phase 9, série E (z-buffer, défaut de render_workers, group_radius = 0)

Date : 2026-12-15

## Environnement

- Commit : 8a8b5dd1a322a42411ff58dfa0f4cd2b1af1eddb (v0.1-140-g8a8b5dd)
- Empreinte uv.lock : 14daf2703a83ff9705bc46f9f762fe81bf01c3dc4279d3e5945ffd2acab1ec91
- Processeur : AMD64 Family 25 Model 33 Stepping 2, AuthenticAMD, 24 cœurs logiques
- RAM : 32681 Mio ; Windows 10.0.26300 ; Python Python 3.14.4
- IfcOpenShell : 0.9.0.post1

## Protocole

- Plafond du Job : 8192 Mio ; délai : 3600.0 s
- Passes par paire : 1 (médiane des passes de rejeu : 0)
- Échantillonnage : pilote 10.0 Hz, plugin 10.0 Hz
- Mémoire libre au départ : 12549 Mio ; minimale : 6201 Mio

## Jeu de paires mesurées

| paire | type | schémas | tailles (Mio) | sélection A | sélection B | conflits | groupes | sujets BCF | statut | durée totale (s) | pic du Job (Mio) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| paire-01 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 14967 | 8070 | 1114 | 1114 | 1114 | mesurée | 152 | 4318 |
| paire-02 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 23445 | 8070 | 2742 | 2742 | 2742 | mesurée | 234.9 | 4569 |
| paire-03 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 34628 | 8070 | 3690 | 3690 | 3690 | mesurée | 306.9 | 6226 |
| paire-04 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 8477 | 8070 | 1627 | 1627 | 1627 | mesurée | 147.3 | 3737 |

## Étapes par paire

### paire-01

Statut : mesurée.
Images : demandées 1114, rendues 1114, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 1187 maillage(s) pour 1187 objet(s) en conflit, 0 doublon(s), 4 itérateur(s), magasin 14 Mio.
Frontière de processus : surcoût 1.26 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 19.89 | 0.94 | 2675 | 3147 | exact | 3194 |  |
| tree_init | 0.01 | 5.88 | 2677 | 2677 | minorant | 3194 |  |
| select_a | 1.43 | 1 | 2684 | 2685 | minorant | 3194 |  |
| triangulate_a | 27.02 | 5.01 | 3833 | 3853 | exact | 3899 | aveugle |
| select_b | 0.24 | 1.05 | 3603 | 3603 | minorant | 3899 |  |
| triangulate_b | 28.09 | 4.83 | 3924 | 4272 | exact | 4318 | aveugle |
| detect | 0.63 | 8.5 | 3739 | 3739 | minorant | 4318 |  |
| release_detection | 0.01 | 1.14 | 3739 | 3739 | minorant | - |  |
| prepare | 0.01 | 0 | 3739 | 3739 | minorant | - |  |
| write_clashes | 0.01 | 1.6 | 3740 | 3740 | minorant | - |  |
| titles | 0.2 | 1.01 | 3769 | 3769 | minorant | 4318 |  |
| bcf_doc | 0.01 | 1.45 | 3769 | 3769 | minorant | - |  |
| triangulate_conflicts | 43.05 | 4.57 | 3899 | 3939 | minorant | 4318 | aveugle |
| images | 23.2 | 0 | 49 | 49 | exact | 4318 |  |
| bcf_write | 6.85 | 0.01 | 47 | 47 | minorant | 4318 |  |
| finalize | 0.01 | 1.14 | 49 | 51 | exact | - |  |

### paire-02

Statut : mesurée.
Images : demandées 2742, rendues 2742, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 3277 maillage(s) pour 3277 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 25 Mio.
Frontière de processus : surcoût 1.559 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.33 | 1 | 2675 | 3146 | exact | 3192 |  |
| tree_init | 0.01 | 0 | 2676 | 2676 | minorant | 3192 |  |
| select_a | 1.42 | 1 | 2691 | 2691 | minorant | 3192 |  |
| triangulate_a | 51.09 | 5.03 | 4415 | 4427 | exact | 4473 | aveugle |
| select_b | 0.24 | 1.02 | 3898 | 3898 | minorant | 4473 |  |
| triangulate_b | 27.83 | 4.91 | 4169 | 4524 | exact | 4569 | aveugle |
| detect | 0.9 | 9.92 | 4172 | 4172 | minorant | 4569 |  |
| release_detection | 0.02 | 0.94 | 4169 | 4172 | minorant | - |  |
| prepare | 0.03 | 0.91 | 4169 | 4169 | minorant | - |  |
| write_clashes | 0.02 | 1.29 | 4169 | 4169 | minorant | 4569 |  |
| titles | 0.54 | 1.02 | 4197 | 4197 | minorant | 4569 |  |
| bcf_doc | 0.03 | 0.62 | 4197 | 4197 | minorant | - |  |
| triangulate_conflicts | 57.02 | 4.79 | 4217 | 4238 | minorant | 4569 | aveugle |
| images | 59.66 | 0.01 | 55 | 56 | exact | 4569 |  |
| bcf_write | 16.04 | 0.01 | 54 | 54 | minorant | 4569 |  |
| finalize | 0.02 | 0.76 | 56 | 62 | exact | - |  |

### paire-03

Statut : mesurée.
Images : demandées 3690, rendues 3690, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 4161 maillage(s) pour 4161 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 27 Mio.
Frontière de processus : surcoût 2.961 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.26 | 1 | 2675 | 3147 | exact | 3193 |  |
| tree_init | 0.01 | 3.44 | 2676 | 2676 | minorant | - |  |
| select_a | 0.38 | 0.98 | 2693 | 2693 | minorant | 3193 |  |
| triangulate_a | 166.54 | 4.72 | 6159 | 6180 | exact | 6226 | aveugle |
| select_b | 0.1 | 1.09 | 4366 | 4366 | minorant | 6226 |  |
| triangulate_b | 30.67 | 4.67 | 4613 | 4941 | minorant | 6226 | aveugle |
| detect | 1.16 | 8.99 | 4634 | 4634 | minorant | 6226 | aveugle |
| release_detection | 0.02 | 1.48 | 4629 | 4634 | minorant | - |  |
| prepare | 0.05 | 1 | 4629 | 4629 | minorant | 6226 |  |
| write_clashes | 0.04 | 0.89 | 4630 | 4630 | minorant | - |  |
| titles | 0.56 | 1 | 4658 | 4658 | minorant | 6226 |  |
| bcf_doc | 0.04 | 1.31 | 4658 | 4658 | minorant | 6226 |  |
| triangulate_conflicts | 66.68 | 4.56 | 4686 | 4703 | minorant | 6226 | aveugle |
| images | 6.18 | 0.04 | 60 | 62 | exact | 6226 |  |
| bcf_write | 13.11 | 0.01 | 59 | 59 | minorant | 6226 |  |
| finalize | 0.03 | 0.94 | 59 | 65 | exact | - |  |

### paire-04

Statut : mesurée.
Images : demandées 1627, rendues 1627, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 2172 maillage(s) pour 2172 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 11 Mio.
Frontière de processus : surcoût 1.294 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.76 | 0.99 | 2676 | 3146 | exact | 3192 |  |
| tree_init | 0.01 | 5.88 | 2677 | 2677 | minorant | 3192 |  |
| select_a | 1.33 | 0.99 | 2685 | 2686 | minorant | 3192 |  |
| triangulate_a | 24.27 | 4.95 | 3233 | 3258 | exact | 3303 |  |
| select_b | 0.24 | 0.99 | 3062 | 3062 | minorant | 3303 |  |
| triangulate_b | 28.57 | 4.83 | 3346 | 3691 | exact | 3737 | aveugle |
| detect | 0.41 | 8.62 | 3348 | 3348 | minorant | 3737 |  |
| release_detection | 0.02 | 1 | 3348 | 3348 | minorant | - |  |
| prepare | 0.03 | 0.97 | 3348 | 3348 | minorant | 3737 |  |
| write_clashes | 0.02 | 1.41 | 3348 | 3348 | minorant | - |  |
| titles | 0.41 | 0.96 | 3380 | 3380 | minorant | 3737 |  |
| bcf_doc | 0.02 | 1 | 3380 | 3380 | minorant | - |  |
| triangulate_conflicts | 21.73 | 4.18 | 3380 | 3410 | minorant | 3737 |  |
| images | 40.41 | 0 | 51 | 52 | exact | 3737 |  |
| bcf_write | 9.7 | 0 | 51 | 51 | minorant | 3737 |  |
| finalize | 0.02 | 0.84 | 52 | 54 | exact | - |  |

## Banc de rejeu

Banc non mesuré.

## Écriture du BCF

Banc non mesuré.

## Indicateurs pour les phases 7 à 10

- Part ouverture + sélection + triangulation (seuil de référence EXE-02 : 40 %) :
  - paire-01 : 78.8 %
  - paire-02 : 66.4 %
  - paire-03 : 92.1 %
  - paire-04 : 64.4 %
  - global : 77.7 %
- Images : 9173 ; 14.11 ms par image ; dessin 926.4 %, PNG 31.7 %, projection 11.4 %
- BCF par sujet (ms) : paire-01 6.15, paire-02 5.85, paire-03 3.55, paire-04 5.96 ; banc : -
- Étapes où l'échantillonneur est aveugle : detect, triangulate_a, triangulate_b, triangulate_conflicts
- Mémoire engagée de fin par étape (Mio) : open 2676, tree_init 2677, select_a 2693, triangulate_a 6159, select_b 4366, triangulate_b 4613, detect 4634, release_detection 4629, prepare 4629, write_clashes 4630, titles 4658, bcf_doc 4658, triangulate_conflicts 4686, images 60, bcf_write 59, finalize 59

## Paires non rejouables sur ce PC

0 paire(s), à mesurer chez le testeur.

## Limites

- Le pic mémoire d'une étape est monotone : quand « minorant » est indiqué, le pic réel peut être plus haut (`peak_exact` faux).
- L'échantillonneur du plugin est aveugle pendant les appels longs de détection (`clash_*_many`) : le pic pilote complète la lecture.
- Le Job est immédiat : les processus enfants sont comptés.
