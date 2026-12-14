# Phase 8 : Triangulation unique et magasin de maillages - Recherche

**Recherche faite le :** 2026-12-14
**Domaine :** plugin `deskgate-bim` (`ifc.clash`) : itérateur de géométrie IfcOpenShell 0.9.0.post1, format binaire
numpy lu en memmap, frontière de processus Windows dans un Job Object, outillage de mesure du dépôt
**Confiance :** HAUTE pour le constat du code et les expériences locales ; MOYENNE pour les gains attendus sur les
maquettes réelles (extrapolés de maquettes synthétiques et de la mesure de la phase 7)

<user_constraints>
## Contraintes utilisateur (pas de CONTEXT.md : mode auto, options recommandées retenues)

Aucun `08-CONTEXT.md`. L'auteur enchaîne en mode auto ; les décisions verrouillées viennent de
`.arthemis/reports/cadrage-2.md`, `.arthemis/reports/llm-council-2.md`, de la feuille de route et des décisions
datées de `STATE.md`. Recopiées ici sans reformulation de fond.

### Décisions verrouillées

- **Optimisation poussée au maximum**, pas jusqu'à « acceptable » ; chaque gain est prouvé par mesure, étape par
  étape (cadrage-2, décisions 1 et 4).
- **Conseil, architecture mémoire, point 4** : « Une seule triangulation des GUID en conflit, dédoublonnés, écrite au
  fil de l'eau dans un magasin compact sur disque : sommets float32 relatifs à une origine float64 par élément, faces
  int32, index des décalages. »
- **Point 5** : « Fermeture des IFC avant le rendu ; les processus de rendu lisent le magasin en `np.memmap` lecture
  seule (pages adossées à un fichier, non comptées dans la mémoire engagée du Job). »
- **Point 6 (garde-fou)** : « si la mesure montre que la mémoire engagée ne retombe pas après l'étape 2 (allocateur
  d'OpenCASCADE, tas Windows), la détection passe dans un sous-processus qui écrit `clashes.json` + titres + magasin
  puis meurt : le pic du job devient le maximum des deux processus, pas leur somme. Décidé sur mesure en phase 8. »
- **Conseil, unanime** : « La géométrie de `trianglebvh` n'est pas réutilisée : l'arbre n'expose pas ses triangles en
  Python, et garder 25 926 maillages pendant la détection recrée le problème. »
- **Conseil, rendu** : modules de rendu **sans ifcopenshell** ; `OPENBLAS_NUM_THREADS=1` dans les processus de rendu ;
  « La phase 8 fige le format du magasin de maillages consommé par la 9 ».
- **Critères de la phase 8 (ROADMAP)** :
  1. Sur un job réel, la mesure par étape montre une seule triangulation après la détection, limitée aux objets en
     conflit dédoublonnés ; conflits, titres et BCF restent identiques pour une même entrée.
  2. Le format du magasin de maillages (sommets float32 relatifs à une origine float64, faces int32, lu en memmap) est
     figé et documenté pour la phase 9.
  3. La frontière de processus de détection est retenue ou écartée sur mesure, avec l'écart et son motif consignés.
- **Mesure intermédiaire de la phase 7** (`docs/mesures/phase-7-vs-v0.1.0.md`, règle fixe de `comparer.py`) :
  « mémoire partielle : phase 8 : détection en sous-processus à retenir (protection n°6 du conseil) (recul minimal
  256 Mio) ».
