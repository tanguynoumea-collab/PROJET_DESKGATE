# Mesure de la phase 10, série G (cache de géométrie activé, vide au départ)

Date : 2026-12-15

## Environnement

- Commit : 042d27bbd7c78bcb326c08011c87cb46bfb6a005 (v0.1-186-g042d27b)
- Empreinte uv.lock : 14daf2703a83ff9705bc46f9f762fe81bf01c3dc4279d3e5945ffd2acab1ec91
- Processeur : AMD64 Family 25 Model 33 Stepping 2, AuthenticAMD, 24 cœurs logiques
- RAM : 32681 Mio ; Windows 10.0.26300 ; Python Python 3.14.4
- IfcOpenShell : 0.9.0.post1

## Protocole

- Plafond du Job : 8192 Mio ; délai : 3600.0 s
- Passes par paire : 1 (médiane des passes de rejeu : 0)
- Échantillonnage : pilote 10.0 Hz, plugin 10.0 Hz
- Mémoire libre au départ : 11785 Mio ; minimale : 6382 Mio

## Jeu de paires mesurées

| paire | type | schémas | tailles (Mio) | sélection A | sélection B | conflits | groupes | sujets BCF | statut | durée totale (s) | pic du Job (Mio) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| paire-01 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 14967 | 8070 | 1114 | 1114 | 1114 | mesurée | 166.8 | 4368 |
| paire-02 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 23445 | 8070 | 2742 | 2742 | 2742 | mesurée | 142.1 | 4139 |
| paire-03 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 34628 | 8070 | 3690 | 3690 | 3690 | mesurée | 174.7 | 5468 |
| paire-04 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 8477 | 8070 | 1627 | 1627 | 1627 | mesurée | 70.3 | 3194 |

## Étapes par paire

### paire-01

Statut : mesurée.
Images : demandées 1114, rendues 1114, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 1187 maillage(s) pour 1187 objet(s) en conflit, 0 doublon(s), 4 itérateur(s), magasin 14 Mio.
Frontière de processus : surcoût 0.886 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| geometry_cache_key | 0.32 | 1.02 | 43 | 43 | exact | 90 |  |
| open | 18.71 | 0.99 | 2676 | 3148 | exact | 3194 |  |
| tree_init | 0.01 | 0 | 2677 | 2677 | minorant | - |  |
| select_a | 1.43 | 1.01 | 2686 | 2686 | minorant | 3194 |  |
| triangulate_a | 34.81 | 4.66 | 3632 | 3890 | exact | 3937 | aveugle |
| select_b | 0.25 | 0.99 | 3635 | 3635 | minorant | 3937 |  |
| triangulate_b | 32.26 | 4.63 | 3771 | 4322 | exact | 4368 | aveugle |
| detect | 0.63 | 8.69 | 3785 | 3785 | minorant | 4368 |  |
| geometry_cache_write | 0.47 | 0.13 | 3788 | 3788 | minorant | 4368 |  |
| release_detection | 0.01 | 1.45 | 3788 | 3788 | minorant | - |  |
| prepare | 0.02 | 1 | 3788 | 3788 | minorant | - |  |
| write_clashes | 0.01 | 1.45 | 3789 | 3789 | minorant | - |  |
| titles | 0.22 | 1 | 3786 | 3786 | minorant | 4368 |  |
| bcf_doc | 0.01 | 1.45 | 3786 | 3786 | minorant | - |  |
| triangulate_conflicts | 49.31 | 4.5 | 3905 | 3952 | minorant | 4368 | aveugle |
| images | 20.07 | 0 | 48 | 48 | exact | 4368 |  |
| bcf_write | 7.2 | 0.01 | 48 | 48 | minorant | 4368 |  |
| finalize | 0.01 | 0 | 48 | 50 | exact | - |  |

### paire-02

Statut : mesurée.
Images : demandées 2742, rendues 2742, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 3277 maillage(s) pour 3277 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 25 Mio.
Frontière de processus : surcoût 0.869 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| geometry_cache_key | 0.33 | 1 | 43 | 43 | exact | 89 |  |
| open | 18.68 | 0.99 | 2674 | 3147 | exact | 3194 |  |
| tree_init | 0.01 | 0 | 2675 | 2675 | minorant | - |  |
| select_a | 1.41 | 0.98 | 2690 | 2690 | minorant | 3194 |  |
| triangulate_a | 30.61 | 4.19 | 3858 | 4093 | exact | 4139 |  |
| select_b | 0.25 | 1.01 | 3856 | 3856 | minorant | 4139 |  |
| triangulate_b | 1.36 | 1.01 | 3994 | 3995 | minorant | 4139 |  |
| detect | 0.93 | 9.75 | 4030 | 4030 | minorant | 4139 |  |
| geometry_cache_write | 0.13 | 0.48 | 4023 | 4030 | minorant | 4139 |  |
| release_detection | 0.01 | 1.14 | 4021 | 4023 | minorant | - |  |
| prepare | 0.04 | 0.89 | 4021 | 4021 | minorant | - |  |
| write_clashes | 0.02 | 1.29 | 4021 | 4024 | minorant | - |  |
| titles | 0.52 | 0.99 | 4016 | 4016 | minorant | 4139 |  |
| bcf_doc | 0.03 | 1.15 | 4016 | 4016 | minorant | - |  |
| triangulate_conflicts | 19.64 | 4.41 | 4033 | 4051 | minorant | 4139 |  |
| images | 50.87 | 0 | 57 | 57 | exact | 4139 |  |
| bcf_write | 16.29 | 0 | 55 | 55 | minorant | 4139 |  |
| finalize | 0.02 | 1.41 | 56 | 63 | exact | - |  |

