# Phase 7: BCF allégé, images jamais fatales et garde-fous - Research

**Researched:** 2026-12-14
**Domain:** post-traitement de la capacité `ifc.clash` (plugin `deskgate-bim` MIT + `deskgate-bcf` GPL-3) : BCF 2.1 à un point de vue, rendu logiciel Pillow/numpy, garde-fous, libération mémoire sous Job Object Windows
**Confidence:** HAUTE sur le code existant et les contrats (lu en entier) ; MOYENNE sur la mémoire rendue au système après libération (à prouver par la mesure) ; MOYENNE sur les temps prévus (extrapolés de la référence v0.1.0)

<user_constraints>
## User Constraints (from CONTEXT.md)

Pas de `07-CONTEXT.md` (le dossier de phase était vide). Les contraintes verrouillées viennent de `.arthemis/reports/cadrage-2.md` (décisions arrêtées), de `.planning/REQUIREMENTS.md`, de `.planning/ROADMAP.md` (phase 7) et de `llm-council-2.md`. Le planificateur les traite comme décisions verrouillées.

### Locked Decisions
- D1 Optimisation poussée au maximum, chaque gain prouvé par mesure (phase 6 livre l'outillage).
- D2 Plus de contexte gris : ni calcul, ni image, ni point de vue « contexte » (BCF-02).
- D3 Un sujet par conflit par défaut, `group_radius = 0` ; regroupement seulement si l'appelant fixe `group_radius > 0` (BCF-03).
- D4 Mesurer d'abord (fait en phase 6) ; mesure intermédiaire en fin de phase 7 (critère 6) qui décide le contenu des phases 8 et 9.
- D5 L'image et le point de vue restent compatibles avec le pipeline consommateur : il lit tous les `.bcfv` et exige les deux objets du conflit ; la livraison n'utilise que `snapshot.png` (COMP-01).
- D6 Le pipeline consommateur fixe lui-même `group_radius = 2.0` : changer le défaut de Deskgate ne change rien chez lui avant son propre cycle (H3).
- H2 L'image unique garde le rendu actuel de l'image 1 (objets A et B en couleur, fond neutre), taille identique.
- GARD-03 : plafond d'images **sans valeur par défaut** (REQUIREMENTS et ROADMAP font foi ; le « plafond 5 000 » de H4 dans `cadrage-2.md` est écarté).
- Règles du dépôt (`CLAUDE.md`) : français partout ; le cœur `src/deskgate/` n'importe jamais `deskgate_bim` ; aucun `shell=True` ; plugin en sous-processus dans un Job Object ; déterminisme ; seul `plugins/bim/bcf/` (GPL-3) importe `bcf-client` ; dépôt public : jamais de nom de client, d'entreprise, de personne, de fichier ni de chemin réel dans un artefact.

### Claude's Discretion
- Nom exact des nouveaux paramètres, des codes d'avertissement et des étapes de `timings` (propositions ci-dessous).
- Version du contrat BCF (nouveau `bcf-write-v3` recommandé).
- Sort des paramètres `context_radius` et `max_context` (acceptés et ignorés recommandé).
- Découpage en plans et vagues ; forme du banc de comparaison.

### Deferred Ideas (OUT OF SCOPE)
- Triangulation unique des objets en conflit et magasin de maillages disque (PERF-01, phase 8).
- Élimination de triangles, z-buffer, rendu par lots et multiprocessus (PERF-03, PERF-04, phase 9).
- Jobs en parallèle et géométrie partagée entre paires (EXE-01, EXE-02, phase 10).
- Rapport comparatif final, PERF-05, PERF-06, MES-03 (phase 11) ; publication 0.2.0 (phase 12).
- Regroupement maîtrisé des sujets ; rendu GPU ; statut « partiel » côté pipeline.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| BCF-01 | Une seule image par sujet, objets du conflit (couleurs A et B), cadrée sur le conflit | `render_topics` n'écrit plus que `render_view(cam, opaque, None, ...)` ; contrat `bcf-write-v3` ; writer à un point de vue ; §Architecture Patterns 1 et 2 |
| BCF-02 | Aucun contexte gris calculé ; plus de point de vue « contexte » ; lisible dans BIMcollab Zoom | Suppression de `context.py`, de l'étape `context`, de `context_guids`, de `colors.context`, de `_context()` du writer ; noms `viewpoint.bcfv` + `snapshot.png` conservés ; proxy automatique §Validation Architecture |
| BCF-03 | Défaut `group_radius = 0` | `params.py` ligne 59 ; `grouping.group_clashes` gère déjà `radius <= 0` ; tests et README à mettre à jour |
| GARD-01 | Erreur d'image (MemoryError compris) = sujet sans image + avertissement, jamais un job en échec | Capture par sujet et par lot de maillages ; disjoncteur ; garde 2 Mio du writer ; §Pattern 3 |
| GARD-02 | Budget de temps des images (défaut 1 200 s) en fusible, avertissement qui liste les sujets restants | Paramètre `snapshot_budget_s`, échéance mesurée en `time.monotonic()`, rendu en ordre de priorité ; §Pattern 4 |
| GARD-03 | Plafond d'images réglable, sans défaut ; ordre stable pénétration d'abord puis GUID ; avertissement avec le nombre sans image | Paramètre `max_snapshots`, `severity()` depuis `ClashResult.distance` ; §Pattern 4 |
| PERF-02 | Arbre de détection et IFC libérés dès qu'inutiles ; la mesure par étape le montre | Références à couper (liste exacte) ; nouvelles étapes `release_detection` et `release_ifc` ; §Pattern 5 |
</phase_requirements>

## Summary

La phase 7 est essentiellement une **suppression** (contexte gris, seconde image, second point de vue) plus **trois ajouts bornés** (capture d'erreur d'image, fusible de temps et plafond, libération explicite). Elle touche quatre zones : `plugins/bim/src/deskgate_bim/` (clash, render, bcfdoc, params, suppression de context), le contrat JSON (nouveau `bcf-write-v3`, trois copies identiques), le writer GPL `deskgate_bcf/writer.py` + `cli.py`, et les outils de recette/mesure (`scripts/recette/bcf_check.py`, `scripts/bench/campagne.py`, un comparateur de rapports). La mesure de référence de la phase 6 donne le gain attendu : l'étape `context` coûte 165 à 322 s et fait monter la mémoire engagée d environ 3,4 Gio (commit 3735 -> 7115 Mio sur la paire 01), elle est la cause du pic de 7,7 à 8,7 Gio sur trois paires ; elle disparaît. Les 3 376 images de la référence coûtent 588 ms en moyenne (deux par sujet) : une image par sujet les divise par au moins deux.

Le point délicat n'est pas le code mais la **mémoire** : la référence montre que la mémoire engagée ne redescend jamais (le tas de l'arbre de contexte reste engagé après le retour de `context_guids`, commit 7115 puis 7147 Mio). Rien ne prouve donc qu'un `del` rendra la mémoire au système. La phase doit créer des étapes de libération mesurables (`commit_end_mb` avant/après) et **rapporter honnêtement** le résultat ; si la mémoire ne redescend pas, c'est le garde-fou du conseil (détection en sous-processus, phase 8) qui s'applique, pas une correction en phase 7.

Autre point structurant : `group_radius = 0` multiplie les sujets (1 940 contre 742 sur le run de terrain ; 9 173 sujets sur les 4 paires de référence contre 1 688). À 0,3 à 0,6 s par image seule, le budget de 1 200 s peut se déclencher sur les grosses paires : c'est précisément le rôle du fusible, et la mesure intermédiaire doit le constater.