- **Garde-fous de la phase 7 (vérifiés, à ne pas régresser)** : GARD-01 (aucune erreur d'image ne fait échouer le job),
  GARD-02 (budget `snapshot_budget_s`, défaut 1 200 s, fusible ; déterminisme garanti sous le budget), GARD-03
  (plafond `max_snapshots` choisi par pénétration décroissante puis GUID), PERF-02 (libération mesurée).
- **COMP-01** : `clashes.json`, le résumé et le rappel restent lisibles par n8n : seuls des champs sont ajoutés, aucun
  retiré ni renommé sans être documenté.
- **Entrée de capacité** `deskgate_bim.clash:run` inchangée (déclarée dans `runner.toml` chez les deux utilisateurs).

### Latitude de Claude

- Disposition exacte des fichiers du magasin, nom des réglages, découpage des modules, protocole de mesure et règle
  fixe de décision de la frontière de processus, découpage en plans.

### Idées reportées (HORS PÉRIMÈTRE)

- Rendu z-buffer, élimination de triangles, lots vectorisés, plusieurs cœurs, compression PNG : phase 9.
- Jobs en parallèle, `pairs[]`, géométrie partagée entre paires (EXE-01, EXE-02) : phase 10.
- Rendu par carte graphique ; regroupement maîtrisé des sujets ; verrous SQLite (999.11) ; backlog 999.x.
</user_constraints>

<phase_requirements>
## Exigence de la phase

| ID | Description | Ce que la recherche apporte |
|----|-------------|-----------------------------|
| PERF-01 | Après la détection, la géométrie n'est triangulée qu'une fois, pour les seuls objets en conflit, dédoublonnés | État actuel exact (aucun objet triangulé deux fois *après* la détection, mais un itérateur recréé par lot de 256 GUID et par fichier : c'est le vrai coût) ; triangulation par lots croissants vers un magasin disque `deskgate-meshes` v1 ; compteurs qui prouvent « une fois, dédoublonné » ; frontière de processus et sa règle fixe ; protocole de mesure séries C et D |
</phase_requirements>

## Contraintes du projet (CLAUDE.md)

- Français partout (documents, messages, journaux, commits) ; identifiants de code, routes et champs JSON en anglais.
- **Règle 1** : `src/deskgate/` n'importe jamais `deskgate_bim` ni IfcOpenShell. Tout le travail de la phase reste
  dans `plugins/bim/` (et l'outillage `scripts/bench/`).
- **Règle 2** : aucun `shell=True`, aucune commande construite par concaténation. Le sous-processus de détection se
  lance par `subprocess.Popen` avec une **liste** d'arguments fixe (`sys.executable`, options, module, chemin).
- **Règle 3** : un plugin ne tourne jamais dans le processus du runner, sous-processus dans un Job Object, breakaway
  interdit. Le sous-processus de détection reste dans le Job de Deskgate (vérifié plus bas).
- **Règle 4** : chemins validés contre `allowed_roots` par le runner ; le plugin n'écrit que dans `work_dir`.
- **Règle 6** : secrets jamais dans journaux ni audit ; l'environnement de l'enfant hérite de la liste blanche du worker.
- **Règle 8 (déterminisme)** : mêmes entrées, mêmes sorties : le magasin doit l'être en **contenu** (voir Piège 3).
- **Règles 9 et 10** : MIT ; `deskgate-bcf` (GPL-3) seulement en sous-processus, jamais importé.
- **Tests obligatoires** (CLAUDE.md § Tests) : arrêt de l'arbre de processus au délai : le nouveau sous-processus de
  détection doit être couvert. Les plugins BIM se testent sur de petits IFC d'exemple dans `plugins/bim/tests/`.
- **Dépôt public** : aucun nom de client, de projet, de personne, de fichier IFC ni chemin réel dans `docs/mesures/`
  ni dans le code ; les campagnes restent hors dépôt ; `rapport.py` et `comparer.py` refusent d'écrire (code 3).
- **Commits** : `type(scope): sujet` ≤ 72 caractères en français ; `.arthemis/**` jamais mêlé au code ni à `.planning/`.
- **Skill `gsd-file-manuelle`** : toute intervention humaine est classée au plan (B1, B2, B3 ou différable). Ici, le
  format du magasin est un fichier **intermédiaire** effacé en fin de job : ce n'est pas un format persistant chez
  l'utilisateur, donc pas de B1. La campagne de mesure est jouée par l'agent (comme en 07-08) : aucune main humaine.
  Une seule vérification humaine utile, **différable** : jeter un œil à quelques images de la série D (aspect inchangé).

## Résumé

Le code actuel ne triangule **aucun objet deux fois après la détection** : `snapshots.batches` dédoublonne les GUID et
`render.harvest` garde le premier fichier gagnant. Le vrai défaut est ailleurs : `harvest_ordered` découpe les éléments
en lots de 256 GUID et `render.harvest` **recrée un itérateur IfcOpenShell par lot et par fichier**. Sur une maquette
synthétique de 172 Mo, l'initialisation d'un itérateur coûte 0,57 s quelle que soit la taille de l'`include`
(0,1 s à 22 Mo : coût linéaire en taille de fichier), et l'approche par lots est **4,5 fois plus lente** que
l'itérateur unique (11,18 s contre 2,47 s pour 4 000 éléments). Extrapolé à la maquette de référence de 507 Mio
(environ 1,7 s par initialisation) et aux 17 lots de la paire 03, c'est l'essentiel des 62 s de
`triangulate_conflicts` mesurées en série B ; en détection, la même maquette triangule 4 ms par élément contre 15 ms
après la détection. La phase 8 remplace cela par **quelques lots de taille croissante** (256, 1 024, 4 096, …) dans
l'ordre de priorité, lus par tampons numpy (`verts_buffer`, `faces_buffer`) et **écrits au fil de l'eau** dans un
magasin `deskgate-meshes` v1 (trois fichiers `.npy` standard + un manifeste), relu en memmap par le rendu.

Deuxième résultat, décisif pour le critère 3 : la mémoire engagée **ne revient pas** dans le processus. Reproduit
localement : arbre de détection libéré, `gc.collect()`, puis `HeapCompact` sur tous les tas et `_heapmin` de l'UCRT :
**0 Mio rendu** ; fichier IFC libéré : 165 Mio rendus sur 870 engagés. C'est exactement ce que la phase 7 a mesuré
(recul -1 à 5 Mio après `release_detection`, environ 417 Mio après `release_ifc`, puis 2,8 à 4,3 Gio engagés pendant
`images` et `bcf_write`). Seule la **fin d'un processus** rend cette mémoire. La bonne frontière est donc celle du
conseil : **un sous-processus fait tout ce qui a besoin des IFC** (détection, titres, document BCF, triangulation vers le
magasin) puis sort par `os._exit(0)` ; le worker, qui n'a jamais ouvert d'IFC, rend les images depuis le magasin et
écrit le BCF. Coût mesuré du lancement : 0,8 s (création, imports, sortie), aucune réouverture d'IFC, et la sortie
brutale économise l'étape `release_ifc` (0,9 à 1,4 s).

Troisième résultat : le format float32 relatif est sûr en géométrie (erreur 7e-11 m sur la synthèse, contre 1,2e-4 m
en float32 absolu), mais **il change jusqu'à un pixel** dans 43 % des images (au plus 1 pixel sur 360 000) par rapport au
rendu float64 de la phase 7. « BCF identique pour une même entrée » doit donc s'entendre : `clashes.json` et
`bcf-input.json` identiques à l'octet à la phase 7, PNG identiques à l'octet entre deux exécutions de la phase 8 (et
entre les modes avec et sans sous-processus), écart de pixels contre la phase 7 **mesuré et consigné**, pas exigé nul.

**Recommandation principale :** un plan « magasin » (format figé, lecteur et écrivain numpy purs), un plan
« triangulation unique » (lots croissants, tampons, échéance par élément), un plan « frontière de processus » derrière
un réglage `detection_process = "child" | "inline"`, un plan d'outillage (règle fixe de décision dans `comparer.py`,
`--setting` dans `campagne.py`, comparaison des sorties), puis la mesure des séries C (`inline`) et D (`child`) qui fixe
le défaut et consigne la décision.

## Pile standard

### Cœur (déjà dans l'environnement du plugin, rien à ajouter)

| Bibliothèque | Version | Rôle | Pourquoi |
|---|---|---|---|
| IfcOpenShell | 0.9.0.post1 (épinglée) | `ifcopenshell.geom.iterator(settings, f, threads, include=...)`, `shape.geometry.verts_buffer` / `faces_buffer` | Seule source de triangles ; mêmes réglages qu'en phase 7 (`use-world-coords` vrai) pour garder les images |
| numpy | 2.5.4 (transitif via IfcOpenShell) | `np.frombuffer`, `numpy.lib.format` (en-tête `.npy`), `np.load(mmap_mode="r")`, tableau structuré pour l'index | Format standard, lisible par tout outil numpy, memmap natif ; aucune dépendance de plus |
| Pillow | 13.0.0 | Rendu actuel (inchangé en phase 8) | Le moteur change en phase 9 |
| stdlib `subprocess`, `json`, `os` | Python 3.14.4 (plancher 3.11) | Sous-processus de détection, contrat de fichiers JSON | Même motif que `bcfjob.write_bcf` (liste d'arguments, `CREATE_NO_WINDOW`) |

Versions vérifiées dans `.cache/plugin-envs/py314/bim` : `ifcopenshell 0.9.0.post1`, `numpy 2.5.4`, Python 3.14.4 ;
numpy est lié à `scipy-openblas 0.3.34` (`MAX_THREADS=24`).

**Facultatif :** déclarer `numpy>=2,<3` dans `plugins/bim/pyproject.toml` (aujourd'hui transitif). Le lock ne change que
de forme. À faire seulement si le planner veut rendre explicite une dépendance directe de `render.py` et du magasin.

### Alternatives écartées

| Au lieu de | On pourrait | Pourquoi non |
|---|---|---|
| `.npy` + manifeste | HDF5 (`h5py`), zarr, Arrow/Parquet | Dépendance native ou lourde ; aucun gain pour trois tableaux plats |
| `.npy` + manifeste | `.npz` | `np.load` d'un `.npz` ne se lit pas en memmap |
| `.npy` + manifeste | fichiers bruts + dtype/forme dans le JSON | Valable, mais non auto-descriptif ; le `.npy` se relit par `np.load` seul (bancs de la phase 9) |
| Réutiliser l'arbre `trianglebvh` | `tree.add_element` puis lire ses triangles | L'arbre n'expose aucun triangle : `dir(tree)` = `add_element, add_file, add_iterator, clash_*, distances, select*, styles, ...` (vérifié) |
| Capturer toute la géométrie pendant la détection | écrire les 43 000 maillages de la sélection au fil de l'eau | Contredit la décision du conseil et PERF-01 (« objets en conflit seuls ») ; réglages de détection différents (coordonnées locales) ; copie disque de toute la sélection |
| Sous-processus de détection | rendre la mémoire dans le processus (`HeapCompact`, `_heapmin`, `del` + `gc`) | Mesuré sans effet (0 Mio) |
| Sous-processus de post-traitement (rouvre l'IFC) | détection en place, post-traitement dans un enfant | Rouvre 507 Mio : 19 à 26 s et 2,6 Gio de plus ; le worker garde de toute façon les 4 Gio |
| `subprocess.Popen` | `multiprocessing` (spawn) | Réimporte le `__main__` du worker, passe par le lanceur du venv avec des réglages implicites, pickling ; la liste d'arguments explicite est plus lisible et testée (`bcfjob`) |

## Architecture

### Constat du code actuel (lu dans `clash.py`, `render.py`, `snapshots.py`)

```
worker (un seul processus)
  open (A, B) ─ tree_init ─ select_a ─ triangulate_a ─ select_b ─ triangulate_b ─ detect
  release_detection (rien de rendu) ─ prepare ─ write_clashes ─ titles ─ bcf_doc
  triangulate_conflicts : harvest_ordered(order, elements, lots de 256)
        └─ par lot : render.harvest(fichiers, guids) -> pour chaque fichier : NOUVEL itérateur,
           np.array(geo.verts) en float64 monde -> dict en mémoire
  release_ifc (~417 Mio rendus) ─ images (render_topic sur le dict) ─ bcf_write ─ finalize
```

- Aucun objet triangulé deux fois après la détection (lots dédoublonnés, premier fichier gagnant). PERF-01 est
  surtout tenu **en coût** : 5 lots (paire 01, 1 187 maillages) à 17 lots (paire 03, 4 161 maillages), soit 10 à 34
  initialisations d'itérateur sur deux fichiers.
- Compteur existant `timings.counters.meshes` (série B) : 1 187 / 3 277 / 4 161 / 2 172 maillages, pour
  46,1 / 52,6 / 62,4 / 18,3 s de `triangulate_conflicts`, soit 39 / 16 / 15 / 8 ms par maillage, contre 1,7 à 4 ms
  par élément pendant `triangulate_a`.

### Architecture cible

```
worker (processus parent, n'ouvre jamais d'IFC)            sous-processus de détection (même Job)
  parse_params ; Recorder ; écrit detect-input.json
  Popen([python, -X utf8, -P, -m, deskgate_bim.detection,   ─► open ─ tree_init ─ select/triangulate a,b ─ detect
         --input, <work>/detect-input.json])                   release_detection ─ prepare ─ write_clashes
  attend la fin                                                titles ─ bcf_doc
                                                               ─► écrit detect-result.json  (POINT DE REPRISE)
                                                               triangulate_conflicts -> meshes/ (lots croissants,
                                                                 échéance par élément) ─► meshes/manifest.json
                                                               rec.close(sans ligne close) ; os._exit(0)
  lit detect-result.json (+ clashes.json, + manifest)
  absorbe les étapes de l'enfant dans son Recorder
  images (memmap du magasin) ─ bcf_write ─ finalize ─ efface meshes/ (sauf keep_meshes)
```

Mode `inline` (réglage) : la même suite de fonctions appelée dans le worker, comme en phase 7, avec le magasin. Il sert
de témoin pour la mesure, de repli si le lancement de l'enfant échoue, et au banc `replay_post.py`.

### Structure recommandée des modules

```
plugins/bim/src/deskgate_bim/
├── meshstore.py     # NOUVEAU : format deskgate-meshes v1, MeshStoreWriter / MeshStore ; numpy + stdlib SEULS
├── triangulate.py   # NOUVEAU : itérateur IfcOpenShell -> MeshStoreWriter (remplace render.harvest)
├── detection.py     # NOUVEAU : point d'entrée de l'enfant (`python -m deskgate_bim.detection`), contexte minimal
├── clash.py         # orchestration : run() garde l'entrée ; mode child ou inline ; images, BCF, finalize
├── snapshots.py     # batches(..., growth=1) ; harvest_ordered inchangé hors paramètre ; reste stdlib seule
├── render.py        # render_topic reçoit un Mapping (MeshStore) ; plus aucun import d'ifcopenshell
└── stages.py        # Recorder.absorb(summary) ; close(write_close=True|False) ; champ "proc" optionnel
docs/contrats/deskgate-meshes-v1.md   # NOUVEAU : format figé, verrouillé par test (comme bcf-write-v3)
```

`clash.py` (618 lignes, finding MNT-001 au backlog 999.4) se découpe naturellement : la phase n'a pas à traiter tout
MNT-001, seulement sortir ce qui doit tourner dans l'enfant.

### Motif 1 : magasin `deskgate-meshes` v1 (à figer pour la phase 9)

**Dossier** `work_dir/meshes/` (jamais déclaré comme artefact) :

| Fichier | Contenu | dtype / forme |
|---|---|---|
| `verts.npy` | sommets **relatifs** à l'origine de leur élément | `<f4`, `(V, 3)`, C, mètres |
| `faces.npy` | triangles, indices **locaux** à l'élément (0 … `v_count`-1) | `<i4`, `(F, 3)` |
| `index.npy` | une ligne par élément, **triée par GUID** | tableau structuré, voir ci-dessous |
| `manifest.json` | écrit **en dernier**, par remplacement atomique | JSON strict |

Index (`np.dtype`, ordre et noms figés) :

```python
INDEX_DTYPE = np.dtype([
    ("guid", "S22"),              # GlobalId IFC, ASCII
    ("origin", "<f8", (3,)),      # = coin minimal de la boîte, monde, mètres
    ("bbox_max", "<f8", (3,)),    # coin maximal de la boîte, monde, mètres
    ("v_start", "<i8"), ("v_count", "<i8"),
    ("f_start", "<i8"), ("f_count", "<i8"),
])
```

Manifeste :

```json
{"format": "deskgate-meshes", "version": 1, "unit": "m", "complete": true,
 "elements": 4161, "vertices": 1234567, "triangles": 2345678,
 "arrays": {"verts": "verts.npy", "faces": "faces.npy", "index": "index.npy"},
 "ifcopenshell": "0.9.0.post1", "geometry_settings": {"use-world-coords": true}}
```

Règles du format (à écrire dans `docs/contrats/deskgate-meshes-v1.md`) :
- Sommet monde = `origin` (float64) + `verts[v_start : v_start + v_count]` converti en float64. Faces locales.
- `origin` = minimum de la boîte : `bbox_min` n'existe pas comme champ, c'est `origin`. Élément sans sommet :
  `origin = bbox_max = 0`, comptes nuls (conservé : « maillage présent mais vide », comme en phase 7).
- Un GUID apparaît **au plus une fois** (premier fichier gagnant, comme `render.harvest`).
- Disposition des données dans `verts.npy`/`faces.npy` = ordre d'arrivée de l'itérateur (non déterministe avec
  plusieurs threads) ; **contenu par GUID déterministe** ; index trié, donc lecture déterministe.
- Lecteur : refuse un dossier sans `manifest.json`, un `format`/`version` inattendu, des formes incohérentes.
  `complete: false` = triangulation interrompue (budget) : les éléments présents sont complets.
- Évolution : un tableau **ajouté** (par exemple `shade.npy` par face en phase 9) est listé dans `arrays` et ignoré
  des lecteurs qui ne le connaissent pas ; toute autre modification = `version: 2`.
- L'index se charge **en mémoire** (petit : environ 104 octets par élément) ; seuls `verts` et `faces` sont en memmap.

**Taille attendue** (MOYENNE-BASSE, à confirmer par compteur) : 12 octets par sommet + 12 octets par triangle + environ
104 octets par élément. Estimation par les compteurs de dessin de la phase 7 (environ 500 à 1 200 triangles par
élément) : 25 à 60 Mo pour les paires de référence (1 187 à 4 161 éléments), 100 à 150 Mo pour un jeu à 10 000 objets
en conflit. Ces pages en memmap ne comptent pas dans la mémoire engagée du Job.

**Écriture au fil de l'eau d'un `.npy`** (prototype validé localement) : réserver 128 octets, écrire les données,
puis réécrire l'en-tête par `numpy.lib.format.write_array_header_1_0` et vérifier que `fh.tell() == 128`. Relu par
`np.load(path, mmap_mode="r")` : `numpy.memmap` float32 de forme `(V, 3)`, recherche par `np.searchsorted` sur
`index["guid"]`, erreur de reconstruction 2,6e-11 m.

### Motif 2 : triangulation unique par lots croissants

- `snapshots.batches(order, elements, size, growth=1)` : avec `growth=4`, lots de 256, 1 024, 4 096, 16 384 GUID
  **nouveaux**, toujours dans l'ordre de priorité. 4 161 éléments = 3 lots (6 itérateurs au lieu de 34) ; 15 000
  éléments = 4 lots. `growth=1` garde le comportement et les tests de la phase 7.
- Par lot et par fichier : un itérateur, `settings` identiques à la phase 7 (défauts + `use-world-coords`), threads
  = `resolve_threads` ; pour chaque forme : `np.frombuffer(geo.verts_buffer, "<f8")`, origine = minimum, écriture
  float32 relative, faces `<i4`. Aucune liste Python de flottants (`geo.verts`).
- **Échéance vérifiée avant chaque lot et après chaque élément produit** : si elle tombe au milieu d'un lot, arrêter
  l'itérateur (mesuré : destruction en 0,11 s), le lot interrompu et les suivants passent `over_budget`, le manifeste
  porte `complete: false`. Les sujets des lots terminés restent imageables : l'ordre de priorité du fusible (GARD-02)
  est conservé lot par lot. Déterminisme garanti sous le budget seulement (déjà documenté).
- `MemoryError`/exception pendant un lot : sémantique de la phase 7 (lot en échec, disjoncteur à 3).
- Compteurs ajoutés (`timings.counters`, additifs) : `conflict_elements` (GUID uniques demandés), `meshes`
  (écrits ; existe déjà), `mesh_duplicates` (doit valoir 0), `triangulate_iterators`, `mesh_vertices`,
  `mesh_triangles`, `mesh_store_bytes`. Ils **prouvent** le critère 1 : une étape `triangulate_conflicts` (`calls: 1`),
  `meshes ≤ conflict_elements`, `mesh_duplicates == 0`.

### Motif 3 : frontière de processus de détection

- Lancement (même motif que `bcfjob`) :

```python
argv = [sys.executable, "-X", "utf8", "-P", "-m", "deskgate_bim.detection", "--input", str(inp)]
env = {**os.environ, "PYTHONPATH": os.pathsep.join([pkg_root, *existing])}  # pkg_root = parent de deskgate_bim
proc = subprocess.Popen(argv, cwd=work_dir, env=env, stdin=subprocess.DEVNULL,
                        creationflags=NO_WINDOW)  # stdout/stderr hérités : job.log
rc = proc.wait()
```

  `-P` évite que le dossier courant masque un module ; pas de `-I` (il ignorerait `PYTHONPATH`, utile si la capacité
  déclare `pythonpath`). `sys.executable` est le `python.exe` du venv du plugin (vérifié).
- **Contrat de fichiers** (JSON strict, `allow_nan=False`, `ensure_ascii=False`) :
  - `detect-input.json` : `params` bruts, `settings`, `work_dir`, `threads`, `budget_s` (reste du budget d'images),
    `sampler_hz`.
  - `detect-result.json` (écrit **avant** la triangulation, point de reprise) : `schema`, `ok`, `error`
    (`{type, message}` si `ClashError`), `ifcopenshell`, `warnings`, `warning_details`, `total`, `truncated`,
    `artifacts` (le parent les déclare par `ctx.artifact`), document BCF (ou `bcf-doc.json` à côté), `chosen`,
    `capped`, `pid`.
  - `meshes/manifest.json` + `harvest.json` (échecs par sujet, `over_budget`, `breaker`, `budget_used_s`) et le
    résumé des étapes de l'enfant (`timings`) écrits **après** la triangulation.
- Erreurs : `ClashError` de l'enfant (`invalid_selector`, `ifc_not_found`, `ifc_unreadable`, `memory`, …) → le
  parent relève **le même code** (tests `test_clash_errors.py` inchangés). Enfant mort **avant** le point de reprise →
  nouveau code documenté `detection_failed` (code de sortie dans le message) ; le runner le requalifie déjà
  `memory_limit` si le pic du Job atteint 95 % de `memory_mb` (`core/outcome.py`). Enfant mort **après** le point de
  reprise → `clashes.json` et le BCF sont livrés, sujets sans image (raison « préparation : processus interrompu ») :
  GARD-01 étendu aux plantages natifs (lève la limite écrite dans le README : « un plantage natif d'IfcOpenShell
  pendant la préparation reste fatal »).
- Mesure : l'enfant a son `Recorder`, écrit ses lignes `begin`/`end` dans le **même** `stages.jsonl` (champ additif
  `"proc": "detection"`), **sans** ligne `close` ; le parent absorbe le résumé de l'enfant (étapes dans l'ordre,
  compteurs additionnés, notes fusionnées) et ajoute `detection_process_s` (lancement → fin) et
  `detection_overhead_s` (= `detection_process_s` − somme des étapes de l'enfant) dans `counters`. Pas d'étape
  englobante côté parent (sinon `sum(seconds) <= total_s`, vérifié par `test_etapes_dans_l_ordre`, casse).
- Progression : l'enfant ajoute ses événements `progress` à `events.jsonl` (même format que le SDK ; le parent
  n'écrit pas pendant l'attente) ; le parent repart de la dernière valeur (jamais décroissante, `test_progression`).
- Sortie de l'enfant : `rec.close()`, fichiers fermés, `sys.stdout/stderr.flush()`, puis `os._exit(0)` : le système
  reprend les 4 Gio d'un coup, sans les 0,9 à 1,4 s de `release_ifc`.

### Motif 4 : rendu depuis le magasin (phase 8, sans changer le moteur)

`MeshStore` implémente `__contains__` et `__getitem__(guid) -> (verts float64 monde, faces)` : `render_topic` et la
sonde `render_probe.py` (qui passe un `dict`) restent inchangés. La phase 9 lira directement `origin` + `verts` float32.

### Anti-motifs à éviter

- **Mapper l'index** : un enregistrement `index[k]` (scalaire `np.void`) garde la vue du fichier ; sous Windows le
  dossier ne s'efface plus (`PermissionError` 32, reproduit). Charger l'index en mémoire, ne mapper que
  `verts`/`faces`, et tout relâcher avant l'effacement.
- **Consommateur lent de l'itérateur** : les threads d'IfcOpenShell calculent en avance (+109 Mio en 3 s sans
  consommateur, mesuré) ; aucune étape Python lourde par élément dans la boucle.
- **Étape englobante du sous-processus** dans `timings.stages` (double compte des durées).
- **Clé de résumé ajoutée au premier niveau** : `test_compat_v010` exige `set(summary) - V010 == {"timings",
  "snapshots"}`. Tout ajout va dans `timings` (`counters`, champs additifs).
- **Lancer l'enfant par `sys._base_executable`** : sort du venv.

## Ne pas réinventer

| Problème | Ne pas écrire | Utiliser | Pourquoi |
|---|---|---|---|
| En-tête et lecture de tableaux binaires | un format maison avec en-tête | `numpy.lib.format` + `np.load(mmap_mode="r")` | Auto-descriptif, testé, lisible par la phase 9 sans code |
| Conversion des sommets | `np.array(geo.verts)` (tuple Python) | `np.frombuffer(geo.verts_buffer, "<f8")` | Sans copie ; c'est ce que fait `ifcopenshell.util.shape.get_vertices` en 0.9.0.post1 |
| Mémoire non rendue | allocateur, `HeapCompact`, `_heapmin` | fin de processus | Mesuré sans effet ; le conseil interdit de « bricoler un allocateur » |
| Recherche par GUID | dictionnaire Python de 20 000 entrées par processus de rendu | `np.searchsorted(index["guid"], g.encode())` | Déterministe, partageable entre processus |
| Pic du Job global | lecture depuis le plugin | pilote `run_in_job.py` (`run.json`, `jobsamples.jsonl`) | Le Job « immédiat » du plugin ne voit pas l'enfant (Piège 1) |
| Équivalence des sorties | relecture à l'œil | script de comparaison de dossiers (comptes seulement) | Anonyme, reproductible |

## Inventaire d'état à l'exécution

Phase de refactorisation interne d'un plugin, sans renommage ni migration :
- **Données stockées** : aucune (aucune table SQLite touchée ; le magasin est un fichier temporaire du `work_dir`).
- **Configuration de services vivants** : aucune ; n8n ne voit que `clashes.json`, le résumé et le BCF, inchangés.
- **État enregistré dans l'OS** : aucun (tâche du Planificateur inchangée).
- **Secrets et variables d'environnement** : aucun nom changé ; l'enfant hérite de l'environnement en liste blanche,
  plus `PYTHONPATH` local et, si retenu, `OPENBLAS_NUM_THREADS=1`.
- **Artefacts installés** : les deux PC réinstallent le paquet `deskgate-bim` (non éditable, `--reinstall-package`)
  à la publication 0.2.0 ; les réglages nouveaux (`detection_process`, `keep_meshes`) ont des défauts : `runner.toml`
  existant reste valide.

## Pièges

### Piège 1 : le Job « immédiat » du plugin ne voit pas l'enfant
**Ce qui se passe :** le `python.exe` du venv est un lanceur qui place l'interpréteur dans son propre Job
(`LimitFlags = 0x3000` : `KILL_ON_JOB_CLOSE | SILENT_BREAKAWAY_OK`, un seul processus actif, vérifié). Un enfant lancé
par `sys.executable` sort silencieusement de ce Job et reste dans le Job de Deskgate (qui interdit le breakaway) : le
plafond `memory_mb` s'applique bien, mais `job_peak()` lu par le plugin (`QueryInformationJobObject(NULL)`) ne compte
que son propre processus.
**Conséquence :** en mode `child`, `timings.peak_job_mb` est un maximum par processus, pas une somme. Le pic du Job qui
fait foi est celui du pilote (`run.json`, colonne « pic du Job » des rapports) et celui du runner
(`memory_exhausted`).
**Éviter :** documenter dans le README ; la règle de décision lit le pic du pilote.

### Piège 2 : la mémoire libérée ne revient pas
Reproduit : `tree = None` + `gc.collect()` + `HeapCompact` sur les 4 tas + `_heapmin` : 1 926 → 1 926 Mio ; fichier
libéré : 1 926 → 1 761 Mio. Seule la fin du processus la rend. Ne pas promettre plus en mode `inline`.

### Piège 3 : le déterminisme se juge sur le contenu, pas sur les octets du magasin
L'ordre de sortie de l'itérateur change d'une exécution à l'autre avec 4 threads, et entre 1 et 4 threads (vérifié) ;
les maillages par GUID sont identiques (vérifié : lots contre itérateur unique, 1 contre 4 threads). Test : comparer les
tableaux par GUID, pas un hachage de `verts.npy`. Les images, elles, doivent être identiques à l'octet entre deux
exécutions de la phase 8.

### Piège 4 : float32 relatif change quelques pixels contre la phase 7
Mesuré : 43 images sur 100 diffèrent d'**un** pixel au plus (sur 360 000). Comparer à la phase 7 par nombre de pixels
différents, pas par octets ; l'écart est consigné, pas bloquant (la phase 9 change de moteur).

### Piège 5 : effacer un magasin encore mappé
`PermissionError` 32 sous Windows tant qu'une vue existe (un scalaire d'enregistrement suffit). Fermer, relâcher, puis
`shutil.rmtree` avec quelques réessais ; un échec d'effacement est journalisé, jamais fatal. `np.memmap` sur un fichier
de taille nulle échoue : magasin vide = ne pas mapper.

### Piège 6 : écrivain incohérent après une erreur d'écriture
Si l'écriture des sommets passe et celle des faces échoue (disque plein), les décalages suivants sont faux. Mettre à
jour les compteurs seulement après les deux écritures ; à la première `OSError`, l'écrivain passe « cassé » et tous les
sujets restants partent en échec (« magasin : OSError »), sans faire échouer le job.

### Piège 7 : lignes `close` et ordre des étapes
`test_etapes_dans_l_ordre` exige que la dernière ligne de `stages.jsonl` soit la seule `close`, et `begin == end`.
L'enfant écrit ses lignes sans `close` ; le parent ferme à la fin.

### Piège 8 : OpenBLAS peut engager environ 750 Mio par processus (BASSE confiance sur la cause)
Constat local : `import numpy` en tout premier dans un processus neuf donne 756 Mio engagés, 17 Mio si un autre import
précède ou si `OPENBLAS_NUM_THREADS=1`. Un import « comme le worker » (`importlib.import_module("deskgate_bim.clash")`)
donne 40 Mio dans les deux cas. Cause non élucidée. Prudence pour l'enfant et pour les processus de rendu de la phase 9 :
poser `os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")` en tête de `deskgate_bim/__init__.py` (avant tout import de
numpy ; l'enfant en hérite ; bénéfice de déterminisme pour le rendu) et lire `timings.start_commit_mb` des deux
processus pendant la mesure.

### Piège 9 : le temps de l'enfant se mesure dans le même run
Le bruit entre runs est grand (série A contre B : `open` 21 à 26 s). Le surcoût de la frontière se mesure **dans** le
run (`detection_overhead_s`), pas par différence de durées totales entre séries.

## Exemples de code

### Lecture d'une forme sans copie (IfcOpenShell 0.9.0.post1, vérifié dans `ifcopenshell/util/shape.py`)

```python
geo = shape.geometry
verts = np.frombuffer(geo.verts_buffer, "<f8").reshape(-1, 3)   # monde, mètres
faces = np.frombuffer(geo.faces_buffer, "<i4").reshape(-1, 3)
origin = verts.min(axis=0) if len(verts) else np.zeros(3)
rel = (verts - origin).astype("<f4")
```

### `.npy` écrit au fil de l'eau puis relu en memmap (prototype validé)

```python
from numpy.lib import format as npf
HEADER = 128
fh = open(path, "wb"); fh.write(b"\0" * HEADER)
# ... fh.write(rel.tobytes()) pour chaque élément, rows += len(rel)
fh.flush(); fh.seek(0)
npf.write_array_header_1_0(fh, {"descr": npf.dtype_to_descr(np.dtype("<f4")),
                                "fortran_order": False, "shape": (rows, 3)})
assert fh.tell() == HEADER
fh.close()
verts = np.load(path, mmap_mode="r")          # numpy.memmap float32 (rows, 3)
```

### Lots croissants (extension compatible de `snapshots.batches`)

```python
def batches(order, elements, size=HARVEST_BATCH, growth=1):
    out, seen, subjects, guids, cap = [], set(), [], [], size
    for g in order:
        subjects.append(g)
        for e in elements.get(g, ()):
            if e not in seen:
                seen.add(e); guids.append(e)
        if len(guids) >= cap:
            out.append((subjects, guids)); subjects, guids = [], []
            cap *= growth
    if subjects:
        out.append((subjects, guids))
    return out
```

## État de l'art

| Ancien (phase 7) | Phase 8 | Effet attendu |
|---|---|---|
| Itérateur recréé par lot de 256 GUID et par fichier | 2 à 4 lots croissants par fichier | `triangulate_conflicts` divisée par 1,5 à 2,5 sur les paires de référence (paire 03 : 62 s → 25 à 35 s ; estimation MOYENNE) |
| `np.array(geo.verts)` float64, dict en mémoire | tampons numpy, magasin disque float32 relatif | mémoire des maillages hors du tas ; lecture memmap |
| Tout dans le worker (2,8 à 4,3 Gio engagés pendant les images) | détection et préparation dans un enfant qui meurt | worker à quelques dizaines de Mio pendant les images (attendu) ; marge pour les processus de rendu de la phase 9 |
| Plantage natif pendant la préparation : job en échec | point de reprise avant la triangulation | BCF livré sans images |

**Retiré :** `render.harvest` (remplacé par `triangulate.py`) ; l'étape `release_ifc` disparaît en mode `child`
(remplacée par la fin de l'enfant), elle reste en mode `inline` et dans le banc de rejeu. À documenter (COMP-01 :
`timings.stages` liste les étapes exécutées ; l'étape `context` a déjà disparu en phase 7).

## Impact sur l'existant (question 4)

| Élément | Impact | Action |
|---|---|---|
| `test_clash_timings.py` `ORDRE`, `POST`, `noms.count("release_ifc") == 1` | ordre inchangé jusqu'à `triangulate_conflicts` ; `release_ifc` absente en `child` | paramétrer par mode ; ajouter les compteurs ; garder `sum(seconds) <= total_s` |
| `test_compat_v010` | aucune clé de résumé ajoutée | inchangé, doit rester vert |
| `test_deterministe_hors_timings` | ajouter la comparaison des PNG (octets) entre deux runs | étendre |
| `test_clash_snapshots.py` (`test_budget_fusible` à 1e-9 s, plafond, ordre) | sémantique gardée | inchangés |
| `test_snapshots.py` (`batches`, `harvest_ordered`) | `growth=1` par défaut | inchangés ; tests ajoutés pour `growth` |
| `test_release.py` / `release_probe.py` | mode `inline` seulement | inchangés (la sonde appelle les fonctions, pas `run`) |
| `test_render.py` / `render_probe.py` | `render_topic` accepte un Mapping | inchangés |
| `test_clash_errors.py` | codes relevés depuis l'enfant | inchangés, doivent rester verts en `child` |
| `test_bench_replay.py` `ETAPES` | banc en `inline` | inchangé si `replay_post.py` appelle les mêmes fonctions découpées |
| `tests/architecture/test_import_boundaries.py::test_aucun_shell_true` | ne parcourt pas `plugins/bim/src` | étendre la liste des racines (le plugin lance désormais un enfant) |
| `comparer.py` | `recul()` lit `detect`/`release_detection`/`release_ifc` | ajouter la règle de la frontière (ci-dessous) et la mémoire du worker pendant `images` |
| `campagne.py` | `--param` impose des paramètres de job | ajouter `--setting CLE=VALEUR` (réglages de capacité) |
| `rapport.py` | lit `timings.counters` | afficher `conflict_elements`, `meshes`, `triangulate_iterators`, `mesh_store_bytes`, `detection_overhead_s` |
| README du plugin, `ARCHITECTURE.md` | étapes, réglages, erreur `detection_failed`, Job immédiat | mettre à jour (le README contient la phrase de limite à retirer) |

## Mesure intermédiaire de fin de phase (question 5) et règle fixe (question 3)

**Protocole** (sur le modèle de 07-08, hors dépôt, par exemple `C:\BIM\recherche-8\serie-c` et `serie-d`, `jeu.json`
et `interdits.txt` recopiés de la campagne de référence) :
- Code de la phase 8 ; 4 paires de référence ; `--memory-mb 8192 --timeout-s 3600` ; `--param group_radius=0`
  (configuration la plus lourde, celle de la série B) ; 1 passe ; `--budget-h 2`.
- Série C : `--setting detection_process="inline"` ; série D : `--setting detection_process="child"`
  et `--setting keep_meshes=true` (garde les magasins pour la phase 9, hors dépôt).
- Rapports `rapport.py` (anonymes), comparatif `comparer.py --avant reference-v0.1.0.json --apres
  serie-b=phase-7-serie-b.json --apres serie-c=… --apres serie-d=…`.
- Comparaison des sorties (script, comptes seulement) : D contre C (doit être identique à l'octet : `clashes.json`,
  `bcf-input.json`, chaque PNG) ; D contre la série B de la phase 7 (`clashes.json`, `bcf-input.json` à l'octet ;
  PNG : nombre d'images touchées et maximum de pixels différents).
- Durée attendue : environ 20 min par série (la série B a pris 22 min avant le gain de triangulation).

**Règle fixe de la frontière de processus** (codée dans `comparer.py` **avant** la mesure, comme les règles de 07-03) :
la frontière est **retenue** si, sur toutes les paires mesurées des deux séries :
1. sorties D identiques à C (conflits, `bcf-input.json`, PNG) ;
2. gain mémoire du worker pendant le rendu `commit_end_mb(images, C) − commit_end_mb(images, D) ≥ 256 Mio`
   (`RECUL_MIN_MB` existant) ;
3. surcoût `counters.detection_overhead_s ≤ 5 s` ;
4. pic du Job du pilote `D ≤ C + 256 Mio`.
Sinon **écartée**, motif = premier critère en défaut. La phrase de décision est produite par le générateur, jamais à la
main ; le défaut de `detection_process` est ensuite fixé selon elle et la décision datée dans `STATE.md`.
Résultat attendu (MOYENNE) : retenue, gain de 2,5 à 4 Gio sur le worker pendant `images`, surcoût d'environ 1 s.

**Critère 1 prouvé par** : `timings.counters` (une étape `triangulate_conflicts`, `meshes ≤ conflict_elements`,
`mesh_duplicates = 0`), conflits identiques à la référence (ligne « Conflits identiques » du comparatif), sorties
identiques (script).

## Questions ouvertes

1. **« BCF identiques pour une même entrée » inclut-il les PNG de la phase 7 ?**
   - Su : float32 relatif décale au plus un pixel dans 43 % des images (synthèse).
   - Recommandation : identité à l'octet de `clashes.json` et `bcf-input.json` contre la phase 7 ; identité à l'octet
     des PNG entre deux runs de la phase 8 (et entre `inline` et `child`) ; écart de pixels contre la phase 7 mesuré
     et consigné, non bloquant.
2. **Garder le mode `inline` après la décision ?**
   - Recommandation : oui, comme réglage documenté (témoin de mesure, repli, banc de rejeu) ; une poignée de tests le
     couvrent ; le défaut suit la règle fixe.
3. **Nom et place des réglages.**
   - Recommandation : réglages de capacité (`settings`, `runner.toml`), pas paramètres de job (contrat n8n) :
     `detection_process = "child" | "inline"` (défaut `child` si retenue) et `keep_meshes = false`.
4. **Magasin effacé en fin de job ?**
   - Recommandation : oui par défaut (dizaines à centaines de Mo par job dans le dossier de travail), sauf
     `keep_meshes = true` (campagnes, bancs de la phase 9).
5. **Où documenter le format ?**
   - Recommandation : `docs/contrats/deskgate-meshes-v1.md` + constantes verrouillées par un test d'égalité, comme
     `bcf-write-v3`.
6. **Plus de threads pour la triangulation dans l'enfant (24 cœurs) ?**
   - Recommandation : non en phase 8 (`threads` inchangé, comparabilité avec la phase 7) ; c'est l'objet du partage
     de cœurs de la phase 10.
7. **`OPENBLAS_NUM_THREADS=1` dès la phase 8 ?**
   - Recommandation : oui, `setdefault` en tête de `deskgate_bim/__init__.py` ; coût nul, protège l'enfant et prépare
     la phase 9 ; vérifier `start_commit_mb` à la mesure.

## Disponibilité de l'environnement

| Dépendance | Requise par | Disponible | Version | Repli |
|---|---|---|---|---|
| uv | environnements, gate | oui | 0.12.17 | - |
| Environnement du plugin (`.cache/plugin-envs/py314/bim`) | tests `bim`, sondes | oui | Python 3.14.4, IfcOpenShell 0.9.0.post1, numpy 2.5.4 | - |
| `deskgate-bcf.exe` (`.cache/plugin-envs/py314/bcf`) | tests BCF, campagne | oui | - | - |
| Maquettes de référence (hors dépôt) | séries C et D | oui (campagnes 6 et 7 jouées sur ce PC) | - | - |
| Sorties de la série B de la phase 7 (hors dépôt, PNG compris) | comparaison D contre phase 7 | oui (dossier de campagne présent, `snapshots/` présent) | - | comparer seulement `clashes.json`/`bcf-input.json` |
| psutil | test « aucun PID survivant » | oui (dépendance de dev) | 7.2 | - |

Aucune dépendance manquante bloquante.

## Architecture de validation

### Infrastructure de test

| Propriété | Valeur |
|---|---|
| Framework | pytest 9.1 (`--strict-markers`, `--import-mode=importlib`), marqueurs `unit`, `fs`, `proc`, `bim` |
| Fichier de config | `pyproject.toml` (`[tool.pytest.ini_options]`) |
| Commande rapide | `uv run pytest -m unit plugins/bim/tests/test_meshstore.py plugins/bim/tests/test_snapshots.py tests/plugins/test_contract_equality.py tests/architecture -x` |
| Suite complète | `uv run pytest -m "not e2e"` (gate : `ruff check`, `ruff format --check`, `pyright`, puis pytest) |

### Exigence → tests

| Req | Comportement | Type | Commande automatisée | Fichier |
|---|---|---|---|---|
| PERF-01 | Écrivain/lecteur : aller-retour exact à 1e-6 m près, index trié, GUID en double refusé et compté, magasin vide, manifeste absent refusé, version inconnue refusée, `complete: false`, en-tête de 128 octets | unit (numpy du dev) | `uv run pytest plugins/bim/tests/test_meshstore.py -x` | ❌ Wave 0 |
| PERF-01 | Format figé : constantes du code = `docs/contrats/deskgate-meshes-v1.md` | unit | `uv run pytest tests/plugins/test_contract_equality.py -x` (ou nouveau test) | ❌ à étendre |
| PERF-01 | `meshstore.py` n'importe que numpy et la stdlib ; `render.py` n'importe plus ifcopenshell | unit (AST) | dans `test_meshstore.py` / `test_render.py` | ❌ Wave 0 |
| PERF-01 | Lots croissants : `batches(..., growth=4)` ordre de priorité, dédoublonnage ; échéance au milieu d'un lot → `over_budget` du lot et des suivants | unit (fonctions pures, horloge injectée) | `uv run pytest plugins/bim/tests/test_snapshots.py -x` | ✅ à étendre |
| PERF-01 | Triangulation réelle : maillages identiques par GUID entre 1 et 4 threads et entre lots et itérateur unique ; un GUID écrit une fois | bim (sonde env) | `uv run pytest plugins/bim/tests/test_triangulate.py -x` | ❌ Wave 0 |
| PERF-01 | Job réel : une étape `triangulate_conflicts`, `meshes == conflict_elements` (scènes sans élément vide), `mesh_duplicates == 0`, compteurs présents | proc, bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -x` | ✅ à étendre |
| PERF-01 | Ordre des étapes par mode (`child` sans `release_ifc`, `inline` avec) ; `sum(seconds) <= total_s` ; une seule ligne `close` | proc, bim | idem | ✅ à étendre |
| PERF-01 / COMP-01 | Sorties identiques `child` contre `inline` (`clashes.json`, `bcf-input.json`, PNG) ; deux runs identiques ; clés du résumé inchangées | proc, bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -k "deterministe or compat" -x` | ✅ à étendre |
| PERF-01 | Codes d'erreur relevés depuis l'enfant (`invalid_selector`, `ifc_unreadable`, `ifc_not_found`) | proc, bim | `uv run pytest plugins/bim/tests/test_clash_errors.py -x` | ✅ (doit rester vert) |
| PERF-01 | Enfant mort avant le point de reprise → `detection_failed` ; après → BCF livré sans images, `snapshots_unavailable` | bim (enfant factice injecté par argument interne) | `uv run pytest plugins/bim/tests/test_detection_child.py -x` | ❌ Wave 0 |
| CLAUDE.md | Délai dépassé pendant la détection : worker **et** enfant tués, aucun PID survivant (PID lu dans `detect-result.json`/`stages.jsonl`) | proc, bim (scène synthétique moyenne, délai court) | `uv run pytest plugins/bim/tests/test_detection_child.py -k delai -x` | ❌ Wave 0 |
| Règle 2 | Aucun `shell=True` dans `plugins/bim/src` | unit (AST) | `uv run pytest tests/architecture -x` | ✅ à étendre |
| Critère 3 | `comparer.py` : règle de la frontière (4 critères, motif du premier en défaut) ; `campagne.py --setting` ; script de comparaison des sorties (comptes seulement, anonymat) | fs | `uv run pytest tests/fs/test_bench_comparer.py tests/fs/test_bench_campagne.py -x` | ✅ à étendre |
| Critères 1 à 3 | Mesure séries C et D sur les paires de référence | manuel-agent (campagne hors dépôt, environ 40 min) | `scripts/bench/campagne.py mesurer ...` | jouée en fin de phase |

### Fréquence

- **Après chaque tâche :** commande rapide.
- **Après chaque vague :** `uv run pytest -m "not e2e"`.
- **Porte de phase :** gate complet vert, puis campagne C et D, rapports et comparatif commités (anonymes).

### Manques de la vague 0

- [ ] `plugins/bim/tests/test_meshstore.py` (unit, numpy du dev, chargement par chemin comme `test_snapshots.py`)
- [ ] `plugins/bim/tests/test_triangulate.py` + sonde `envside/triangulate_probe.py` (env bim)
- [ ] `plugins/bim/tests/test_detection_child.py` (+ enfant factice dans `envside/`)
- [ ] scène synthétique moyenne pour le test de délai (générée une fois par session, quelques milliers d'éléments)
- [ ] extension de `tests/architecture/test_import_boundaries.py` à `plugins/bim/src`

## Sources

### Primaires (HAUTE)
- Code lu : `plugins/bim/src/deskgate_bim/{clash,render,snapshots,stages,bcfjob,bcfdoc,params}.py`,
  `src/deskgate_sdk/run.py`, `src/deskgate/{engine,jobobject}.py`, `src/deskgate/core/{outcome,env}.py`,
  `scripts/bench/{campagne,rapport,comparer}.py`, tests `plugins/bim/tests/*`, `tests/architecture/*`.
- Mesures : `docs/mesures/reference-v0.1.0.*`, `phase-7-serie-a.*`, `phase-7-serie-b.*`, `phase-7-vs-v0.1.0.*`
  (compteurs `meshes`, durées et mémoire par étape).
- Expériences locales (scratchpad, maquettes synthétiques générées, jamais de maquette réelle) :
  coût d'initialisation de l'itérateur (0,10 s à 22 Mo, 0,57 s à 172 Mo) ; lots de 256 contre itérateur unique
  (11,18 s contre 2,47 s) ; ordre non déterministe, maillages identiques ; précision float32 ; mémoire non rendue
  (`HeapCompact`, `_heapmin`) ; drapeaux du Job du lanceur du venv (`0x3000`) ; lancement d'un enfant (0,8 s) ;
  arrêt d'un itérateur (0,11 s) ; prototype `.npy` au fil de l'eau + memmap ; effacement bloqué par une vue ;
  PNG float64 contre float32 relatif (43/100 diffèrent d'un pixel au plus).
- IfcOpenShell 0.9.0.post1 installé : `ifcopenshell.util.shape.get_vertices/get_faces` (`verts_buffer`,
  `faces_buffer`), `ifcclash.Clasher.__init__` (réglages de géométrie par défaut), `dir(ifcopenshell.geom.tree())`.

### Secondaires (MOYENNE)
- Documentation Microsoft des Job Objects imbriqués et de `JOB_OBJECT_LIMIT_SILENT_BREAKAWAY_OK` (comportement de
  remontée de la chaîne) : connaissance antérieure, cohérente avec l'expérience des drapeaux.
- Documentation numpy `numpy.lib.format` (format `.npy` 1.0, alignement de l'en-tête sur 64 octets) : confirmée par le
  prototype (en-tête de 128 octets).

### Tertiaires (BASSE)
- Cause de l'engagement d'environ 750 Mio à l'import de numpy (OpenBLAS supposé) : constatée, non expliquée.
- Tailles du magasin sur les paires réelles : estimées depuis les compteurs de dessin de la phase 7.

## Métadonnées

**Confiance :**
- Pile : HAUTE (tout est déjà installé et vérifié).
- Architecture : HAUTE pour le constat et le format (prototype) ; MOYENNE pour le gain chiffré sur maquette réelle.
- Pièges : HAUTE (reproduits), sauf OpenBLAS (BASSE sur la cause).

**Date :** 2026-12-14
**Valable jusqu'au :** 2027-01-14 (IfcOpenShell épinglé ; stable)
