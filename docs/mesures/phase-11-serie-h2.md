# Mesure finale de la phase 11, série H2 (rayon 2, comme la référence)

Date : 2026-12-15

## Environnement

- Commit : 3a2225337e46a5472b9188b513105e10e4364373 (v0.1-218-g3a22253)
- Empreinte uv.lock : 14daf2703a83ff9705bc46f9f762fe81bf01c3dc4279d3e5945ffd2acab1ec91
- Processeur : AMD64 Family 25 Model 33 Stepping 2, AuthenticAMD, 24 cœurs logiques
- RAM : 32681 Mio ; Windows 10.0.26300 ; Python Python 3.14.4
- IfcOpenShell : 0.9.0.post1

## Protocole

- Plafond du Job : 8192 Mio ; délai : 3600.0 s
- Passes par paire : 1 (médiane des passes de rejeu : 0)
- Échantillonnage : pilote 10.0 Hz, plugin 10.0 Hz
- Mémoire libre au départ : 10161 Mio ; minimale : 5204 Mio

## Jeu de paires mesurées

| paire | type | schémas | tailles (Mio) | sélection A | sélection B | conflits | groupes | sujets BCF | statut | durée totale (s) | pic du Job (Mio) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| paire-01 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 14967 | 8070 | 1114 | 152 | 152 | mesurée | 133.4 | 4319 |
| paire-02 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 23445 | 8070 | 2742 | 520 | 520 | mesurée | 211.5 | 4555 |
| paire-03 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 34628 | 8070 | 3690 | 526 | 526 | mesurée | 295.6 | 6214 |
| paire-04 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 8477 | 8070 | 1627 | 490 | 490 | mesurée | 119.1 | 3738 |

## Étapes par paire

### paire-01

Statut : mesurée.
Images : demandées 152, rendues 152, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 1187 maillage(s) pour 1187 objet(s) en conflit, 0 doublon(s), 4 itérateur(s), magasin 14 Mio.
Frontière de processus : surcoût 1.059 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.96 | 1 | 2675 | 3147 | exact | 3193 |  |
| tree_init | 0.01 | 5.22 | 2676 | 2676 | minorant | 3193 |  |
| select_a | 1.45 | 0.99 | 2685 | 2685 | minorant | 3193 |  |
| triangulate_a | 28.23 | 4.97 | 3607 | 3855 | exact | 3901 | aveugle |
| select_b | 0.26 | 0.98 | 3609 | 3609 | minorant | 3901 |  |
| triangulate_b | 28.54 | 4.76 | 3721 | 4273 | exact | 4319 | aveugle |
| detect | 0.66 | 8.54 | 3756 | 3756 | minorant | 4319 |  |
| release_detection | 0.02 | 0.89 | 3756 | 3756 | minorant | - |  |
| prepare | 0.04 | 0.89 | 3756 | 3756 | minorant | 4319 |  |
| write_clashes | 0.01 | 1.45 | 3757 | 3757 | minorant | - |  |
| titles | 0.23 | 1.02 | 3787 | 3787 | minorant | 4319 |  |
| bcf_doc | 0.01 | 0 | 3787 | 3787 | minorant | - |  |
| triangulate_conflicts | 46.12 | 4.51 | 3916 | 3924 | minorant | 4319 | aveugle |
| images | 5.98 | 0.02 | 45 | 45 | minorant | 4319 |  |
| bcf_write | 1.77 | 0.01 | 45 | 45 | minorant | 4319 |  |
| finalize | 0.01 | 1.45 | 45 | 47 | exact | - |  |

### paire-02

Statut : mesurée.
Images : demandées 520, rendues 520, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 3277 maillage(s) pour 3277 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 25 Mio.
Frontière de processus : surcoût 1.056 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.47 | 1 | 2676 | 3147 | exact | 3194 |  |
| tree_init | 0.01 | 0 | 2677 | 2677 | minorant | - |  |
| select_a | 1.49 | 1 | 2692 | 2692 | minorant | 3194 |  |
| triangulate_a | 63.2 | 4.71 | 3885 | 4428 | exact | 4475 | aveugle |
| select_b | 0.26 | 1.02 | 3884 | 3884 | minorant | 4475 |  |
| triangulate_b | 32.24 | 4.61 | 4152 | 4509 | exact | 4555 | aveugle |
| detect | 0.94 | 9.78 | 3939 | 3939 | minorant | 4555 |  |
| release_detection | 0.02 | 0.94 | 3939 | 3939 | minorant | - |  |
| prepare | 0.08 | 1.03 | 3939 | 3939 | minorant | 4555 |  |
| write_clashes | 0.02 | 1.55 | 3940 | 3940 | minorant | - |  |
| titles | 0.4 | 1.01 | 3968 | 3968 | minorant | 4555 |  |
| bcf_doc | 0.01 | 0 | 3968 | 3968 | minorant | - |  |
| triangulate_conflicts | 73.06 | 4.42 | 4153 | 4185 | minorant | 4555 | aveugle |
| images | 16.77 | 0 | 49 | 49 | minorant | 4555 |  |
| bcf_write | 3.33 | 0 | 49 | 49 | minorant | 4555 |  |
| finalize | 0.01 | 1.07 | 49 | 53 | exact | 4555 |  |

