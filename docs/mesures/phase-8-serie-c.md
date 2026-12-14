# Mesure de la phase 8, série C (en processus, group_radius = 0)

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
- Mémoire libre au départ : 11937 Mio ; minimale : 4738 Mio

## Jeu de paires mesurées

| paire | type | schémas | tailles (Mio) | sélection A | sélection B | conflits | groupes | sujets BCF | statut | durée totale (s) | pic du Job (Mio) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| paire-01 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 14967 | 8070 | 1114 | 1114 | 1114 | mesurée | 239.6 | 4272 |
| paire-02 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 23445 | 8070 | 2742 | 2742 | 2742 | mesurée | 451.9 | 4526 |
| paire-03 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 34628 | 8070 | 3690 | 3690 | 3690 | mesurée | 291 | 6181 |
| paire-04 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 8477 | 8070 | 1627 | 1627 | 1627 | mesurée | 273.1 | 3692 |

## Étapes par paire

### paire-01

Statut : mesurée.
Images : demandées 1114, rendues 1114, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 1187 maillage(s) pour 1187 objet(s) en conflit, 0 doublon(s), 4 itérateur(s), magasin 14 Mio.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.86 | 0.99 | 2674 | 3145 | exact | 3147 |  |
| tree_init | 0.01 | 0 | 2675 | 2675 | minorant | - |  |
| select_a | 1.36 | 1 | 2683 | 2685 | minorant | 3147 |  |
| triangulate_a | 20.86 | 4.95 | 3832 | 3853 | exact | 3854 |  |
| select_b | 0.24 | 0.97 | 3594 | 3594 | minorant | 3854 |  |
| triangulate_b | 20.4 | 4.87 | 3921 | 4271 | exact | 4272 |  |
| detect | 0.6 | 8.39 | 3915 | 3919 | minorant | 4272 |  |
| release_detection | 0.01 | 1.07 | 3915 | 3915 | minorant | - |  |
| prepare | 0.02 | 0.94 | 3915 | 3915 | minorant | - |  |
| write_clashes | 0.01 | 1.45 | 3914 | 3915 | minorant | 4272 |  |
| titles | 0.2 | 1.02 | 3943 | 3943 | minorant | 4272 |  |
| bcf_doc | 0.01 | 0 | 3943 | 3943 | minorant | - |  |
| triangulate_conflicts | 28.72 | 4.77 | 3944 | 3969 | minorant | 4272 | aveugle |
| release_ifc | 0.96 | 0.99 | 3326 | 3944 | minorant | 4272 |  |
| images | 138.67 | 0.99 | 3343 | 3437 | minorant | 4272 |  |
| bcf_write | 8.16 | 0 | 3343 | 3343 | minorant | 4272 |  |
| finalize | 0.02 | 1 | 3345 | 3345 | minorant | - |  |

### paire-02

Statut : mesurée.
Images : demandées 2742, rendues 2742, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 3277 maillage(s) pour 3277 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 25 Mio.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.19 | 0.99 | 2674 | 3145 | exact | 3147 |  |
| tree_init | 0.01 | 0 | 2675 | 2675 | minorant | - |  |
| select_a | 1.37 | 0.97 | 2691 | 2691 | minorant | 3147 |  |
| triangulate_a | 38.31 | 4.98 | 4409 | 4423 | exact | 4424 |  |
| select_b | 0.24 | 0.98 | 3946 | 3946 | minorant | 4424 |  |
| triangulate_b | 20.32 | 4.89 | 4187 | 4525 | exact | 4526 |  |
| detect | 0.9 | 9.6 | 4190 | 4190 | minorant | 4526 |  |
| release_detection | 0.02 | 0.89 | 4189 | 4190 | minorant | - |  |
| prepare | 0.04 | 0.86 | 4189 | 4189 | minorant | - |  |
| write_clashes | 0.02 | 1.29 | 4189 | 4193 | minorant | - |  |
| titles | 0.5 | 0.96 | 4217 | 4217 | minorant | 4526 |  |
| bcf_doc | 0.03 | 1.19 | 4217 | 4217 | minorant | - |  |
| triangulate_conflicts | 43.23 | 4.73 | 4263 | 4281 | minorant | 4526 | aveugle |
| release_ifc | 0.93 | 1.01 | 3846 | 4263 | minorant | 4526 |  |
| images | 308.36 | 0.99 | 3846 | 3942 | minorant | 4526 |  |
| bcf_write | 18.62 | 0.01 | 3845 | 3846 | minorant | 4526 |  |
| finalize | 0.02 | 0.67 | 3845 | 3845 | minorant | - |  |

### paire-03

