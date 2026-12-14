# Mesure de la phase 8, série D (frontière de processus, group_radius = 0)

Date : 2026-12-14

## Environnement

- Commit : 53206f36bcaae175c922aecd2f4132fd38ff4afe (v0.1-100-g53206f3)
- Empreinte uv.lock : 14daf2703a83ff9705bc46f9f762fe81bf01c3dc4279d3e5945ffd2acab1ec91
- Processeur : AMD64 Family 25 Model 33 Stepping 2, AuthenticAMD, 24 cœurs logiques
- RAM : 32681 Mio ; Windows 10.0.26300 ; Python Python 3.14.4
- IfcOpenShell : 0.9.0.post1

## Protocole

- Plafond du Job : 8192 Mio ; délai : 3600.0 s
- Passes par paire : 1 (médiane des passes de rejeu : 0)
- Échantillonnage : pilote 10.0 Hz, plugin 10.0 Hz
- Mémoire libre au départ : 11472 Mio ; minimale : 2110 Mio

## Jeu de paires mesurées

| paire | type | schémas | tailles (Mio) | sélection A | sélection B | conflits | groupes | sujets BCF | statut | durée totale (s) | pic du Job (Mio) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| paire-01 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 14967 | 8070 | 1114 | 1114 | 1114 | mesurée | 246.9 | 4321 |
| paire-02 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 23445 | 8070 | 2742 | 2742 | 2742 | mesurée | 465.5 | 4601 |
| paire-03 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 34628 | 8070 | 3690 | 3690 | 3690 | mesurée | 338.9 | 6228 |
| paire-04 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 8477 | 8070 | 1627 | 1627 | 1627 | mesurée | 280.7 | 3736 |

## Étapes par paire

### paire-01

Statut : mesurée.
Images : demandées 1114, rendues 1114, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 1187 maillage(s) pour 1187 objet(s) en conflit, 0 doublon(s), 4 itérateur(s), magasin 14 Mio.
Frontière de processus : surcoût 1.418 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 19.61 | 0.99 | 2675 | 3146 | exact | 3190 |  |
| tree_init | 0.01 | 6.71 | 2676 | 2676 | minorant | - |  |
| select_a | 1.44 | 0.99 | 2685 | 2686 | minorant | 3190 |  |
| triangulate_a | 22.27 | 4.98 | 3837 | 3857 | exact | 3901 |  |
| select_b | 0.26 | 1.03 | 3635 | 3635 | minorant | 3901 |  |
| triangulate_b | 21.73 | 4.86 | 3929 | 4277 | exact | 4321 |  |
| detect | 0.64 | 8.29 | 3930 | 3930 | minorant | 4321 |  |
| release_detection | 0.02 | 1 | 3930 | 3930 | minorant | - |  |
| prepare | 0.02 | 0.89 | 3930 | 3930 | minorant | - |  |
| write_clashes | 0.01 | 1.45 | 3930 | 3930 | minorant | - |  |
| titles | 0.21 | 0.99 | 3960 | 3960 | minorant | 4321 |  |
| bcf_doc | 0.01 | 1.33 | 3960 | 3960 | minorant | - |  |
| triangulate_conflicts | 30.86 | 4.76 | 3962 | 3984 | minorant | 4321 | aveugle |
| images | 139.83 | 0.99 | 86 | 183 | exact | 4321 |  |
| bcf_write | 8.5 | 0 | 84 | 85 | minorant | 4321 |  |
| finalize | 0.01 | 0 | 85 | 85 | minorant | - |  |

### paire-02

Statut : mesurée.
Images : demandées 2742, rendues 2742, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 3277 maillage(s) pour 3277 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 25 Mio.
Frontière de processus : surcoût 1.737 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 19.33 | 1 | 2675 | 3146 | exact | 3191 |  |
| tree_init | 0.01 | 0 | 2676 | 2676 | minorant | - |  |
| select_a | 1.45 | 0.98 | 2691 | 2691 | minorant | 3191 |  |
| triangulate_a | 40.6 | 4.96 | 4416 | 4428 | exact | 4473 |  |
| select_b | 0.26 | 0.98 | 3945 | 3945 | minorant | 4473 |  |
| triangulate_b | 21.51 | 4.87 | 4199 | 4556 | exact | 4601 |  |
| detect | 0.98 | 9.51 | 4201 | 4201 | minorant | 4601 |  |
| release_detection | 0.02 | 1.63 | 4199 | 4201 | minorant | 4601 |  |
| prepare | 0.04 | 0.78 | 4199 | 4199 | minorant | - |  |
| write_clashes | 0.03 | 1.15 | 4199 | 4202 | minorant | - |  |
| titles | 0.54 | 0.99 | 4227 | 4227 | minorant | 4601 |  |
| bcf_doc | 0.03 | 0.57 | 4227 | 4227 | minorant | - |  |
| triangulate_conflicts | 44.48 | 4.77 | 4259 | 4280 | minorant | 4601 | aveugle |
| images | 315.14 | 0.99 | 95 | 191 | exact | 4601 |  |
| bcf_write | 19.19 | 0 | 91 | 91 | minorant | 4601 |  |
| finalize | 0.02 | 0.73 | 93 | 93 | minorant | - |  |

