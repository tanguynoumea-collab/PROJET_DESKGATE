# Mesure de la phase 10, série G2 (second passage sur le cache de la série G)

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
- Mémoire libre au départ : 11923 Mio ; minimale : 7813 Mio

## Jeu de paires mesurées

| paire | type | schémas | tailles (Mio) | sélection A | sélection B | conflits | groupes | sujets BCF | statut | durée totale (s) | pic du Job (Mio) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| paire-01 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 14967 | 8070 | 1114 | 1114 | 1114 | mesurée | 57.4 | 3724 |
| paire-02 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 23445 | 8070 | 2742 | 2742 | 2742 | mesurée | 99.7 | 3965 |
| paire-03 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 34628 | 8070 | 3690 | 3690 | 3690 | mesurée | 53.3 | 4187 |
| paire-04 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 8477 | 8070 | 1627 | 1627 | 1627 | mesurée | 70.6 | 3193 |

## Étapes par paire

### paire-01

Statut : mesurée.
Images : demandées 1114, rendues 1114, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 1187 maillage(s) pour 1187 objet(s) en conflit, 0 doublon(s), None itérateur(s), magasin 14 Mio.
Frontière de processus : surcoût 0.873 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| geometry_cache_key | 0.33 | 1.04 | 43 | 43 | exact | 89 |  |
| open | 18.74 | 0.99 | 2674 | 3147 | exact | 3193 |  |
| tree_init | 0.01 | 0 | 2675 | 2675 | minorant | - |  |
| select_a | 1.6 | 1.01 | 2684 | 2685 | minorant | 3193 |  |
| triangulate_a | 5.71 | 1 | 3480 | 3480 | exact | 3523 |  |
| select_b | 0.27 | 0.99 | 3482 | 3482 | exact | 3528 |  |
| triangulate_b | 1.49 | 1.01 | 3615 | 3616 | exact | 3662 |  |
| detect | 0.77 | 7.56 | 3668 | 3672 | exact | 3719 |  |
| geometry_cache_write | 0.1 | 0.97 | 3647 | 3668 | minorant | - |  |
| release_detection | 0.01 | 1.23 | 3647 | 3647 | minorant | 3719 |  |
| prepare | 0.02 | 0.73 | 3647 | 3647 | minorant | - |  |
| write_clashes | 0.01 | 1.14 | 3647 | 3647 | minorant | - |  |
| titles | 0.31 | 0.97 | 3676 | 3677 | exact | 3723 |  |
| bcf_doc | 0.01 | 1.45 | 3676 | 3676 | minorant | - |  |
| triangulate_conflicts | 0.11 | 0.96 | 3676 | 3676 | minorant | 3724 |  |
| images | 20.01 | 0.01 | 47 | 48 | exact | 3724 |  |
| bcf_write | 6.93 | 0.01 | 47 | 47 | minorant | 3724 |  |
| finalize | 0.01 | 1.23 | 47 | 50 | exact | 3724 |  |

### paire-02

Statut : mesurée.
Images : demandées 2742, rendues 2742, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 3277 maillage(s) pour 3277 objet(s) en conflit, 0 doublon(s), None itérateur(s), magasin 25 Mio.
Frontière de processus : surcoût 0.914 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| geometry_cache_key | 0.33 | 0.99 | 43 | 43 | exact | 89 |  |
| open | 18.7 | 0.99 | 2677 | 3147 | exact | 3194 |  |
| tree_init | 0.01 | 5.22 | 2678 | 2678 | minorant | - |  |
| select_a | 1.48 | 0.98 | 2693 | 2693 | minorant | 3194 |  |
| triangulate_a | 7.52 | 1 | 3699 | 3699 | exact | 3741 |  |
| select_b | 0.28 | 0.99 | 3695 | 3695 | minorant | 3745 |  |
| triangulate_b | 1.31 | 0.99 | 3828 | 3829 | exact | 3875 |  |
| detect | 0.89 | 9.91 | 3910 | 3919 | exact | 3965 |  |
| geometry_cache_write | 0.08 | 1.03 | 3889 | 3910 | minorant | - |  |
| release_detection | 0.01 | 1.14 | 3886 | 3889 | minorant | 3965 |  |
| prepare | 0.04 | 0.84 | 3886 | 3886 | minorant | - |  |
| write_clashes | 0.03 | 1.24 | 3886 | 3886 | minorant | - |  |
| titles | 0.56 | 1 | 3914 | 3914 | minorant | 3965 |  |
| bcf_doc | 0.03 | 1.11 | 3914 | 3914 | minorant | 3965 |  |
| triangulate_conflicts | 0.23 | 1.01 | 3914 | 3914 | minorant | 3965 |  |
| images | 50.76 | 0 | 57 | 57 | exact | 3965 |  |
| bcf_write | 16.4 | 0 | 55 | 55 | minorant | 3965 |  |
| finalize | 0.02 | 0.7 | 55 | 61 | exact | - |  |

### paire-03

