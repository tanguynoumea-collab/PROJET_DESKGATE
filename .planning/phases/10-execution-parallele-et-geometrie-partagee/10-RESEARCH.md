# Phase 10 : Exécution parallèle et géométrie partagée - Recherche

**Recherche :** 2026-12-15
**Domaine :** ordonnancement multi-tâches du runner (SQLite WAL, Job Objects Windows, admission par mémoire
déclarée) ; cache disque de géométrie IfcOpenShell 0.9.0.post1 réutilisé par l'arbre `opencascade.trianglebvh`
**Confiance :** HAUTE pour EXE-02 (prototypes mesurés sur les maquettes réelles du jeu de référence, conflits
identiques au bit près) ; HAUTE pour l'état du code ; MOYENNE pour les gains de EXE-01 (non mesurés : dépendent
de la mémoire libre de la machine au moment de la mesure)

## Résumé

**Le runner exécute aujourd'hui une seule tâche à la fois, par construction à deux endroits.** En base,
`store.claim_next` ne réclame que si aucune ligne n'est `running` (`NOT EXISTS (SELECT 1 FROM jobs WHERE
status='running')`, `src/deskgate/store.py:371`). En mémoire, l'`Engine` ne garde qu'un `_cur: _Running | None`
et un seul verdict différé `_unsettled`. La colonne `resource` est écrite à la soumission mais jamais lue. Le
reste est déjà prêt pour N tâches : un Job Object par tâche (`create_job(memory_mb)`, `KILL_ON_JOB_CLOSE`, sans
breakaway), un délai par tâche, l'annulation par tâche, `recover_interrupted` qui passe **toutes** les lignes
`running` en `interrupted` avec leur rappel dans la même transaction, et un sender qui traite les rappels ligne
par ligne. EXE-01 se réduit donc à trois changements du cœur, sans BIM et sans migration :
1. un réglage `[execution]` dans `runner.toml` (`max_parallel_jobs`, `memory_budget_mb`) ;
2. une admission pure (FIFO strict ; somme des `memory_mb` des tâches en cours + candidate ≤ budget) ;
3. un `Engine` qui suit un dictionnaire de tâches en cours au lieu d'une seule.

La « part de cœurs » passe au plugin par une variable d'environnement générique. Le plugin s'en sert pour borner
`render_workers` et `threads`.

**EXE-02 : la prémisse du conseil d'approche est réfutée par mesure.** Le conseil avait écarté le cache disque
parce que « l'arbre ne se nourrit que de l'itérateur ». Or l'API SWIG d'IfcOpenShell 0.9 permet de construire
un `triangulation_element` depuis des tableaux : `triangulation(settings, entity, id, verts, faces, …)`, puis
`element(…, matrix4() identité, produit)`. Un arbre `opencascade.trianglebvh` nourri ainsi donne **exactement**
les mêmes conflits que l'itérateur : mêmes paires, distances, points p1/p2 et types, au bit près. Mesuré sur les
maquettes réelles du jeu de référence :
- côté B : 8 070 éléments, 1 657 conflits, arbre reconstruit en **1,0 s** contre 26,9 s par l'itérateur ;
- côté A de la paire 1 : 14 967 éléments, 2 805 conflits, **5,2 s** contre 26,8 s.

Le résultat ne dépend pas de l'ordre d'insertion (ordre mélangé ou trié : multiensemble identique). Le cache
pèse environ 14 Kio par élément en float64 (212 Mio pour 15 000 éléments). L'empreinte SHA-256 du fichier de
507 Mio coûte 0,29 s.

Les 4 paires du jeu partagent **les deux mêmes fichiers**. Côté A, la somme des sélections fait 81 517
triangulations pour une union de 34 628 éléments (58 % évitables). Côté B, la même sélection de 8 070 éléments
est triangulée 4 fois (75 % évitables). Les maillages des objets en conflit (`triangulate_conflicts`, 22 % du
temps) se recoupent aussi : 10 797 maillages pour une union de 4 161 (61 % évitables) ; la paire 4 n'a aucun
maillage nouveau. L'ouverture du fichier (17 à 20 s par paire) reste inévitable sans regrouper les paires : l'arbre
interroge des `entity_instance` vivantes, et sélecteurs comme titres ont besoin du fichier ouvert.

**Fait décisif pour la priorité : le pipeline de coordination soumet les paires une par une.** La boucle
« prochaine paire » appelle un sous-workflow avec `waitForSubWorkflow: true`, qui attend le rappel avant la paire
suivante. Avec le pipeline actuel, EXE-01 ne change donc rien tant que le pipeline ne soumet pas plusieurs paires
à la fois. Le cache d'EXE-02, lui, accélère dès maintenant chaque paire après la première, sans changer aucun
contrat. Le regroupement `pairs[]` exigerait un changement de contrat et du pipeline (COMP-01, cycle 20 du
pipeline) et sérialiserait le travail.

**Recommandation principale :**
- **EXE-02** : cache disque de géométrie par fichier dans `deskgate_bim`, clé = SHA-256 du contenu +
  version d'IfcOpenShell + réglages de géométrie + version de format. Deux usages :
  - `detect` : sommets monde float64, pour reconstruire l'arbre ;
  - `render` : maillages `use-world-coords`, pour `triangulate_conflicts`, PNG identiques au bit près.

  Le cache est écrit en segments immuables publiés par renommage atomique, lu en memmap, jamais fatal, plafonné
  en taille. Il est retenu ou écarté par une règle fixée avant la mesure.
- **EXE-01** : `[execution] max_parallel_jobs` (défaut 1) et `memory_budget_mb` (obligatoire au-delà de 1),
  admission FIFO par mémoire déclarée, `Engine` multi-tâches, variable `DESKGATE_CPU_SHARE`. Le nombre
  recommandé pour ce PC est fixé par une règle de mesure sur 4 paires soumises ensemble.

## Contraintes de l'utilisateur (pas de CONTEXT.md : mode auto intégral, options recommandées prises)

Aucun `10-CONTEXT.md`. Les contraintes viennent de `.arthemis/reports/cadrage-2.md`, de
`.arthemis/reports/llm-council-2.md`, des décisions de `STATE.md` et de `REQUIREMENTS.md`.

### Décisions verrouillées

- Optimisation « au maximum », chaque gain prouvé par mesure, étape par étape (cadrage, décisions 1 et 4).
- Le cœur `src/deskgate/` n'importe jamais le BIM (règle 1) ; les tests d'architecture restent verts (critère 2).
- EXE-01 : « admission d'un job si la somme des `memory_mb` des jobs en cours tient dans un budget de
  `runner.toml`, et part de cœurs transmise au job. Défaut : un job à la fois » (conseil, § Parallélisme) ;
  « Nombre fixe de jobs parallèles : ne protège pas la mémoire ; admission par budget de `memory_mb` retenue »
  (conseil, alternatives écartées).
- H4 (cadrage) : un seul job à la fois tant que la mesure n'a pas tranché EXE-01.
- Impact données (cadrage) : « Migration nécessaire : non ; EXE-01 peut ajouter un réglage, pas une colonne. »
- EXE-02 : « regroupement des paires d'un fichier dans un job, ou cache de géométrie ; retenu ou écarté sur mesure,
  l'écart consigné avec son motif » (REQUIREMENTS) ; règle de décision fixée **avant** la mesure, comme aux phases 8
  et 9 (`comparer.py`).
- COMP-01 (phase 11, mais à respecter dès maintenant) : `clashes.json`, le résumé et le rappel ne gagnent que des
  champs ; rien n'est retiré ni renommé.
- Détection dans un processus enfant (`detection_process = "child"`, défaut retenu en phase 8), moteur z-buffer et
  `render_workers = 12` (phase 9) : acquis, à ne pas défaire.
- Dossiers de mesure hors dépôt ; seuls des rapports anonymes (`docs/mesures/*.md|json`) sont commités.

### Choix laissés à Claude

- Forme exacte du réglage (`[execution]`), règle FIFO, traitement d'une capacité sans `memory_mb`.
- Mécanisme de la part de cœurs (nom de la variable, calcul).
- Format, clé, emplacement, invalidation, plafond et concurrence du cache de géométrie.
- Seuils des règles de décision EXE-01 et EXE-02 (à fixer avant la mesure).

### Idées reportées (hors périmètre)

- Regroupement maîtrisé des sujets ; droits par plugin, exécuteur `cli`, `plugin.yaml` ; verrous SQLite au repos
  (999.11) ; backlog 999.1 à 999.10 ; rendu GPU.
- Concurrence **par ressource** (`gui-session` = 1, `light` = N : cible d'ARCHITECTURE.md) : non exigée par EXE-01 ;
  recommandée en report (aucun plugin `gui-session` n'existe).
- Changement du pipeline de coordination (soumission en parallèle, `pairs[]`) : cycle 20 du pipeline, pas ce dépôt.

### Écart au conseil d'approche, à consigner

Le conseil (llm-council-2, § EXE-02) a écarté le cache disque sur la prémisse « l'arbre ne se nourrit que de
l'itérateur d'IfcOpenShell », et proposé `pairs[]` comme seul levier. Les prototypes de cette recherche réfutent
la prémisse (voir Motif 4). REQUIREMENTS laisse explicitement les deux options ouvertes. Ce n'est pas une
décision de l'auteur qui serait défaite : la recommandation suit la mesure, et l'écart est consigné ici et dans
le rapport de fin de phase.

<phase_requirements>
## Exigences de la phase

| ID | Description | Ce que la recherche apporte |
|----|-------------|-----------------------------|
| EXE-01 | Le runner exécute plusieurs jobs en parallèle, nombre maximal réglable dans `runner.toml`, sans dépasser la mémoire allouée ; le cœur reste sans dépendance au BIM | Points de blocage exacts (`store.py:371`, `Engine._cur`, `_unsettled`) ; `[execution]` validé par Pydantic ; admission FIFO par mémoire déclarée (somme des plafonds des Job ≤ budget : garantie par construction) ; réclamation par identifiant avec garde de comptage en SQL ; `Engine` multi-tâches ; `DESKGATE_CPU_SHARE` ; règle de mesure du nombre recommandé ; tests obligatoires rejoués à N tâches |
| EXE-02 | Un même fichier IFC n'est plus triangulé une fois par paire (regroupement ou cache) ; retenu ou écarté sur mesure, écart consigné | Faisabilité prouvée (arbre reconstruit depuis des tableaux, conflits identiques au bit près, 5 à 27 fois plus rapide) ; recoupements chiffrés du jeu (58 %, 75 %, 61 %) ; format, clé, concurrence et invalidation du cache ; `pairs[]` écarté avec motif ; règle fixe à 4 critères ; protocole des séries F, G et G2 |
</phase_requirements>

## Contraintes du projet (depuis CLAUDE.md)

- Français partout (documents, messages, journaux, sujets de commit) ; identifiants et champs JSON en anglais.
- Règle 1 : `src/deskgate/` n'importe jamais `deskgate_bim`, `ifcopenshell`, `ifcclash`, `bcf`, `deskgate_bcf`
  (`tests/architecture/test_import_boundaries.py`). `src/deskgate/core/` n'importe ni `sqlite3`, ni `subprocess`,
  ni `ctypes`, ni `fastapi`, etc. (noyau pur) : la fonction d'admission va dans `core/`, sans ces imports.
- Règle 2 : aucun `shell=True` (test AST sur `src`, `scripts/bench`, `plugins/bim/bench`, `plugins/bim/src`).
- Règle 3 : un plugin ne tourne jamais dans le processus du runner ; un Job Object **par tâche**, créé suspendu,
  assigné, repris ; breakaway interdit. Les enfants du plugin (détection, pool de rendu) restent dans ce Job.
- Règle 4 : tout chemin **reçu** (paramètres n8n) est converti et validé contre `allowed_roots`. Le dossier du
  cache vient des `settings` de la capacité (configuration de confiance), pas de n8n.
- Règle 5 : écoute sur `127.0.0.1`, jeton obligatoire sauf `/health`.
- Règle 6 : secrets jamais dans les journaux ; la `resumeUrl` (paramètre `signature`) masquée partout. Environnement
  des sous-processus en **liste blanche** (`core/env.py`) : toute variable nouvelle passe par `extra`.
- Règle 8 : déterminisme : un plugin de calcul donne les mêmes sorties pour les mêmes entrées (cache chaud ou froid
  compris).
- Règle 9 et 10 : MIT ; aucun code GPL/AGPL ; IfcOpenShell (LGPL-3) comme bibliothèque.
- Pile : Python ≥ 3.11, `uv`, FastAPI/Uvicorn, SQLite WAL (un écrivain logique, `BEGIN IMMEDIATE`), `ctypes` pour les
  Job Objects ; pas d'ORM, pas d'Alembic ; migrations par `PRAGMA user_version` (aucune prévue ici).
- Tests obligatoires (à garder verts **avec plusieurs tâches en parallèle**) : refus de chemin hors racine (`..`,
  lien, jonction), arrêt de l'arbre de processus au délai, `running` → `interrupted` au redémarrage, masquage de
  la signature, refus d'un jeton sans droit. Chaque exécuteur a des tests avec de vrais sous-processus Windows.
- Commits : `type(scope): sujet` ≤ 72 caractères, sujet en français ; `.arthemis/**` jamais mêlé au code ni à
  `.planning/`. `.planning/` n'est écrit que par les commandes GSD et gsd-tools.
- Skill de projet `gsd-file-manuelle` : toute intervention humaine est classée au plan (B1/B2/B3 ou différable). Ici :
  la mesure de fin de phase est **automatique** (aucune main humaine) ; une recette différable possible : un job réel
  depuis n8n avec `max_parallel_jobs = 2` (constat, pas une valeur consommée).

## Pile retenue

Aucune dépendance nouvelle. Tout repose sur ce qui est déjà verrouillé (`uv.lock`).

| Élément | Version | Rôle dans la phase | Vérifié |
|---|---|---|---|
| Python | 3.14.4 (dev), plancher 3.11 | `hashlib.file_digest` (3.11+), `os.rename` atomique de dossiers | exécuté |
| SQLite (stdlib) | WAL, `BEGIN IMMEDIATE`, `RETURNING` | réclamation par identifiant avec garde de comptage | code lu |
| Pydantic | 2.14 | `ExecutionConfig` + `model_validator` sur `RunnerConfig` | code lu |
| `ctypes` (jobobject.py) | stdlib | un Job par tâche, inchangé | code lu |
| IfcOpenShell | 0.9.0.post1 (épinglé) | `ifcopenshell_wrapper.triangulation`, `element`, `triangulation_element`, `matrix4`, `geom.tree(backend="opencascade.trianglebvh")` | prototypes exécutés |
| numpy | 2.5.4 (env bim) | transformation local → monde, tableaux du cache, `np.load(mmap_mode="r")` | exécuté |

### Écartés ou non nécessaires

| Écarté | Motif |
|---|---|
| `pairs[]` (plusieurs paires dans un job) | Change le contrat (params, résumé, rappel, plusieurs `clashes.json`) : COMP-01, pipeline à modifier (cycle 20). Sérialise le travail (contraire d'EXE-01). L'arbre de l'union des sélections dépasserait le pic actuel (6,2 Gio pour 34 628 éléments, union ≥ cette sélection, plus B). Seul gain propre restant : l'ouverture (≈ 19 s par paire, 9 % du temps), consigné comme écart résiduel |
| Sérialiseur RocksDB / réglage `cache-shapes` d'IfcOpenShell | `cache-shapes` vaut `False` par défaut et n'est pas documenté pour l'itérateur Python ; `RocksDbSerializer` sert au format de document `.ifcrdb`, sans lecture vers un `triangulation_element` : non vérifié, API instable ; le cache maison sur tableaux est vérifié au bit près |
| Stocker les sommets en local + matrice | `matrix4` n'accepte qu'un `Eigen::Matrix4d` depuis SWIG (refusé depuis une liste Python, essayé) ; on stocke donc les sommets **monde** float64 calculés par numpy, avec une matrice identité : conflits identiques au bit près (mesuré) |
| Sommets en float32 dans le cache de détection | Change les distances et les points de conflit ; seul float64 garantit l'identité |
| Dériver les maillages de rendu du cache de détection | `use-world-coords` maille autrement : sur 1 500 éléments, 5 n'ont pas la même topologie, 654 diffèrent après passage en float32 relatif (écart ≤ 4,7e-10 m). Les PNG changeraient. D'où un second usage `render` à réglages `use-world-coords` |
| Admission dynamique par mémoire physique libre | Non déterministe, non testable, contraire au conseil (« budget de `runner.toml` »). Au plus un avertissement de `deskgate doctor` si le budget dépasse la RAM physique |
| Affinité CPU ou plafond de taux CPU du Job | Rigide (un job seul ne profite pas des cœurs libres) ; la part de cœurs par variable suffit |
| `PYTHON_CPU_COUNT` seul | Vérifié : fonctionne en 3.13+, **ignoré** en 3.11/3.12 et sous `-I`/`-E`. Variable Deskgate explicite à la place |
| Colonne `memory_mb` dans `jobs` | Interdit par le cadrage (aucune migration) et inutile : l'`Engine` est l'unique lanceur, il connaît les tâches en cours |

## Motifs d'architecture

### Structure recommandée

```
src/deskgate/
├── core/config.py          # + ExecutionConfig, validation croisée budget / memory_mb
├── core/admission.py       # NOUVEAU, pur : admissible(), cpu_share()
├── store.py                # peek_next() + claim_job(id, max_running) ; claim_next conservé ou retiré
├── engine.py               # _running: dict[str, _Running], _unsettled: list, stop() tue tous les Job
├── supervisor.py           # inchangé sur le fond (recover_interrupted couvre déjà N lignes)
└── runner.example.toml     # + [execution] commenté
plugins/bim/src/deskgate_bim/
├── geomcache.py            # NOUVEAU : clé, segments, écrivain, lecteur memmap, éviction (sans import du cœur)
├── clash.py                # DeskgateClasher : hits du cache -> arbre ; misses -> itérateur + écriture
├── triangulate.py          # triangulate_batch : hits du cache "render" -> MeshStoreWriter ; misses -> itérateur
└── renderpool.py           # resolve_workers borné par DESKGATE_CPU_SHARE
scripts/bench/
├── parallele.py            # NOUVEAU : runner réel, 4 paires soumises ensemble, N = 1, 2, 4 ; règle EXE-01
└── comparer.py             # + règle fixe EXE-02 (--cache témoin:essai)
```

### Motif 1 : réglage `[execution]` (EXE-01)

```python
# core/config.py : même style que CallbackConfig (Strict, messages français sans valeur)
class ExecutionConfig(Strict):
    max_parallel_jobs: int = Field(default=1, ge=1, le=16)
    memory_budget_mb: int | None = Field(default=None, ge=16)

class RunnerConfig(Strict):
    ...
    execution: ExecutionConfig = ExecutionConfig()

    @model_validator(mode="after")
    def _budget(self) -> RunnerConfig:
        ex = self.execution
        if ex.max_parallel_jobs == 1:
            return self                      # comportement v0.1 inchangé, budget facultatif
        if ex.memory_budget_mb is None:
            raise PydanticCustomError("budget_missing",
                "execution.memory_budget_mb est obligatoire quand max_parallel_jobs > 1")
        for cap_id, cap in self.capabilities.items():
            if cap.memory_mb is None:
                raise PydanticCustomError("memory_mb_missing",
                    "capabilities.{cap} : memory_mb est obligatoire quand max_parallel_jobs > 1",
                    {"cap": cap_id})
            if cap.memory_mb > ex.memory_budget_mb:
                raise PydanticCustomError("memory_mb_over_budget",
                    "capabilities.{cap} : memory_mb dépasse execution.memory_budget_mb",
                    {"cap": cap_id})
        return self
```

Pourquoi obliger `memory_mb` en mode parallèle : c'est la seule façon de **garantir** « sans dépasser la mémoire
allouée ». Chaque Job est plafonné en dur par `JOB_OBJECT_LIMIT_JOB_MEMORY` ; la somme des plafonds admis reste
≤ budget, donc la mémoire engagée de toutes les tâches ≤ budget, par construction. Une capacité sans plafond
rendrait la garantie fausse. Le refus au chargement est simple, et le message cite la clé sans la valeur
(convention de `_format_errors`). Si `memory_mb > budget`, la tâche ne serait jamais admissible : la file serait
bloquée pour toujours, d'où le refus au chargement.

### Motif 2 : admission pure, FIFO strict (EXE-01)

```python
# core/admission.py : noyau pur, testé en unit
def admissible(running_mb: Sequence[int | None], candidate_mb: int | None,
               max_parallel: int, budget_mb: int | None) -> bool:
    if len(running_mb) >= max_parallel:
        return False
    if budget_mb is None:            # max_parallel == 1 (validé au chargement)
        return True
    used = sum(m or 0 for m in running_mb)
    return used + (candidate_mb or 0) <= budget_mb

def cpu_share(cpu_count: int | None, max_parallel: int) -> int:
    return max(1, (cpu_count or 1) // max_parallel)
```

- **FIFO strict** : si la plus ancienne tâche `queued` ne tient pas, on attend ; on ne lance pas une tâche plus
  récente à sa place. C'est simple, sans famine, et conforme à l'ordre de soumission. Avec un même `memory_mb`
  par capacité (cas réel : `ifc.clash` seul), c'est aussi optimal.
- Capacité absente de la config (retirée pendant que la tâche attendait) : admissible, elle échoue aussitôt en
  `spawn_failed` (comportement actuel) ; sinon elle bloquerait la file.

### Motif 3 : réclamation par identifiant et Engine multi-tâches (EXE-01)

```python
# store.py : une seule transaction BEGIN IMMEDIATE ; l'Engine reste l'unique lanceur
def peek_next(conn) -> tuple[str, str] | None:
    row = conn.execute("SELECT id, capability FROM jobs WHERE status='queued' ORDER BY seq LIMIT 1").fetchone()
    return None if row is None else (row["id"], row["capability"])

def claim_job(conn, job_id: str, max_running: int, now=None) -> JobRow | None:
    with tx(conn):
        rows = conn.execute(
            "UPDATE jobs SET status='running', started_at=? WHERE id=? AND status='queued' "
            "AND (SELECT count(*) FROM jobs WHERE status='running') < ? RETURNING *",
            (iso(moment), job_id, max_running)).fetchall()
        ...  # audit job.started dans la même transaction (inchangé)
```

Boucle de `tick()` : (1) régler tous les verdicts différés ; (2) tant qu'il y a de la place, regarder la tête de
file, tester `admissible`, réclamer cette tête et la lancer ; s'arrêter dès qu'elle ne tient pas. Une réclamation
qui rend `None` (annulée entre-temps) fait regarder la tête suivante. (3) Observer **chaque** tâche en cours.

- La garde `count(*) < ?` en SQL garde l'invariant même si un ancien thread `engine` bloqué (non joint par le
  superviseur après `stop(timeout=5)`) réclamait encore. C'est le même niveau de protection que l'actuel
  `NOT EXISTS`.
- `_cur` devient `_running: dict[str, _Running]` (ordre d'insertion = ordre de lancement). `_unsettled` devient une
  liste. `running_job_id` devient `running_job_ids` ; garder une propriété de compatibilité ou adapter les
  tests et `tests/_support/serve_with_fault.py`.
- Isolation par tâche : une exception pendant l'observation de la tâche X conclut X en `engine_error` et ne touche
  pas les autres. Seule une erreur d'infrastructure (`OperationalError`, conclusion impossible) remonte au
  superviseur, qui tue **tous** les Job (`stop()`) puis recouvre toutes les lignes `running` (déjà le cas).
- `stop()` : `terminate` + `wait(2.0)` + `close` pour chaque tâche. `KILL_ON_JOB_CLOSE` garantit la mort de tous
  les arbres si le runner meurt.
- Part de cœurs : `LaunchSpec.env` reçoit `DESKGATE_CPU_SHARE = cpu_share(os.cpu_count(), max_parallel_jobs)` par
  `build_env(base, extra)` (liste blanche respectée). Une part **statique** par `max_parallel_jobs` est
  prévisible. Les sorties du plugin ne dépendent pas du nombre de processus (prouvé en phase 9 pour le rendu,
  en phase 8 pour l'itérateur). Elle vaut 24 pour N = 1 (comportement actuel : `render_workers` = 12), 12 pour
  N = 2 (11 processus de rendu) et 6 pour N = 4 (5 processus).

### Motif 4 : arbre de détection nourri par le cache (EXE-02, vérifié)

```python
# Source : prototype exécuté sur les maquettes réelles (dossier temporaire de session, hors dépôt).
# API : ifcopenshell_wrapper.pyi 0.9.0.post1 (triangulation, element, triangulation_element, matrix4)
import ifcopenshell.ifcopenshell_wrapper as W
settings = ifcopenshell.geom.settings()          # mêmes réglages que ifcclash.Clasher.geom_settings
ident = W.matrix4()                              # identité : les sommets sont déjà en coordonnées monde
tree = ifcopenshell.geom.tree(backend="opencascade.trianglebvh")
for step_id, parent_id, guid, name, typ, ctx, verts_world_f64, faces_i32 in cache_entries:
    product = ifc_file.by_id(step_id)            # entity_instance vivante : l'IFC reste ouvert
    nf = len(faces_i32) // 3
    tri = W.triangulation(settings, product.is_a(), str(step_id), verts_world_f64.tolist(),
                          faces_i32.tolist(), [], [], [], [-1] * nf, [], [0] * nf, [])
    el = W.element(settings, step_id, parent_id, name, typ, guid, ctx, ident, product)
    tree.add_element(W.triangulation_element(el, tri))
# clash_intersection_many / clash_clearance_many inchangés : mêmes résultats au bit près
```

À l'écriture (itérateur, cache froid) : `M = np.array(shape.transformation.matrix).reshape(4, 4).T` puis
`v_world = v_local @ M[:3, :3].T + M[:3, 3]` en float64, faces `faces_buffer` en int32, et `id`, `parent_id`,
`guid`, `name`, `type`, `context` de la forme. L'extraction coûte 0,4 s pour 14 967 éléments.

Mesures (env bim py314, 4 threads, maquettes du jeu de référence) :

| Côté | Éléments | Itérateur → arbre | Écriture du cache | Taille | Arbre depuis le cache | Conflits (auto-détection) |
|---|---|---|---|---|---|---|
| B (48,7 Mio) | 8 070 | 26,86 s | 0,07 s | 33,7 Mio | **1,01 s** | 1 657 = 1 657, identiques au bit près |
| A, sélection paire 1 (507 Mio) | 14 967 | 26,82 s | 1,51 s | 211,7 Mio | **5,20 s** | 2 805 = 2 805, identiques au bit près |

Ordre d'insertion mélangé ou trié : mêmes conflits (multiensemble identique). L'**ordre brut** des résultats
change, d'où le Piège 3.

### Motif 5 : cache de géométrie par fichier, segments immuables (EXE-02)

- **Clé** : `sha256(contenu du fichier)` via `hashlib.file_digest` (0,29 s pour 507 Mio, avant l'ouverture : le
  fichier est alors en cache système pour `ifcopenshell.open`), combinée à `ifcopenshell.version`, au JSON trié
  des réglages de géométrie, à l'usage (`detect` ou `render`) et à `FORMAT_VERSION`. Jamais mtime ni chemin : le
  même fichier copié ailleurs donne un succès, un fichier modifié donne une autre clé. L'invalidation est donc
  automatique.
- **Disposition** : `<racine>/v1/<clé>/seg-<uuid>/` avec `verts.npy` (float64, n×3), `faces.npy` (int32, m×3),
  `index.npy` (structuré : `step_id`, `guid S22`, `parent_id`, `v_start`, `v_count`, `f_start`, `f_count` ;
  `v_count = -1` = « l'itérateur n'a rien rendu », négatif mis en cache), `meta.jsonl` (name, type, context) et
  `manifest.json` écrit en dernier. Le segment est écrit dans `tmp-<uuid>/`, `fsync`, puis `os.rename(tmp, seg)`.
  Le lecteur ne lit que les `seg-*` dotés d'un manifeste valide.
- **Concurrence entre jobs parallèles** : aucun verrou. Deux jobs froids sur le même fichier écrivent chacun leur
  segment ; les doublons sont inoffensifs, car le maillage d'un élément ne dépend ni de l'`include` ni du nombre
  de threads (vérifié en phase 8). Le lecteur prend la première entrée dans l'ordre trié des segments. Le
  renommage d'un dossier neuf à nom unique n'entre jamais en collision.
- **Lecture** : `np.load(..., mmap_mode="r")` : pages adossées au fichier, non comptées dans la mémoire engagée du
  Job. Conversion `tolist()` par élément (0,62 s pour 14 967). Toute erreur de lecture (segment tronqué, manifeste
  absent, GUID différent de `by_id(step_id).GlobalId`) = absence d'entrée, jamais d'exception vers le job.
- **Écriture** : seulement pour les éléments absents du cache, au fil de l'itérateur, dans un écrivain au fil de
  l'eau (modèle `MeshStoreWriter`). Une erreur d'écriture arrête l'écriture sans arrêter la détection.
- **Éviction** : `geometry_cache_max_mb` (défaut proposé 8 192). Après la détection, si la taille dépasse le
  plafond, suppression des clés les moins récemment utilisées (date d'un fichier `last_used` touché à chaque
  lecture). Les clés touchées depuis moins d'une heure et la clé du job courant sont exclues ; les `tmp-*` de
  plus d'une heure (écrivain mort) sont supprimés. Sous Windows, un fichier ouvert en memmap par un autre job ne
  peut pas être supprimé (`PermissionError`) : on l'ignore et on passe.
- **Emplacement** : réglage de capacité `geometry_cache_dir`, chemin absolu. Défaut proposé :
  `<parent du dossier de tâche>/_cache/geometrie`, c'est-à-dire sous `work_root`, local et sous une racine
  autorisée. Pas `%LOCALAPPDATA%` : le plugin ne connaît pas `DESKGATE_HOME`, et l'application Claude
  (MSIX) virtualise ce dossier pendant les tests et les mesures. Le bench passe toujours `--setting
  geometry_cache_dir=<dossier de série>`.
- **Réglages** : `geometry_cache` (bool ; défaut `false` pendant le développement, basculé par la décision mesurée,
  comme `detection_process` en phase 8), `geometry_cache_dir`, `geometry_cache_max_mb`. Ils sont validés dans
  `clash.read_settings` (`invalid_settings`) et ne portent ni commande ni chemin reçu de n8n.
- **Compteurs additifs** (COMP-01) : `geometry_cache_hits_a|b`, `geometry_cache_misses_a|b`,
  `geometry_cache_bytes_written`, `geometry_cache_errors`, `render_cache_hits`, `render_cache_misses` ; étape
  `geometry_cache_key` (empreinte). Les étapes `triangulate_a`/`triangulate_b`/`triangulate_conflicts` gardent
  leur nom et leurs frontières : comparables avec la série E.

### Motif 6 : usage `render` pour `triangulate_conflicts`

`triangulate_batch` (réglages `use-world-coords`) cherche d'abord chaque GUID voulu dans le cache `render` du
fichier, dans l'ordre des fichiers : la règle « premier fichier gagnant » est conservée. Les succès passent tels
quels à `MeshStoreWriter.add(guid, verts_f64, faces)` ; ce sont les mêmes octets float64 que l'itérateur, donc
le même magasin float32 et les **mêmes PNG**. Les absences passent par l'itérateur actuel, puis sont ajoutées au
cache. Le budget d'images (`deadline`) reste vérifié après chaque élément.

### Anti-motifs

- **Lancer une tâche plus récente quand la tête ne tient pas** : famine des gros jobs, ordre imprévisible pour n8n.
- **Lire `memory_mb` en base** : impose une migration interdite par le cadrage ; l'Engine a l'information.
- **Une connexion SQLite partagée entre threads** : interdit (`store.py`, une connexion par thread).
- **Verrou fichier global sur le cache** : inutile (segments immuables), et un verrou orphelin bloquerait les jobs.
- **Faire confiance à mtime/taille pour la clé** : une copie garde mtime ; le SHA-256 coûte 0,3 s.
- **Écrire le cache dans le dossier de tâche** : le cache doit survivre au job, sinon aucun gain entre paires.
- **Passer le cache de détection au rendu** : PNG modifiés (Motif 6).

## Ne pas réinventer

| Problème | Ne pas construire | Utiliser | Pourquoi |
|---|---|---|---|
| Plafond mémoire par tâche | un surveillant qui tue au-dessus d'un seuil | `JOB_OBJECT_LIMIT_JOB_MEMORY` (déjà là) + admission par plafonds | Garantie noyau, déjà testée (`memory_limit`) |
| Arbre de processus d'une tâche | `psutil.children` | Job Object par tâche (déjà là) | Rate les orphelins (vérifié au cycle 1) |
| Échantillonnage mémoire machine pour le bench | nouveau code | `run_in_job.py` (`GlobalMemoryStatusEx`, `commit_sum_mb`, `avail_mb`) | Déjà en place et testé |
| Comparaison des sorties | nouveau diff | `scripts/bench/sorties.py` (étiquettes, comptes, PNG) | Anonyme, déjà utilisé en phases 8 et 9 |
| Règles fixes et rapports | rapports ad hoc | `comparer.py`, `rapport.py`, `anonymat.py` | Refus d'écrire un terme interdit (code 3), garde `test_mesures_anonymes.py` |
| Écriture au fil de l'eau de tableaux | sérialiseur maison | modèle `MeshStoreWriter` (en-tête `.npy` réécrit à la fermeture) | Format déjà éprouvé, memmap en lecture |
| Faux serveur n8n pour le bench | — | `http.server` stdlib dans un thread (modèle `tests/_support/fake_n8n.py`), sans importer `tests/` depuis `scripts/` | Rappels réels du runner, sans Docker |

**Point clé :** la garantie mémoire d'EXE-01 vient du noyau Windows (plafond dur par Job) et d'une inégalité
vérifiée avant chaque lancement. Aucun relevé de mémoire en temps réel n'est nécessaire, ni souhaitable : il
serait non déterministe et non testable.

## Pièges

### Piège 1 : le pipeline de coordination soumet en série
**Ce qui arrive :** EXE-01 livré, mais aucun gain constaté sur un run réel.
**Cause :** le workflow principal appelle le sous-workflow de paire avec `waitForSubWorkflow: true` dans une boucle
« prochaine paire ». Une seule tâche est en file à la fois.
**Éviter :** mesurer EXE-01 par soumission simultanée (bench `parallele.py`) ; consigner dans le rapport que le gain
réel attend la soumission en parallèle côté pipeline (todo pour son cycle 20). EXE-02 profite déjà au pipeline série.

### Piège 2 : références `fichier:ligne` d'ARCHITECTURE.md verrouillées par test
**Ce qui arrive :** `tests/unit/test_architecture_doc.py` échoue après la modification de `store.py` ou d'`engine.py`.
**Cause :** la section livrée cite `src/deskgate/store.py:371` (`NOT EXISTS …`) et l'ancre doit exister à la ligne
citée. La phrase « Une seule tâche running à la fois » devient fausse.
**Éviter :** une tâche de documentation dans le même plan que le changement de `store.py`/`engine.py` : mettre à
jour la section livrée (concurrence réglable), les références et `ABSENTS_V01`. La « part de cœurs par variable
d'environnement » est aujourd'hui marquée absente : le motif `threads` + `variables d'environnement` doit sortir
de la liste des absents si elle est livrée.

### Piège 3 : dédoublonnage « premier vu » de `prepare` sensible à l'ordre
**Ce qui arrive :** `clashes.json` différent entre cache chaud et froid sur un cas particulier.
**Cause :** `grouping.prepare` garde la première occurrence d'une paire non ordonnée (`frozenset`), puis arrondit
et trie. L'ordre brut des résultats de l'arbre dépend de l'ordre d'insertion (vérifié : multiensemble identique,
ordre brut différent). Un doublon inverse (a,b)/(b,a) avec des p1/p2 différents ferait gagner l'un ou l'autre.
Aucun doublon inverse n'a été vu sur B×B (0 sur 1 657), mais c'est possible avec deux sélections qui se
recouvrent dans le même fichier. Le défaut existe déjà, latent, avec l'itérateur à 4 threads.
**Éviter :** rendre le choix canonique entre doublons, par exemple le plus petit selon `sort_key`, et le tester
sur une scène synthétique « même fichier, sélections qui se recouvrent », avec l'arbre construit dans deux
ordres.

### Piège 4 : jobs parallèles froids sur le même fichier
**Ce qui arrive :** la série parallèle ne profite pas du cache.
**Cause :** deux jobs lancés ensemble trouvent le cache vide et triangulent tous deux.
**Éviter :** c'est attendu et sans danger (doublons inoffensifs). Mesurer chaque scénario N à cache vide au départ
pour comparer à armes égales, et le dire dans le rapport.

### Piège 5 : mémoire physique de la machine plus petite que le budget
**Ce qui arrive :** avec N = 4 et un budget de 32 Gio, la machine pagine, et le makespan s'allonge au lieu de
baisser.
**Cause :** le plafond d'un Job porte sur la mémoire engagée, pas sur la mémoire physique. Au départ de la
série E, 12,5 Gio seulement étaient libres sur 32 Gio (Docker/WSL), et les pics par paire vont de 3,7 à 6,2 Gio.
**Éviter :** critère « mémoire physique disponible minimale ≥ 1 024 Mio » dans la règle EXE-01 ; scénario N = 4 en
dernier ; aucune autre suite pendant la mesure ; `deskgate doctor` avertit si `memory_budget_mb` dépasse la RAM
physique. Documenter : régler le budget sous la RAM réellement libre en usage normal.

### Piège 6 : la part de cœurs ignorée par le plugin
**Ce qui arrive :** 2 jobs × 12 processus de rendu + 2 × 4 threads d'itérateur, sur 24 cœurs : surcharge pendant les
images.
**Éviter :** `renderpool.resolve_workers(requested, cpu)` et `clash.resolve_threads` prennent
`min(…, DESKGATE_CPU_SHARE)` quand la variable est présente. Le pool `spawn` et l'enfant de détection héritent de
l'environnement (`child_env(os.environ)`). Les tests de déterminisme en fonction du nombre de processus existent
déjà (phase 9).

### Piège 7 : `-I` et variables `PYTHON*`
**Ce qui arrive :** un réglage par `PYTHON_CPU_COUNT` n'a aucun effet.
**Cause :** vérifié : `python -I` ignore `PYTHON_CPU_COUNT`, et la variable n'existe pas avant 3.13.
**Éviter :** variable `DESKGATE_CPU_SHARE` lue explicitement par le plugin.

### Piège 8 : dossier du cache dans un dossier de run du bench
**Ce qui arrive :** série G sans aucun succès de cache.
**Cause :** le défaut `<parent du dossier de tâche>/_cache` vaut, sous `run_in_job.py`, le dossier du run, qui est
neuf à chaque paire.
**Éviter :** toujours `--setting geometry_cache_dir=<serie-g>/cache` (un dossier par série, vide au départ).

### Piège 9 : écriture du cache depuis un processus lancé par l'app Claude (MSIX)
**Ce qui arrive :** le cache semble vide d'un run à l'autre, ou se trouve à un autre endroit.
**Cause :** virtualisation de `%LOCALAPPDATA%` pour les processus de l'app (décision de la phase 5).
**Éviter :** le cache n'est jamais sous `%LOCALAPPDATA%` par défaut ; mesures et tests passent un dossier sous
`C:\BIM\…` ou `tmp_path`.

### Piège 10 : verdicts différés multiples
**Ce qui arrive :** une erreur `OperationalError` à la conclusion de deux tâches dans le même tour perd un verdict.
**Cause :** `_unsettled` ne garde qu'un verdict.
**Éviter :** une liste ; `tick()` règle toute la liste avant toute réclamation ; test fs avec une connexion qui
échoue sur deux `finish` consécutifs.

### Piège 11 : anonymat
**Ce qui arrive :** un rapport de la phase 10 refusé (code 3) ou un nom de fichier commité.
**Éviter :** fichiers désignés F1/F2 et tailles seulement ; `jeu.json` jamais copié ni modifié ; les clés du cache
(empreintes) n'apparaissent pas dans les rapports.

## Exemples de code vérifiés

### Réclamation et admission dans `tick()`

```python
# Esquisse ; noms à ajuster. L'Engine est le seul à réclamer : pas de concurrence entre réclamants.
def _fill(self, conn: store.Connection) -> None:
    ex = self._config.execution
    while len(self._running) < ex.max_parallel_jobs:
        head = store.peek_next(conn)
        if head is None:
            return
        job_id, cap_id = head
        cap = self._config.capabilities.get(cap_id)
        need = cap.memory_mb if cap is not None else None
        running = [r.memory_mb for r in self._running.values()]
        if cap is not None and not admissible(running, need, ex.max_parallel_jobs, ex.memory_budget_mb):
            return                                   # FIFO strict : la tête attend
        row = store.claim_job(conn, job_id, ex.max_parallel_jobs, self._wall())
        if row is not None:
            self._launch(conn, row)                  # ajoute à self._running si le lancement réussit
```

### Publication atomique d'un segment de cache

```python
# Source : sémantique de os.rename (Windows : MoveFileExW sans écrasement) ; fsync avant publication.
tmp = key_dir / f"tmp-{uuid.uuid4().hex}"
tmp.mkdir(parents=True)
... # écrire verts.npy, faces.npy, index.npy, meta.jsonl, puis manifest.json ; fsync chacun
os.rename(tmp, key_dir / f"seg-{uuid.uuid4().hex}")  # nom unique : jamais de collision
```

## État de l'art (mesures de ce PC)

Série E (phase 9, 4 paires, 841 s au total), par étape et sommée sur les 4 paires :

| Étape | Somme (s) | Part | Effet attendu |
|---|---|---|---|
| `open` | 75,2 | 9 % | inchangé (écart résiduel, motif : `pairs[]` écarté) |
| `triangulate_a` + `triangulate_b` | 384,1 | 46 % | cache `detect` : ≈ coût de l'union une fois (≈ 166 + 28 s) + reconstruction (≈ 20 s) |
| `triangulate_conflicts` | 188,5 | 22 % | cache `render` : 61 % des maillages déjà vus ; paire 4 : 0 nouveau |
| `images` | 129,5 | 15 % | inchangé (part de cœurs seulement en parallèle) |
| `bcf_write` | 45,7 | 5 % | inchangé (phase 11) |

Estimation, cache froid au départ, ordre 1 → 4 : étapes de géométrie ≈ 320 s au lieu de 573 s (−44 %), total
≈ 590 s au lieu de 841 s (−30 %). Cache chaud (second passage) : total ≈ 430 s (−49 %). Ce sont des
estimations, à remplacer par la mesure.

## Règle de décision EXE-02, à fixer avant la mesure (dans `comparer.py`)

Séries comparées : **F** (témoin, `geometry_cache=false`) et **G** (essai, `geometry_cache=true`, dossier du cache
vide au départ, paires dans l'ordre du jeu). Mêmes réglages sinon (`group_radius=0`, `detection_process=child`,
`render_engine=zbuffer`, `memory_mb 8192`, délai 3 600 s). Quatre critères, évalués dans l'ordre :

1. **Sorties identiques** entre G et F pour chaque paire : `clashes.json`, `bcf-input.json` et PNG identiques
   octet pour octet (`sorties.py`).
2. **Gain** : somme sur les 4 paires de `triangulate_a + triangulate_b + triangulate_conflicts +
   geometry_cache_key` dans G ≤ **80 %** de la même somme dans F.
3. **Surcoût à froid** : pour la première paire de G (cache vide), ces mêmes étapes ≤ F × 1,05 + 2 s.
4. **Mémoire** : pic du Job de chaque paire de G ≤ celui de F + 256 Mio, et sous `memory_mb`.

Retenu si les quatre tiennent, et `geometry_cache` passe alors à `true` par défaut, verrouillé par test comme
`detection_process` et `render_engine`. Sinon écarté, avec pour motif le premier critère en défaut. Une valeur
absente donne « indéterminé ». Information complémentaire, hors règle : série **G2** (second passage sur le cache
chaud de G), qui montre le gain plafond.

Si le critère 1 échoue pour le seul usage `render`, l'usage `detect` peut être retenu seul. La règle peut porter
deux verdicts, un par usage, avec le critère 2 calculé sur les étapes de chaque usage. Décision à figer dans le
plan avant la mesure.

## Règle du nombre de tâches en parallèle (EXE-01), à fixer avant la mesure (dans `parallele.py`)

Scénarios P1, P2, P4 : runner réel (`deskgate serve`, `DESKGATE_HOME` et `DESKGATE_INSTANCE_NAME` de bench, port
libre, jeton de bench), capacité `ifc.clash` (`memory_mb = 8192`), `max_parallel_jobs = N`,
`memory_budget_mb = N × 8192`. Le cache suit la décision EXE-02, vide au départ de chaque scénario. Les 4 paires
sont soumises **ensemble** (POST `/jobs`), avec un récepteur de rappels local. Le bench relève :
- le makespan (première soumission → dernier rappel) et la durée de chaque tâche ;
- les statuts, le pic du Job de chaque tâche (`summary.timings`) ;
- la mémoire de la machine à 2 Hz : `commit` total moins sa valeur de départ, et la mémoire physique disponible.

Un N est **valide** si :
- les 4 tâches réussissent, sans `memory_limit` ;
- `clashes.json` est identique à P1 pour chaque paire ;
- la hausse de la mémoire engagée de la machine reste ≤ `memory_budget_mb` ;
- la mémoire physique disponible ne descend jamais sous 1 024 Mio.

Nombre recommandé : le plus petit N valide dont le makespan est ≤ 1,10 × le meilleur makespan valide. Le défaut
du code **reste 1** (H4, retour arrière sûr sur une machine inconnue). La valeur recommandée va dans le rapport,
dans le commentaire de `runner.example.toml` et dans la configuration de l'auteur. H4 est alors clos.

## Mesure de fin de phase

Ordre conseillé, aucune autre suite de tests pendant la mesure, dossiers hors dépôt (par exemple sous
`C:\BIM\recherche-10\`), `jeu.json` et `interdits.txt` copiés depuis la série E :

```
# série F : témoin, cache désactivé (code de la phase 10)
uv run python scripts/bench/campagne.py mesurer --out <serie-f> --python <python du plugin bim> \
    --bcf-exe <deskgate-bcf.exe> --memory-mb 8192 --timeout-s 3600 --passes 1 --budget-h 1 \
    --param group_radius=0 --setting detection_process=child --setting render_engine=zbuffer \
    --setting geometry_cache=false
# série G : cache activé, dossier vide au départ, paires dans l'ordre du jeu
uv run python scripts/bench/campagne.py mesurer --out <serie-g> ... --setting geometry_cache=true \
    --setting geometry_cache_dir=<serie-g>/cache
# série G2 : même dossier de cache, second passage (gain plafond, information)
uv run python scripts/bench/campagne.py mesurer --out <serie-g2> ... --setting geometry_cache=true \
    --setting geometry_cache_dir=<serie-g>/cache
uv run python scripts/bench/rapport.py --out <serie-f|g|g2> --dest docs/mesures/phase-10-serie-<f|g|g2> ...
uv run python scripts/bench/sorties.py --comparer serie-f=<serie-f> serie-g=<serie-g> \
    --comparer serie-f=<serie-f> serie-g2=<serie-g2> --dest docs/mesures/phase-10-sorties ...
uv run python scripts/bench/comparer.py --avant docs/mesures/phase-9-serie-e.json \
    --apres serie-f=docs/mesures/phase-10-serie-f.json --apres serie-g=docs/mesures/phase-10-serie-g.json \
    --cache serie-f:serie-g --sorties docs/mesures/phase-10-sorties.json \
    --dest docs/mesures/phase-10-vs-phase-9 ...
# scénarios parallèles (après la décision EXE-02)
uv run python scripts/bench/parallele.py --jeu <serie-g>/jeu.json --out <parallele> --python <python du plugin bim> \
    --bcf-exe <deskgate-bcf.exe> --n 1,2,4 --memory-mb 8192 --dest docs/mesures/phase-10-parallele ...
```

Durée estimée : 3 séries × ≈ 10 à 14 min, plus 3 scénarios parallèles × ≈ 6 à 14 min ; environ 1 h 15 à 1 h 45.
La série F re-mesure le témoin sur le même code et dans la même session, au lieu de comparer à la série E,
mesurée avant les changements du cœur.

## Disponibilité de l'environnement

| Dépendance | Requise par | Disponible | Version | Repli |
|---|---|---|---|---|
| Python (dev, `.venv`) | runner, tests | ✓ | 3.14.4 | — |
| uv | environnements, commandes | ✓ | 0.12.17 | — |
| Env plugin bim (`.cache/plugin-envs/py314/bim`) | prototypes, mesure | ✓ | IfcOpenShell 0.9.0.post1, numpy 2.5.4 | — |
| Env plugin bcf (`deskgate-bcf.exe`) | mesure (BCF) | ✓ | — | — |
| Jeu de référence (2 fichiers, 4 paires) | mesure | ✓ | F1 507,2 Mio, F2 48,7 Mio | — |
| RAM | scénarios parallèles | ✓ partiel | 32 Gio, ≈ 12 Gio libres mesurés | critère « ≥ 1 024 Mio disponibles » ; N = 4 en dernier |
| Disque C: | cache (≈ 0,6 à 1 Gio par série) | ✓ | 655 Gio libres | — |
| Cœurs logiques | part de cœurs | ✓ | 24 | — |
| Runner de production (tâche du Planificateur) | — | en cours d'exécution | — | bench avec `DESKGATE_INSTANCE_NAME`, `DESKGATE_HOME` et port distincts |
| n8n / Docker | — | non nécessaires | — | récepteur de rappels local du bench |

Aucune dépendance manquante bloquante.

## Architecture de validation

### Cadre de test

| Propriété | Valeur |
|---|---|
| Framework | pytest 9.1 (`--strict-markers`, `--import-mode=importlib`), marqueurs `unit`, `fs`, `proc`, `e2e`, `bim` |
| Config | `pyproject.toml` (`[tool.pytest.ini_options]`) |
| Commande rapide | `uv run pytest tests/unit tests/architecture tests/fs/test_engine_tick.py tests/fs/test_store_queue.py plugins/bim/tests/test_geomcache.py -x -q` |
| Suite complète | `uv run pytest -m "not e2e"` puis `uv run pytest -m e2e` ; `uv run ruff check` ; `uv run pyright` |

### Exigences et tests

| Exigence | Comportement | Type | Commande | Fichier |
|---|---|---|---|---|
| EXE-01 | `[execution]` : défaut 1 ; >1 sans budget refusé ; capacité sans `memory_mb` refusée ; `memory_mb` > budget refusé ; message avec clé, sans valeur | unit | `uv run pytest tests/unit/test_config_execution.py -x -q` | ❌ W0 |
| EXE-01 | `admissible` (place, budget, FIFO) et `cpu_share` | unit | `uv run pytest tests/unit/test_admission.py -x -q` | ❌ W0 |
| EXE-01 | `peek_next` / `claim_job` : garde `count(*) < N`, tête annulée sautée, audit `job.started` | fs | `uv run pytest tests/fs/test_store_queue.py -k "claim_job or peek" -x -q` | ✅ à étendre |
| EXE-01 | Engine (faux launcher) : 2 lancées en un tour, 3e attend ; fin d'une → 3e lancée ; tête trop grosse bloque la plus récente ; défaut 1 = comportement v0.1 | fs | `uv run pytest tests/fs/test_engine_tick.py -k parallel -x -q` | ✅ à étendre |
| EXE-01 | Deux verdicts différés réglés ; erreur d'une tâche n'atteint pas l'autre | fs | `uv run pytest tests/fs/test_engine_db_transient.py -k parallel -x -q` | ✅ à étendre |
| EXE-01, test obligatoire | Délai de A : arbre de A tué (aucun PID survivant), B termine `succeeded` | proc | `uv run pytest tests/proc/test_engine_timeout.py -k parallel -x -q` | ✅ à étendre |
| EXE-01 | Annulation de A sans effet sur B ; `memory_limit` de A seul (faux plugin `hog`) | proc | `uv run pytest tests/proc/test_engine_cancel.py tests/proc/test_engine_memory.py -k parallel -x -q` | ✅ à étendre |
| EXE-01 | `DESKGATE_CPU_SHARE` présent dans l'environnement du worker, liste blanche respectée | fs | `uv run pytest tests/fs/test_engine_launch_params.py -k cpu_share -x -q` | ✅ à étendre |
| EXE-01, test obligatoire | Deux tâches `running`, runner tué (`taskkill`) puis relancé → toutes deux `interrupted`, rappels `pending`, aucun PID survivant | e2e | `uv run pytest tests/e2e/test_jobs_restart.py -k parallel -x -q` | ✅ à étendre |
| EXE-01 | Superviseur : recréation de l'engine avec 2 tâches → toutes deux `interrupted` | fs | `uv run pytest tests/fs/test_supervisor_restart.py -k parallel -x -q` | ✅ à étendre |
| Tests obligatoires | Chemins (`..`, lien, jonction), signature masquée, jeton refusé : inchangés et verts | fs/unit/e2e | `uv run pytest tests/fs/test_paths_real.py tests/e2e/test_callback_secret.py tests/fs/test_routes_jobs.py -q` | ✅ |
| Critère 2 | Cœur sans BIM, noyau pur (`core/admission.py` compris) | unit | `uv run pytest tests/architecture -q` | ✅ |
| Doc | ARCHITECTURE.md : références `fichier:ligne` à jour, parallélisme livré | unit | `uv run pytest tests/unit/test_architecture_doc.py -q` | ✅ à adapter |
| EXE-02 | Cache : aller-retour identique, segment `tmp-*` ignoré, manifeste absent ou tronqué = absent, clé change avec le contenu / la version / les réglages, éviction LRU qui épargne les clés récentes | bim | `uv run pytest plugins/bim/tests/test_geomcache.py -x -q` | ❌ W0 |
| EXE-02 | Deux processus écrivent la même clé en même temps : deux segments lisibles, aucune erreur | bim/proc | `uv run pytest plugins/bim/tests/test_geomcache.py -k concurrent -x -q` | ❌ W0 |
| EXE-02 | Scènes synthétiques : `clashes.json` identique cache désactivé / froid / chaud (dur, jeu, même fichier des deux côtés) ; compteurs succès/absences | bim | `uv run pytest plugins/bim/tests/test_clash_cache.py -x -q` | ❌ W0 |
| EXE-02 | PNG identiques cache désactivé / chaud (usage `render`) | bim | `uv run pytest plugins/bim/tests/test_clash_cache.py -k png -x -q` | ❌ W0 |
| EXE-02 | `prepare` canonique entre doublons inverses (arbre construit dans deux ordres) | bim | `uv run pytest plugins/bim/tests/test_grouping.py -k canonique -x -q` | ✅ à étendre |
| EXE-02 | Réglages `geometry_cache*` invalides → `invalid_settings` | bim | `uv run pytest plugins/bim/tests/test_clash_errors.py -k cache -x -q` | ✅ à étendre |
| EXE-01 (plugin) | `resolve_workers` / `resolve_threads` bornés par `DESKGATE_CPU_SHARE` | unit/bim | `uv run pytest plugins/bim/tests/test_render_pool.py -k share -x -q` | ✅ à étendre |
| COMP-01 | Champs du résumé seulement ajoutés (étapes et compteurs nouveaux, aucun retiré) | bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -x -q` | ✅ à étendre |
| Règles | Règle EXE-02 (4 critères, motif, indéterminé) ; règle EXE-01 (validité, 10 %) ; anonymat | fs | `uv run pytest tests/fs/test_bench_comparer.py tests/fs/test_bench_parallele.py tests/fs/test_mesures_anonymes.py -q` | ✅ / ❌ W0 |
| Défauts | `geometry_cache` et la recommandation de N égaux aux décisions des rapports commités | unit | `uv run pytest plugins/bim/tests/test_render_default.py tests/unit/test_execution_default.py -q` | ✅ à étendre / ❌ W0 |

### Fréquence d'échantillonnage

- Après chaque commit de tâche : la commande rapide.
- Après chaque vague : `uv run pytest -m "not e2e"`, puis `uv run ruff check` et `uv run pyright`.
- Avant `/gsd:verify-work` : suite complète (e2e comprise) verte, puis la mesure de fin de phase.

### Manques de la vague 0

- [ ] `tests/_support/jobs.py::make_config` : accepter une table `[execution]` (aujourd'hui `**top` n'écrit que des
  clés de premier niveau) ; aide `submit` répétée ; `FakeLauncher` déjà multi-procs (`procs[index]`).
- [ ] `tests/unit/test_config_execution.py`, `tests/unit/test_admission.py`.
- [ ] `plugins/bim/tests/test_geomcache.py`, `plugins/bim/tests/test_clash_cache.py` (scènes de `ifc_synth.py` :
  `mille_conflits.ifc` (1 024 conflits), `cinq_gaines.ifc`, `PRJ-CVC-etages.ifc`).
- [ ] `tests/fs/test_bench_parallele.py` (règle EXE-01 sur JSON synthétiques, anonymat).
- [ ] Faux plugin « dort N s puis écrit son PID » : `deskgate_fakes.sleep` suffit (PID déjà relevé par
  `test_engine_timeout`).

## Questions ouvertes (réponse recommandée)

1. **Capacité sans `memory_mb` en mode parallèle : refus ou exclusivité ?**
   Recommandé : refus au chargement quand `max_parallel_jobs > 1` (garantie mémoire exacte, rien de caché). Le
   coût est d'ajouter `memory_mb` à `mcp.call` dans la config de l'auteur.
2. **Défaut de `max_parallel_jobs` dans le code ?** Recommandé : 1 pour toujours (H4, machines inconnues). Le
   nombre mesuré va dans le rapport et dans la config de l'auteur.
3. **Faut-il la concurrence par ressource (`[resources]`) ?** Recommandé : non en phase 10 (aucun plugin
   `gui-session`) ; ARCHITECTURE.md garde « cible ».
4. **Usage `render` du cache dans cette phase, ou plus tard ?** Recommandé : dans cette phase. Même mécanisme
   (moins de 100 lignes en plus), 22 % du temps, PNG identiques par construction. Verdict séparé par usage si
   le critère 1 échoue pour lui seul.
5. **Valeur du plafond `geometry_cache_max_mb` ?** Recommandé : 8 192 Mio. L'union du jeu de référence fait
   ≈ 0,5 Gio en `detect` et moins de 0,1 Gio en `render` ; un projet de 18 paires et 6 à 8 fichiers tient dans
   quelques Gio.
6. **Faut-il prévenir l'auteur que le pipeline doit soumettre en parallèle ?** Oui, par un todo hors dépôt pour son
   cycle 20, cité dans le rapport. Ce n'est pas une décision de ce dépôt et cela ne bloque pas la phase.
7. **Effacer le cache à la désinstallation ou par une commande ?** Recommandé : non en phase 10. Le cache est une
   pure optimisation : on peut le supprimer à la main à tout moment, ce que la documentation du plugin dira.
   `deskgate purge` reste dans le cœur et ne connaît pas le BIM.

## Sources

### Primaires (confiance HAUTE)

- Code du dépôt lu : `src/deskgate/engine.py`, `store.py` (`claim_next`, `recover_interrupted`), `core/config.py`,
  `core/env.py`, `jobobject.py`, `supervisor.py`, `runtime.py`, `locations.py`, `instance.py` ;
  `plugins/bim/src/deskgate_bim/clash.py`, `detection.py`, `triangulate.py`, `meshstore.py`, `renderpool.py`,
  `grouping.py` ; `tests/architecture/test_import_boundaries.py`, `tests/unit/test_architecture_doc.py`.
- `ifcopenshell_wrapper.pyi` et `ifcopenshell_wrapper.py` 0.9.0.post1 (signatures de `triangulation`,
  `triangulation_element`, `element`, `matrix4`, `tree`) ; `ifcopenshell/geom/main.py` (classe `tree`, réglages).
- Prototypes exécutés sur ce PC (dossier temporaire de session, hors dépôt) : arbre depuis le cache (scènes
  synthétiques puis maquettes réelles, 2 jeux), indépendance à l'ordre d'insertion, comparaison monde / local +
  matrice, recoupement des sélections et des maillages de conflit, coût du SHA-256, `PYTHON_CPU_COUNT` sous `-I`.
- `docs/mesures/phase-9-serie-e.md`, `phase-9-banc-rendu.md` ; `.planning/phases/08-*/08-RESEARCH.md` (coût des
  itérateurs, maillages identiques entre lots et threads) ; `09-07/08/09-SUMMARY.md` (`render_workers = 12`).
- Workflow principal du pipeline de coordination (lecture seule, hors dépôt) : boucle de paires et
  `waitForSubWorkflow: true`.

### Secondaires (confiance MOYENNE)

- Gains d'EXE-01 : estimés d'après les ratios CPU/durée de la série E (4,7 à 5 pour la triangulation, 8 à 10 pour la
  détection) et la mémoire libre observée ; à mesurer.

### Tertiaires (confiance BASSE)

- Aucune affirmation de ce document ne repose sur une recherche web seule.

## Métadonnées

**Confiance par domaine :**
- Pile : HAUTE (aucune dépendance nouvelle ; API IfcOpenShell vérifiée par exécution).
- Architecture EXE-01 : HAUTE (code lu, changements localisés) ; gains : MOYENNE.
- Architecture EXE-02 : HAUTE (identité des conflits au bit près sur deux jeux réels) ; gain total : MOYENNE (estimé).
- Pièges : HAUTE (vérifiés dans le code ou par exécution).

**Date de recherche :** 2026-12-15
**Valable jusqu'au :** 2027-01-15 (IfcOpenShell épinglé ; à revoir si la version change)
