# Conseil d'approche (llm-council) : cycle 2 : 2026-12-14

Question : comment implémenter l'optimisation maximale du post-traitement d'`ifc.clash` (temps et mémoire, preuve
par mesure), dans le périmètre figé par `.arthemis/reports/cadrage-2.md`. Cinq membres indépendants (pragmatique,
red-teamer, rigoriste du domaine, premiers principes, généraliste), cinq relectures à l'aveugle, synthèse du président.

Classement agrégé (position moyenne, 5 relecteurs) : rigoriste 1,0 · red-teamer 2,8 · pragmatique 3,0 ·
généraliste 3,8 · premiers principes 4,4. Les relecteurs ont vérifié dans le code : plafond `JOB_OBJECT_LIMIT_JOB_MEMORY`
sans breakaway (`src/deskgate/jobobject.py`), rendu du peintre `lexsort` + `draw.polygon` et PNG `compress_level=6`
(`render.py`), arbre `opencascade.trianglebvh` (`clash.py:112`), BCF écrit par `deskgate-bcf` en sous-processus.

## Architecture retenue

### Mémoire (phases 7 et 8)

1. Détection, puis conversion immédiate des résultats en dictionnaires simples.
2. Libération de l'arbre de détection et de **toutes** les références aux fichiers : `clasher.tree`,
   `groups[*]["elements"]`, `clash_set[*]["ifc"]` (les `entity_instance` gardent l'IFC en vie), puis `gc.collect()`.
3. Titres et références spatiales (seule étape qui a encore besoin des IFC).
4. Une seule triangulation des GUID en conflit, dédoublonnés, écrite au fil de l'eau dans un magasin compact sur
   disque : sommets float32 relatifs à une origine float64 par élément, faces int32, index des décalages.
5. Fermeture des IFC **avant** le rendu ; les processus de rendu lisent le magasin en `np.memmap` lecture seule
   (pages adossées à un fichier, non comptées dans la mémoire engagée du Job).
6. Garde-fou : si la mesure montre que la mémoire engagée ne retombe pas après l'étape 2 (allocateur d'OpenCASCADE,
   tas Windows), la détection passe dans un sous-processus qui écrit `clashes.json` + titres + magasin puis meurt :
   le pic du job devient le maximum des deux processus, pas leur somme. Décidé sur mesure en phase 8.

La géométrie de `trianglebvh` n'est pas réutilisée : l'arbre n'expose pas ses triangles en Python, et garder
25 926 maillages pendant la détection recrée le problème (unanime).

### Rendu (phases 7 et 9)

- Une interface de rendu unique (`maillages + caméra → PNG`), testée par images de référence.
- Commun à toutes les variantes, d'abord : normales et ombrage calculés une fois par maillage (une dalle revient dans
  des centaines de conflits) ; élimination de l'objet entier par sa boîte contre la pyramide de vue ; projection
  numpy vectorisée ; élimination des triangles hors cadre ; découpage au plan proche seulement pour les triangles
  qui le traversent ; faces arrière **conservées** (orientation IFC non fiable).
- Petits triangles : jamais écartés sur leur aire ; écartés seulement s'ils ne couvrent aucun centre de pixel, sinon
  dessinés comme un point (sinon les tuyaux fins vus de loin sont troués : quatre membres sur cinq).
- Moteur : le peintre vectorisé (Pillow) dessine faux là où les deux objets s'interpénètrent, c'est-à-dire au conflit
  lui-même. **Position du président : z-buffer numpy déterministe (départage par indice de triangle) comme cible**,
  avec contour d'un pixel aux changements d'objet ; le peintre vectorisé reste le repli. Tranché en phase 9 par une
  dizaine de sujets réels en images de référence et par le temps mesuré. numba (BSD) seulement si la mesure l'exige.
- PNG : `compress_level` 1 à 3 ou image en palette, à mesurer ; écartés : VTK, Open3D, moderngl, Mesa (pile
  OpenGL, fragile hors écran sous Windows, déterminisme non garanti).

### Parallélisme (phases 9 et 11)

- Rendu en processus (`ProcessPoolExecutor`, spawn), jamais en threads (GIL) ; modules de rendu sans ifcopenshell ;
  `OPENBLAS_NUM_THREADS=1` ; `max_tasks_per_child` ; lots de sujets triés, fichiers nommés par GUID : résultat
  indépendant de l'ordonnancement.
- Nombre de processus = min(cœurs / jobs actifs − 1, (memory_mb − pic du parent − marge) / coût mesuré d'un
  processus). La marge est indispensable : au plafond du Job, l'allocation échoue dans n'importe quel processus,
  parent compris (GARD-01 n'est tenable qu'avec elle).
- Un processus qui meurt ou manque de mémoire ne coûte que son lot, livré sans image (GARD-01 par construction).
- EXE-01 dans le cœur, sans BIM : admission d'un job si la somme des `memory_mb` des jobs en cours tient dans un
  budget de `runner.toml`, et part de cœurs transmise au job. Défaut : un job à la fois.

### Garde-fous

