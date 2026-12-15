# Mesure finale de la phase 11, série H0 (défauts livrés, un sujet par conflit)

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
- Mémoire libre au départ : 10777 Mio ; minimale : 5290 Mio

## Jeu de paires mesurées

| paire | type | schémas | tailles (Mio) | sélection A | sélection B | conflits | groupes | sujets BCF | statut | durée totale (s) | pic du Job (Mio) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| paire-01 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 14967 | 8070 | 1114 | 1114 | 1114 | mesurée | 159.1 | 4321 |
| paire-02 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 23445 | 8070 | 2742 | 2742 | 2742 | mesurée | 276.2 | 4581 |
| paire-03 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 34628 | 8070 | 3690 | 3690 | 3690 | mesurée | 342.4 | 6224 |
| paire-04 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 8477 | 8070 | 1627 | 1627 | 1627 | mesurée | 147.3 | 3741 |

## Étapes par paire

### paire-01

Statut : mesurée.
Images : demandées 1114, rendues 1114, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 1187 maillage(s) pour 1187 objet(s) en conflit, 0 doublon(s), 4 itérateur(s), magasin 14 Mio.
Frontière de processus : surcoût 1.046 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.8 | 1 | 2675 | 3147 | exact | 3194 |  |
| tree_init | 0.01 | 0 | 2676 | 2676 | minorant | - |  |
| select_a | 1.47 | 1 | 2685 | 2685 | minorant | 3194 |  |
| triangulate_a | 30.62 | 4.76 | 3600 | 3855 | exact | 3902 | aveugle |
| select_b | 0.26 | 1.04 | 3603 | 3603 | minorant | 3902 |  |
| triangulate_b | 30.28 | 4.69 | 3922 | 4275 | exact | 4321 | aveugle |
| detect | 0.62 | 8.58 | 3921 | 3922 | minorant | 4321 |  |
| release_detection | 0.01 | 1.07 | 3921 | 3921 | minorant | - |  |
| prepare | 0.02 | 1 | 3921 | 3921 | minorant | 4321 |  |
| write_clashes | 0.01 | 1.45 | 3921 | 3921 | minorant | - |  |
| titles | 0.23 | 0.96 | 3750 | 3750 | minorant | 4321 |  |
| bcf_doc | 0.01 | 1.45 | 3750 | 3750 | minorant | - |  |
| triangulate_conflicts | 45.27 | 4.57 | 3920 | 3942 | minorant | 4321 | aveugle |
| images | 23.51 | 0.01 | 48 | 48 | exact | 4321 |  |
| bcf_write | 6.79 | 0.01 | 47 | 47 | minorant | 4321 |  |
| finalize | 0.02 | 0.76 | 47 | 50 | exact | - |  |

### paire-02

Statut : mesurée.
Images : demandées 2742, rendues 2742, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 3277 maillage(s) pour 3277 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 25 Mio.
Frontière de processus : surcoût 1.089 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 27.02 | 1 | 2671 | 3143 | exact | 3189 |  |
| tree_init | 0.01 | 5.22 | 2672 | 2672 | minorant | 3189 |  |
| select_a | 2.16 | 0.99 | 2687 | 2687 | minorant | 3189 |  |
| triangulate_a | 64.39 | 4.7 | 3955 | 4426 | exact | 4472 | aveugle |
| select_b | 0.33 | 0.99 | 3953 | 3953 | minorant | 4472 |  |
| triangulate_b | 33.45 | 4.64 | 4188 | 4535 | exact | 4581 | aveugle |
| detect | 1.06 | 8.73 | 4191 | 4191 | minorant | 4581 |  |
| release_detection | 0.02 | 0.7 | 4190 | 4191 | minorant | - |  |
| prepare | 0.05 | 1.22 | 4190 | 4190 | minorant | - |  |
| write_clashes | 0.04 | 0.76 | 4190 | 4190 | minorant | 4581 |  |
| titles | 0.82 | 0.99 | 4218 | 4218 | minorant | 4581 |  |
| bcf_doc | 0.03 | 1 | 4218 | 4218 | minorant | 4581 |  |
| triangulate_conflicts | 74.55 | 4.45 | 4244 | 4275 | minorant | 4581 | aveugle |
| images | 56.17 | 0.01 | 55 | 57 | exact | 4581 |  |
| bcf_write | 14.86 | 0.01 | 54 | 54 | minorant | 4581 |  |
| finalize | 0.02 | 0.73 | 56 | 62 | exact | - |  |

### paire-03

Statut : mesurée.
Images : demandées 3690, rendues 3690, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 4161 maillage(s) pour 4161 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 27 Mio.
Frontière de processus : surcoût 1.018 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.62 | 1 | 2676 | 3148 | exact | 3194 |  |
| tree_init | 0.01 | 0 | 2677 | 2677 | minorant | - |  |
| select_a | 0.4 | 1.03 | 2693 | 2693 | minorant | 3194 |  |
| triangulate_a | 193.91 | 4.56 | 4327 | 6178 | exact | 6224 | aveugle |
| select_b | 0.1 | 1.07 | 4325 | 4325 | minorant | 6224 |  |
| triangulate_b | 31.87 | 4.66 | 4533 | 4870 | minorant | 6224 | aveugle |
| detect | 1.14 | 8.51 | 4548 | 4548 | minorant | 6224 | aveugle |
| release_detection | 0.02 | 0.8 | 4544 | 4548 | minorant | - |  |
| prepare | 0.05 | 1.27 | 4544 | 4544 | minorant | 6224 |  |
| write_clashes | 0.03 | 0.91 | 4546 | 4546 | minorant | - |  |
| titles | 0.59 | 0.98 | 4574 | 4574 | minorant | 6224 |  |
| bcf_doc | 0.04 | 0.84 | 4574 | 4574 | minorant | - |  |
| triangulate_conflicts | 74.53 | 4.51 | 4621 | 4647 | minorant | 6224 | aveugle |
| images | 5.99 | 0.05 | 59 | 61 | exact | 6224 |  |
| bcf_write | 13.87 | 0.01 | 59 | 59 | minorant | 6224 |  |
| finalize | 0.03 | 1.11 | 59 | 66 | exact | 6224 |  |