**Primary recommendation :** passer à `bcf-write-v3` (un point de vue, pas de contexte), ajouter un module pur `snapshots.py` (ordre de priorité, plafond, échéance, capture par sujet, testable sans IfcOpenShell avec horloge et rendu injectés), couper explicitement toutes les références à l'arbre et aux IFC dans deux étapes mesurées, puis rejouer `scripts/bench/campagne.py` sur les 4 paires de référence sous 8 192 Mio / 3 600 s avec un comparateur de rapports réutilisable par la phase 11.

## Project Constraints (from CLAUDE.md)

- Français : documents, messages, journaux, commits (`type(scope): sujet` <= 72 caractères). Identifiants de code et clés JSON en anglais.
- `src/deskgate/` n'importe jamais `deskgate_bim` ni IfcOpenShell ; `tests/architecture/test_import_boundaries.py` le garde.
- Pas de `shell=True`, pas de commande construite par concaténation ; les plugins tournent en sous-processus dans un Job Object (création suspendue, breakaway interdit).
- Frontière GPL : seul `plugins/bim/bcf/` importe `bcf-client` ; `deskgate-bim` (MIT) appelle `deskgate-bcf` par sous-processus et fichiers JSON. Le contrat JSON est le seul lien : ne jamais importer le paquet GPL, même pour partager un modèle.
- Déterminisme : mêmes entrées, mêmes sorties (même binaire, même machine). Écrit dans la documentation pour le budget de temps.
- Tests : `pytest` ; marqueurs `unit`, `bim`, `proc`, `fs` (`--strict-markers`) ; plugins BIM testés sur de petits IFC synthétiques de `plugins/bim/tests/envside/ifc_synth.py`.
- Gate du profil (`.arthemis/state.json`) : `uv sync --locked`, `ruff check`, `ruff format --check`, `pyright`, `pytest -m "not e2e"`, `uv build --all-packages`, `pytest -m e2e`.
- Dépôt public : aucune donnée réelle (noms, chemins) dans `docs/mesures/` ; `tests/fs/test_mesures_anonymes.py` garde et `rapport.py` refuse (code 3).
- Skill `gsd-file-manuelle` : toute intervention humaine est classée par le planificateur ; voir §Validation Architecture (Zoom = différable).
- Règle d'écriture GSD : `.planning/` n'est écrit que par les commandes GSD ; `.arthemis/**` jamais mêlé au code dans un commit.

## Standard Stack