Statut : mesurée.
Images : demandées 3690, rendues 3690, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 4161 maillage(s) pour 4161 objet(s) en conflit, 0 doublon(s), None itérateur(s), magasin 27 Mio.
Frontière de processus : surcoût 0.935 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| geometry_cache_key | 0.34 | 1.02 | 43 | 43 | exact | 89 |  |
| open | 18.83 | 1 | 2676 | 3148 | exact | 3194 |  |
| tree_init | 0.01 | 5.22 | 2677 | 2677 | minorant | - |  |
| select_a | 0.38 | 0.99 | 2694 | 2694 | minorant | 3194 |  |
| triangulate_a | 9.32 | 1.01 | 3886 | 3886 | exact | 3928 |  |
| select_b | 0.09 | 1.03 | 3883 | 3883 | minorant | 3932 |  |
| triangulate_b | 1.3 | 1 | 4017 | 4018 | exact | 4064 |  |
| detect | 1.15 | 8.77 | 4126 | 4141 | exact | 4187 | aveugle |
| geometry_cache_write | 0.08 | 1.15 | 4105 | 4126 | minorant | 4187 |  |
| release_detection | 0.02 | 0.94 | 4100 | 4105 | minorant | - |  |
| prepare | 0.05 | 1 | 4100 | 4100 | minorant | 4187 |  |
| write_clashes | 0.03 | 0.91 | 4100 | 4105 | minorant | - |  |
| titles | 0.59 | 1.01 | 4127 | 4127 | minorant | 4187 |  |
| bcf_doc | 0.04 | 0.86 | 4127 | 4127 | minorant | 4187 |  |
| triangulate_conflicts | 0.27 | 1.05 | 4127 | 4127 | minorant | 4187 |  |
| images | 5.88 | 0.03 | 60 | 62 | exact | 4187 |  |
| bcf_write | 13.83 | 0.01 | 59 | 59 | minorant | 4187 |  |
| finalize | 0.03 | 1.07 | 60 | 67 | exact | - |  |

### paire-04

Statut : mesurée.
Images : demandées 1627, rendues 1627, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 2172 maillage(s) pour 2172 objet(s) en conflit, 0 doublon(s), None itérateur(s), magasin 11 Mio.
Frontière de processus : surcoût 0.848 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| geometry_cache_key | 0.33 | 1 | 43 | 43 | exact | 89 |  |
| open | 18.79 | 1 | 2675 | 3147 | exact | 3193 |  |
| tree_init | 0.01 | 0 | 2676 | 2676 | minorant | - |  |
| select_a | 1.38 | 1 | 2685 | 2686 | minorant | 3193 |  |
| triangulate_a | 1.86 | 1.01 | 2904 | 2904 | minorant | 3193 |  |
| select_b | 0.26 | 0.97 | 2906 | 2906 | minorant | 3193 |  |
| triangulate_b | 1.33 | 1.01 | 3039 | 3039 | minorant | 3193 |  |
| detect | 0.36 | 9.06 | 3074 | 3074 | minorant | 3193 |  |
| geometry_cache_write | 0.04 | 0.74 | 3057 | 3074 | minorant | 3193 |  |
| release_detection | 0.01 | 1.78 | 3057 | 3057 | minorant | - |  |
| prepare | 0.02 | 0.73 | 3057 | 3057 | minorant | - |  |
| write_clashes | 0.01 | 1.07 | 3057 | 3059 | minorant | - |  |
| titles | 0.34 | 1.01 | 3089 | 3089 | minorant | 3193 |  |
| bcf_doc | 0.02 | 1 | 3089 | 3089 | minorant | - |  |
| triangulate_conflicts | 0.14 | 1.01 | 3089 | 3089 | minorant | 3193 |  |
| images | 34.83 | 0.01 | 52 | 53 | exact | 3193 |  |
| bcf_write | 9.88 | 0.01 | 51 | 51 | minorant | 3193 |  |
| finalize | 0.02 | 0.8 | 52 | 54 | exact | 3193 |  |

## Banc de rejeu

Banc non mesuré.

## Écriture du BCF

Banc non mesuré.

## Indicateurs pour les phases 7 à 10

- Part ouverture + sélection + triangulation (seuil de référence EXE-02 : 40 %) :
  - paire-01 : 48.7 %
  - paire-02 : 29.6 %
  - paire-03 : 56.6 %
  - paire-04 : 33.7 %
  - global : 39.7 %
- Images : 9173 ; 12.15 ms par image ; dessin 918.2 %, PNG 32.9 %, projection 12.3 %
- BCF par sujet (ms) : paire-01 6.22, paire-02 5.98, paire-03 3.75, paire-04 6.07 ; banc : -
- Étapes où l'échantillonneur est aveugle : detect
- Mémoire engagée de fin par étape (Mio) : geometry_cache_key 43, open 2677, tree_init 2678, select_a 2694, triangulate_a 3886, select_b 3883, triangulate_b 4017, detect 4126, geometry_cache_write 4105, release_detection 4100, prepare 4100, write_clashes 4100, titles 4127, bcf_doc 4127, triangulate_conflicts 4127, images 60, bcf_write 59, finalize 60

## Paires non rejouables sur ce PC

0 paire(s), à mesurer chez le testeur.

## Limites

- Le pic mémoire d'une étape est monotone : quand « minorant » est indiqué, le pic réel peut être plus haut (`peak_exact` faux).
- L'échantillonneur du plugin est aveugle pendant les appels longs de détection (`clash_*_many`) : le pic pilote complète la lecture.
- Le Job est immédiat : les processus enfants sont comptés.
