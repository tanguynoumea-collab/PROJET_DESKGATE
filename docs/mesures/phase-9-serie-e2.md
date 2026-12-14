# Mesure de la phase 9, série E2 (z-buffer, render_workers = 3, group_radius = 0)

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
- Mémoire libre au départ : 12410 Mio ; minimale : 6283 Mio

## Jeu de paires mesurées

| paire | type | schémas | tailles (Mio) | sélection A | sélection B | conflits | groupes | sujets BCF | statut | durée totale (s) | pic du Job (Mio) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| paire-01 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 14967 | 8070 | 1114 | 1114 | 1114 | mesurée | 166 | 4317 |
| paire-02 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 23445 | 8070 | 2742 | 2742 | 2742 | mesurée | 298.2 | 4579 |
| paire-03 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 34628 | 8070 | 3690 | 3690 | 3690 | mesurée | 299.5 | 6226 |
| paire-04 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 8477 | 8070 | 1627 | 1627 | 1627 | mesurée | 173.3 | 3736 |

## Étapes par paire

### paire-01

Statut : mesurée.
Images : demandées 1114, rendues 1114, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 1187 maillage(s) pour 1187 objet(s) en conflit, 0 doublon(s), 4 itérateur(s), magasin 14 Mio.
Frontière de processus : surcoût 1.331 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.41 | 1 | 2675 | 3147 | exact | 3193 |  |
| tree_init | 0.01 | 0 | 2676 | 2676 | minorant | - |  |
| select_a | 1.41 | 1.01 | 2684 | 2686 | minorant | 3193 |  |
| triangulate_a | 26.84 | 5.01 | 3835 | 3853 | exact | 3898 | aveugle |
| select_b | 0.24 | 0.98 | 3613 | 3613 | minorant | 3898 |  |
| triangulate_b | 27.34 | 4.9 | 3928 | 4272 | exact | 4317 | aveugle |
| detect | 0.65 | 8.58 | 3750 | 3750 | minorant | 4317 |  |
| release_detection | 0.01 | 1.14 | 3751 | 3751 | minorant | - |  |
| prepare | 0.01 | 1.07 | 3751 | 3751 | minorant | - |  |
| write_clashes | 0.01 | 0 | 3751 | 3751 | minorant | 4317 |  |
| titles | 0.29 | 0.97 | 3781 | 3781 | minorant | 4317 |  |
| bcf_doc | 0.01 | 1.45 | 3781 | 3781 | minorant | - |  |
| triangulate_conflicts | 38.12 | 4.82 | 3932 | 3950 | minorant | 4317 | aveugle |
| images | 44.28 | 0 | 48 | 48 | exact | 4317 |  |
| bcf_write | 6.9 | 0.01 | 48 | 48 | minorant | 4317 |  |
| finalize | 0.01 | 1.14 | 48 | 51 | exact | 4317 |  |

### paire-02

Statut : mesurée.
Images : demandées 2742, rendues 2742, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 3277 maillage(s) pour 3277 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 25 Mio.
Frontière de processus : surcoût 1.645 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.23 | 1 | 2676 | 3147 | exact | 3194 |  |
| tree_init | 0.01 | 5.88 | 2677 | 2677 | minorant | - |  |
| select_a | 1.41 | 1 | 2693 | 2693 | minorant | 3194 |  |
| triangulate_a | 51.31 | 5.01 | 4410 | 4421 | exact | 4467 | aveugle |
| select_b | 0.24 | 0.99 | 3951 | 3951 | minorant | 4467 |  |
| triangulate_b | 29.29 | 4.8 | 4194 | 4533 | exact | 4579 |  |
| detect | 0.91 | 10.17 | 4198 | 4198 | minorant | 4579 |  |
| release_detection | 0.02 | 0.94 | 4197 | 4198 | minorant | - |  |
| prepare | 0.03 | 1.38 | 4197 | 4197 | minorant | 4579 |  |
| write_clashes | 0.02 | 0.67 | 4197 | 4201 | minorant | - |  |
| titles | 0.53 | 1.04 | 4225 | 4225 | minorant | 4579 |  |
| bcf_doc | 0.03 | 1.19 | 4225 | 4225 | minorant | - |  |
| triangulate_conflicts | 64.54 | 4.51 | 4276 | 4296 | minorant | 4579 | aveugle |
| images | 113.5 | 0 | 55 | 57 | exact | 4579 |  |
| bcf_write | 16.32 | 0 | 54 | 54 | minorant | 4579 |  |
| finalize | 0.02 | 1.48 | 56 | 62 | exact | - |  |

### paire-03