### paire-03

Statut : mesurée.
Images : demandées 3690, rendues 3690, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 4161 maillage(s) pour 4161 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 27 Mio.
Frontière de processus : surcoût 3.503 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 19.37 | 0.99 | 2676 | 3146 | exact | 3192 |  |
| tree_init | 0.01 | 2 | 2678 | 2678 | minorant | - |  |
| select_a | 0.41 | 1.02 | 2693 | 2693 | minorant | 3192 |  |
| triangulate_a | 180.75 | 4.36 | 6164 | 6182 | exact | 6228 | aveugle |
| select_b | 0.11 | 0.99 | 4364 | 4364 | minorant | 6228 |  |
| triangulate_b | 25.25 | 4.62 | 4614 | 4944 | minorant | 6228 | aveugle |
| detect | 1.24 | 8.64 | 4637 | 4637 | minorant | 6228 | aveugle |
| release_detection | 0.02 | 0.73 | 4634 | 4637 | minorant | - |  |
| prepare | 0.05 | 1 | 4634 | 4634 | minorant | 6228 |  |
| write_clashes | 0.03 | 1.38 | 4634 | 4634 | minorant | - |  |
| titles | 0.59 | 0.98 | 4661 | 4661 | minorant | 6228 |  |
| bcf_doc | 0.04 | 0.79 | 4661 | 4661 | minorant | 6228 |  |
| triangulate_conflicts | 55.22 | 4.45 | 4726 | 4753 | minorant | 6228 | aveugle |
| images | 36.79 | 0.97 | 99 | 107 | exact | 6228 |  |
| bcf_write | 15.33 | 0.01 | 97 | 97 | minorant | 6228 |  |
| finalize | 0.03 | 1.07 | 99 | 99 | minorant | 6228 |  |

### paire-04

Statut : mesurée.
Images : demandées 1627, rendues 1627, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 2172 maillage(s) pour 2172 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 11 Mio.
Frontière de processus : surcoût 1.381 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.62 | 0.99 | 2673 | 3146 | exact | 3191 |  |
| tree_init | 0.01 | 2.29 | 2674 | 2674 | minorant | - |  |
| select_a | 1.3 | 0.98 | 2683 | 2684 | minorant | 3191 |  |
| triangulate_a | 18.47 | 4.99 | 3230 | 3259 | exact | 3304 |  |
| select_b | 0.25 | 0.98 | 3034 | 3034 | minorant | 3304 |  |
| triangulate_b | 20.79 | 4.86 | 3338 | 3691 | exact | 3736 |  |
| detect | 0.36 | 8.45 | 3173 | 3173 | minorant | 3736 |  |
| release_detection | 0.01 | 1.14 | 3173 | 3173 | minorant | - |  |
| prepare | 0.02 | 0.73 | 3173 | 3173 | minorant | 3736 |  |
| write_clashes | 0.01 | 1.07 | 3174 | 3174 | minorant | - |  |
| titles | 0.32 | 0.97 | 3205 | 3205 | minorant | 3736 |  |
| bcf_doc | 0.02 | 1 | 3205 | 3205 | minorant | - |  |
| triangulate_conflicts | 17.37 | 4.11 | 3223 | 3250 | minorant | 3736 |  |
| images | 188.85 | 0.99 | 86 | 181 | exact | 3736 |  |
| bcf_write | 12.82 | 0 | 86 | 86 | minorant | 3736 |  |
| finalize | 0.02 | 0.84 | 86 | 86 | minorant | - |  |

## Banc de rejeu

Banc non mesuré.

## Écriture du BCF

Banc non mesuré.

## Indicateurs pour les phases 7 à 10

- Part ouverture + sélection + triangulation (seuil de référence EXE-02 : 40 %) :
  - paire-01 : 38.9 %
  - paire-02 : 27.4 %
  - paire-03 : 83 %
  - paire-04 : 27.4 %
  - global : 43.7 %
- Images : 9173 ; 74.2 ms par image ; dessin 4.3 %, PNG 71.6 %, projection 3.1 %
- BCF par sujet (ms) : paire-01 7.63, paire-02 7, paire-03 4.16, paire-04 7.88 ; banc : -
- Étapes où l'échantillonneur est aveugle : detect, triangulate_a, triangulate_b, triangulate_conflicts
- Mémoire engagée de fin par étape (Mio) : open 2676, tree_init 2678, select_a 2693, triangulate_a 6164, select_b 4364, triangulate_b 4614, detect 4637, release_detection 4634, prepare 4634, write_clashes 4634, titles 4661, bcf_doc 4661, triangulate_conflicts 4726, images 99, bcf_write 97, finalize 99

## Paires non rejouables sur ce PC

0 paire(s), à mesurer chez le testeur.

## Limites

- Le pic mémoire d'une étape est monotone : quand « minorant » est indiqué, le pic réel peut être plus haut (`peak_exact` faux).
- L'échantillonneur du plugin est aveugle pendant les appels longs de détection (`clash_*_many`) : le pic pilote complète la lecture.
- Le Job est immédiat : les processus enfants sont comptés.