Statut : mesurée.
Images : demandées 3690, rendues 3690, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 4161 maillage(s) pour 4161 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 27 Mio.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.37 | 0.99 | 2674 | 3145 | exact | 3147 |  |
| tree_init | 0.01 | 0 | 2675 | 2675 | minorant | - |  |
| select_a | 0.39 | 0.96 | 2691 | 2691 | minorant | 3147 |  |
| triangulate_a | 127.87 | 4.78 | 6158 | 6179 | exact | 6181 |  |
| select_b | 0.1 | 0.98 | 4358 | 4358 | minorant | 6181 |  |
| triangulate_b | 23.45 | 4.65 | 4603 | 4934 | minorant | 6181 | aveugle |
| detect | 1.2 | 8.77 | 4623 | 4623 | minorant | 6181 | aveugle |
| release_detection | 0.02 | 0.76 | 4618 | 4623 | minorant | - |  |
| prepare | 0.05 | 1 | 4618 | 4618 | minorant | 6181 |  |
| write_clashes | 0.04 | 1.31 | 4619 | 4619 | minorant | - |  |
| titles | 0.58 | 0.99 | 4647 | 4647 | minorant | 6181 |  |
| bcf_doc | 0.04 | 0.84 | 4647 | 4647 | minorant | - |  |
| triangulate_conflicts | 56.72 | 4.45 | 4704 | 4733 | minorant | 6181 | aveugle |
| release_ifc | 1.18 | 0.98 | 4287 | 4704 | minorant | 6181 | aveugle |
| images | 39.19 | 0.98 | 4293 | 4297 | minorant | 6181 |  |
| bcf_write | 19.47 | 0.01 | 4292 | 4292 | minorant | 6181 |  |
| finalize | 0.04 | 1.31 | 4293 | 4297 | minorant | - |  |

### paire-04

Statut : mesurée.
Images : demandées 1627, rendues 1627, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 2172 maillage(s) pour 2172 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 11 Mio.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 20.08 | 0.99 | 2673 | 3144 | exact | 3146 |  |
| tree_init | 0.01 | 5.22 | 2675 | 2675 | minorant | - |  |
| select_a | 1.36 | 1 | 2684 | 2684 | minorant | 3146 |  |
| triangulate_a | 19.34 | 4.95 | 3231 | 3260 | exact | 3261 |  |
| select_b | 0.25 | 0.99 | 3040 | 3040 | minorant | 3261 |  |
| triangulate_b | 21.7 | 4.88 | 3339 | 3691 | exact | 3692 |  |
| detect | 0.38 | 8.56 | 3175 | 3175 | minorant | 3692 |  |
| release_detection | 0.02 | 1 | 3175 | 3175 | minorant | - |  |
| prepare | 0.03 | 0.62 | 3175 | 3175 | minorant | 3692 |  |
| write_clashes | 0.02 | 0.94 | 3176 | 3176 | minorant | - |  |
| titles | 0.33 | 0.98 | 3208 | 3208 | minorant | 3692 |  |
| bcf_doc | 0.02 | 1 | 3208 | 3208 | minorant | - |  |
| triangulate_conflicts | 16.76 | 4.18 | 3237 | 3261 | minorant | 3692 |  |
| release_ifc | 1.02 | 0.96 | 2820 | 3237 | minorant | 3692 |  |
| images | 180.48 | 0.99 | 2824 | 2919 | minorant | 3692 |  |
| bcf_write | 10.74 | 0.01 | 2824 | 2824 | minorant | 3692 |  |
| finalize | 0.03 | 0.64 | 2824 | 2824 | minorant | - |  |

## Banc de rejeu

Banc non mesuré.

## Écriture du BCF

Banc non mesuré.

## Indicateurs pour les phases 7 à 10

- Part ouverture + sélection + triangulation (seuil de référence EXE-02 : 40 %) :
  - paire-01 : 37.8 %
  - paire-02 : 26.9 %
  - paire-03 : 78 %
  - paire-04 : 29.1 %
  - global : 41.3 %
- Images : 9173 ; 72.68 ms par image ; dessin 4.3 %, PNG 72.4 %, projection 3.2 %
- BCF par sujet (ms) : paire-01 7.33, paire-02 6.79, paire-03 5.28, paire-04 6.6 ; banc : -
- Étapes où l'échantillonneur est aveugle : detect, release_ifc, triangulate_b, triangulate_conflicts
- Mémoire engagée de fin par étape (Mio) : open 2674, tree_init 2675, select_a 2691, triangulate_a 6158, select_b 4358, triangulate_b 4603, detect 4623, release_detection 4618, prepare 4618, write_clashes 4619, titles 4647, bcf_doc 4647, triangulate_conflicts 4704, release_ifc 4287, images 4293, bcf_write 4292, finalize 4293

## Paires non rejouables sur ce PC

0 paire(s), à mesurer chez le testeur.

## Limites

- Le pic mémoire d'une étape est monotone : quand « minorant » est indiqué, le pic réel peut être plus haut (`peak_exact` faux).
- L'échantillonneur du plugin est aveugle pendant les appels longs de détection (`clash_*_many`) : le pic pilote complète la lecture.
- Le Job est immédiat : les processus enfants sont comptés.
