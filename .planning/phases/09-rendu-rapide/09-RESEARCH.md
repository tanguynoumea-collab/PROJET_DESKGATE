# Phase 9 : Rendu rapide - Recherche

**Recherche :** 2026-12-14
**Domaine :** rendu logiciel hors écran (numpy, Pillow), encodage PNG, rendu parallèle en processus sous Job Object Windows
**Confiance :** HAUTE pour les mesures (prises sur ce PC, magasins réels de la série D), MOYENNE pour les règles de parallélisme sous le runner réel (non encore exécutées dans un Job de production)

## Résumé

Mesuré sur les magasins de maillages réels de la série D (phase 8), en 3840x2160 (réglage réel de l'auteur) :
le temps d'une image (environ 100 à 125 ms) part presque entièrement dans des opérations sur l'image pleine,
pas dans la géométrie. Projection 1,6 ms et dessin 3,2 ms par image. Le reste se partage entre l'encodage PNG
RGB (environ 73 à 84 ms) et la création et la composition de deux calques RGBA de 8,3 Mpx (environ 35 ms).
`compress_level` n'est **pas** un levier : 72,7 ms au niveau 1, 75,1 ms au niveau 6. En plus, le niveau 1 de
zlib-ng (embarqué dans Pillow 13.0.0) produit des fichiers six fois plus gros (256 Ko contre 42 Ko). Le seul
levier PNG est l'**image en palette** (mode `P`, un octet d'indice par pixel). Elle coûte 4,3 à 4,8 ms par image,
fait 15 à 16 Ko en médiane (53 Ko au plus) et reste lisible par le pipeline JARVIS, qui convertit en RGB avant
sa réduction Lanczos.

La régression d'ombrage signalée en phase 8 n'est pas un défaut des normales ni de l'orientation. C'est une
**égalité numérique dans l'ordre du peintre**. Un bruit de 1e-7 m sur les sommets, ou la simple permutation des
sommets d'un triangle, bascule 210 156 pixels. Cause : la direction fixe (−1, 1, −0,8) de `camera_pose`, combinée
à une géométrie alignée sur les axes, donne des centroïdes de profondeur mathématiquement égales. L'arrondi
décide alors de l'ordre de dessin, et le float32 relatif du magasin a changé cet arrondi. Un oracle indépendant
par lancer de rayons montre que, sur ce sujet, c'est l'image de la **phase 7** qui était fausse (la tranche
arrière dessinée par-dessus le dessus) ; la phase 8 était juste par chance. Sur 10 sujets réels de la paire 04,
le peintre se trompe sur environ 5,5 % des pixels d'objet échantillonnés (1 099 sur 19 927) ; un z-buffer
prototype ne se trompe sur aucun, hors une égalité de faces coplanaires A/B (écart de profondeur de 2e-15 m,
ambiguïté réelle).

Un z-buffer numpy par segments (spans), avec clé `profondeur float32 | indice de triangle` réduite par
`np.minimum.at`, rend en **68,6 ms par image en série**, donc plus vite que le peintre actuel (environ 102 ms).
Ses octets sont identiques quel que soit le nombre de processus (1, 4, 8, 12, 22). Avec des processus `spawn`,
il descend à **16,2 ms par image à 8 processus** ; au-delà, la bande passante mémoire sature (24,6 ms par image
à 22 processus). Le peintre en palette tombe à 9,0 ms par image, mais il reste faux à l'interpénétration,
c'est-à-dire au conflit lui-même.

**Recommandation principale :** z-buffer numpy par segments, déterministe (clé `minimum`), sortie PNG en palette
`compress_level=6`, rendu par lots dans un `ProcessPoolExecutor` `spawn` dont le nombre de processus se règle
(défaut mesuré, probablement 8, pas « tous les cœurs moins un »). Les fragments sont traités par blocs de
65 536 et les tampons sont réutilisés par processus. Une règle de segments garde visibles les triangles qui ne
couvrent aucun centre de pixel. Le peintre en palette reste le repli, tranché par une règle fixée avant la
mesure finale.

<user_constraints>
## Contraintes de l'utilisateur (pas de CONTEXT.md : mode auto intégral, options recommandées prises)

Il n'y a pas de `09-CONTEXT.md`. Les décisions verrouillées viennent du cadrage et du conseil d'approche du
cycle 2, validés par l'auteur. Elles sont recopiées ici.

### Décisions verrouillées

- **Conseil (`.arthemis/reports/llm-council-2.md`, § Rendu)** :
  - « Une interface de rendu unique (`maillages + caméra → PNG`), testée par images de référence. »
  - « Commun à toutes les variantes, d'abord : normales et ombrage calculés une fois par maillage (une dalle revient dans des centaines de conflits) ; élimination de l'objet entier par sa boîte contre la pyramide de vue ; projection numpy vectorisée ; élimination des triangles hors cadre ; découpage au plan proche seulement pour les triangles qui le traversent ; faces arrière **conservées** (orientation IFC non fiable). »
  - « Petits triangles : jamais écartés sur leur aire ; écartés seulement s'ils ne couvrent aucun centre de pixel, sinon dessinés comme un point (sinon les tuyaux fins vus de loin sont troués : quatre membres sur cinq). »
  - « Moteur : […] **z-buffer numpy déterministe (départage par indice de triangle) comme cible**, avec contour d'un pixel aux changements d'objet ; le peintre vectorisé reste le repli. Tranché en phase 9 par une dizaine de sujets réels en images de référence et par le temps mesuré. numba (BSD) seulement si la mesure l'exige. »
  - « PNG : `compress_level` 1 à 3 ou image en palette, à mesurer ; écartés : VTK, Open3D, moderngl, Mesa (pile OpenGL, fragile hors écran sous Windows, déterminisme non garanti). »