### paire-03

Statut : mesurée.
Images : demandées 3690, rendues 3690, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 4161 maillage(s) pour 4161 objet(s) en conflit, 0 doublon(s), 5 itérateur(s), magasin 27 Mio.
Frontière de processus : surcoût 0.912 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| geometry_cache_key | 0.34 | 1.01 | 43 | 43 | exact | 90 |  |
| open | 18.8 | 1 | 2674 | 3147 | exact | 3193 |  |
| tree_init | 0.01 | 0 | 2676 | 2676 | minorant | - |  |
| select_a | 0.38 | 1.03 | 2692 | 2692 | minorant | 3193 |  |
| triangulate_a | 125.91 | 4.35 | 4279 | 5421 | exact | 5468 | aveugle |
| select_b | 0.09 | 1.02 | 4278 | 4278 | minorant | 5468 |  |
| triangulate_b | 1.34 | 1.01 | 4371 | 4371 | minorant | 5468 |  |
| detect | 1.12 | 8.75 | 4462 | 4462 | minorant | 5468 | aveugle |
| geometry_cache_write | 0.18 | 0.43 | 4445 | 4462 | minorant | 5468 |  |
| release_detection | 0.02 | 1 | 4441 | 4445 | minorant | - |  |
| prepare | 0.05 | 1.02 | 4441 | 4441 | minorant | 5468 |  |
| write_clashes | 0.03 | 1.38 | 4441 | 4446 | minorant | - |  |
| titles | 0.59 | 1.01 | 4436 | 4436 | minorant | 5468 |  |
| bcf_doc | 0.04 | 0.86 | 4436 | 4436 | minorant | - |  |
| triangulate_conflicts | 5.07 | 3.7 | 4438 | 4459 | minorant | 5468 |  |
| images | 5.83 | 0.04 | 59 | 61 | exact | 5468 |  |
| bcf_write | 13.8 | 0.01 | 58 | 58 | minorant | 5468 |  |
| finalize | 0.03 | 1.07 | 59 | 65 | exact | 5468 |  |

### paire-04

Statut : mesurée.
Images : demandées 1627, rendues 1627, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 2172 maillage(s) pour 2172 objet(s) en conflit, 0 doublon(s), None itérateur(s), magasin 11 Mio.
Frontière de processus : surcoût 0.853 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| geometry_cache_key | 0.33 | 0.94 | 43 | 43 | exact | 90 |  |
| open | 18.63 | 0.99 | 2674 | 3148 | exact | 3194 |  |
| tree_init | 0.01 | 1.78 | 2676 | 2676 | minorant | - |  |
| select_a | 1.37 | 1.01 | 2684 | 2684 | minorant | 3194 |  |
| triangulate_a | 2.08 | 1 | 2903 | 2903 | minorant | 3194 |  |
| select_b | 0.26 | 0.97 | 2905 | 2905 | minorant | 3194 |  |
| triangulate_b | 1.35 | 1 | 3038 | 3038 | minorant | 3194 |  |
| detect | 0.36 | 8.59 | 3073 | 3073 | minorant | 3194 |  |
| geometry_cache_write | 0.04 | 0.79 | 3055 | 3073 | minorant | - |  |
| release_detection | 0.01 | 1.78 | 3055 | 3055 | minorant | - |  |
| prepare | 0.02 | 0.76 | 3055 | 3055 | minorant | - |  |
| write_clashes | 0.01 | 1.07 | 3055 | 3057 | minorant | - |  |
| titles | 0.36 | 1 | 3087 | 3087 | minorant | 3194 |  |
| bcf_doc | 0.02 | 1 | 3087 | 3087 | minorant | - |  |
| triangulate_conflicts | 0.14 | 1 | 3087 | 3087 | minorant | 3194 |  |
| images | 34.5 | 0.01 | 51 | 52 | exact | 3194 |  |
| bcf_write | 9.84 | 0.01 | 51 | 51 | minorant | 3194 |  |
| finalize | 0.02 | 1.63 | 53 | 54 | exact | - |  |

## Banc de rejeu

Banc non mesuré.

## Écriture du BCF

Banc non mesuré.

## Indicateurs pour les phases 7 à 10

- Part ouverture + sélection + triangulation (seuil de référence EXE-02 : 40 %) :
  - paire-01 : 82 %
  - paire-02 : 50.6 %
  - paire-03 : 86.8 %
  - paire-04 : 33.9 %
  - global : 69.4 %
- Images : 9173 ; 12.13 ms par image ; dessin 915.6 %, PNG 33 %, projection 12.1 %
- BCF par sujet (ms) : paire-01 6.47, paire-02 5.94, paire-03 3.74, paire-04 6.05 ; banc : -
- Étapes où l'échantillonneur est aveugle : detect, triangulate_a, triangulate_b, triangulate_conflicts
- Mémoire engagée de fin par étape (Mio) : geometry_cache_key 43, open 2676, tree_init 2677, select_a 2692, triangulate_a 4279, select_b 4278, triangulate_b 4371, detect 4462, geometry_cache_write 4445, release_detection 4441, prepare 4441, write_clashes 4441, titles 4436, bcf_doc 4436, triangulate_conflicts 4438, images 59, bcf_write 58, finalize 59

## Paires non rejouables sur ce PC

0 paire(s), à mesurer chez le testeur.

## Limites

- Le pic mémoire d'une étape est monotone : quand « minorant » est indiqué, le pic réel peut être plus haut (`peak_exact` faux).
- L'échantillonneur du plugin est aveugle pendant les appels longs de détection (`clash_*_many`) : le pic pilote complète la lecture.
- Le Job est immédiat : les processus enfants sont comptés.