Statut : mesurée.
Images : demandées 3690, rendues 3690, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 4161 maillage(s) pour 4161 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 27 Mio.
Frontière de processus : surcoût 3.002 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.34 | 0.99 | 2677 | 3147 | exact | 3193 |  |
| tree_init | 0.01 | 0 | 2678 | 2678 | minorant | - |  |
| select_a | 0.39 | 0.97 | 2694 | 2694 | minorant | 3193 |  |
| triangulate_a | 152.02 | 4.96 | 6159 | 6180 | exact | 6226 | aveugle |
| select_b | 0.11 | 1.02 | 4358 | 4358 | minorant | 6226 |  |
| triangulate_b | 30.8 | 4.71 | 4603 | 4934 | minorant | 6226 | aveugle |
| detect | 1.16 | 8.75 | 4623 | 4623 | minorant | 6226 | aveugle |
| release_detection | 0.03 | 1.19 | 4618 | 4623 | minorant | 6226 |  |
| prepare | 0.05 | 0.92 | 4618 | 4618 | minorant | - |  |
| write_clashes | 0.04 | 1.21 | 4620 | 4620 | minorant | - |  |
| titles | 0.58 | 0.99 | 4648 | 4648 | minorant | 6226 |  |
| bcf_doc | 0.03 | 1.38 | 4648 | 4648 | minorant | - |  |
| triangulate_conflicts | 67.19 | 4.56 | 4696 | 4711 | minorant | 6226 | aveugle |
| images | 12.02 | 0.01 | 59 | 61 | exact | 6226 |  |
| bcf_write | 13.59 | 0.01 | 58 | 58 | minorant | 6226 |  |
| finalize | 0.03 | 0.5 | 59 | 65 | exact | - |  |

### paire-04

Statut : mesurée.
Images : demandées 1627, rendues 1627, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 2172 maillage(s) pour 2172 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 11 Mio.
Frontière de processus : surcoût 1.281 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.3 | 1 | 2676 | 3146 | exact | 3193 |  |
| tree_init | 0.01 | 0 | 2677 | 2677 | minorant | - |  |
| select_a | 1.29 | 0.99 | 2685 | 2685 | minorant | 3193 |  |
| triangulate_a | 24.35 | 4.94 | 3234 | 3265 | exact | 3311 |  |
| select_b | 0.24 | 1.03 | 3045 | 3045 | minorant | 3311 |  |
| triangulate_b | 27.67 | 4.91 | 3340 | 3690 | exact | 3736 | aveugle |
| detect | 0.37 | 9.36 | 3172 | 3172 | minorant | 3736 |  |
| release_detection | 0.01 | 1.23 | 3172 | 3172 | minorant | - |  |
| prepare | 0.02 | 0.67 | 3172 | 3172 | minorant | - |  |
| write_clashes | 0.02 | 1 | 3172 | 3172 | minorant | - |  |
| titles | 0.33 | 0.99 | 3203 | 3203 | minorant | 3736 |  |
| bcf_doc | 0.02 | 1 | 3203 | 3203 | minorant | - |  |
| triangulate_conflicts | 19.83 | 4.29 | 3243 | 3260 | minorant | 3736 |  |
| images | 69.75 | 0 | 50 | 52 | exact | 3736 |  |
| bcf_write | 9.68 | 0 | 49 | 49 | minorant | 3736 |  |
| finalize | 0.02 | 0.84 | 51 | 52 | exact | - |  |

## Banc de rejeu

Banc non mesuré.

## Écriture du BCF

Banc non mesuré.

## Indicateurs pour les phases 7 à 10

- Part ouverture + sélection + triangulation (seuil de référence EXE-02 : 40 %) :
  - paire-01 : 67.7 %
  - paire-02 : 55.3 %
  - paire-03 : 89.8 %
  - paire-04 : 52.9 %
  - global : 68.1 %
- Images : 9173 ; 26.11 ms par image ; dessin 272.5 %, PNG 11 %, projection 3.9 %
- BCF par sujet (ms) : paire-01 6.2, paire-02 5.95, paire-03 3.68, paire-04 5.95 ; banc : -
- Étapes où l'échantillonneur est aveugle : detect, triangulate_a, triangulate_b, triangulate_conflicts
- Mémoire engagée de fin par étape (Mio) : open 2677, tree_init 2678, select_a 2694, triangulate_a 6159, select_b 4358, triangulate_b 4603, detect 4623, release_detection 4618, prepare 4618, write_clashes 4620, titles 4648, bcf_doc 4648, triangulate_conflicts 4696, images 59, bcf_write 58, finalize 59

## Paires non rejouables sur ce PC

0 paire(s), à mesurer chez le testeur.

## Limites

- Le pic mémoire d'une étape est monotone : quand « minorant » est indiqué, le pic réel peut être plus haut (`peak_exact` faux).
- L'échantillonneur du plugin est aveugle pendant les appels longs de détection (`clash_*_many`) : le pic pilote complète la lecture.
- Le Job est immédiat : les processus enfants sont comptés.