- **Conseil, § Parallélisme** : « Rendu en processus (`ProcessPoolExecutor`, spawn), jamais en threads (GIL) ; modules de rendu sans ifcopenshell ; `OPENBLAS_NUM_THREADS=1` ; `max_tasks_per_child` ; lots de sujets triés, fichiers nommés par GUID : résultat indépendant de l'ordonnancement. » « Nombre de processus = min(cœurs / jobs actifs − 1, (memory_mb − pic du parent − marge) / coût mesuré d'un processus). » « Un processus qui meurt ou manque de mémoire ne coûte que son lot, livré sans image (GARD-01 par construction). »
- **Conseil, § Garde-fous** : le budget de temps reste un fusible, et le déterminisme ne vaut que sous le budget. « Même binaire, même machine (numpy choisit son code selon le processeur). »
- **Cadrage (`.arthemis/reports/cadrage-2.md`)** : « rendu par carte graphique : hors pile, seulement si la mesure l'exige ». Une image par sujet, objets du conflit seuls, A rouge `FFE53935`, B bleu `FF1E88E5`, fond neutre. H2 : « L'image unique garde le rendu actuel de l'image 1 […] à taille identique ». Point 5 : « Image et viewpoint restent compatibles avec le pipeline : `controler_bcf` lit tous les `.bcfv` […] la livraison n'utilise que `snapshot.png` ».
- **Réglage réel de l'auteur** (`runner.toml`, décision du 2026-11-04, phase 05.1) : `snapshot_size = [3840, 2160]`, réduit en 1920x1080 par Lanczos dans le pipeline « pour des bords lisses ». La taille n'est pas à changer en phase 9.
- **Exigences** : PERF-03 et PERF-04 (texte dans `<phase_requirements>`).

### Choix laissés à Claude

- Format de sortie PNG (RGB ou palette), niveau de compression, quantification de l'ombrage.
- Découpage du code (modules), nom et défaut des réglages (nombre de processus, moteur), taille des lots.
- Règle exacte des triangles qui ne couvrent aucun centre de pixel (point ou segment), règle de départage des faces coplanaires.
- Largeur du contour aux changements d'objet.
- Règle de décision fixe du moteur et protocole de la mesure de fin de phase.

### Idées reportées (hors périmètre)

- Rendu GPU, OpenGL, VTK, Open3D, moderngl, Mesa (écartés par le conseil).
- Parallélisme entre jobs et part de cœurs transmise par le runner : phase 10 (EXE-01). La phase 9 prévoit seulement le point d'entrée.
- Changement de `snapshot_size` ou anticrénelage interne : hors périmètre, le pipeline réduit lui-même.
</user_constraints>

<phase_requirements>
## Exigences de la phase

