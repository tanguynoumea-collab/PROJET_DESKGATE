# Mesure de la phase 10, série F (cache de géométrie désactivé)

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
- Mémoire libre au départ : 13023 Mio ; minimale : 6100 Mio

## Jeu de paires mesurées

| paire | type | schémas | tailles (Mio) | sélection A | sélection B | conflits | groupes | sujets BCF | statut | durée totale (s) | pic du Job (Mio) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| paire-01 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 14967 | 8070 | 1114 | 1114 | 1114 | mesurée | 146.5 | 4323 |
| paire-02 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 23445 | 8070 | 2742 | 2742 | 2742 | mesurée | 259.2 | 4584 |
| paire-03 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 34628 | 8070 | 3690 | 3690 | 3690 | mesurée | 308 | 6224 |
| paire-04 | deux_fichiers | IFC2X3 | 507.2, 48.7 | 8477 | 8070 | 1627 | 1627 | 1627 | mesurée | 142.5 | 3743 |

## Étapes par paire

### paire-01

Statut : mesurée.
Images : demandées 1114, rendues 1114, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 1187 maillage(s) pour 1187 objet(s) en conflit, 0 doublon(s), 4 itérateur(s), magasin 14 Mio.
Frontière de processus : surcoût 0.911 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.45 | 1 | 2676 | 3147 | exact | 3193 |  |
| tree_init | 0.01 | 6.71 | 2677 | 2677 | minorant | - |  |
| select_a | 1.4 | 0.99 | 2685 | 2686 | minorant | 3193 |  |
| triangulate_a | 27.25 | 4.98 | 3599 | 3852 | exact | 3898 | aveugle |
| select_b | 0.25 | 0.94 | 3602 | 3602 | minorant | 3898 |  |
| triangulate_b | 27.4 | 4.9 | 3922 | 4277 | exact | 4323 | aveugle |
| detect | 0.63 | 8.96 | 3744 | 3744 | minorant | 4323 |  |
| release_detection | 0.01 | 1.14 | 3744 | 3744 | minorant | - |  |
| prepare | 0.01 | 1.07 | 3744 | 3744 | minorant | - |  |
| write_clashes | 0.01 | 0 | 3744 | 3744 | minorant | - |  |
| titles | 0.21 | 0.99 | 3775 | 3775 | minorant | 4323 |  |
| bcf_doc | 0.01 | 1.45 | 3775 | 3775 | minorant | 4323 |  |
| triangulate_conflicts | 38.92 | 4.79 | 3919 | 3936 | minorant | 4323 | aveugle |
| images | 24.08 | 0.01 | 48 | 48 | minorant | 4323 |  |
| bcf_write | 6.84 | 0 | 48 | 48 | minorant | 4323 |  |
| finalize | 0.01 | 1.14 | 48 | 51 | exact | - |  |

### paire-02

Statut : mesurée.
Images : demandées 2742, rendues 2742, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 3277 maillage(s) pour 3277 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 25 Mio.
Frontière de processus : surcoût 0.848 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 20.41 | 1 | 2678 | 3147 | exact | 3193 |  |
| tree_init | 0.01 | 3.1 | 2679 | 2679 | minorant | - |  |
| select_a | 1.66 | 1 | 2694 | 2694 | minorant | 3193 |  |
| triangulate_a | 62.25 | 4.71 | 3899 | 4432 | exact | 4478 | aveugle |
| select_b | 0.26 | 1.02 | 3896 | 3896 | minorant | 4478 |  |
| triangulate_b | 32.06 | 4.66 | 4186 | 4538 | exact | 4584 | aveugle |
| detect | 0.93 | 9.77 | 4189 | 4189 | minorant | 4584 |  |
| release_detection | 0.02 | 0.73 | 4188 | 4189 | minorant | - |  |
| prepare | 0.04 | 0.86 | 4188 | 4188 | minorant | - |  |
| write_clashes | 0.03 | 1.24 | 4188 | 4191 | minorant | 4584 |  |
| titles | 0.54 | 1.01 | 4216 | 4216 | minorant | 4584 |  |
| bcf_doc | 0.03 | 1.15 | 4216 | 4216 | minorant | - |  |
| triangulate_conflicts | 71.66 | 4.46 | 4245 | 4276 | minorant | 4584 | aveugle |
| images | 51.96 | 0.01 | 57 | 57 | exact | 4584 |  |
| bcf_write | 16.38 | 0 | 54 | 54 | minorant | 4584 |  |
| finalize | 0.02 | 1.48 | 56 | 63 | exact | - |  |

### paire-03