Aucune dépendance nouvelle : la phase réutilise la pile de `plugins/bim/pyproject.toml` (IfcOpenShell 0.9.0.post1, numpy, Pillow, pydantic v2) et celle de `deskgate-bcf` (bcf-client, xsdata, jsonschema). Versions vérifiées dans le dépôt (pas de nouvelle publication à vérifier au registre).

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| ifcopenshell | 0.9.0.post1 (épinglé) | ouverture IFC, arbre `opencascade.trianglebvh`, itérateur de géométrie | contrainte du projet |
| numpy + Pillow | selon `plugins/bim` | rendu logiciel (`render.py`) | contrainte (PERF hors GPU) |
| pydantic v2 | selon `plugins/bim` | `ClashParams` (`extra="forbid"`) | existant |
| bcf-client (xsdata) | 0.9.0 | écriture BCF 2.1 dans `deskgate-bcf` uniquement | existant, frontière GPL |
| jsonschema | selon `plugins/bim/bcf` | validation d'entrée de `deskgate-bcf` | existant |
| `gc`, `weakref`, `time.monotonic` (stdlib) | Python 3.14 (env plugin) | libération, preuve de libération, échéance | pas de dépendance |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `deskgate_bim.stages.Recorder` | phase 6 | étapes mesurées, compteurs | nouvelles étapes `release_*`, compteurs d'images ignorées |
| `scripts/bench/{campagne,rapport,anonymat,run_in_job}.py` | phase 6 | mesure intermédiaire | critère 6 |
| `plugins/bim/bench/replay_post.py` | phase 6 | rejeu du seul post-traitement | mesure rapide sans détection |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `bcf-write-v3` nouveau fichier | relâcher `bcf-write-v2` (rendre `context` et `snapshots.context` facultatifs) | Moins de fichiers, mais la règle du dépôt (`docs/contrats/README.md`) impose un nouveau fichier pour toute modification incompatible, et la même entrée v2 produirait un BCF différent. Recommandation : v3. |
| Supprimer `context_radius` / `max_context` | les garder acceptés et ignorés | `extra="forbid"` ferait échouer un appelant qui les envoie encore (le pipeline de coordination ne les envoie pas : vérifié dans le `jeu.json` des 4 paires, clés `bcf, bcf_project, created_at, group_radius, ifc_a, ifc_b, include_openings, mappings, mode, selector_*, snapshots, title_template, tolerance`). Recommandation : accepter et ignorer, avertissement `params_obsolete`, retrait à un prochain jalon majeur. |
| Budget mesuré par job entier | budget mesuré sur harvest + rendu | Le texte (« préparation ou rendu d'une image ») couvre les deux ; départ de l'échéance au début de `triangulate_conflicts`. |

**Installation :** aucune. Environnements de test déjà présents : `.cache/plugin-envs/py314/bim` et `.../bcf` (`deskgate-bcf.exe` présent). uv 0.12.17.

## Architecture Patterns

### Recommended Project Structure
```
plugins/bim/src/deskgate_bim/
├── clash.py        # postprocess réordonné, libération, appel de snapshots.py
├── snapshots.py    # NOUVEAU, stdlib seule : priorité, plafond, échéance, capture par sujet
├── render.py       # render_topics à une image ; harvest par lots ; garde 2 Mio
├── bcfdoc.py       # schema_version 3, plus de context
├── params.py       # group_radius=0, max_snapshots, snapshot_budget_s, context_* obsolètes
├── contracts/bcf-write-v3.json   # copie identique
└── (context.py supprimé)
plugins/bim/bcf/src/deskgate_bcf/{writer.py,cli.py,schemas/bcf-write-v3.json}
docs/contrats/{bcf-write-v3.json,README.md}
scripts/bench/comparer.py        # NOUVEAU, réutilisé par la phase 11
scripts/recette/bcf_check.py     # mode un point de vue
```

### Ce qui change exactement (question 1)

**`bcf-input.json` (produit par `bcfdoc.build_doc`, `schema_version` passe de 2 à 3) :**

| Champ | Avant (v2) | Après (v3) |
|-------|-----------|------------|
| `colors` | `{a, b, context}` requis | `{a, b}` requis (`FFE53935`, `FF1E88E5`) ; `DEFAULT_COLORS` perd `context` |
| `topics[].context_guids` | liste <= 5000 | **supprimé** (`additionalProperties: false` : un document v3 qui le porte est refusé) |
| `topics[].snapshots` | `{only, context}` requis tous deux | `{only}` ; objet **facultatif** par sujet (sujet sans image) |
| `topics[].camera`, `guids_a`, `guids_b`, `title`, `guid`, `description`, `header_files` | inchangés | inchangés (le sujet garde GUID de groupe, caméra monde, Header/File) |
| `snapshot_path` | motif `.png` relatif | inchangé |

**`.bcf` (zip) pour un sujet :**

| Membre | Avant | Après |
|--------|-------|-------|
| `bcf.version`, `project.bcfp` (racine) | présents | inchangés |
| `<guid-sujet>/markup.bcf` | 2 `Viewpoints` (Index 0 et 1), 2 `Comment`, `Header/File` | 1 `Viewpoints` (Index 0, `Viewpoint=viewpoint.bcfv`, `Snapshot=snapshot.png`), 1 `Comment` lié, `Header/File` inchangé |
| `<guid-sujet>/viewpoint.bcfv` | vue « only » | **identique** (visibilité par défaut fausse, exceptions = GUID A+B, coloration A rouge et B bleu, aucune sélection, caméra monde) ; son GUID reste `uuid5(topic, "viewpoint-1-only")` |
| `<guid-sujet>/snapshot.png` | image « only » | image « only » (800x450 par défaut, `settings.snapshot_size`) |
| `<guid-sujet>/<guid-vue2>.bcfv` | vue « context » | **absent** |
| `<guid-sujet>/<guid-vue2>.png` | image contexte | **absent** |

Un sujet sans image (erreur, budget, plafond, sans géométrie) garde `viewpoint.bcfv` et `markup.bcf` mais pas `snapshot.png` ni `Snapshot` ; le writer sait déjà le faire (`nom = None` si `snapshots` absent ; test `test_sans_images` existant). Source : lecture de `writer.py` lignes 159-186.

**Côté GPL (`writer.py`, `cli.py`) :** `SUPPORTED = {1:…, 2:…, 3:"bcf-write-v3.json"}` ; dans `_build`, `v2 = schema_version == 2` devient « `>= 2` » pour Header/caméra/snapshot, et la boucle `for i, (make, label) in enumerate(((_only,"only"),(_context,"context")),1)` se limite à `_only` quand `schema_version == 3`. Les entrées v1 et v2 restent écrites à deux points de vue (non-régression, tests existants conservés). `_check_snapshots` itère `topic["snapshots"].values()` : fonctionne tel quel avec une seule valeur. Garde existante : un PNG > 2 097 152 octets fait sortir `deskgate-bcf` en code 2 (`bcf_contract_error`) donc **échouer le job** : voir Pitfall 3.

**Consommateur (lecture du code du pipeline, lecture seule) :** `controler_bcf` lit les entrées `markup.bcf` et `*.bcfv` du dossier de chaque sujet, retire de l'ensemble « conflit » les composants colorés `40B0B0B0` et exige que tous les GUID des paires du groupe figurent dans les exceptions ou colorations : un seul `.bcfv` contenant A et B satisfait ce contrôle. `snapshots_par_guid` choisit `<dossier>/snapshot.png` sinon le premier PNG, et tolère un sujet sans image (`sans_image` compté). `controler_bcf` signale « sujet absent du BCF » si un groupe de `clashes.json` n'a pas de dossier : garder un sujet **par groupe** (même avec `group_radius = 0`). Confiance HAUTE (code lu), mais le pipeline consommateur est hors de ce dépôt : la compatibilité reste vérifiée par proxy.

### Pattern 1 : image unique (BCF-01)
**What:** `render.render_topics` ne produit que `render_view(cam, opaque, None, size)` ; supprimer les paramètres `context`, `context_rgba`, la clé `snapshots["context"]`, la couche grise de `render_view` et la lecture de `colors["context"]`. Nom de fichier `<guid>-1.png` -> `<guid>.png` (le chemin relatif reste valide pour le motif `snapshot_path`).
**When to use:** toujours (plus de mode contexte, décision D2).
**Note:** `_layer(... alpha ...)` n'a plus de sens avec `alpha=None` seul : simplifier mais **ne pas changer** l'algorithme du peintre (tri `lexsort`, `draw.polygon`) : la phase 9 le remplace sur images de référence ; en phase 7 les pixels de l'image « only » doivent rester identiques à v0.1.0 (H2). Preuve : comparer le PNG « only » d'un sujet de `mur_gaine` avant/après (octets), puisque `equivalence_v010.py` comparait déjà les PNG.

### Pattern 2 : un sujet par conflit (BCF-03)
**What:** `params.py:59` `group_radius: float = Field(default=0.0, ge=0, le=1000)`. `grouping.group_clashes` renvoie déjà `[[c] for c in clashes]` si `radius <= 0`. Le GUID du groupe `uuid5(NS, "a:b#mode#seuil")` ne change pas pour un groupe d'un conflit (identité stable d'un run à l'autre).
**Impact sur `summary` :** `groups` == `clashes` (après `max_clashes`) ; `counts.groups` idem. Le volume de `data` explose : sur la paire de 3 690 conflits, `data.groups` fait ~1,8 Mio avant allègement, donc `data_pairs_omitted` se déclenchera presque toujours au-delà de ~1 800 conflits (`clashes` vidés dans les groupes ; `clashes.json` reste complet) et `data_groups_omitted` au-delà de plusieurs dizaines de milliers. C'est le comportement existant (`finalize`), pas un défaut : le documenter dans le README (lire `clashes.json` pour les paires). Les tests qui dépendent du défaut 2.0 sont à passer explicitement à `group_radius` (voir §Tests impactés).

### Pattern 3 : image jamais fatale (GARD-01)
**What:** supprimer les `except MemoryError: raise` du bloc images de `postprocess` (lignes 298-299) et capturer **par sujet** (`except (MemoryError, Exception)`) dans la boucle de rendu, **par lot** dans la récolte des maillages, et ne laisser remonter que les erreurs de l'écriture du BCF (`ClashError`).
**Format (conventions existantes) :** `warn(code, message)` ajoute le code à `warnings` (liste de chaînes) et `{"code","message"}` à `warning_details` et écrit dans `ctx.log`. Un seul avertissement agrégé par code et par job ; le message donne le nombre, la raison dominante et les 20 premiers GUID de sujet (même convention que `no_geom[:20]` aujourd'hui). Code existant `snapshots_unavailable` conservé pour « sans géométrie » et « erreur de préparation ou de rendu » (le test existant `test_rendu_impossible` avec `snapshot_size [0,0]` reste vrai et le contrôle `bcf_check.py` continue de le traiter comme défaut).
**Après un MemoryError sous plafond de Job :** `JOB_OBJECT_LIMIT_JOB_MEMORY` fait échouer les **allocations** (le processus survit) ; numpy lève `MemoryError`, les tableaux locaux sont libérés à la remontée de l'exception, le parent peut continuer. Règles : `gc.collect()` après chaque MemoryError ; **disjoncteur** (3 MemoryError consécutifs : abandonner le reste des images avec un seul avertissement, sinon on brûle le budget à échouer) ; libérer `meshes` (`del`, `gc.collect()`) **avant** de lancer `deskgate-bcf` : le sous-processus du writer est créé dans le même Job et échoue à son tour si le Job est au plafond (`OSError` -> `bcf_write_failed`, job en échec, exactement ce que GARD-01 doit éviter). Une marge se gagne en libérant l'arbre et les IFC avant les images (PERF-02).
**Limite à documenter :** une `std::bad_alloc` C++ non convertie ou un plantage natif d'IfcOpenShell pendant la récolte tue le worker : seule l'isolation en processus (phase 9) le couvre. En phase 7, la récolte se fait par lots de GUID triés avec `try/except Exception` par lot ; ce qu'IfcOpenShell lève sur `bad_alloc` n'est pas vérifié (LOW) : attraper `Exception` large autour de chaque lot et ne pas dépendre du type.

### Pattern 4 : fusible de temps et plafond (GARD-02, GARD-03)
**Paramètres proposés (discrétion) :**
- `max_snapshots: int | None = Field(default=None, ge=1, le=1_000_000)` (aucun plafond par défaut).
- `snapshot_budget_s: float | None = Field(default=1200.0, gt=0, le=86400)` (`null` = sans fusible).
**Pénétration :** disponible dans chaque conflit de `clashes.json` : champ `distance` (arrondi à 1e-6 par `prepare`). Mesuré sur une paire de référence : en mode `hard`, `distance` est la profondeur de pénétration, toujours >= `tolerance` (0,01 à 0,85 m, types `pierce` et `protrusion`). En mode `clearance`, `distance` est la distance réelle (0 = contact) : la sévérité est donc `threshold - distance`. Fonction pure : `severity(group, mode, threshold) = max(sev(c) for c in group["clashes"])` avec `sev = distance` en `hard`, `threshold - distance` en `clearance`. Interprétation du texte « pénétration la plus forte d'abord » en `clearance` : à signaler au planificateur comme décision à consigner (la plus grande violation d'abord).
**Ordre stable :** `order = sorted(groups, key=lambda g: (-severity(g), g["id"]))` ; le GUID de départage est celui du sujet (`g["id"]`, UUID v5 déterministe, identique au `guid` du topic). Cet ordre sert à trois choses : choisir les `max_snapshots` premiers, ordonner la récolte des maillages par lots, ordonner le rendu. Les sujets au-delà du plafond ne sont **ni récoltés ni rendus**.
**Échéance :** `deadline = monotonic() + budget` pris au **début de `triangulate_conflicts`** (préparation + rendu). Contrôle avant chaque lot de récolte et avant chaque sujet ; un sujet en cours n'est jamais interrompu (dépassement maximal = un rendu). Au-delà : les sujets restants n'ont pas d'image, avertissement `snapshots_budget_exceeded` avec le nombre et les 20 premiers GUID. Déterminisme : l'image d'un sujet ne dépend pas des autres ; l'ensemble des sujets imagés est déterministe **tant que le budget n'est pas atteint** (à écrire dans le README, comme le conseil le prescrit) ; sous budget atteint, le jeu dépend de la vitesse de la machine.
**Plafond :** avertissement `snapshots_capped` avec le nombre de sujets sans image du fait du plafond. `summary.snapshots` (nouvel objet, champ ajouté, COMP-01) : `{requested, rendered, no_geometry, failed, capped, over_budget}`.
**Liste complète :** le résumé est limité par `RESULT_MAX_BYTES` : ne pas y mettre des milliers de GUID. Écrire la liste complète dans `snapshots-skipped.json` (dossier de la tâche) et la déclarer comme artefact (`kind: snapshots_skipped`) seulement s'il y a des sujets ignorés ; point à confirmer par l'auteur (artefact visible de n8n).

### Pattern 5 : libération précoce (PERF-02) — références exactes à couper
Constat sur `clash.py` : `process_clash_set` termine avec `clash_set["clashes"]` (dictionnaires simples) ; `prepare` n'utilise ensuite que `clasher.selected` (ensembles de chaînes) et `clash_set["clashes"]`. L'arbre et les groupes d'éléments sont donc inutiles dès la fin de `detect`. Les IFC restent nécessaires pour `topic_titles`, `project_refs` et la récolte des maillages.

| Référence | Où | Action |
|-----------|----|--------|
| `clasher.tree` (arbre `opencascade.trianglebvh`) | `DeskgateClasher.tree`, créé dans `tree_init` | `self.tree = None` |
| `clasher.groups["a"/"b"]["elements"]` (`GlobalId -> entity_instance`) | `create_group`, rempli par `add_collision_objects` | `g["elements"].clear()` ou `clasher.groups.clear()` |
| `clash_set["a"][i]["ifc"]`, `clash_set["b"][i]["ifc"]` | `src["ifc"] = self.load_ifc(...)` | `src.pop("ifc", None)` |
| locaux `a`, `b` (listes d'entités), `results` (objets `ClashResult` qui portent `r.a`, `r.b` entités) | `process_clash_set` | `del results, a, b` dès que le dictionnaire `clashes` est construit |
| `clasher.opened` (dict chemin -> `ifcopenshell.file`) | partagé par `_run`, passé tel quel à `postprocess` | `opened.clear()` (même objet dict partout) **après** la récolte |
| variable locale `clasher` dans `_run` | vit jusqu'à la fin de `_run` | ne pas la garder après `release_ifc` (vider ses attributs) |
| `entity_instance` de la récolte (`els`, `it`) | `render.harvest` | locaux, libérés au retour ; vérifier qu'aucun cache ne les garde |

Aucun `lru_cache` n'a été trouvé dans `ifcopenshell.util.{selector,element,unit,placement,shape}` de l'env du plugin (lecture ciblée, pas exhaustive : MOYENNE). Les entités gardent l'IFC en vie (conseil, vérifié par lecture du code d'`ifcclash`), donc une seule référence oubliée annule toute la libération : d'où la preuve par `weakref`.

**Ordre cible de `postprocess` :**
1. (fin de `detect`) **`release_detection`** : arbre, groupes, `ifc` des `clash_set`, `results`, `gc.collect()`. Étape mesurée.
2. `prepare`, `write_clashes` (inchangés ; le job ne dépend plus de l'arbre).
3. `titles` (+ `project_refs`) : besoin des IFC.
4. `bcf_doc` (sans `context`).
5. Sélection (plafond) puis `triangulate_conflicts` : récolte par lots dans l'ordre de priorité, sous échéance, besoin des IFC.
6. **`release_ifc`** : `opened.clear()`, `gc.collect()`. Étape mesurée. Si `snapshots` est faux ou si aucun conflit n'est imagé, `release_ifc` suit `bcf_doc`.
7. `images` (rendu en ordre de priorité, capture par sujet, échéance) ; `del meshes` + `gc.collect()`.
8. `bcf_write`.
La signature publique `postprocess(p, ctx, opened, threads, groups, warnings, details, progress, rec)` doit rester **compatible** (le banc `replay_post.py` l'appelle) : ajouter seulement des arguments facultatifs.

**Preuve par la mesure :** les étapes `release_detection` et `release_ifc` figurent dans `summary.timings.stages` avec `commit_start_mb` et `commit_end_mb` ; le critère de réussite est `commit_end_mb(release_detection) < commit_end_mb(detect)` et `commit_end_mb(release_ifc) < commit_start_mb(release_ifc)`, sur le rapport de la mesure intermédiaire (référence : `detect` fin 3 735 Mio paire 01, 4 176 paire 02, 4 622 paire 03, 3 187 paire 04 ; `open` fin ~2 675 Mio). **Hypothèse non prouvée :** la mémoire engagée peut ne pas redescendre (tas Windows, allocateur d'OpenCASCADE) ; la référence montre que la mémoire de l'arbre de contexte n'est pas revenue après `context` (7 115 -> 7 147 -> 7 511 Mio). Si la mesure ne montre aucun recul, le rapport le dit et la décision « détection en sous-processus » est consignée pour la phase 8 (garde-fou n°6 du conseil). Ne pas bricoler d'allocateur en phase 7.

**Preuve structurelle automatisée :** sonde `envside` (env `bim`) qui exécute la détection sur `mur_gaine.ifc`, prend `weakref.ref` de chaque `ifcopenshell.file` ouvert et de l'arbre (à confirmer : ces objets Python acceptent les références faibles), appelle les deux libérations, et vérifie `ref() is None`. En cas d'échec, `gc.get_referrers` nomme la référence oubliée.

### Anti-Patterns to Avoid
- **Garder un second chemin « contexte »** (paramètre `max_context` actif, vue 2 conditionnelle) : décision D2, code mort et risque de régression.
- **Trier les sujets par titre pour choisir les images** : `build_doc` trie par `(title, guid)` ; la priorité doit venir de `severity`, calculée depuis `groups`, jamais de l'ordre de `doc["topics"]`.
- **Mettre la sévérité dans `bcf-input.json`** : le schéma est `additionalProperties: false` ; garder une table à côté.
- **Libérer l'IFC avant `titles`** : `topic_titles` et `project_refs` lisent encore les entités.
- **Mesurer la libération avec `tracemalloc` ou le working set** : interdit par la décision du conseil ; seule la mémoire engagée (`commit_end_mb`) compte.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Écriture du BCF | un zip/XML à la main côté MIT | `deskgate-bcf write` en sous-processus (existant) | frontière GPL, déterminisme déjà testé |
| Mesure par étape et mémoire engagée | nouveau compteur | `Recorder.stage()` et `rec.count()` (phase 6) | déjà prouvé, journal `stages.jsonl` |
| Validation du document BCF | validation maison | `jsonschema` contre `bcf-write-v3.json` (déjà en test `test_bcfdoc`) | une source de vérité, trois copies octet pour octet |
| Campagne de mesure et anonymat | script ad hoc | `scripts/bench/campagne.py`, `rapport.py`, `anonymat.py` | refuse l'écriture d'un terme interdit ; reprise par `run.json` |
| Arrondi/ordre de pénétration | nouvelle métrique géométrique | `ClashResult.distance` déjà dans `clashes.json` | aucun calcul géométrique nouveau |
| Horloge de budget | thread de surveillance | `time.monotonic()` + test avant chaque sujet | pas de thread, déterministe en test avec horloge injectée |

**Key insight:** tout ce que la phase ajoute est de la logique pure autour d'un rendu existant ; la mettre dans un module sans IfcOpenShell (`snapshots.py`) la rend testable en test `unit` rapide, avec une horloge et un `render_one` factices qui lèvent `MemoryError` à volonté. C'est la seule façon fiable de tester GARD-01/02/03 : les tests `clash_env.run` exécutent le plugin dans un autre processus et ne permettent aucune injection.

## Runtime State Inventory

> Phase de suppression de fonctionnalité (contexte gris) et de changement de défaut : inventaire par catégorie.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | Aucune base ne stocke `context_guids`, `colors.context` ni les noms `-2.png`. Les résultats de jobs déjà en base (`result_json`) gardent leurs anciens champs : COMP-01, rien à migrer (cadrage : « aucune table SQLite touchée »). | Aucune migration. Code seulement. |
| Live service config | n8n : le workflow d'exemple (`tests/unit/test_example_workflow.py`, `n8n/`) ne porte ni `group_radius` ni `context_*` (vérifié par recherche : seul `max_clashes` apparaît, absent de la sortie). Le pipeline de coordination envoie `group_radius = 2` explicitement (jeu.json) : son comportement ne change pas tant qu'il n'est pas modifié (D6). | Aucune action dans ce dépôt ; dire au testeur que le regroupement reste actif chez lui. |
| OS-registered state | Aucune tâche planifiée ni service n'embarque ces chaînes (la tâche planifiée lance `deskgate serve`). | Aucune. |
| Secrets/env vars | Aucun secret ne référence ces noms. | Aucune. |
| Build artifacts | Les trois copies du contrat sont dans les paquets installés : `.cache/plugin-envs/py314/{bim,bcf}` embarquent les anciens schémas et l'ancien writer. | Réinstaller les environnements des plugins (les fixtures de test `plugin_envs` le font à partir du dépôt ; vérifier qu'elles reconstruisent après modification de `plugins/bim/bcf`). `uv tool install` chez l'utilisateur : phase 12. Le banc `campagne.py` utilise le Python de l'env `bim` et `bcf_executable` : le reconstruire avant la mesure. |

## Common Pitfalls

### Pitfall 1 : une référence oubliée garde l'IFC en vie
**What goes wrong:** après `release_ifc`, `commit_end_mb` ne baisse pas ; ce n'est pas l'allocateur, c'est un objet encore référencé (`results`, un `entity_instance` dans `titles`, un cache de sélecteur, `clash_set[..]["ifc"]`).
**Why it happens:** tout `entity_instance` retient le fichier.
**How to avoid:** sonde `weakref` en test ; `gc.get_referrers` pour nommer le coupable ; ne passer à `postprocess` que des chaînes.
**Warning signs:** `weakref` vivant après libération.

### Pitfall 2 : la mémoire libérée ne revient pas au système
**What goes wrong:** les références sont coupées mais `commit_end_mb` reste haut.
**Why it happens:** tas Windows/allocateur natif ; observé partiellement en phase 6 (mémoire du contexte non rendue).
**How to avoid:** ne pas promettre le gain : le mesurer, le rapporter tel quel ; enregistrer la décision de la phase 8 (processus dédié à la détection) dans le rapport intermédiaire.
**Warning signs:** `release_*` avec `commit_end_mb == commit_start_mb`.

### Pitfall 3 : une image trop grosse fait échouer tout le job
**What goes wrong:** `deskgate-bcf` refuse un PNG > 2 Mio (`MAX_SNAPSHOT`) avec le code 2 -> `bcf_contract_error` -> job en échec, malgré GARD-01.
**How to avoid:** après encodage, tout PNG de plus de 2 097 152 octets est traité comme erreur d'image (sujet sans image + avertissement) ; idem pour une erreur d'écriture disque (`OSError`) du PNG. À 800x450 le cas est improbable mais une taille `snapshot_size` réglable peut le provoquer.

### Pitfall 4 : le sous-processus d'écriture du BCF échoue au plafond du Job
**What goes wrong:** après des MemoryError d'image, le Job est proche du plafond ; `subprocess.run(deskgate-bcf)` échoue à la création.
**How to avoid:** libérer `meshes`, IFC et arbre avant l'écriture ; `gc.collect()` ; ordre de la section Pattern 5 ; test de bout en bout avec un plafond bas si faisable (marqué `proc`).

### Pitfall 5 : boucle de MemoryError qui brûle le budget
**What goes wrong:** chaque sujet échoue après un long calcul, 1 200 s perdues.
**How to avoid:** disjoncteur (3 consécutifs) ; ne pas retenter un sujet.

### Pitfall 6 : le budget se déclenche pendant la récolte et l'ordre de récolte n'est pas l'ordre de priorité
**What goes wrong:** `harvest` trie les GUID alphabétiquement, donc l'échéance coupe des sujets sans rapport avec la priorité.
**How to avoid:** récolter par lots dans l'ordre de priorité des sujets (GUID d'éléments dédoublonnés au fur et à mesure).

### Pitfall 7 : le volume explose avec `group_radius = 0`
**What goes wrong:** `bcf_write` coûte ~26 à 57 ms par sujet (référence) et `images` passe de 327 s à 3 031 s au banc de rejeu à rayon nul ; `data` dépasse 900 Ko.
**How to avoid:** ne rien « corriger » en phase 7 hors fusible et plafond ; la mesure intermédiaire le chiffre ; PERF-05 est en phase 11. Les tests doivent seulement vérifier que `data_pairs_omitted` apparaît sans casser `clashes.json`.

### Pitfall 8 : le test des clés de `summary` fige « seul `timings` est ajouté »
`test_clash_timings.py` : `set(summary) - V010_SUMMARY_KEYS == {"timings"}`. Ajouter `summary.snapshots` casse ce test : le mettre à jour **dans le même plan** (COMP-01 autorise l'ajout).

### Pitfall 9 : l'outil d'équivalence avec v0.1.0 devient faux par construction
`scripts/bench/equivalence_v010.py` compare `bcf-input.json`, PNG et membres du BCF avec le tag v0.1.0 : il échouera désormais (un point de vue, schéma 3, pas de contexte). Le marquer obsolète dans `scripts/bench/README.md` (ou le restreindre à `clashes.json` à `group_radius` explicite) ; ne pas le laisser dans la porte de vérification de la phase.

### Pitfall 10 : les paramètres `params.json` de la campagne n'ont pas de surcharge
`campagne.mesurer` écrit `pair["params"]` tels que relevés (donc `group_radius: 2`) : pour mesurer à `group_radius = 0` il faut une option (`--param CLE=VALEUR` répétable, JSON) ou une copie du `jeu.json` ; décision à prendre dans le plan de mesure.

## Code Examples

### Ordre de priorité et plafond (module pur, `snapshots.py`)
```python
# Source : conception de cette phase ; données = clashes.json (champ distance, arrondi 1e-6)
def severity(group: dict, mode: str, threshold: float) -> float:
    """Pénétration (hard) ou violation (clearance) maximale du sujet."""
    if mode == "hard":
        return max(float(c["distance"]) for c in group["clashes"])
    return max(threshold - float(c["distance"]) for c in group["clashes"])

def priority(groups: list[dict], mode: str, threshold: float) -> list[str]:
    return [g["id"] for g in sorted(groups, key=lambda g: (-severity(g, mode, threshold), g["id"]))]
```

### Rendu en ordre, échéance et capture par sujet
```python
# Source : conception ; clock et render_one injectables pour les tests unitaires
def render_all(order, render_one, *, deadline, clock, max_memory_errors=3):
    done, failed, over = {}, {}, []
    consecutive = 0
    for i, guid in enumerate(order):
        if deadline is not None and clock() >= deadline:
            over = order[i:]
            break
        try:
            done[guid] = render_one(guid)
            consecutive = 0
        except MemoryError:
            gc.collect()
            failed[guid] = "mémoire"
            consecutive += 1
            if consecutive >= max_memory_errors:
                failed.update({g: "mémoire" for g in order[i + 1:]})
                break
        except Exception as exc:        # jamais fatal
            failed[guid] = type(exc).__name__
            consecutive = 0
    return done, failed, over
```

### Libération mesurée
```python
# Source : conception ; Recorder.stage fournit commit_start_mb / commit_end_mb
with rec.stage("release_detection"):
    clasher.tree = None
    for g in clasher.groups.values():
        g["elements"].clear()
    for side in ("a", "b"):
        for src in clash_set.get(side, []):
            src.pop("ifc", None)
    gc.collect()
```

### Writer v3 : un seul point de vue
```python
# Source : plugins/bim/bcf/src/deskgate_bcf/writer.py (adaptation)
views = ((_only, "only"),) if doc["schema_version"] >= 3 else ((_only, "only"), (_context, "context"))
for i, (make, label) in enumerate(views, 1):
    ...  # reste inchangé : viewpoint.bcfv + snapshot.png pour i == 1
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| 2 points de vue + contexte gris BREP (arbre `opencascade.brep` sur tous les `IfcElement`) | 1 point de vue, conflit seul | cycle 2, décision D2 (2026-12-14) | -165 à -322 s, -3,4 Gio de commit, -1 image par sujet |
| `group_radius = 2.0` par défaut | `0.0` | cycle 2, D3 | ~2,6x plus de sujets, volume de `data` et de `bcf_write` en hausse |
| `except MemoryError: raise` dans `postprocess` | capture par sujet | cette phase | un échec d'image ne fait plus échouer le job |
| Plafond d'images 5 000 par défaut (H4 du cadrage) | aucun plafond par défaut | REQUIREMENTS GARD-03 | à documenter : l'auteur règle ensuite |

**Deprecated/outdated:** `context.py`, étape `context`, `context_guids`, `colors.context`, `snapshots.context`, `context_radius`, `max_context`, avertissement `context_unavailable`, test `test_contexte_gris_voisins_seulement`, sonde `render_probe` du contexte.

## Open Questions

1. **La mémoire engagée redescend-t-elle après `release_*` ?**
   - Connu : la référence ne l'a jamais testé ; l'arbre de contexte n'a pas rendu sa mémoire.
   - Inconnu : comportement du tas Windows et d'OpenCASCADE.
   - Recommandation : étapes mesurées, résultat consigné quel qu'il soit ; si pas de recul, décision phase 8 (détection en sous-processus).
2. **`severity` en mode `clearance` ?** Le texte parle de « pénétration ». Recommandation : plus grande violation d'abord (`threshold - distance`) ; faire consigner par le planificateur.
3. **Artefact `snapshots_skipped` ?** Visible de n8n et du pipeline ; recommandation oui (fichier complet, résumé borné). À confirmer.
4. **`context_radius` / `max_context` : accepter et ignorer, ou refuser ?** Recommandation : accepter, avertissement `params_obsolete`.
5. **Valeur du budget par défaut (H4, 1 200 s)** : à confirmer après la mesure finale (todo GSD existant) ; la mesure intermédiaire dit si elle se déclenche sur les grosses paires.
6. **Exception levée par IfcOpenShell sur `bad_alloc`** : non vérifiée ; on attrape `Exception` large par lot.
7. **Reconstruction des environnements de plugin** avant la mesure et avant les tests `bim` : vérifier que la fixture `plugin_envs` réinstalle `deskgate-bcf` modifié (sinon tests sur l'ancien writer).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | tests, builds | ✓ | 0.12.17 | — |
| Env plugin `bim` (py314) | tests `bim`, banc, campagne | ✓ | `.cache/plugin-envs/py314/bim` | reconstruit par la fixture |
| Env plugin `bcf` + `deskgate-bcf.exe` | écriture BCF | ✓ | `.cache/plugin-envs/py314/bcf/Scripts/deskgate-bcf.exe` | idem |
| Maquettes réelles des 4 paires de référence | critère 6 | ✓ | dossier hors dépôt `C:\BIM\recherche-6` (`jeu.json`, `interdits.txt`, 802 Mo de sorties de référence) | à mesurer chez le testeur sinon |
| RAM libre pour la campagne | critère 6 | à vérifier au lancement | 32 Go installés ; la référence a démarré à 11 Go libres | fermer les applications, noter la mémoire libre au départ (le rapport la consigne) |
| BIMcollab Zoom (visuel) | critère 1 | ✗ pour l'agent | — | élément différable pour l'humain, proxy automatique |

**Missing dependencies with no fallback:** aucune.
**Missing dependencies with fallback:** relecture visuelle Zoom (humain).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.1, `--strict-markers`, `--import-mode=importlib`, `pythonpath = ["tests"]` |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` ; marqueurs `unit`, `fs`, `proc`, `bim` |
| Quick run command | `uv run pytest -m unit plugins/bim/tests/test_params.py plugins/bim/tests/test_bcfdoc.py plugins/bim/tests/test_snapshots.py tests/plugins/test_contract_equality.py tests/architecture -x` |
| Full suite command | `uv run pytest -m "not e2e"` (gate complet : `uv run ruff check`, `ruff format --check`, `pyright`, `uv build --all-packages`) |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| BCF-01 | une seule image par sujet : `snapshot.png` seul, pas de `<guid>.png`, PNG valide | bim/proc | `uv run pytest plugins/bim/tests/test_clash_bcf.py -k "un_point_de_vue or mur_gaine" -x` | ✅ à réécrire (`test_clash_bcf.py`) |
| BCF-01 | pixels « only » identiques à v0.1.0 (rouge et bleu, fond blanc) | bim | `uv run pytest plugins/bim/tests/test_render.py -x` | ✅ à adapter (`render_probe.py` retire le contexte) |
| BCF-02 | aucun `context_guids`, `colors.context` ; document v3 valide ; un document avec `context_guids` est refusé | unit | `uv run pytest plugins/bim/tests/test_bcfdoc.py -x` | ✅ à adapter (schéma v3) |
| BCF-02 | writer v3 : un `Viewpoints`, un `Comment`, `viewpoint.bcfv`, pas de second `.bcfv` ; v1 et v2 inchangés | bim | `uv run pytest plugins/bim/bcf/tests/test_bcf_content.py -x` | ✅ à compléter (cas v3) |
| BCF-02 | contrat v3 : trois copies identiques | unit | `uv run pytest tests/plugins/test_contract_equality.py -x` | ✅ `VERSIONS = ("v1","v2","v3")` |
| BCF-02 | proxy Zoom : structure du `.bcf` (un `.bcfv` par sujet, exceptions = GUID des deux côtés, couleurs A/B seules, aucun gris, pas de sélection, `snapshot.png` PNG ou sujet listé sans image) | unit | `uv run pytest tests/unit/test_bcf_check.py -x` | ✅ à réécrire (`scripts/recette/bcf_check.py`) |
| BCF-02 | aucun contexte calculé : pas d'étape `context` dans `timings`, pas de `context.py` | bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -k etapes -x` | ✅ à adapter |
| BCF-03 | défaut `group_radius == 0` ; rayon > 0 regroupe | unit | `uv run pytest plugins/bim/tests/test_params.py -k group -x` | ✅ à compléter |
| BCF-03 | cinq conflits sans paramètre = 5 sujets ; rayon 10 = moins | bim/proc | `uv run pytest plugins/bim/tests/test_clash_limits.py plugins/bim/tests/test_clash_bcf.py -k "rayon or regroupement" -x` | ✅ à adapter (`test_regroupement` paramètre le rayon explicitement) |
| GARD-01 | `render_one` qui lève `MemoryError` / `ValueError` : sujet sans image, suite du rendu, aucune exception, disjoncteur après 3 | unit | `uv run pytest plugins/bim/tests/test_snapshots.py -x` | ❌ Wave 0 |
| GARD-01 | job réel avec rendu impossible : `succeeded`, `clashes.json` et BCF livrés, avertissement | bim/proc | `uv run pytest plugins/bim/tests/test_clash_bcf.py -k rendu_impossible -x` | ✅ (`snapshot_size [0,0]`) |
| GARD-01 | PNG > 2 Mio traité comme erreur d'image, pas de `bcf_contract_error` | unit | `uv run pytest plugins/bim/tests/test_snapshots.py -k gros -x` | ❌ Wave 0 |
| GARD-02 | horloge injectée : au-delà de l'échéance, les restes sont listés, ordre de priorité respecté ; sans dépassement, deux exécutions identiques | unit | `uv run pytest plugins/bim/tests/test_snapshots.py -k budget -x` | ❌ Wave 0 |
| GARD-02 | job réel `snapshot_budget_s` minuscule sur `mille_conflits.ifc` : avertissement `snapshots_budget_exceeded`, BCF complet en sujets | bim/proc | `uv run pytest plugins/bim/tests/test_clash_bcf.py -k budget -x` | ❌ Wave 0 |
| GARD-03 | plafond N : N sujets imagés = les N plus pénétrants, départage GUID ; sans plafond tous | unit | `uv run pytest plugins/bim/tests/test_snapshots.py -k plafond -x` | ❌ Wave 0 |
| GARD-03 | job réel `max_snapshots` : nombre de PNG dans le zip == N ; avertissement avec le nombre sans image ; `clearance` : violation décroissante | bim/proc | `uv run pytest plugins/bim/tests/test_clash_bcf.py -k plafond -x` | ❌ Wave 0 |
| PERF-02 | après libération, plus aucune référence faible vivante (fichiers IFC, arbre) | bim | `uv run pytest plugins/bim/tests/test_release.py -x` | ❌ Wave 0 (sonde `envside/release_probe.py`) |
| PERF-02 | étapes `release_detection` et `release_ifc` présentes, avant `titles` et `images` | bim/proc | `uv run pytest plugins/bim/tests/test_clash_timings.py -k etapes -x` | ✅ à adapter |
| PERF-02 | recul de `commit_end_mb` sur jeu réel | mesure | rapport de la mesure intermédiaire (critère 6) | ❌ manuel/mesure |
| COMP-01 (préparé) | clés v0.1.0 de `summary` et `data` conservées, seul `timings` et `snapshots` ajoutés | bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -k compat -x` | ✅ à adapter |
| Critère 6 | comparaison au rapport de référence, anonymat | fs | `uv run pytest tests/fs/test_bench_comparer.py tests/fs/test_mesures_anonymes.py -x` | ❌ Wave 0 (`comparer.py`) |

### Sampling Rate
- **Per task commit:** la ligne « Quick run command » (tests `unit`, ~30 s, sans environnement de plugin).
- **Per wave merge:** `uv run pytest plugins/bim plugins/bim/bcf tests/plugins tests/unit/test_bcf_check.py -m "bim or unit or proc"` puis `uv run ruff check` et `uv run pyright`.
- **Phase gate:** gate complet du profil vert (`pytest -m "not e2e"`, `uv build --all-packages`) avant `/gsd:verify-work`, plus la mesure intermédiaire.

### Wave 0 Gaps
- [ ] `plugins/bim/tests/test_snapshots.py` — GARD-01, GARD-02, GARD-03 (module pur chargé par chemin comme `test_params.py` ; horloge et rendu factices)
- [ ] `plugins/bim/tests/test_release.py` + `plugins/bim/tests/envside/release_probe.py` — PERF-02 (weakref)
- [ ] `tests/fs/test_bench_comparer.py` — comparateur de rapports (deux JSON de `docs/mesures/`, anonymat)
- [ ] `plugins/bim/bcf/tests/` : cas `schema_version: 3` (fixture `doc_v3`)
- [ ] Mise à jour de `scripts/recette/bcf_check.py` et de `tests/unit/test_bcf_check.py` (un point de vue)
- [ ] `docs/contrats/bcf-write-v3.json` et ses deux copies (`plugins/bim/src/deskgate_bim/contracts/`, `plugins/bim/bcf/src/deskgate_bcf/schemas/`)

### Tests existants à modifier (impact certain)
`test_clash_bcf.py` (vues, contexte gris, `viewpoint-2-context`, `test_sans_images` attend 2 `.bcfv`, `test_contexte_gris_voisins_seulement` à supprimer) ; `test_bcfdoc.py` (`context={...}`, `test_contexte_ne_contient_pas_le_conflit`, schéma v2 -> v3) ; `test_render.py` + `envside/render_probe.py` (contexte, `grey`, `red2`) ; `test_clash_timings.py` (`ORDER`/`POST` sans `context`, avec `release_*` ; `c["images"] == 2` devient 1 ; clés de `summary`) ; `test_clash_limits.py`, `test_clash_hard.py` et autres qui supposent le regroupement par défaut (`CINQ` sans `group_radius`) ; `bcf/tests/test_bcf_content.py` (`test_deux_vues_et_couleurs`, `test_vue2_sans_contexte`, `test_v2_*` conservés pour v2) ; `test_bench_replay.py` (`bcf_topics`, étapes) ; `tests/plugins/test_contract_equality.py` ; `tests/unit/test_bcf_check.py`.

### Critère 1 : vérification visuelle dans BIMcollab Zoom (question 7)
Classement selon `.claude/skills/gsd-file-manuelle/SKILL.md` : **DIFFÉRABLE**. Aucun B1 (aucune tâche automatique ultérieure ne consomme une valeur produite par l'humain), aucun B2 (la tâche automatique suivante ne publie pas ; la publication est la phase 12), aucun B3 (aucun geste de compte). C'est « une vérification visuelle » : différable par défaut. À déclarer dans un bloc `<manual-items>` d'un plan `autonomous: true`, jamais comme `checkpoint` : `kind="verify"`, `source="07-0X/T…"`, `blocks="publication"` (règle web_saas du skill : un `verify` avant un déploiement bloque au moins la publication), `expected` sur une seule ligne (« un `.bcf` de test s'ouvre dans BIMcollab Zoom : chaque sujet montre une image cadrée sur le conflit, objets A rouge et B bleu, sélection du point de vue active, aucun contexte gris »), `if_fail` : gap, `/gsd:plan-phase 7 --gaps`.

**Proxy automatique** (fait foi pour le critère tant que l'humain n'a pas relu) : `scripts/recette/bcf_check.py` réécrit pour un point de vue, appliqué à un `.bcf` produit sur une scène synthétique (test) et sur les paires de la mesure intermédiaire (hors dépôt) :
- par dossier de sujet : exactement `markup.bcf`, `viewpoint.bcfv`, et `snapshot.png` sauf si le sujet figure dans la liste des sujets sans image ; aucun autre fichier ;
- `markup.bcf` : un seul `Viewpoints` (`Index` 0), un seul `Comment` lié, `Header/File` avec `IfcProject` de 22 caractères ;
- `viewpoint.bcfv` : `DefaultVisibility=false`, `Exceptions` = union exacte des GUID des paires du groupe (lus dans `clashes.json`) ; couleurs seulement `FFE53935` (côté A) et `FF1E88E5` (côté B), chacune sur les bons GUID ; aucune coloration `40B0B0B0` ; aucune `Selection` ; caméra perspective présente ;
- `snapshot.png` : signature PNG, largeur et hauteur égales à `snapshot_size` ;
- relecture par `BcfXml.load` (`read_bcf.py`, déjà utilisé par `test_clash_bcf.py`) : même nombre de sujets, un point de vue chacun ;
- sujets == groupes de `clashes.json` (`controler_bcf` du consommateur l'exige) ;
- le nombre de PNG == sujets - (sans géométrie + échecs + plafond + budget) lu dans `summary.snapshots`.

## Mesure intermédiaire de fin de phase (question 6, critère 6)

**Outils (phase 6, hors dépôt pour les données) :** `scripts/bench/campagne.py` (`mesurer`, `banc`), `scripts/bench/rapport.py`, `scripts/bench/run_in_job.py`, `plugins/bim/bench/replay_post.py`. Réutiliser le `jeu.json` et `interdits.txt` de la campagne de référence (copier vers un nouveau dossier hors dépôt) : mêmes 4 paires (`paire-01` à `paire-04`), mêmes sélections.

**Protocole recommandé :**
1. Reconstruire les environnements de plugin (code de la phase 7) ; vérifier que l'arbre git est propre ; noter le commit.
2. Série A (comparabilité) : `mesurer` avec les paramètres de la référence (`group_radius = 2`), plafond **8 192 Mio**, délai **3 600 s** (conditions de PERF-06), 1 passe. Le comptage de conflits doit être identique à la référence (1 114, 2 742, 3 690, 1 627) : garde de non-régression de la détection.
3. Série B (nouveau défaut) : `mesurer` avec `group_radius = 0` (pas d'option aujourd'hui : ajouter `--param CLE=VALEUR` répétable à `campagne.mesurer` et un suffixe d'étiquette de série). C'est elle qui chiffre le fusible de 1 200 s (9 173 sujets au total).
4. `banc` : rejeu à rayon nul pour mesurer le post-traitement seul (3 passes) ; le coût d'écriture du BCF est déjà mesuré (25,6 ms par sujet) et n'a pas besoin d'être refait.
5. `rapport.py` produit `docs/mesures/phase-7.md` et `.json` (anonymisés, refus code 3 si terme interdit) ; **nouveau** `scripts/bench/comparer.py` lit deux JSON (`reference-v0.1.0.json` et le nouveau) et écrit `docs/mesures/phase-7-vs-v0.1.0.md` : par étape, durée et `commit_end_mb` avant/après, pic du Job, comptes de conflits (égalité exigée), part ouverture + triangulation, sujets imagés/ignorés ; étapes supprimées (`context`) et ajoutées (`release_*`) marquées explicitement. `comparer.py` sera réutilisé par la phase 11 (MES-03) : il lit uniquement les JSON de `docs/mesures/`, sans chemin ni nom de fichier.
6. Le rapport conclut sur trois décisions que le critère 6 demande pour les phases 8 et 9 : (a) la mémoire redescend-elle (étapes `release_*`) -> détection en sous-processus ou non ; (b) part ouverture + sélection + triangulation (seuil EXE-02 de 40 %) maintenant que le post-traitement a fondu ; (c) temps par image seule et part dessin/PNG/projection -> choix du moteur de rendu.

**Durée attendue (estimation, MOYENNE ; hypothèse à vérifier) :** paire par paire, v0.1.0 total 734 / 1 515 / 1 250 / 1 010 s. Sans `context` (-165, -322, -290, -173 s) et avec une image au lieu de deux (images 258 / 767 / 421 / 541 s -> environ la moitié), la série A tombe à environ 440 / 800 / 900 / 600 s, soit **~45 minutes** pour les quatre paires. La série B, à un sujet par conflit et ~0,3 à 0,6 s par image seule (le rejeu à rayon nul de la référence donnait 3 031 s pour les images de la paire choisie), atteint ou dépasse 1 200 s d'images sur les paires de plus de ~2 000 à 4 000 conflits : prévoir ~1,5 à 2,5 h, avec fusible actif. Budget de campagne conseillé : `--budget-h 4`. La campagne de référence avait pris ~3 h 10 sous 24 Go et 10 800 s ; ici moins de temps mais plafond plus serré : une paire peut échouer sous 8 192 Mio, ce que le rapport doit nommer (étape fatale lue dans `stages.jsonl`), c'est une information, pas une erreur de la mesure.

## Sources

### Primary (HIGH confidence)
- Code du dépôt lu en entier : `plugins/bim/src/deskgate_bim/{clash,context,render,grouping,bcfjob,bcfdoc,params,stages}.py`, `plugins/bim/bcf/src/deskgate_bcf/{writer,cli}.py`, `docs/contrats/{README.md,bcf-write-v2.json}`, `plugins/bim/README.md`, `scripts/recette/bcf_check.py`, `scripts/bench/{README.md,campagne.py,rapport.py}`, `plugins/bim/bench/replay_post.py`, tests `plugins/bim/tests/*`, `plugins/bim/bcf/tests/*`, `tests/plugins/test_contract_equality.py`.
- `.arthemis/reports/cadrage-2.md`, `.arthemis/reports/llm-council-2.md` (architecture retenue, garde-fous, ajustements du découpage).
- `docs/mesures/reference-v0.1.0.{md,json}` et résumés `06-04` à `06-07`.
- Code d'`ifcclash` v0.9.0 de l'env du plugin (`Clasher.process_clash_set`, `self.groups`, `self.tree`) et `src/deskgate/jobobject.py` (`JOB_OBJECT_LIMIT_JOB_MEMORY`).
- Pipeline consommateur (lecture seule, hors dépôt) : `controler_bcf` (`coord/conflits.py`), `snapshots_par_guid` (`coord/paquets_livraison.py`), `coord/configuration.py` (`group_radius` 2.0).
- Données de la campagne de référence (hors dépôt) : clés de `params`, distribution de `distance` en mode `hard` (min 0,01, max 0,85 m).

### Secondary (MEDIUM confidence)
- Absence de `lru_cache` dans `ifcopenshell.util` (recherche ciblée, non exhaustive).
- Estimations de durée de la mesure intermédiaire (extrapolées de la référence).

### Tertiary (LOW confidence)
- Type d'exception levé par IfcOpenShell sur `std::bad_alloc` ; capacité de `ifcopenshell.file` et de l'arbre à recevoir une référence faible ; retour effectif de la mémoire au système après libération. Tous trois à établir par la sonde et par la mesure.

## Metadata

**Confidence breakdown:**
- Standard stack : HAUTE — aucune dépendance nouvelle, versions épinglées dans le dépôt.
- Architecture : HAUTE pour la suppression du contexte, le contrat v3 et les garde-fous (logique pure) ; MOYENNE pour PERF-02 (preuve par la mesure).
- Pitfalls : HAUTE sur le code lu ; MOYENNE sur le comportement mémoire de Windows.

**Research date:** 2026-12-14
**Valid until:** 2026-12-28 (le code évolue entre phases 7 et 9 ; revalider si `render.py` ou `clash.py` changent hors phase 7)