| ID | Description | Appui de la recherche |
|----|-------------|-----------------------|
| PERF-03 | Le rendu écarte, avant de dessiner, les objets et les triangles hors du cadre et ceux qui ne couvrent aucun pixel ; un réseau fin vu de loin reste visible (aucun triangle visible n'est perdu) | Élimination par boîte contre la pyramide, triangles hors cadre écartés (2,6 à 4 % mesurés), segments pour les triangles sans centre de pixel : sans cette règle, un réseau de 5 tuyaux de 1 cm à 80 m donne **0 pixel** ; avec elle, 521 pixels sur les 98 lignes attendues. Preuves : invariance « élimination active ou non » et oracle par lancer de rayons (Motifs 2 et 3, Validation). |
| PERF-04 | Les images sont rendues par lots vectorisés et réparties sur plusieurs cœurs (nombre réglable) ; une même entrée donne les mêmes images | Segments vectorisés sur tous les triangles d'une image ; `ProcessPoolExecutor` `spawn`, réglage `render_workers` ; octets identiques mesurés pour 1, 4, 8, 12 et 22 processus (réduction `minimum` commutative) ; plateau à 8 processus (Motifs 4 et 5). |
</phase_requirements>

## Contraintes du projet (depuis CLAUDE.md)

- Français partout (documents, messages, journaux, commits) ; identifiants de code, routes et champs JSON en anglais.
- Le cœur `src/deskgate/` n'importe jamais `deskgate_bim` ni IfcOpenShell. Le rendu vit dans `plugins/bim/`.
- Aucune exécution de commande libre : pas de `shell=True`, pas de chaîne de commande concaténée. Un sous-processus se lance par liste fixe (motif `clash._run_child`).
- Un plugin ne tourne jamais dans le processus du runner : sous-processus dans un Job Object, sans breakaway. Les processus de rendu restent dans le même Job, et le plafond `memory_mb` les compte.
- Secrets jamais dans les manifestes, journaux ni l'audit. Rappel ≤ 1 Mio.
- **Déterminisme** : un plugin de calcul donne les mêmes sorties pour les mêmes entrées.
- **Licences** : dépôt MIT. Aucun code GPL ni AGPL. IfcOpenShell (LGPL-3) comme bibliothèque. Seul `plugins/bim/bcf/` importe `bcf-client`.
- **Dépôt public** : aucune donnée client, aucun chemin ni nom de fichier IFC dans les fichiers commités. Les images de référence réelles restent hors dépôt (`C:\BIM\recherche-9\`). `docs/mesures/` passe par `anonymat.py` (garde `tests/fs/test_mesures_anonymes.py`).
- Tests : `pytest`, marqueurs `unit`, `fs`, `proc`, `bim`. Chaque exécuteur a des tests avec de vrais sous-processus Windows. Les plugins BIM ont leurs tests sur de petits fichiers d'exemple synthétiques.
- Commits `type(scope): sujet` ≤ 72 caractères, sujet en français. `.arthemis/**` jamais mêlé au code. `.planning/` écrit seulement par GSD.
- Pile figée : Python ≥ 3.11 (environnement des plugins : 3.14.4), numpy 2.5.4, Pillow 13.0.0 épinglé, IfcOpenShell 0.9.0.post1. Toute nouvelle dépendance doit être justifiée par la mesure.
- Skill de projet `gsd-file-manuelle` : interventions humaines classées B1/B2/B3 ou différables (`<manual-items>`). La vérification visuelle des images est **différable** (verdict pass/issue, `blocks: publication`).

## Pile retenue

### Cœur

| Bibliothèque | Version | Rôle | Motif |
|---|---|---|---|
| numpy | 2.5.4 (installé) | Projection, élimination, segments, z-buffer (`np.minimum.at`) | Déjà présent ; `ufunc.at` rapide en numpy 2.x (14,6 ms pour 1,7 M de fragments mesurés) |
| Pillow | 13.0.0 (épinglé, zlib-ng 2.2.4) | Encodage PNG en palette (`Image.fromarray(idx)` puis `putpalette`, puis `save(..., "PNG", compress_level=6)`) | Déjà présent ; encodage en palette ≈ 5 ms contre ≈ 75 ms en RGB à 3840x2160 |
| concurrent.futures / multiprocessing (stdlib) | Python 3.14.4 | `ProcessPoolExecutor(max_workers=n, mp_context=get_context("spawn"), initializer=..., max_tasks_per_child=...)` | Verrouillé par le conseil ; `max_tasks_per_child` exige `spawn` (Python ≥ 3.11) |

### Écartés ou non nécessaires

| Au lieu de | Option | Motif |
|---|---|---|
| z-buffer numpy | numba (BSD-2) | Non nécessaire : le z-buffer numpy est déjà plus rapide que le rendu actuel en série (68,6 contre ≈ 102 ms par image). Coût : llvmlite (≈ 100 Mo) et compilation JIT par processus. À n'envisager que si la règle de temps échoue. |
| z-buffer numpy | skia-python (BSD-3), pyrender, moderngl, VTK, Open3D | Pas de z-buffer exploitable sans OpenGL (skia est 2D) ; pile OpenGL écartée par le conseil. Non installés, non vérifiés. |
| PNG en palette | RGB `compress_level` 1 à 3 | Mesuré sans gain : 72,7 / 72,9 / 73,6 ms contre 75,1 ms au niveau 6. Le niveau 1 de zlib-ng gonfle les fichiers (256 Ko contre 42 Ko). |
| PNG en palette | RGB `optimize=True` ou niveau 9 | 160 et 145,6 ms par image : deux fois plus lent. |
| Conversion RGB puis quantification | `im.quantize()` ou `convert("P", ADAPTIVE)` | 218 ms par image : il faut produire les indices directement dans le moteur, jamais quantifier après coup. |
| Processus | Threads | Verrouillé par le conseil (GIL). |

**Installation :** aucune dépendance nouvelle.

## Motifs d'architecture

### Structure recommandée

```
plugins/bim/src/deskgate_bim/
├── raster.py        # NOUVEAU, numpy seul : préparation (boîte/pyramide, plan proche, ombrage), segments,
│                    #   triangles minces en segments, clé de profondeur, image d'indices (uint8)
├── render.py        # interface unique inchangée : render_view(camera, opaque, size, stats) -> bytes,
│                    #   render_topic(...) ; moteur choisi par réglage ("zbuffer" défaut, "painter" repli)
├── renderpool.py    # NOUVEAU : rendu parallèle par lots (spawn), échéance, disjoncteur, pool cassé,
│                    #   Outcome identique à snapshots.render_all
├── snapshots.py     # inchangé ou étendu : render_all reste le chemin série (petits jobs)
└── clash.py         # render_phase : choisit série ou pool, lit render_workers / render_engine
```

`raster.py` et `renderpool.py` n'importent ni ifcopenshell ni ifcclash (ajouter un test d'architecture comme
`test_magasin_numpy_et_stdlib`). Le travail du processus de rendu importe seulement `deskgate_bim.meshstore`,
`deskgate_bim.raster`, `deskgate_bim.render`, numpy et Pillow.

### Motif 1 : z-buffer par segments, clé de réduction déterministe

**Quoi :** pour chaque image, tous les triangles retenus sont rastérisés en une passe vectorisée. Calculs, dans
l'ordre :

1. Lignes couvertes `ymin = ceil(min(y) - 0.5)`, `ymax = floor(max(y) - 0.5)`, bornées à l'image.
2. Une ligne par (triangle, y) par `np.repeat`.
3. Bornes `xl`, `xr` par intersection des trois arêtes avec `y + 0.5`.
4. Colonnes `ceil(xl - 0.5) .. floor(xr - 0.5)`.
5. Fragments par `np.repeat` et un `arange` décalé.
6. Profondeur par le plan affine de `1/z` en espace écran (`w = A·x + B·y + C`), incrémental par ligne
   (`w = w_ligne + A·x`).
7. Clé `uint64 = (bits float32 de z) << 32 | indice global du triangle`, réduite par
   `np.minimum.at(buf, pixel, clé)`.

Le mot bas de la clé gagnante donne l'indice du triangle, une table donne l'indice de palette.

**Pourquoi :** `minimum` est commutatif et associatif, donc le résultat ne dépend ni de l'ordre des triangles
ni du découpage en blocs ni du nombre de processus (vérifié : octets identiques de 1 à 22 processus). L'égalité
de profondeur se départage par l'indice de triangle, comme l'exige le conseil.

**À faire impérativement :**

- traiter les fragments **par blocs de 65 536** (découpe des lignes par `np.searchsorted` sur la somme cumulée
  des colonnes) ;
- restreindre le tampon à la boîte écran des triangles retenus ;
- **réutiliser** par processus un tampon `uint64` de `W·H` et une image `uint8` de `W·H` ;
- lire l'indice gagnant par `buf.view(np.uint32)[0::2]` (petit-boutiste), sans `astype(int64)` plein cadre.

Mesures du prototype (paire 04, 400 sujets, 3840x2160) :

| Variante | Temps par image (série) | Pic tracemalloc par processus |
|---|---|---|
| Tableaux entiers | 112 à 141 ms | 1 649 Mio, plateau à 2 fois en parallèle |
| Blocs de 1 M | 74 ms | 213 Mio |
| Blocs de 65 536 et tampons réutilisés | 68,6 ms | 137 Mio |

Médiane 58 ms, p90 189 ms, maximum 0,73 s (15,6 M de fragments, caméra proche d'une grande dalle).

```python
# Source : prototype mesuré dossier temporaire de la session, hors dépôt : zbuf.py
# (hors dépôt) ; API numpy : np.minimum.at, ndarray.view
depth = (1.0 / w).astype(np.float32).view(np.uint32).astype(np.uint64)   # z > 0 : bits monotones
np.minimum.at(buf, lin, (depth << np.uint64(32)) | tri_id.astype(np.uint64))
winner = buf.view(np.uint32)[0::2]          # mot bas = indice du triangle (EMPTY -> 0xFFFFFFFF)
out[by0:by1, bx0:bx1] = lut[np.minimum(winner, np.uint32(n_tri))].reshape(bh, bw)   # lut[n_tri] = fond
```

### Motif 2 : élimination conservatrice (PERF-03)

Dans l'ordre :

1. **Objet entier** : les 8 coins de la boîte (`origin`, `bbox_max` de l'index du magasin, déjà en float64)
   passés en repère caméra. L'objet est écarté seulement si tous les coins sont du même côté extérieur d'un
   même plan (proche, gauche, droit, haut, bas). Le test est conservatif et n'écarte jamais un objet visible.
2. **Triangles derrière le plan proche** : écartés. Ceux qui le traversent sont découpés (Sutherland-Hodgman
   existant, `_clip_near`), puis le polygone obtenu est triangulé en éventail.
3. **Triangles hors cadre** : écartés si leur boîte écran est entièrement hors de `[0, W] x [0, H]`. Mesuré :
   2,6 à 4 % des triangles sur les sujets réels, car la caméra est cadrée sur le conflit. Le gain réel de la
   phase vient du PNG et du parallélisme, pas de l'élimination : le consigner honnêtement.
4. **Triangles qui ne couvrent aucun centre de pixel** : ils ne passent pas par les segments (aucun coût de
   remplissage) mais ne sont **jamais perdus**. Leur arête la plus longue est tracée en segment d'un pixel
   (échantillons `ceil(max(|dx|, |dy|)) + 1`, profondeur interpolée), avec le même test de profondeur.

Le conseil dit « dessinés comme un point ». Un point au centroïde ne suffit pas : un tuyau fin vu de loin est
fait de longs triangles effilés, et un point par triangle donnerait des pointillés. Le segment garde la ligne
continue : 98 lignes touchées sur 98 attendues dans le test synthétique, comme le peintre actuel (490 pixels
contre 521).

Faces arrière conservées (orientation IFC non fiable). Ombrage `0,55 + 0,45·|n·L|` inchangé, calculé une fois
par triangle en float64 depuis les sommets monde.

### Motif 3 : sortie en palette, déterministe

- Palette fixe :
  - 0 = fond blanc ;
  - 1 à 64 = couleur A × 64 niveaux d'ombrage ;
  - 65 à 128 = couleur B × 64 niveaux ;
  - une entrée pour le contour.

  Niveau `rint((shade − 0,55) / 0,45 · 63)`. La palette est construite depuis `doc["colors"]`, donc les couleurs
  ARGB du contrat restent la source.
- `Image.fromarray(idx)` (mode `L`) puis `putpalette(liste)`, qui passe l'image en `P` ; ensuite
  `save(buf, "PNG", compress_level=6)`. Docs Pillow : `compress_level` 0 à 9, 6 par défaut, sans effet si
  `optimize` ; mode `P` écrit en 8 bits, PLTE limité à la palette réelle.
- Le contrôle `snapshots.check_png` (2 Mio) reste en place : 53 Ko au plus mesurés.
- Compatibilité vérifiée par lecture de code :
  - `deskgate-bcf` (`cli.py:28-43`) ne contrôle que la signature et la taille ;
  - `bcf_check` lit la taille dans l'IHDR ;
  - le pipeline JARVIS (`bcf_enrichi.py:167-186`) fait `image.convert("RGB")` si le mode n'est ni RGB ni
    RGBA, **avant** `resize(LANCZOS)` ;
  - `rapport_html.py:171-173` convertit aussi en RGB.

  Reste à constater à l'œil : l'affichage dans BIMcollab Zoom (élément différable).

### Motif 4 : rendu parallèle par lots (PERF-04)

```python
# Source : docs Python concurrent.futures (ProcessPoolExecutor, max_tasks_per_child exige "spawn")
ctx = multiprocessing.get_context("spawn")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")       # hérité par les enfants (cf. clash.child_env)
with ProcessPoolExecutor(n, mp_context=ctx, initializer=_init, initargs=(store_dir, sub_doc_path),
                         max_tasks_per_child=64) as ex:
    # soumettre les lots dans l'ordre de priorité ; ne plus soumettre après l'échéance ;
    # chaque lot écrit ses PNG (nom = GUID du sujet) et renvoie {guid: rel | None | raison} + compteurs
    ...
```

- **Initialiseur** : il ouvre `MeshStore` en memmap, en lecture seule. Les pages adossées au fichier ne
  comptent pas dans la mémoire engagée. Il lit un fichier JSON des seuls sujets à rendre (caméra, GUID A et B,
  couleurs), écrit par le parent. Aucun gros objet ne passe par pickle.
- **Lots** : 4 à 16 sujets, soumis dans l'ordre de priorité (`chosen`), pour garder l'équilibrage (une image
  lourde coûte jusqu'à 0,7 s) et la granularité de l'échéance.
- **Le processus écrit lui-même** `snapshots/<guid>.png` et renvoie le chemin relatif. Le parent agrège
  `images_project_s`, `images_draw_s`, `images_png_s` et les compteurs. Les noms existants sont conservés
  (COMP-01, `comparer.py` et `rapport.py` les lisent).
- **Sémantique de `render_all` conservée** :
  - un sujet commencé n'est jamais interrompu ;
  - à l'échéance, les lots non soumis passent en `over_budget` et `shutdown(cancel_futures=True)` est appelé ;
  - une `MemoryError` sur un sujet donne la raison `mémoire` ;
  - le disjoncteur compte les erreurs mémoire consécutives dans l'ordre de priorité des résultats.
- **Pool cassé** (`BrokenProcessPool`, plantage natif ou processus tué) : les sujets du lot en cours et les
  sujets restants sont marqués « processus de rendu ». On peut recréer **une seule fois** un pool pour les
  restants. Le job ne doit jamais échouer (GARD-01).
- **Petit job** : sous un seuil (par exemple moins de 2·n sujets), rendu en série dans le processus, avec la
  même fonction et donc les mêmes octets. On évite ainsi le démarrage du pool.

### Motif 5 : nombre de processus réglable

- Réglage de capacité `render_workers` : entier de 1 à 64, validé dans `read_settings`, refus
  `invalid_settings`.
- **Défaut fixé par la mesure de la phase** (règle plus bas). Ce PC compte 24 cœurs logiques ; balayage du
  prototype sur la paire 04, 400 sujets, en 4K :

| Processus | Durée (s) | Temps par image (ms) |
|---|---|---|
| 1 | 27,4 | 68,6 |
| 4 | 8,8 | 22,0 |
| 8 | 6,5 | 16,2 |
| 12 | 6,9 | 17,2 |
| 22 | 9,8 | 24,6 |

  Au-delà de 8 processus, la bande passante mémoire sature (et l'hyperthreading n'aide pas). L'hypothèse H5 du
  cadrage (« tous les cœurs moins un ») est contredite par la mesure : à consigner.
- Résolution proposée :

  ```
  n = min(render_workers ou défaut, max(1, cpu_count − 1), nombre de lots)
  ```

  Point d'entrée unique, par exemple `resolve_render_workers(settings, environ)`, que la phase 10 pourra borner
  par la part de cœurs que le runner transmettra. La phase 9 ne lit aucune variable du runner.
- Mémoire : environ 137 Mio de pic numpy par processus en 4K (tampon `W·H·8` réutilisé, image `W·H`, blocs de
  fragments), plus le socle de l'interpréteur. Le parent pèse environ 86 Mio à l'étape `images` depuis la
  frontière de processus. À 8 processus, la marge est large sous `memory_mb = 8192`. Le pic du Job de la mesure
  finale fait foi : le consigner comme « coût mesuré d'un processus » pour la formule de la phase 10.

### Anti-motifs

- **Peintre trié par profondeur moyenne** : faux à l'interpénétration et sur les égalités numériques (cause de
  la régression de la phase 8). Il reste seulement en repli.
- **Affectation indexée avec doublons** (`buf[pix] = val`, « le dernier gagne ») : numpy ne garantit pas l'ordre
  des affectations avancées. Toujours passer par une réduction (`minimum.at`).
- **Quantifier une image RGB après coup** (218 ms) : produire directement des indices.
- **Gros tableaux de fragments par image** : 1,6 Gio de pic, parallélisme plafonné à 2 fois par les défauts de
  page Windows.
- **Threads, OpenGL, pile GPU** : verrouillés hors périmètre.
- **Importer ifcopenshell dans le processus de rendu** : interdit. Le processus ne lit que le magasin.

## Ne pas réinventer

| Problème | Ne pas écrire | Utiliser | Motif |
|---|---|---|---|
| Encodage PNG | encodeur maison | Pillow `save(..., "PNG")` en mode `P` | Déjà épinglé, zlib-ng rapide |
| Pool, annulation, recyclage | file maison sur `subprocess` | `ProcessPoolExecutor` (`spawn`, `max_tasks_per_child`, `cancel_futures`) | Verrouillé par le conseil ; gère `sys.path` des enfants (données de préparation de `spawn`) |
| Lecture des maillages | copie dans chaque processus | `meshstore.MeshStore` (memmap) | Pages adossées au fichier, hors mémoire engagée |
| Garde-fous (échéance, disjoncteur, comptes, rapport) | nouvelle logique | `snapshots.Outcome`, `counts`, `skipped_report`, `dominant_reason` | Comptes et avertissements déjà contractuels (COMP-01) |
| Découpage au plan proche | nouveau découpeur | `render._clip_near` (déjà testé : `floor_ratio`) | Cas déjà couvert |
| Mesure par étape | chronométrage ad hoc | `Recorder.stage("images")`, `rec.add`, `rec.count` | `summary.timings` déjà lu par `rapport.py` et `comparer.py` |

## Cause de la régression d'ombrage (question 4)

Expérience (`cause_side.py`, hors dépôt) sur le sujet à 210 156 pixels d'écart de la paire 04 :

| Perturbation | Pixels changés |
|---|---|
| Bruit gaussien de 1e-7 m sur les sommets (3 essais) | 210 156 à chaque essai |
| Bruit de 1e-6 m | 41, puis 210 226, puis 0 |
| Faces retournées (ordre des sommets, donc ordre de sommation de la moyenne) | 210 160 |
| Triangles en ordre inverse (départage par indice) | 0 |

Le rendu courant est identique à la phase 8 ; l'écart contre la phase 7 est de 210 156 pixels.

**Conclusion :** ni les normales float32 (l'ombrage prend `|n·L|`, l'orientation est sans effet), ni la
triangulation (mêmes réglages IfcOpenShell). Les profondeurs moyennes de triangles qui se recouvrent sont
égales à l'arrondi près. `camera_pose` (`bcfdoc.py:60-77`) prend la direction fixe (−1, 1, −0,8), symétrique en
x et y : pour une dalle alignée sur les axes, des centroïdes différents tombent à la même profondeur, et
l'arrondi (float64 brut en phase 7, origine float64 plus float32 relatif en phase 8) choisit l'ordre.

L'oracle par rayons voit, dans la zone d'écart, une face de normale (0, 0, 1) : le dessus. Le z-buffer donne
aussi le dessus (niveau d'ombrage 54, celui du dessus). **La phase 8 était juste, la phase 7 fausse.**
Correction : le z-buffer, et non une retouche des normales.

Conséquence pour 08-D1 : la phase 9 fournit la preuve. L'élément reste humain ; le relier à la vérification
visuelle de la phase 9.

## Pièges

### Piège 1 : égalités numériques du peintre

**Ce qui arrive :** de grandes plaques de pixels changent d'objet ou d'ombrage pour un arrondi.
**Cause :** ordre par profondeur moyenne, caméra à direction fixe symétrique.
**Prévention :** z-buffer par pixel. Test : scène synthétique de dalle et caméra `camera_pose` ; le rendu doit
être identique avec et sans bruit de 1e-7 m sur les sommets, et conforme à l'oracle.

### Piège 2 : faces coplanaires A/B (« z-fighting »)

**Ce qui arrive :** quand une face de A et une face de B sont dans le même plan (écart de 2e-15 m mesuré sur un
sujet réel), le choix est arbitraire. Les profondeurs float32 recalculées par plan de triangle peuvent varier
d'un bit et moucheter la zone.
**Prévention :** règle documentée et testée, par exemple égalité à la quantification float32 donc victoire de
l'indice le plus bas, soit A puisque ses triangles passent en premier. Si un mouchetage est constaté sur la
scène test, quantifier la profondeur plus grossièrement (par exemple 2^-20 relatif) avant la clé. L'oracle des
tests exclut les pixels où l'écart de profondeur A/B est inférieur à 1e-6 m.

### Piège 3 : triangles minces perdus

**Ce qui arrive :** un échantillonnage au centre des pixels efface un réseau fin vu de loin : **0 pixel** mesuré
pour 5 tuyaux de 1 cm à 80 m en 800x450.
**Prévention :** règle des segments (Motif 2), test obligatoire « réseau fin visible » (lignes touchées =
longueur projetée ± 1).

### Piège 4 : compress_level et zlib-ng

**Ce qui arrive :** passer à `compress_level=1` « pour aller vite » ne gagne rien (72,7 contre 75,1 ms) et
multiplie la taille par 6 (le niveau 1 de zlib-ng utilise une stratégie rapide).
**Prévention :** le levier est le mode palette. Garder le niveau 6.
Le coût du PNG RGB semble dominé par le filtrage adaptatif des lignes, que Pillow n'applique pas aux images en
palette. Ce point est **constaté par la mesure** ; l'explication n'est pas vérifiée dans la doc Pillow.

### Piège 5 : mémoire transitoire et parallélisme

**Ce qui arrive :** des tableaux de fragments de plusieurs centaines de Mio par image saturent les défauts de
page Windows. On mesure un plateau à 2 fois quel que soit le nombre de processus, et 1,6 Gio par processus. À
8 processus, le plafond `memory_mb` serait dépassé.
**Prévention :** blocs de 65 536, tampons réutilisés, boîte écran.
**Signal d'alerte :** `ms/img` qui ne baisse plus entre 4 et 8 processus ; `job_peak_mb` de l'étape `images`
supérieur à environ 2 Gio.

### Piège 6 : pool `spawn` sous le worker du SDK

- `spawn` réimporte le module principal du parent (`deskgate_sdk/run.py`) sous le nom `__mp_main__`. Il est
  gardé (`run.py:139`, `if __name__ == "__main__"`), donc sans effet.
- Le `sys.path` du parent, complété par `input.json`, est transmis par les données de préparation de `spawn`.
  Le fichier `-P` ou `-I` éventuel du parent reste **à vérifier par test réel** sous `run_in_job.py worker`.
- Console : les enfants héritent de la console masquée du worker lancé avec `CREATE_NO_WINDOW`. À constater
  sous la tâche planifiée (aucune fenêtre qui clignote).
- `OPENBLAS_NUM_THREADS=1` est à poser avant la création du pool : `rel @ r` passe par BLAS, sinon on
  surcharge les cœurs.
- Un plantage natif d'un processus casse **tout** le pool (`BrokenProcessPool`) : à gérer (Motif 4).
- Tous les enfants restent dans le Job : pas de breakaway, et l'arrêt de l'arbre au délai les tue.

### Piège 7 : comparaison des sorties

Toutes les images changent contre la phase 8 (moteur, palette, ombrage quantifié). `sorties.py` répondra
« PNG différents » contre la série D : c'est attendu. Les preuves sont :

1. `clashes.json` et `bcf-input.json` identiques à la série D ;
2. PNG identiques **entre deux exécutions** de la phase 9, et entre deux nombres de processus ;
3. erreurs de l'oracle par rayons nulles hors égalités coplanaires.

### Piège 8 : déterminisme et budget

Le rendu parallèle ne change pas la règle : mêmes images tant que le budget n'est pas atteint. Au-delà,
l'ensemble des sujets imagés dépend de la machine et désormais aussi du nombre de processus. Mettre à jour le
README (« Déterminisme et limites »).

### Piège 9 : anonymat

Les GUID de sujet sont des UUID v5 dérivés des GUID IFC. Ne pas les écrire dans `docs/mesures/` : étiquettes de
paire et comptes seulement, comme `sorties.py`. Images de référence et comparaisons côte à côte hors dépôt.

## Exemples de code vérifiés

### Image d'indices vers PNG en palette

```python
# Source : docs Pillow (handbook/image-file-formats, PNG : compress_level, mode P, bits) ; mesuré 4,3 à 4,8 ms à 3840x2160
im = Image.fromarray(idx)          # idx : np.uint8 (H, W), 0 = fond
im.putpalette(palette_rgb)         # liste plate R, G, B ; passe l'image en mode "P"
buf = io.BytesIO()
im.save(buf, format="PNG", compress_level=6)
```

### Oracle par lancer de rayons (tests et banc)

Möller-Trumbore vectorisé sur des pixels échantillonnés, en float64. Le rayon part de la position de caméra
vers `((px + 0,5) / W · 2 − 1) · aspect / f · r + (1 − (py + 0,5) / H · 2) / f · u + d`. Le triangle le plus
proche avec `t ≥ NEAR` donne l'objet attendu. Prototype hors dépôt :
`oracle.py` du dossier temporaire de la session. À recopier en sonde de test
`envside/` sur scènes synthétiques.

## État de l'art (mesures de ce PC)

| Avant (phase 8) | Phase 9 recommandée | Effet mesuré (prototype) |
|---|---|---|
| Peintre RGBA, deux calques composés, PNG RGB niveau 6 : ≈ 102 à 125 ms par image en 4K | z-buffer par segments, PNG en palette : 68,6 ms par image en série | Plus rapide en série et juste (oracle) |
| Une image à la fois dans le processus du plugin | 8 processus `spawn` | 16,2 ms par image ; étape `images` des 4 paires estimée ≈ 100 s contre ≈ 680 s en série D (≈ 9 173 × 74,2 ms) |
| PNG 42 Ko en médiane | PNG 15 à 16 Ko en médiane, 53 Ko au plus | BCF plus léger |
| 800x450 (paire 03) : 9,6 ms | 6,1 ms | — |
| Peintre en palette (repli) | 9,0 ms par image en série | 1 099 erreurs sur 19 927 échantillons (5,5 %) |

## Règle de décision du moteur (critère 3), à fixer avant la mesure

Elle est à coder dans l'outillage, comme la règle de la frontière en phase 8, avec motif du premier critère en
défaut et « indéterminée » si une valeur manque.

1. **Exactitude** : sur les 10 sujets de référence (choix déterministe consigné, par exemple les 5 sujets où le
   peintre diverge le plus de l'oracle, plus 5 sujets à pas fixe dans l'ordre des GUID, répartis sur les
   paires 01, 02 et 04 en 4K), le z-buffer compte 0 erreur d'objet contre l'oracle (≥ 2 000 échantillons par
   sujet), hors pixels d'égalité coplanaire (|Δz| < 1e-6 m).
2. **Temps** : avec le défaut retenu de `render_workers`, l'étape `images` de chaque paire de la série finale
   est au plus 50 % de celle de la série D.
3. **Mémoire** : pic du Job de chaque paire ≤ celui de la série D + 1 024 Mio, et sous `memory_mb`.

Les trois tiennent : z-buffer retenu. Le critère 1 échoue : rechercher le défaut, pas de repli automatique. Le
critère 2 ou 3 échoue : peintre en palette retenu, motif consigné.

**Défaut de `render_workers` :** balayage 1, 2, 4, 8, 12 sur le banc de rendu (magasins de la série D). On
retient le plus petit N dont le temps est au plus 10 % au-dessus du meilleur. Mesure attendue : 8.

## Mesure de fin de phase (question 6)

- **Banc de rendu seul** (nouveau, par exemple `plugins/bim/bench/render_bench.py`, lancé par
  `run_in_job.py script`) : il lit un magasin gardé et `bcf-input.json` de la série D, hors dépôt, et rend tous
  les sujets avec N processus. Sorties : temps, pic du Job, empreintes SHA-256 des PNG, et sur les 10 sujets de
  référence les erreurs de l'oracle pour z-buffer et peintre. Il écrit seulement dans `C:\BIM\recherche-9\`.
- **Série E** (code de la phase 9) : `campagne.py mesurer --out <serie-e> --memory-mb 8192 --timeout-s 3600
  --passes 1 --param group_radius=0 --setting detection_process=child`, avec le défaut de `render_workers`.
- **Série E2** : même chose avec `--setting render_workers=3`, ou une seconde passe, pour prouver « deux
  exécutions donnent les mêmes images » avec `sorties.py --comparer serie-e=... serie-e2=...`, qui doit donner
  « PNG identiques ».
- `rapport.py` produit `docs/mesures/phase-9-serie-e.md/.json` ; `comparer.py --avant
  docs/mesures/phase-8-serie-d.json --apres serie-e=...` produit l'étape `images` avant et après. Ajouter la
  règle du moteur au comparateur, ou un petit `moteur.py` testé en `tests/fs`.
- Budget : la phase 8 a mesuré C et D en ≈ 43 minutes ; E et E2 tiennent dans ≈ 1 h 30 (la détection domine).
  Mémoire libre au départ ≥ 10 Go, comme en phase 8.
- Anonymat : `rapport.py --check`, `tests/fs/test_mesures_anonymes.py`.

## Disponibilité de l'environnement

| Dépendance | Requise par | Disponible | Version | Repli |
|---|---|---|---|---|
| Python de l'environnement bim | rendu, tests | ✓ | 3.14.4 (`.cache/plugin-envs/py314/bim`) | — |
| numpy | raster | ✓ | 2.5.4 | — |
| Pillow (zlib-ng) | PNG | ✓ | 13.0.0 / zlib-ng 2.2.4 | — |
| Magasins réels de la série D (4 paires) avec `bcf-input.json` | banc, images de référence | ✓ | `C:\BIM\recherche-8\serie-d\runs\paire-0N\pass-1\work\meshes` (11 à 27 Mio) | — |
| PNG de la phase 7 (série B) | comparaison 08-D1 | ✓ | `C:\BIM\recherche-7\serie-b\...` | — |
| Maquettes de référence et `jeu.json` | série E | ✓ | `jeu.json` des campagnes (hors dépôt) | — |
| numba | — | ✗ | — | non nécessaire |
| Cœurs | parallélisme | ✓ | 24 logiques (AMD Family 25 Model 33), 32 Go | — |

Aucune dépendance manquante bloquante.

## Architecture de validation

### Cadre de test

| Propriété | Valeur |
|---|---|
| Framework | pytest 9.1 (`--strict-markers`, `--import-mode=importlib`), marqueurs `unit`, `fs`, `proc`, `bim` |
| Fichier de config | `pyproject.toml` (`[tool.pytest.ini_options]`) |
| Commande rapide | `uv run pytest plugins/bim/tests/test_raster.py plugins/bim/tests/test_render.py plugins/bim/tests/test_snapshots.py tests/architecture -x -q` |
| Suite complète | `uv run pytest -m "not e2e"`, puis `uv run ruff check` et `uv run pyright` |

### Exigences et tests

| Exigence | Comportement | Type | Commande | Existe ? |
|---|---|---|---|---|
| PERF-03 | Élimination sans perte : le même rendu avec et sans élimination (objet, hors cadre) donne des octets identiques sur scènes synthétiques (objet hors champ, dalle traversant le plan proche, objet derrière la caméra) | bim | `uv run pytest plugins/bim/tests/test_raster.py -k invariance -x -q` | ❌ W0 |
| PERF-03 | Réseau fin vu de loin visible : 5 tuyaux de 1 cm à 80 m en 800x450 ; lignes touchées = longueur projetée ± 1 par tuyau ; sans règle, 0 (témoin) | bim | `... -k reseau_fin` | ❌ W0 |
| PERF-03 | Compteurs `images_triangles`, `images_triangles_culled`, `images_triangles_thin`, `images_objects_culled` dans `summary.timings.counters` (ajout seul) | proc, bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -k compteurs_rendu -x -q` | ✅ à étendre |
| Critère 3 / exactitude | Oracle par rayons sur scènes synthétiques : boîtes interpénétrées, dalle et caméra `camera_pose` (cas d'égalité du peintre), faces coplanaires A/B (règle documentée) ; 0 erreur pour le z-buffer ; le peintre en a sur la scène d'égalité (témoin) | bim | `... -k oracle` | ❌ W0 (sonde `envside/raster_probe.py`) |
| Critère 3 / stabilité | Bruit de 1e-7 m sur les sommets : rendu z-buffer inchangé | bim | `... -k bruit` | ❌ W0 |
| PERF-04 | Octets identiques pour `render_workers` = 1 et 3 sur un même document (pool réel `spawn`) | proc, bim | `uv run pytest plugins/bim/tests/test_render_pool.py -k octets -x -q` | ❌ W0 |
| PERF-04 | Échéance : les lots non soumis passent en `over_budget`, un sujet commencé est fini ; comptes `requested = rendered + no_geometry + failed + capped + over_budget` | proc, bim | `... -k echeance` | ❌ W0 |
| PERF-04 / GARD-01 | Processus tué (réglage de test réservé, par exemple `render_test_fault`) : pool cassé, sujets en « processus de rendu », job `succeeded`, BCF livré | proc, bim | `... -k pool_casse` | ❌ W0 |
| PERF-04 | `render_workers` invalide (0, 65, texte) : `invalid_settings` ; `render_engine` hors liste : `invalid_settings` | proc, bim | `uv run pytest plugins/bim/tests/test_clash_errors.py -k render -x -q` | ✅ à étendre |
| PERF-04 | Job réel : mêmes PNG entre deux exécutions et entre 1 et 2 processus (`test_clash_snapshots`) | proc, bim | `uv run pytest plugins/bim/tests/test_clash_snapshots.py -k processus -x -q` | ✅ à étendre |
| Architecture | `raster.py` et `renderpool.py` sans ifcopenshell ni ifcclash ; pas de `shell=True` | unit | `uv run pytest tests/architecture -x -q` | ✅ à étendre |
| Contrat image | PNG signature, mode `P`, taille = `snapshot_size`, ≤ 2 Mio, rouge et bleu présents (`test_render.py` adapté : ses seuils `is_red`/`is_blue` passent par une conversion RGB) | bim | `uv run pytest plugins/bim/tests/test_render.py -x -q` | ✅ à adapter |
| Outillage | Règle fixe du moteur (3 critères, motif, indéterminée) | fs | `uv run pytest tests/fs/test_bench_comparer.py -k moteur -x -q` | ❌ W0 |
| Mesure | Rapports `phase-9-*` anonymes | fs | `uv run pytest tests/fs/test_mesures_anonymes.py -x -q` | ✅ |

Manuel (différable, `blocks: publication`) : une dizaine d'images z-buffer côte à côte avec celles de la
série D et de la phase 7, et ouverture d'un BCF de la série E dans BIMcollab Zoom (images en palette affichées,
couleurs A et B justes). Raison : jugement visuel et logiciel tiers. L'élément 08-D1 se clôt avec ce même
constat.

### Fréquence d'échantillonnage

- **À chaque commit de tâche :** la commande rapide.
- **À chaque fin de vague :** `uv run pytest -m "not e2e"`, `uv run ruff check`, `uv run pyright`.
- **Porte de phase :** suite complète verte avant `/gsd:verify-work`.

### Manques de la vague 0

- [ ] `plugins/bim/tests/envside/raster_probe.py` et `plugins/bim/tests/test_raster.py` : scènes synthétiques
  (boîtes, dalle, tuyaux fins, faces coplanaires), oracle par rayons, invariance de l'élimination, bruit.
- [ ] `plugins/bim/tests/envside/render_pool_probe.py` et `plugins/bim/tests/test_render_pool.py` : pool réel
  `spawn`, octets selon N, échéance, pool cassé.
- [ ] Règle du moteur dans `scripts/bench/comparer.py` (ou `moteur.py`) et tests `tests/fs`.
- [ ] `plugins/bim/bench/render_bench.py` (non packagé, comme `replay_post.py`).

## Questions ouvertes (réponse recommandée)

1. **PNG en palette accepté par BIMcollab Zoom ?** Ce que l'on sait : le pipeline et `deskgate-bcf` l'acceptent
   (code lu). Ce qui manque : l'affichage dans Zoom.
   Recommandation : palette par défaut, constat différable avant publication. En cas d'échec, une option
   `png_mode = "rgb"` (conversion de l'image d'indices en RGB, niveau 6), coûteuse mais simple.
2. **Contour aux changements d'objet (conseil) : largeur ?** En 3840 de large, un contour d'un pixel devient un
   demi-pixel après la réduction Lanczos.
   Recommandation : contour gris foncé entre A et B et entre objet et fond, de `max(1, round(W / 1920))` pixels,
   calculé sur l'image d'indices (quelques ms) ; vérifié dans le même constat visuel.
3. **Défaut de `render_workers` ?** Recommandation : fixé par la règle de balayage ; 8 attendu sur ce PC. Écrire
   la valeur et le motif dans le README et le SUMMARY. Écart à H5 consigné.
4. **Garder le peintre ?** Recommandation : oui, derrière `render_engine = "painter"` (repli exigé par le
   conseil), avec la même sortie en palette, et testé. Défaut « zbuffer » si la règle tient.
5. **Faces coplanaires A/B : qui gagne ?** Recommandation : A (indice le plus bas), documenté dans le README et
   testé ; aucune donnée ne justifie mieux.
6. **numba ?** Recommandation : non. La mesure ne l'exige pas (z-buffer en série déjà plus rapide que
   l'existant).
7. **Seuil du rendu en série (petits jobs) ?** Recommandation : moins de `2 × n` sujets, en série dans le
   processus. Les octets sont identiques par construction (même fonction) et un test le vérifie.

## Sources

### Primaires (confiance HAUTE)

- Mesures locales du 2026-12-14 sur les magasins de la série D (scripts hors dépôt dans
  dossier temporaire de la session : `bench_png.py`, `bench_engines.py`,
  `cause_side.py`, `oracle.py`, `dist.py`, `bench_par.py`, `painter_p.py`, `thin.py`, `side.py`, `zbuf.py` ;
  sorties dans `C:\BIM\recherche-9\`).
- Code du dépôt : `plugins/bim/src/deskgate_bim/render.py`, `meshstore.py`, `clash.py:257-470` et `964-1051`,
  `snapshots.py`, `bcfdoc.py:60-77`, `stages.py:170-187` ; `src/deskgate_sdk/run.py:66-139` ;
  `plugins/bim/bcf/src/deskgate_bcf/cli.py:18-43` ; `scripts/bench/README.md`.
- Pipeline JARVIS (lecture seule) : `pipeline/stack/sidecar/coord/bcf_enrichi.py:167-186`,
  `rapport_html.py:171-173`.
- Context7 `/websites/pillow_readthedocs_io_en_stable` : options PNG de `save` (`compress_level`, `optimize`,
  `bits`, mode `P`), `_apply_encoderinfo`.
- `docs/mesures/phase-7-vs-v0.1.0.md`, `phase-8-serie-d.md`, `phase-8-sorties.md` ;
  `.arthemis/reports/llm-council-2.md`, `cadrage-2.md`.

### Secondaires (confiance MOYENNE)

- Comportement de `multiprocessing` `spawn` sous Windows (transmission de `sys.path`, réimport de `__main__`,
  console héritée, interpréteur de venv) : connaissance générale de la bibliothèque standard, cohérente avec la
  mesure (pool `spawn` fonctionnel dans l'environnement bim). **À vérifier sous `run_in_job.py worker`.**

### Tertiaires (confiance BASSE)

- Explication du coût du PNG RGB par le filtrage adaptatif de Pillow : déduite de la mesure, non vérifiée dans
  le code de Pillow.

## Métadonnées

**Confiance :**
- Pile : HAUTE (aucune dépendance nouvelle, versions installées relevées).
- Architecture : HAUTE pour le moteur et la sortie (prototype mesuré et oracle), MOYENNE pour le pool sous le
  worker réel du SDK (non exécuté dans le Job de production).
- Pièges : HAUTE (chacun reproduit par une mesure), sauf le Piège 6 (MOYENNE).

**Date de recherche :** 2026-12-14
**Valable jusqu'au :** 2027-01-14 (pile épinglée, stable).