Statut : mesurée.
Images : demandées 3690, rendues 3690, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Avertissements : data_pairs_omitted.
Triangulation des conflits : 1 passe, 4161 maillage(s) pour 4161 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 27 Mio.
Frontière de processus : surcoût 0.884 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.77 | 1 | 2676 | 3147 | exact | 3193 |  |
| tree_init | 0.01 | 0 | 2677 | 2677 | minorant | - |  |
| select_a | 0.4 | 1.02 | 2693 | 2693 | minorant | 3193 |  |
| triangulate_a | 163.83 | 4.76 | 4125 | 6178 | exact | 6224 | aveugle |
| select_b | 0.1 | 1.07 | 4123 | 4123 | minorant | - |  |
| triangulate_b | 30.7 | 4.69 | 4434 | 4749 | minorant | 6224 | aveugle |
| detect | 1.13 | 9.13 | 4481 | 4481 | minorant | 6224 | aveugle |
| release_detection | 0.02 | 0.84 | 4477 | 4481 | minorant | - |  |
| prepare | 0.05 | 1.27 | 4477 | 4477 | minorant | 6224 |  |
| write_clashes | 0.03 | 0.91 | 4479 | 4479 | minorant | - |  |
| titles | 0.66 | 1.02 | 4507 | 4507 | minorant | 6224 |  |
| bcf_doc | 0.04 | 0.86 | 4507 | 4507 | minorant | 6224 |  |
| triangulate_conflicts | 68.2 | 4.53 | 4569 | 4585 | minorant | 6224 | aveugle |
| images | 5.79 | 0.03 | 59 | 61 | exact | 6224 |  |
| bcf_write | 17.23 | 0.01 | 58 | 58 | minorant | 6224 |  |
| finalize | 0.03 | 1.07 | 59 | 64 | exact | - |  |

### paire-04

Statut : mesurée.
Images : demandées 1627, rendues 1627, sans géométrie 0, en erreur 0, plafond 0, budget 0.
Triangulation des conflits : 1 passe, 2172 maillage(s) pour 2172 objet(s) en conflit, 0 doublon(s), 6 itérateur(s), magasin 11 Mio.
Frontière de processus : surcoût 0.846 s.

| étape | durée (s) | CPU/durée | commit fin (Mio) | pic plugin (Mio) | pic | pic pilote (Mio) | échantillonneur |
|---|---|---|---|---|---|---|---|
| open | 18.5 | 1 | 2676 | 3147 | exact | 3193 |  |
| tree_init | 0.01 | 0 | 2677 | 2677 | minorant | - |  |
| select_a | 1.39 | 0.99 | 2686 | 2686 | minorant | 3193 |  |
| triangulate_a | 24.7 | 4.89 | 3048 | 3267 | exact | 3313 |  |
| select_b | 0.27 | 1 | 3049 | 3049 | minorant | 3313 |  |
| triangulate_b | 28.26 | 4.8 | 3175 | 3697 | exact | 3743 |  |
| detect | 0.35 | 9.46 | 3184 | 3184 | minorant | 3743 |  |
| release_detection | 0.01 | 1.23 | 3184 | 3184 | minorant | - |  |
| prepare | 0.02 | 0.73 | 3184 | 3184 | minorant | - |  |
| write_clashes | 0.01 | 1.07 | 3185 | 3185 | minorant | - |  |
| titles | 0.35 | 1.02 | 3216 | 3216 | minorant | 3743 |  |
| bcf_doc | 0.02 | 1 | 3216 | 3216 | minorant | - |  |
| triangulate_conflicts | 22.17 | 4.14 | 3250 | 3270 | minorant | 3743 |  |
| images | 35.63 | 0.01 | 51 | 52 | exact | 3743 |  |
| bcf_write | 9.87 | 0.01 | 51 | 51 | minorant | 3743 |  |
| finalize | 0.02 | 0.73 | 52 | 54 | exact | - |  |

## Banc de rejeu

Banc non mesuré.

## Écriture du BCF

Banc non mesuré.

## Indicateurs pour les phases 7 à 10

- Part ouverture + sélection + triangulation (seuil de référence EXE-02 : 40 %) :
  - paire-01 : 77.6 %
  - paire-02 : 72.6 %
  - paire-03 : 91.5 %
  - paire-04 : 66.9 %
  - global : 79.3 %
- Images : 9173 ; 12.8 ms par image ; dessin 921.7 %, PNG 32.5 %, projection 11.8 %
- BCF par sujet (ms) : paire-01 6.14, paire-02 5.97, paire-03 4.67, paire-04 6.06 ; banc : -
- Étapes où l'échantillonneur est aveugle : detect, triangulate_a, triangulate_b, triangulate_conflicts
- Mémoire engagée de fin par étape (Mio) : open 2678, tree_init 2679, select_a 2694, triangulate_a 4125, select_b 4123, triangulate_b 4434, detect 4481, release_detection 4477, prepare 4477, write_clashes 4479, titles 4507, bcf_doc 4507, triangulate_conflicts 4569, images 59, bcf_write 58, finalize 59

## Paires non rejouables sur ce PC

0 paire(s), à mesurer chez le testeur.

## Limites

- Le pic mémoire d'une étape est monotone : quand « minorant » est indiqué, le pic réel peut être plus haut (`peak_exact` faux).
- L'échantillonneur du plugin est aveugle pendant les appels longs de détection (`clash_*_many`) : le pic pilote complète la lecture.
- Le Job est immédiat : les processus enfants sont comptés.