### paire-04

Statut : mesurée.
Images : demandées 1627, rendues 1627, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 2172 maillage(s) pour 2172 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 11 Mio.
Frontière de processus : surcoût 0.979 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.63 | 1 | 2675 | 3148 | exact | 3194 |  |
| tree_init | 0.01 | 0 | 2676 | 2676 | minorant | - |  |
| select_a | 1.36 | 1 | 2685 | 2685 | minorant | 3194 |  |
| triangulate_a | 26.08 | 4.91 | 3040 | 3264 | exact | 3310 |  |
| select_b | 0.25 | 1 | 3040 | 3040 | minorant | 3310 |  |
| triangulate_b | 31.75 | 4.66 | 3170 | 3695 | exact | 3741 | aveugle |
| detect | 0.35 | 9.55 | 3177 | 3177 | minorant | 3741 |  |
| release_detection | 0.01 | 1.23 | 3177 | 3177 | minorant | 3741 |  |
| prepare | 0.02 | 0.73 | 3177 | 3177 | minorant | - |  |
| write_clashes | 0.02 | 0.94 | 3177 | 3177 | minorant | - |  |
| titles | 0.35 | 0.98 | 3209 | 3209 | minorant | 3741 |  |
| bcf_doc | 0.02 | 1 | 3209 | 3209 | minorant | - |  |
| triangulate_conflicts | 24.12 | 4.14 | 3250 | 3272 | minorant | 3741 |  |
| images | 34.6 | 0 | 51 | 52 | exact | 3741 |  |
| bcf_write | 8.62 | 0.01 | 50 | 51 | minorant | 3741 |  |
| finalize | 0.02 | 0.84 | 52 | 54 | exact | - |  |

## Banc de rejeu

Banc non mesuré.

## Écriture du BCF

| N | durée (s) | ms/sujet | pic du Job (Mio) | BCF (Ko) |
|---|---|---|---|---|
| 1000 | 2.11 | 2.11 | 798 | 3492 |
| 3690 | 6.38 | 1.73 | 848 | 12975 |
| 7380 | 12.28 | 1.66 | 917 | 25950 |
| 14760 | 24.12 | 1.63 | 1056 | 51900 |
| 29520 | 47.9 | 1.62 | 1333 | 103800 |

Ajustement t(N) = a + b·N : a = 0.455 s, b = 1.606 ms/sujet, exposant = 0.92 (linéaire).

Profil à N = 1000 :

| fonction | fichier | cumul (s) |
|---|---|---|
| <built-in method builtins.exec> | ~ | 4.05 |
| run_module | <frozen runpy> | 4.05 |
| _run_code | <frozen runpy> | 4.05 |
| <module> | cli.py | 4.05 |
| main | cli.py | 3.88 |
| write | writer.py | 2.42 |
| _build | writer.py | 2.41 |
| save | bcfxml.py | 2.19 |
| _save_topics | bcfxml.py | 2.18 |
| save | topic.py | 2.17 |
| serialize | xml_parser.py | 1.85 |
| render | xml.py | 1.85 |
| write | xml.py | 1.84 |
| write | mixins.py | 1.82 |
| _save_viewpoints | topic.py | 1.2 |

## Indicateurs pour les phases 7 à 10

- Part ouverture + sélection + triangulation (seuil de référence EXE-02 : 40 %) :
  - paire-01 : 79.7 %
  - paire-02 : 73.1 %
  - paire-03 : 93.3 %
  - paire-04 : 69.4 %
  - global : 81.1 %
- Images : 9173 ; 13.11 ms par image ; dessin 922.1 %, PNG 33 %, projection 11.8 %
- BCF par sujet (ms) : paire-01 6.1, paire-02 5.42, paire-03 3.76, paire-04 5.3 ; banc : 1.61
- Étapes où l'échantillonneur est aveugle : detect, triangulate_a, triangulate_b, triangulate_conflicts
- Mémoire engagée de fin par étape (Mio) : open 2676, tree_init 2677, select_a 2693, triangulate_a 4327, select_b 4325, triangulate_b 4533, detect 4548, release_detection 4544, prepare 4544, write_clashes 4546, titles 4574, bcf_doc 4574, triangulate_conflicts 4621, images 59, bcf_write 59, finalize 59

## Paires non rejouables sur ce PC

0 paire(s), à mesurer chez le testeur.

## Limites

- Le pic mémoire d'une étape est monotone : quand « minorant » est indiqué, le pic réel peut être plus haut (`peak_exact` faux).
- L'échantillonneur du plugin est aveugle pendant les appels longs de détection (`clash_*_many`) : le pic pilote complète la lecture.
- Le Job est immédiat : les processus enfants sont comptés.