- Le plafond d'images est la borne normale, **déterministe** : les N premiers sujets dans un ordre stable et utile
  (pénétration la plus forte d'abord, puis GUID).
- Le budget de temps est un fusible : au-delà, les sujets restants partent sans image et l'avertissement les liste.
  Le déterminisme ne vaut alors que sous le budget : écrit dans la documentation.
- Déterminisme précisé : même binaire, même machine (numpy choisit son code selon le processeur).

### Instrumentation (phase 6)

- Durée `perf_counter` et temps processeur `GetProcessTimes` par étape (le rapport des deux mesure le parallélisme).
- Mémoire engagée, jamais le working set ni `tracemalloc` : `PeakJobMemoryUsed` lu à chaque frontière d'étape par
  `QueryInformationJobObject(NULL, …)` (monotone : l'étape qui le fait monter est identifiée exactement), plus un
  échantillonneur de `PrivateUsage`. À vérifier en phase 6 : si les appels d'IfcOpenShell gardent le verrou de
  Python, l'échantillonneur du plugin est aveugle pendant la triangulation ; repli : relevé générique de la mémoire
  du job par le runner, le plugin n'émettant que des marqueurs d'étape.
- Champs ajoutés au résumé (`summary.timings`), rien de retiré (COMP-01).
- Banc reproductible : rejeu du seul post-traitement depuis `clashes.json` et les IFC, sans détection ni n8n ;
  3 passes, médiane, machine et réglages consignés.

### Géométrie partagée entre paires (EXE-02)

Un cache disque n'accélère pas la détection (l'arbre ne se nourrit que de l'itérateur d'IfcOpenShell) : écarté.
Seul levier réel : un paramètre additif `pairs[]` (plusieurs paires d'un même fichier dans un job, fichier lourd
triangulé une fois, plusieurs détections sur le même arbre). Il relève de la détection et ne servira qu'après un
changement de JARVIS (cycle 20). Décision sur la mesure de la phase 6 : retenu si ouverture + triangulation dépassent
environ 40 % du temps d'un run ; sinon écarté, motif consigné.

## Ajustements du découpage recommandés (à valider par l'auteur)

1. Phase 6 : ajouter le banc de rejeu du post-traitement, la mesure du coût d'écriture du BCF par sujet, et la mesure
   de référence avec le code v0.1.0 et un plafond relevé (par exemple 24 Go, 3 h), sinon 7 paires sur 18 n'ont pas de
   chiffres par étape.
2. Phase 7 : y ajouter GARD-02 et GARD-03 (peu de code, suppriment le dépassement de délai dès la phase 7) et la
   libération précoce de l'arbre (PERF-02).
3. Mesure intermédiaire en fin de phase 7, qui décide le contenu des phases 8 et 9 (la phase 7 retire probablement
   l'essentiel des échecs).
4. La phase 8 fige le format du magasin de maillages consommé par la 9.
5. La preuve finale (MES-03, PERF-06) après les jobs en parallèle : permuter les phases 10 et 11.

## Contestations remontées à l'auteur

- **PERF-03** est mal formulé : « écarter les triangles plus petits qu'un pixel » troue les tuyaux fins. Reformulation
  proposée : écarter ceux qui ne couvrent aucun pixel, sans perte visible.
- **Plafond de 5 000 images** : avec un sujet par conflit, une paire de 10 000 conflits livrerait la moitié de ses
  sujets sans image. Choix d'usage à trancher par l'auteur.

## Alternatives écartées

| Alternative | Motif |
|---|---|
| Réutiliser les triangles de `trianglebvh` | non exposés en Python ; garder tous les maillages double le pic |
| Rendu OpenGL (VTK, Open3D, moderngl, Mesa) | contexte graphique fragile en tâche planifiée Windows, déterminisme non garanti |
| Threads pour le rendu | GIL : `ImageDraw` et les petits tableaux numpy ne parallélisent pas |
| Cache disque de géométrie entre paires | n'accélère pas la détection, coût dominant |
| `tracemalloc`, psutil, working set | aveugles à OpenCASCADE, dépendance, ou mauvaise grandeur (le Job plafonne la mémoire engagée) |
| Nombre fixe de jobs parallèles | ne protège pas la mémoire ; admission par budget de `memory_mb` retenue |

## Risques

- La mémoire libérée par `del` peut ne pas revenir au système : prévu (frontière de processus, sur mesure).
- Le z-buffer numpy peut coûter 3 à 10 fois le peintre par grand triangle : parallélisme indispensable, repli sur le
  peintre ou numba.
- La phase 7 peut suffire à elle seule : la mesure intermédiaire évite d'optimiser des problèmes disparus.
- Le coût dominant d'un run peut devenir la détection répétée par paire, hors post-traitement : EXE-02 et cycle 20.
- Écriture BCF à plusieurs milliers de sujets : probablement la prochaine étape la plus longue (PERF-05), mesurée dès
  la phase 6.

## Ce qu'il faut mesurer en phase 6 pour trancher le reste

- Part ouverture + triangulation dans le temps d'un run (décide EXE-02).
- Mémoire engagée avant et après libération de l'arbre (décide la frontière de processus).
- Temps par image actuel, et part du dessin contre l'encodage PNG (décide moteur et compression).
- Coût par sujet de l'écriture BCF (décide l'effort de PERF-05).
- Aveuglement éventuel de l'échantillonneur pendant la triangulation (décide l'instrumentation côté runner).