### paire-03

Statut : mesurée.
Images : demandées 526, rendues 526, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 4161 maillage(s) pour 4161 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 27 Mio.
Frontière de processus : surcoût 1.075 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.54 | 1 | 2675 | 3147 | exact | 3194 |  |
| tree_init | 0.01 | 5.22 | 2677 | 2677 | minorant | - |  |
| select_a | 0.4 | 0.98 | 2693 | 2693 | minorant | 3194 |  |
| triangulate_a | 168.84 | 4.71 | 4285 | 6168 | exact | 6214 | aveugle |
| select_b | 0.1 | 0.92 | 4282 | 4282 | minorant | 6214 |  |
| triangulate_b | 30.48 | 4.69 | 4510 | 4830 | minorant | 6214 | aveugle |
| detect | 1.11 | 8.95 | 4529 | 4529 | minorant | 6214 | aveugle |
| release_detection | 0.02 | 0.84 | 4525 | 4529 | minorant | 6214 |  |
| prepare | 0.1 | 1.12 | 4525 | 4525 | minorant | - |  |
| write_clashes | 0.03 | 0.62 | 4527 | 4527 | minorant | 6214 |  |
| titles | 0.42 | 0.97 | 4554 | 4554 | minorant | 6214 |  |
| bcf_doc | 0.01 | 1.78 | 4554 | 4554 | minorant | - |  |
| triangulate_conflicts | 69.08 | 4.47 | 4556 | 4593 | minorant | 6214 | aveugle |
| images | 2.31 | 0.04 | 50 | 50 | minorant | 6214 |  |
| bcf_write | 3.03 | 0.01 | 49 | 49 | minorant | 6214 |  |
| finalize | 0.02 | 0.84 | 49 | 55 | exact | - |  |

### paire-04

Statut : mesurée.
Images : demandées 490, rendues 490, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 2172 maillage(s) pour 2172 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 11 Mio.
Frontière de processus : surcoût 1.018 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.52 | 1 | 2676 | 3147 | exact | 3193 |  |
| tree_init | 0.01 | 0 | 2677 | 2677 | minorant | 3193 |  |
| select_a | 1.35 | 1.01 | 2686 | 2687 | minorant | 3193 |  |
| triangulate_a | 24.52 | 4.91 | 3072 | 3259 | exact | 3305 |  |
| select_b | 0.25 | 0.98 | 3072 | 3072 | minorant | 3305 |  |
| triangulate_b | 29.69 | 4.75 | 3343 | 3692 | exact | 3738 |  |
| detect | 0.43 | 8.03 | 3345 | 3345 | minorant | 3738 |  |
| release_detection | 0.02 | 1 | 3345 | 3345 | minorant | - |  |
| prepare | 0.06 | 0.85 | 3345 | 3345 | minorant | - |  |
| write_clashes | 0.01 | 1.14 | 3345 | 3345 | minorant | - |  |
| titles | 0.38 | 1 | 3377 | 3377 | minorant | 3738 |  |
| bcf_doc | 0.01 | 2 | 3377 | 3377 | minorant | - |  |
| triangulate_conflicts | 23.65 | 4.14 | 3377 | 3405 | minorant | 3738 | aveugle |
| images | 15.92 | 0 | 48 | 48 | exact | 3738 |  |
| bcf_write | 3.15 | 0.01 | 48 | 48 | minorant | 3738 |  |
| finalize | 0.02 | 1 | 47 | 50 | exact | - |  |

## Banc de rejeu

Banc non mesuré.

## Écriture du BCF

Banc non mesuré.

## Indicateurs pour les phases 7 à 10

- Part ouverture + sélection + triangulation (seuil de référence EXE-02 : 40 %) :
  - paire-01 : 92.6 %
  - paire-02 : 89.3 %
  - paire-03 : 97.2 %
  - paire-04 : 82.3 %
  - global : 91.9 %
- Images : 1688 ; 24.28 ms par image ; dessin 874 %, PNG 26.1 %, projection 20.2 %
- BCF par sujet (ms) : paire-01 11.64, paire-02 6.4, paire-03 5.76, paire-04 6.43 ; banc : -
- Étapes où l'échantillonneur est aveugle : detect, triangulate_a, triangulate_b, triangulate_conflicts
- Mémoire engagée de fin par étape (Mio) : open 2676, tree_init 2677, select_a 2693, triangulate_a 4285, select_b 4282, triangulate_b 4510, detect 4529, release_detection 4525, prepare 4525, write_clashes 4527, titles 4554, bcf_doc 4554, triangulate_conflicts 4556, images 50, bcf_write 49, finalize 49

## Paires non rejouables sur ce PC

0 paire(s), à mesurer chez le testeur.

## Limites

- Le pic mémoire d'une étape est monotone : quand « minorant » est indiqué, le pic réel peut être plus haut (`peak_exact` faux).
- L'échantillonneur du plugin est aveugle pendant les appels longs de détection (`clash_*_many`) : le pic pilote complète la lecture.
- Le Job est immédiat : les processus enfants sont comptés.
