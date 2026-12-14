# Phase 6: Mesure par étape - Research

**Researched:** 2026-12-14
**Domain:** instrumentation Windows (Job Object, mémoire engagée) d'un plugin Python IfcOpenShell, banc de rejeu, mesure de référence
**Confidence:** MEDIUM-HIGH (API Windows vérifiée par la doc Microsoft et par essais locaux ; comportement d'IfcOpenShell sur le verrou Python mesuré sur une maquette synthétique seulement)

<user_constraints>
## User Constraints (from CONTEXT.md)

Aucun `06-CONTEXT.md` n'existe pour cette phase. Les contraintes qui font foi viennent de
`.arthemis/reports/cadrage-2.md` (validé le 2026-12-14), de `.arthemis/reports/llm-council-2.md`
(conseil d'approche) et de `CLAUDE.md`. Elles sont reprises ici telles quelles.

### Locked Decisions
- Optimisation poussée au maximum ; chaque gain est prouvé par mesure, étape par étape (cadrage décision 1).
- Mesurer d'abord : instrumentation (phase 6) et mesure de référence avant toute optimisation (décision 4).
- Instrumentation retenue par le conseil : durée `perf_counter` et temps processeur par étape ; mémoire **engagée**
  (jamais le working set ni `tracemalloc`) : `PeakJobMemoryUsed` lu à chaque frontière d'étape par
  `QueryInformationJobObject(NULL, …)` plus un échantillonneur de `PrivateUsage` ; champs ajoutés au résumé
  (`summary.timings`), rien de retiré (COMP-01) ; banc reproductible, 3 passes, médiane, machine et réglages consignés.
- Ajustement du découpage (à valider par l'auteur, repris dans le ROADMAP) : la phase 6 porte le banc de rejeu du
  post-traitement, la mesure du coût d'écriture du BCF par sujet, et la mesure de référence avec le code v0.1.0 et un
  plafond relevé (exemple du conseil : 24 Go, 3 h).
- Jeu de référence (STATE) : la maquette CVC déjà présente sur le PC de l'auteur (la plus lourde des paires CVC contre
  CVC) dès la phase 6 ; les autres maquettes sont à obtenir du testeur (hors phase 6).
- Règles non négociables de `CLAUDE.md` : le cœur (`src/deskgate/`) n'importe jamais `deskgate_bim` ni IfcOpenShell ;
  aucun `shell=True` ; un plugin ne tourne jamais dans le processus du runner ; déterminisme des sorties de calcul ;
  rappel ≤ 1 Mio ; dépôt **public** : aucun nom de client, d'entreprise ou de personne dans un artefact.

### Claude's Discretion
- Noms exacts des champs de mesure, forme du banc, emplacement des scripts, découpage en plans et en vagues.
- Choix entre mesure dans le plugin seul ou aidée d'un échantillonneur externe (voir « Architecture »).

### Deferred Ideas (OUT OF SCOPE)
- Toute optimisation (BCF allégé, garde-fous, triangulation unique, rendu rapide, parallélisme) : phases 7 à 10.
- Rapport comparatif final avant/après (MES-03) : phase 11 (la phase 6 ne fait que la mesure de référence).
- Regroupement maîtrisé, droits par plugin, exécuteur `cli`, backlog 999.x, rendu GPU : hors cycle.
- Changement du cœur du runner (échantillonnage générique côté runner) : non retenu pour la phase 6 (voir « Open Questions »).
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| MES-01 | Le résumé d'un job `ifc.clash` donne la durée de chaque étape (ouverture, triangulation A et B, détection, préparation, triangulation des objets en conflit, images, titres, écriture du BCF) | « Frontières d'étapes dans le code actuel » (liste exacte des étapes et des lignes) ; recorder `stages.py` ; champ `summary.timings` |
| MES-02 | Le résumé donne le pic mémoire de chaque étape | « Mesure mémoire sous Windows » : `PeakJobMemoryUsed` par `QueryInformationJobObject(NULL)` vérifié, `PrivateUsage`, sémantique monotone, échantillonneur, limite du verrou Python mesurée |
| (critères 3 et 4, rattachés à MES-01/02 et préparant MES-03) | Banc de rejeu du post-traitement, coût BCF par sujet, mesure de référence sous plafond relevé | « Conception du banc », « Mesure de référence », « Intervention humaine » |
</phase_requirements>

## Summary

Le plugin `ifc.clash` v0.1.0 (code du dépôt identique au tag `v0.1.0` : `git diff v0.1.0 -- plugins src` est vide)
déroule en un seul processus, dans un Job Object, les étapes suivantes : ouverture des IFC, sélection et triangulation
A puis B dans l'arbre `opencascade.trianglebvh`, détection (`clash_*_many`), préparation et groupes, écriture de
`clashes.json`, contexte gris, titres, triangulation des objets en conflit (`render.harvest`), images, document BCF,
puis écriture du BCF par `deskgate-bcf` en sous-processus (toujours **dans** le job `ifc.clash` et dans le même Job
Object, sans breakaway). Rien n'est mesuré aujourd'hui : l'engine ne lit que le pic mémoire du Job à la sortie, et
seulement pour classer un échec en `memory_limit`.

Trois faits changent la conception, tous vérifiés ici. (1) `QueryInformationJobObject(NULL, JobObjectExtendedLimitInformation)`
fonctionne depuis le plugin sans droit particulier, **mais** renvoie le Job *immédiat* du processus : avec un
interpréteur lancé par le lanceur d'un venv, c'est un Job imbriqué créé par ce lanceur, pas le Job de Deskgate
(`JobMemoryLimit` y vaut 0). Le pic est quasi identique (écart de 2 Mo mesuré) mais le plafond n'est pas lisible
depuis le plugin. (2) `PeakJobMemoryUsed` est monotone depuis la création du Job : il ne donne un pic d'étape exact
que pour l'étape qui le fait monter. (3) Un job qui échoue (mémoire, délai) ne rend **aucun** `summary` : le résultat
d'erreur ne porte que `type` et `message`. Or c'est justement sur les paires en échec que la mesure de référence est
nécessaire ; il faut donc un journal incrémental (`stages.jsonl`) écrit pendant le job, en plus de `summary.timings`.

Le verrou Python : sur une maquette synthétique de 12 000 éléments, un échantillonneur Python à 5 ms n'est pas gêné
par `ifcopenshell.open` ni par la boucle `it.get()/it.next()` (écarts maximaux 6 à 17 ms), mais il est aveugle pendant
tout l'appel `tree.clash_intersection_many` (écart de 78 ms pour un appel de 70 ms : verrou gardé) et pendant
`it.initialize()` (59 ms). Un échantillonneur dans le plugin est donc utile mais pas fiable pendant la détection ; la
vérité de terrain pour la mesure de référence vient d'un échantillonneur placé dans le **processus pilote** du banc
(qui possède la poignée du Job), pas d'un changement du cœur.

**Primary recommendation:** ajouter au plugin un module autonome `deskgate_bim/stages.py` (stdlib + ctypes, sans
import du cœur) qui enregistre pour chaque étape durée, temps processeur du job, mémoire engagée aux frontières et pic
échantillonné, publie `summary.timings` (champ ajouté) et écrit en parallèle `stages.jsonl` dans le dossier de la
tâche ; extraire le post-traitement de `_run` en une fonction rejouable ; fournir un banc (`plugins/bim/bench/`) et un
pilote (`scripts/bench/`) qui lance le worker dans un Job à plafond relevé avec échantillonneur externe, et mesurer la
référence avec le code de la phase 6 (comportement identique à v0.1.0, prouvé par égalité d'octets), pas avec un
worktree du tag.

## Project Constraints (from CLAUDE.md)

- Français partout (documents, messages, journaux, commits) ; identifiants de code, routes et champs JSON en anglais.
- Cœur sans BIM : `src/deskgate/` n'importe jamais `deskgate_bim`, IfcOpenShell, `bcf` (test AST
  `tests/architecture/test_import_boundaries.py`). Le module de mesure vit donc **dans le plugin** (`plugins/bim/`).
- Le SDK worker (`src/deskgate_sdk/run.py`) ne doit rien importer du cœur ; un plugin ne le fait pas non plus
  (le contrat de fichiers est dupliqué en littéral). Ne pas importer `deskgate.jobobject` depuis `deskgate_bim` :
  dupliquer les quelques structures `ctypes` nécessaires.
- Frontière GPL : seul `plugins/bim/bcf/` importe `bcf-client` ; on n'appelle `deskgate-bcf` qu'en sous-processus
  avec des fichiers JSON. Le banc **ne doit pas** importer `deskgate_bcf` : il lance l'exécutable.
- Aucun `shell=True` ; pas de chaîne de commande par concaténation (le banc construit des listes d'arguments).
- Déterminisme : `data`, `clashes.json`, le BCF et les images ne changent pas. Les durées et mémoires sont par nature
  non déterministes : elles vivent **uniquement** dans `summary.timings` et `stages.jsonl` (les tests de déterminisme
  comparent `data`, pas `summary`).
- Rappel ≤ 1 Mio : `summary.timings` doit rester de l'ordre de 3 Ko.
- Tests plugins BIM sur de petits IFC dans `plugins/bim/tests/` ; marqueurs `unit`, `bim`, `proc` (voir
  `pyproject.toml`). Les modules purs du plugin sont testés « chargés par chemin, sans IfcOpenShell » (modèle :
  `plugins/bim/tests/test_grouping.py`) car l'environnement de dev n'a ni `deskgate_bim` ni `ifcopenshell`.
- Dépôt public : aucun nom de client, de projet client, d'entreprise ou de personne dans le code, les tests, les
  rapports ni les journaux commités. Les maquettes réelles ne sont jamais ouvertes ni imprimées par un agent hors du
  banc ; le rapport de référence commité est anonymisé (étiquettes « paire-01 », comptes, tailles, durées, Mo).
- Commits : `type(scope): sujet` ≤ 72 caractères, `.arthemis/**` jamais mêlé au code ni à `.planning/`.
- GSD : `.planning/` n'est écrit que par les commandes GSD et gsd-tools.
- Skill `gsd-file-manuelle` : classer chaque intervention humaine (B1 valeur consommée, B2 irréversible, B3 mains
  humaines, sinon différable) au moment du plan. Voir « Intervention humaine ».

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `ctypes` (stdlib) | Python ≥ 3.11 (dev 3.14.4) | `QueryInformationJobObject`, `GetProcessMemoryInfo` | Déjà la pile du projet pour les Job Objects (`src/deskgate/jobobject.py`) ; aucune dépendance de plus ; `psutil` est écarté par le conseil (aveugle à OpenCASCADE, dépendance, mauvaise grandeur) |
| `time.perf_counter` (stdlib) | — | durée d'étape | Choix du conseil ; QPC, comparable entre processus de la machine |
| `threading` (stdlib) | — | échantillonneur de `PrivateUsage` (démon) | Suffisant pour open, triangulation, rendu ; aveugle pendant `clash_*_many` (mesuré) |
| `json` (stdlib) | — | `stages.jsonl`, `summary.timings` | Le SDK écrit avec `allow_nan=False` : aucune valeur NaN/inf ne doit entrer dans le résumé |
| `ifcopenshell` | 0.9.0.post1 (épinglé) | ouverture, itérateur, `geom.tree` | Déjà épinglé ; vérifié installé dans l'env de plugin de dev |
| `numpy`, `pillow` | épinglés par le plugin | rendu | Déjà là ; la phase 6 ne fait que **chronométrer** `render.py` |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `deskgate.jobobject` (cœur, hors plugin) | v0.1.0 | pilote du banc : Job à plafond, poignée pour échantillonner | Uniquement dans `scripts/bench/` (le pilote vit hors du plugin, il peut importer le cœur) |
| `cProfile` + `pstats` (stdlib) | — | répartition interne de l'écriture BCF | Lancé **en sous-processus** de `deskgate-bcf` (`python -m cProfile -o … -m deskgate_bcf.cli write …`), lecture du `.prof` par le banc : aucun import GPL |
| `psutil` | 7.2.2 (groupe dev) | recoupement dans les tests (pas dans le plugin) | Tests seulement, comme le reste du dépôt |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Mesure dans le plugin | Échantillonnage générique côté runner (le cœur lit la mémoire du job à chaque tick et les marqueurs de progression) | Contourne le verrou Python mais le résumé est produit par le plugin ; il faudrait que le cœur fusionne des mesures dans le résumé ou écrive un fichier : changement de cœur et de contrat. Non retenu ; le pilote du banc fournit la vérité de terrain sans toucher au cœur |
| `PrivateUsage` du processus | `psutil.Process().memory_info()` | Même grandeur, une dépendance de plus |
| Nouveau type d'événement `stage` dans `events.jsonl` | Marqueurs dans le message de progression | `parse_event` ignore silencieusement les types inconnus et `CONTRACT` est dupliqué en littéral côté SDK et côté cœur (test de cohérence) : ajouter un type est un changement de contrat. Non retenu |
| Worktree de `v0.1.0` pour la référence | Code de la phase 6 (comportement identique) | Le tag ne contient pas d'instrumentation : ses étapes ne se séparent pas sans éditer le code. Voir « Mesure de référence » |

**Installation :** aucune dépendance nouvelle. L'environnement des tests de plugin se construit déjà par
`tests/_support/plugin_envs.py` (`uv sync --locked --package deskgate-bim --no-dev`).

**Version verification :** `ifcopenshell==0.9.0.post1`, `ifcclash==0.9.0`, `pillow==13.0.0` lus dans
`plugins/bim/pyproject.toml` ; Python 3.14.4 dans l'env `.cache/plugin-envs/py314/bim`. Aucun paquet ajouté, donc pas
de vérification de registre nécessaire.

## Architecture Patterns

### Frontières d'étapes dans le code actuel (`plugins/bim/src/deskgate_bim/clash.py`, identique à v0.1.0)

Ordre réel d'exécution, avec le nom de champ proposé (anglais, `snake_case`, stable) :

| # | Nom proposé | Libellé roadmap | Où (clash.py) | Remarque |
|---|-------------|-----------------|---------------|----------|
| 1 | `open` | ouverture | `_run` l.282-284 (`_open` par fichier) | `ifcopenshell.open` ; **libère le verrou Python** (mesuré) |
| 2 | `select_a`, `select_b` | (non listée) | `add_collision_objects` l.77-93 (`sel.filter_elements`, filtre ouvertures) | Aujourd'hui noyé dans « triangulation » ; à séparer pour ne pas fausser A/B |
| 3 | `triangulate_a`, `triangulate_b` | triangulation A et B | `add_collision_objects` l.96-108 (`geom.iterator` + `tree.add_element`) ; création de l'arbre l.112 comptée dans A | Une source par appel : agréger les appels de même nom. Si B est le même fichier que A, B ne retriangule que les éléments « frais » (l.96) |
| 4 | `detect` | détection | `process_clash_set` l.128-155 (`clash_intersection_many` / `clash_clearance_many` puis conversion en dictionnaires) | **Verrou Python gardé** pendant l'appel (mesuré) |
| 5 | `prepare` | préparation | `_run` l.315-331 (`prepare`, plafond `max_clashes`, `build_groups`) | Pur Python |
| 6 | `write_clashes` | (préparation) | l.332-351 (`json.dumps(... indent=1)` puis `write_text`) | Coût proportionnel au nombre de paires |
| 7 | `context` | (contexte, retiré en phase 7) | `_write_bcf` l.200-207 → `context.py` (`_build_tree` BREP natif, `select_box`) | **Une 2e triangulation complète** de tous les `IfcElement` de tous les fichiers : probablement le plus gros pic mémoire (cause des `memory_limit`). À mesurer tant qu'il existe |
| 8 | `titles` | titres | l.208-228 (`topic_titles`, `project_refs`) | Lecture IFC ; encore nécessaire après la phase 7 |
| 9 | `bcf_doc` | (titres/BCF) | l.229-239 (`build_doc`) | Pur Python, tri des sujets |
| 10 | `triangulate_conflicts` | triangulation des objets en conflit | l.243-248 (`render.harvest`) | Pour tous les GUID des sujets **et du contexte** (`context_guids`), donc inclut la 3e triangulation du contexte tant qu'il existe |
| 11 | `images` | images | l.249-266 (`render.render_topics`) | Séquentiel, deux PNG par sujet. Sous-compteurs à relever : `project_s` (`_project`), `draw_s` (boucle `draw.polygon`), `png_s` (encodage), nombre d'images |
| 12 | `bcf_write` | écriture du BCF | l.271-273 → `bcfjob.write_bcf` | `json.dump(indent=2)` de `bcf-input.json`, puis sous-processus `deskgate-bcf write` (validation `jsonschema`, `bcf.add_topic`, zip) ; sous-compteurs `serialize_s` et `subprocess_s` |
| 13 | `finalize` | (hors liste) | l.361-396 (`size()` = `json.dumps(data)` appelé 2 à 3 fois, élagage) | Coût de forme O(taille de `data`) répété ; à mesurer pour PERF-05 |

Notes :
- Le **BCF est écrit dans le job `ifc.clash`** (pas un job séparé) : `write_bcf` lance `deskgate-bcf` par
  `subprocess.run`, le processus reste dans le Job Object du plugin (`CREATE_NO_WINDOW`, jamais de breakaway). Son
  mémoire compte donc dans `PeakJobMemoryUsed` mais pas dans le `PrivateUsage` du plugin.
- L'ordre actuel est `contexte → titres → doc → harvest → images → écriture` ; la roadmap liste `images, titres,
  BCF`. Mesurer dans l'ordre réel, nommer par fonction.
- Le coût de chaque étape de progression (`progress(…)`) est négligeable (une ligne JSON par ≥ 1 % ou 0,5 s).
- Étapes absentes d'un run (pas de BCF, `snapshots: false`, sans conflit) : **n'apparaissent pas** dans
  `timings.stages` (absence = non exécutée ; à documenter).

### Mesure mémoire sous Windows (point 1 de la demande)

**`QueryInformationJobObject(NULL, …)` depuis un processus du Job** — vérifié (Microsoft Learn) et par essai.
- Doc : « If this value is NULL and the calling process is associated with a job, the job associated with the calling
  process is used. If the job is nested, the immediate job of the calling process is used. » Le paramètre `hJob`
  nominal exige `JOB_OBJECT_QUERY` ; avec NULL, **aucune poignée n'est nécessaire** : essai local concluant, appel sans
  droit particulier depuis un worker lancé dans un Job créé par `deskgate.jobobject.create_job`.
- **Piège mesuré (important)** : dans l'env de plugin (`...\Scripts\python.exe`, lanceur de venv), le Job *immédiat*
  du worker n'est pas le Job de Deskgate. Preuves : flags `0x3000` (KILL_ON_JOB_CLOSE + SILENT_BREAKAWAY_OK, ceux que
  pose le lanceur) au lieu de `0x2200` (ceux de `create_job(memory_mb)`) ; `JobMemoryLimit` = 0 au lieu du plafond ;
  `TotalProcesses` = 1 contre 3 dans le Job de Deskgate. Le Job de Deskgate contient le lanceur, l'interpréteur
  réel et les sous-processus. **Conséquences** : (a) le pic lu est celui du Job du lanceur, qui couvre l'interpréteur
  réel et ses descendants (dont `deskgate-bcf`) : écart mesuré 314 Mo contre 316 Mo, négligeable ; (b) le plafond
  `memory_mb` n'est pas lisible depuis le plugin (il n'est de toute façon pas transmis dans `settings`) ; (c) ne jamais
  coder « job courant = job de Deskgate » ; consigner `job_scope: "immediate"` dans `timings`. Si le Job du lanceur
  disparaît un jour (interpréteur non venv), le NULL retomberait sur le Job de Deskgate : la mesure reste valide.
- `JOBOBJECT_EXTENDED_LIMIT_INFORMATION` (déjà défini dans `jobobject.py`, classe 9) : `PeakProcessMemoryUsed` =
  « peak memory used by any process ever associated with the job » ; `PeakJobMemoryUsed` = « peak memory usage of all
  processes currently associated with the job » ; le système les suit en continu. Ce sont des tailles de mémoire
  **engagée** (commit) : l'essai (allocation de 300 Mo touchés) donne un pic de 314-315 Mo, cohérent avec la doc de
  `JobMemoryLimit` (« virtual memory that can be committed for the job »).
- **Sémantique monotone** : le pic ne redescend jamais. Il ne permet de dater que **l'étape qui le fait monter**. Une
  étape qui reste sous le pic antérieur n'a pas de pic exact lisible par cette seule voie.
- `GetProcessMemoryInfo(GetCurrentProcess(), PROCESS_MEMORY_COUNTERS_EX)` (psapi, vérifié par essai) :
  `PrivateUsage` = `PagefileUsage` = « Commit Charge value in bytes for this process » (mémoire privée engagée,
  **valeur courante**, redescend après libération : essai 315 → 15 Mo après `del`) ; `PeakPagefileUsage` = pic de
  commit **du processus** depuis son démarrage (monotone aussi, non remis à zéro). `PeakWorkingSetSize`/`WorkingSetSize`
  sont des grandeurs physiques : à ne **pas** rapporter (le Job plafonne le commit).
- Essai de libération : après `del` d'un `bytearray` de 300 Mo, `PrivateUsage` retombe à 15 Mo mais
  `PeakJobMemoryUsed` et `PeakPagefileUsage` restent à 315. Pour PERF-02 (libération précoce), la grandeur qui prouve
  la libération est **`PrivateUsage` courant aux frontières** (`commit_end_mb`), pas le pic.

**Définition recommandée des champs mémoire d'une étape** (tous en Mio entiers) :
- `commit_start_mb`, `commit_end_mb` : `PrivateUsage` du processus plugin aux frontières (exacts, courants).
- `job_peak_mb` : `PeakJobMemoryUsed` (Job immédiat) à la fin de l'étape (monotone, inclut les sous-processus).
- `peak_mb` : pic de l'étape. Si `job_peak_mb` a augmenté pendant l'étape, `peak_mb = job_peak_mb` et `peak_exact = true`.
  Sinon `peak_mb = max(commit_start, commit_end, échantillons de l'étape)` et `peak_exact = false` (minorant).
- `sample_gap_max_s` : plus long intervalle entre deux échantillons dans l'étape ; au-delà de 1 s, l'échantillonneur
  est déclaré aveugle pour cette étape (mesure honnête de sa propre cécité).
- `cpu_s` : temps processeur du Job immédiat (utilisateur + noyau, `JobObjectBasicAccountingInformation`, classe 1,
  unités de 100 ns, essai concluant avec NULL) en différence sur l'étape ; inclut `deskgate-bcf`. Le rapport
  `cpu_s / seconds` mesure le parallélisme (décision du conseil). Repli : `time.process_time()`.

**Signatures `ctypes`** (style de `jobobject.py` : `ctypes.WinDLL`, `argtypes`/`restype` explicites, `use_last_error=True`),
à dupliquer dans le plugin (pas d'import du cœur) :

```python
# Source : style src/deskgate/jobobject.py ; structure PROCESS_MEMORY_COUNTERS_EX (Microsoft Learn, psapi.h)
import ctypes
from ctypes import wintypes

class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
        ("PrivateUsage", ctypes.c_size_t),
    ]

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)
k32.GetCurrentProcess.argtypes = []
k32.GetCurrentProcess.restype = wintypes.HANDLE
k32.QueryInformationJobObject.argtypes = [
    wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
k32.QueryInformationJobObject.restype = wintypes.BOOL
psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESS_MEMORY_COUNTERS_EX), wintypes.DWORD]
psapi.GetProcessMemoryInfo.restype = wintypes.BOOL

def process_commit() -> int:            # octets, valeur courante
    c = PROCESS_MEMORY_COUNTERS_EX(); c.cb = ctypes.sizeof(c)
    if not psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return int(c.PrivateUsage)

def job_peak() -> int:                  # octets, Job immédiat (NULL), monotone
    info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()        # même définition que jobobject.py
    if not k32.QueryInformationJobObject(None, 9, ctypes.byref(info), ctypes.sizeof(info), None):
        raise ctypes.WinError(ctypes.get_last_error())
    return int(info.PeakJobMemoryUsed)
```

Toute erreur de lecture doit être **non fatale** (mesure indisponible : champ `null`, avertissement dans
`timings.notes`) : l'instrumentation ne doit jamais faire échouer un job.

### Verrou Python et IfcOpenShell (point 2 de la demande)

Essai local (IfcOpenShell 0.9.0.post1, Python 3.14.4, maquette synthétique de 12 004 éléments, 9 Mo ; un thread
échantillonneur dormant 5 ms ; plus grand écart entre deux réveils, par phase) :

| Phase | Durée de la phase | Plus grand écart | Lecture |
|-------|-------------------|------------------|---------|
| `ifcopenshell.open` | 0,37 s | 6,5 ms | verrou libéré |
| boucle `it.get()` / `tree.add_element` / `it.next()` | 8,3 s au total | 15 à 17 ms par appel | verrou libéré entre et pendant les appels courts |
| `it.initialize()` | n.d. | 59 ms | possiblement gardé |
| `tree.clash_intersection_many` | 0,07 s | **78 ms** | **verrou gardé pendant tout l'appel** |

Lecture : l'échantillonneur du plugin voit open, sélection et triangulation ; il est aveugle pendant la détection
(`clash_*_many`) et peut l'être pendant l'initialisation de l'itérateur. Limite de l'essai : maquette synthétique
(boîtes à 12 triangles), appels courts ; sur la maquette réelle un `it.next()` peut bloquer bien plus longtemps. La
doc officielle consultée ne dit rien sur le verrou (aucune source ne l'établit) : **confiance MOYENNE**, à reconfirmer
par `sample_gap_max_s` sur la maquette réelle.

Réponse robuste, sans changer le cœur :
1. Lectures **aux frontières** (`PrivateUsage` courant, `PeakJobMemoryUsed`) : exactes quel que soit le verrou.
   `detect` est quasi certainement l'étape qui fait monter le pic (arbre + géométrie) : le pic lu à sa frontière
   est exact (`peak_exact = true`).
2. Échantillonneur démon dans le plugin (période 50 à 100 ms) : bonus pour open, triangulation, images, rendu.
3. **Vérité de terrain par le pilote du banc** (voir « Conception du banc ») : un thread du processus pilote, qui
   possède la poignée du Job, lit à 10 Hz `PeakJobMemoryUsed` et la somme des `PrivateUsage` des processus du Job
   (`JobObjectBasicProcessIdList` + `OpenProcess` + `GetProcessMemoryInfo`), sans dépendre du verrou du plugin ;
   rapprochement avec `stages.jsonl` par horodatage (`perf_counter` est système sur Windows ; ajouter `time.time()`
   par sécurité).
4. Échantillonnage générique côté runner : **non retenu** en phase 6 (cœur inchangé) ; à rouvrir seulement si le
   pilote montre qu'un pic de production est invisible au plugin.

### Comment le plugin est lancé et communique (point 2, fin)

`Engine` → `default_launcher` → `create_job(spec.memory_mb)` puis `spawn_in_job(job, argv, …)` (suspendu, assigné,
repris) avec `argv` = interpréteur du plugin + `src/deskgate_sdk/run.py --input <work_dir>/input.json`. Le worker
(bibliothèque standard seule) lit `input.json` (`params`, `settings`, `work_dir`, `sys_path`), instancie `Ctx`, appelle
`deskgate_bim.clash:run(params, ctx)` et écrit `result.json` de façon atomique (`allow_nan=False`). Canaux plugin →
runner : `events.jsonl` (types `progress` {pct, message} et `artifact` {kind, path}, `extra="forbid"`, types inconnus
ignorés), `result.json`, stderr dans `job.log`. L'engine lit `events.jsonl` à chaque tick, ne retient que le dernier
`progress`, lit le pic du Job **à la sortie seulement** (et seulement si `memory_mb` est fixé) pour le verdict
`memory_limit`. `summary` et `data` d'un succès passent tels quels dans le rappel (`summary` déporté dans `summary.json`
si le corps dépasse le plafond). `memory_mb` n'est pas transmis au plugin ; seul `settings` de la capacité l'est.

### Où ajouter les mesures sans casser les consommateurs (point 4)

Résumé actuel d'un job réussi (`clash.py` l.398-413), clés exactes :
`clashes, groups, truncated, pairs_omitted, groups_omitted, openings_excluded, warnings, warning_details, mode, unit,
ifcopenshell, bcf, bcf_topics`, plus `tolerance` ou `clearance`. `data` : `unit, mode, threshold, counts{selection_a,
selection_b, clashes, returned, groups, openings_excluded}, truncated, pairs_omitted, groups_omitted, groups`.
`clashes.json` a la forme de `data` complète.

Décision : **un seul champ ajouté, `summary.timings`** ; `data` et `clashes.json` inchangés (ils sont lus par le
pipeline de coordination et comparés octet à octet par `test_deterministe`).

```json
"timings": {
  "schema": 1,
  "clock": "perf_counter",
  "job_scope": "immediate",
  "total_s": 1234.5,
  "cpu_s": 2345.6,
  "start_commit_mb": 48,
  "peak_job_mb": 15234,
  "stages": [
    {"name": "open", "calls": 2, "seconds": 41.2, "cpu_s": 40.9,
     "commit_start_mb": 48, "commit_end_mb": 3120, "job_peak_mb": 3300,
     "peak_mb": 3300, "peak_exact": true, "samples": 12, "sample_gap_max_s": 0.4},
    "..."
  ],
  "counters": {"images": 1940, "images_project_s": 0.0, "images_draw_s": 0.0, "images_png_s": 0.0,
               "bcf_topics": 1940, "bcf_serialize_s": 0.0, "bcf_subprocess_s": 0.0},
  "derived": {"bcf_ms_per_topic": 0.0, "image_ms": 0.0},
  "notes": []
}
```

- Liste ordonnée (ordre d'exécution), un objet par nom d'étape (appels répétés agrégés : `calls`).
- Taille : une quinzaine d'étapes à ~250 octets ≈ 4 Ko, bien sous 1 Mio (le rappel est déjà déporté sur `summary.json`
  au-delà du plafond, sans perte).
- Aucun flottant non fini ; arrondis à 3 décimales (secondes) et entiers (Mio) : le SDK impose `allow_nan=False`.
- Mêmes champs écrits en JSON Lines dans `<work_dir>/stages.jsonl` (voir ci-dessous) : **pas** déclarés comme
  artefact (aucun événement `artifact`, donc aucun changement de `artifacts[]` vu par n8n ni de contrat).
- Documenter dans `plugins/bim/README.md` (section « Sortie ») : champ `timings`, schéma 1, absence = non exécutée,
  grandeurs non déterministes.

**Journal incrémental `stages.jsonl` (indispensable)** : `ResultError` ne porte que `type` et `message`, donc un job
qui échoue ou que le Job tue n'a **aucun** `summary`. Les 7 paires sur 18 en échec du run réel sont précisément celles
qui doivent avoir des chiffres (critère 4). Le plugin écrit donc, ligne par ligne et vidée (`flush`), un événement au
début de chaque étape (`begin` : nom, `t`, `t_wall`, `commit_mb`, `job_peak_mb`) et à sa fin (`end` : mêmes champs
que ci-dessus). Après une mort brutale, la dernière ligne `begin` sans `end` désigne l'étape fatale. Compléter par une
ligne de journal `ctx.log("timings: {…}")` dans un `finally` de `run()` (le texte atterrit dans `job.log`, y compris
sur échec classé).

### Conception du banc (points 3 et 5)

Trois outils, deux emplacements :

1. **`plugins/bim/bench/replay_post.py`** (non packagé : `hatch` ne prend que `src/deskgate_bim` ; non collecté par
   pytest car le nom ne commence pas par `test_`) — tourne dans l'env du plugin (IfcOpenShell présent).
   - Entrée : un dossier de tâche existant (contient `input.json` avec `params` et `settings`, et `clashes.json`) **ou**
     `--params`, `--clashes`, `--settings`. Il existe déjà des dossiers de tâches réels sous `C:\BIM\travail\<id>`
     (milliers ; `clashes.json` jusqu'à ~2 Mo, `bcf-input.json` de ~9,6 Mo pour 526 sujets), utilisables pour la mise
     au point sans toucher à la maquette de 531 Mo.
   - Il aplatit les paires de `clashes.json` (déjà normalisées et triées ; `max_clashes` déjà appliqué), rejoue
     `build_groups` avec le `group_radius` demandé, ouvre **seulement** les IFC nécessaires aux titres, au contexte
     (tant qu'il existe) et au rendu, puis appelle **la même fonction de post-traitement** que le job réel. Zéro
     détection, zéro n8n, zéro runner.
   - Ne jamais recopier le code : **extraire** de `_run` (et de `_write_bcf`) une fonction
     `postprocess(p, ctx, opened, threads, pairs, meta, rec)` où `opened` est un dict chemin → fichier IFC
     (aujourd'hui `clasher.opened`) et `threads` un entier (aujourd'hui `clasher.num_threads`). `_write_bcf` ne dépend
     du `clasher` que par ces deux valeurs : l'extraction est mécanique. Le job réel et le banc exécutent ainsi le
     même code mesuré.
   - Contexte de faux `ctx` minimal (`settings`, `work_dir`, `log`, `progress`, `artifact`) fourni par le banc.
   - Protocole : 3 passes, médiane ; la première est « froide » (cache de fichiers), à étiqueter ; machine (processeur,
     RAM, build Windows, Python, `ifcopenshell.version`, commit git, `threads`, réglages) consignée.
   - Vérification de fidélité (test automatisé, voir Validation) : le rejeu d'une scène synthétique produit un
     `bcf-input.json` **identique octet à octet** à celui du job réel (hors tri des clés).
2. **`plugins/bim/bench/bcf_scaling.py`** — coût d'écriture du BCF **par sujet**, exigé par le critère 3. Prend un
   `bcf-input.json` réel ou synthétique, le tronque à N sujets (suite géométrique : 50, 100, 200, 400, 800, 1 600, tout),
   lance `deskgate-bcf write` **en sous-processus** (liste d'arguments, `CREATE_NO_WINDOW`), mesure durée et pic
   mémoire du Job de chaque exécution, puis ajuste `t(N) = a + b·N` et signale tout écart à la linéarité. Variante
   avec et sans `snapshots`. Répartition interne : même commande sous `python -m cProfile -o <prof> -m deskgate_bcf.cli
   write …` avec l'interpréteur de l'env `bcf`, lecture du `.prof` avec `pstats` (aucun import de `bcf`).
   **Mesure indicative déjà prise** (dossier de tâche réel, 526 sujets avec images, Job sans plafond, machine non
   dédiée, une seule passe) : 50 sujets 2,9 s ; 100 → 3,7 s ; 200 → 7,4 s ; 400 → 17,3 s ; 526 → 27,3 s, soit de 37 à
   52 ms par sujet (**sur-linéaire**), pic de 0,8 à 0,9 Go dès 50 sujets ; sans images 400 sujets → 20,0 s (les images ne
   sont pas le coût dominant de l'écriture). Extrapolé à plusieurs milliers de sujets, l'écriture du BCF devient une
   étape de plusieurs minutes : cela confirme le risque PERF-05 du conseil. **Confiance MOYENNE** (une passe, bruit
   machine) : la phase doit la refaire proprement.
3. **`scripts/bench/run_in_job.py`** (pilote, hors plugin, peut importer `deskgate.jobobject`) — lance le **worker réel**
   (`python <deskgate_sdk/run.py> --input input.json`, interpréteur de l'env du plugin) dans un Job Object à plafond
   relevé, exactement comme le runner, sans Engine ni base ni n8n :
   - il fabrique `input.json` (`protocol`, `job_id`, `capability`, `entry` = `deskgate_bim.clash:run`, `params`,
     `work_dir`, `sys_path`, `settings` avec `bcf_executable`) à partir d'un fichier de paramètres ; chemins
     Windows absolus ;
   - `--memory-mb` (24 576 par défaut pour la référence) et `--timeout-s` (10 800) : le plafond est un argument du
     pilote, **le `runner.toml` de l'utilisateur n'est pas modifié** (il est sous `%LOCALAPPDATA%`, virtualisé par
     l'application MSIX de Claude : décision de phase 5) ;
   - un thread échantillonneur à 10 Hz (poignée du Job : pic + somme des `PrivateUsage` des processus du Job) écrit
     `jobsamples.jsonl` ; à l'échéance, `TerminateJobObject` ;
   - il range tout (stages.jsonl, jobsamples.jsonl, result.json, job.log, `input.json` sans chemins) sous un dossier
     de recherche **hors dépôt** (par exemple `C:\BIM\recherche-6\`) ;
   - il produit un rapport JSON/Markdown **anonymisé** (étiquettes « paire-NN », nombres d'éléments, tailles, durées,
     Mo, jamais un nom de fichier, de projet ou d'entreprise) : seul ce rapport est commité.

### Mesure de référence « avec le code v0.1.0 » (point 5)

- Constat : le code du plugin et du cœur au HEAD est **identique** à `v0.1.0` (`git diff v0.1.0 -- plugins src` vide).
  La phase 6 n'ajoute que de l'instrumentation. La mesure de référence prise sur le dernier commit de la phase 6,
  **avant tout changement de comportement de la phase 7**, est donc une mesure du comportement v0.1.0.
- Un worktree du tag `v0.1.0` n'apporte pas de mesure par étape (pas d'instrumentation, les étapes `select/triangulate/
  detect` sont dans une même fonction). Il ne sert qu'à **prouver l'équivalence** : un test (voir Validation) compare
  `clashes.json` et `bcf-input.json` produits par le tag et par le HEAD de la phase 6 sur les scènes synthétiques.
  Recette si le planificateur veut le worktree : `git worktree add <dossier hors dépôt> v0.1.0`, puis
  `UV_PROJECT_ENVIRONMENT=<env dédié> uv sync --locked --package deskgate-bim --no-dev --python <interpréteur de base>`
  (comme `tests/_support/plugin_envs.py` ; le dépôt a un espace dans son chemin : guillemeter), jamais dans l'env de dev.
- Consigner dans le rapport : commit git mesuré, `git describe`, empreinte du `uv.lock`, version d'IfcOpenShell.
- **Plafond relevé** : `memory_mb = 24 576`, délai 10 800 s (conseil). `timeout_max` de capacité accepte jusqu'à
  43 200 s ; `memory_mb` n'a pas de borne haute. Avec le pilote, ces valeurs sont des arguments.
- **Machine** (sondée ici) : 24 processeurs logiques, ~32 Go de RAM dont ~11 Go libres au moment de l'essai, fichier
  d'échange de 40 Go, ~668 Go libres sur C:. Un plafond d'engagement de 24 Go dépasse la mémoire libre actuelle :
  libérer le PC (fermer les applications lourdes) avant la mesure, sinon le temps des étapes mêle calcul et
  pagination ; consigner la mémoire libre au départ.
- Jeu réellement mesurable **sur ce PC** : la maquette CVC de 531 Mo (la plus lourde paire : CVC contre elle-même) et
  la maquette ARC de 51 Mo (paires CVC contre ARC). Les 18 paires du run réel ne sont pas toutes rejouables ici (les
  autres maquettes sont chez le testeur) : « toutes les paires du jeu » du critère 4 doit se lire « toutes les paires
  rejouables avec les maquettes présentes » (voir Open Questions).
- Les paramètres de la paire lourde (sélecteurs, seuil, `group_radius`) ne sont pas dans ce dépôt : le pipeline
  JARVIS les fixe. Des dossiers de tâches réels (`input.json`) donnent la forme (`hard`, tolérance 0,01 m,
  `group_radius` 2, `snapshots` et `bcf` vrais, sélecteurs « tous les IfcElement sauf ouvertures et éléments
  virtuels ») ; reprendre les paramètres exacts de la paire en échec depuis le dossier du run du 09/12.

### Anti-Patterns to Avoid
- **Lire la mémoire par `tracemalloc`, le working set ou `psutil`** : aveugle à OpenCASCADE / mauvaise grandeur.
- **Importer `deskgate.jobobject` depuis le plugin** : casse la règle « le worker ne dépend pas du cœur ».
- **Supposer que le Job lu par NULL est celui de Deskgate** : c'est le Job *immédiat* (lanceur de venv, mesuré).
- **Faire confiance à `PeakJobMemoryUsed` comme pic d'une étape** sans test de montée : il est monotone.
- **Ne livrer les mesures que dans `summary`** : un job en échec n'a pas de résumé ; écrire aussi `stages.jsonl`.
- **Mettre des mesures dans `data` ou `clashes.json`** : rompt le déterminisme et le contrat COMP-01.
- **Faire échouer le job sur une erreur de lecture mémoire** : mesure facultative, jamais fatale.
- **Nommer des fichiers ou projets réels dans un rapport commité** : dépôt public.
- **Mesurer l'étape sans la borner par `try/finally`** : une exception (dont `MemoryError`) doit fermer l'étape,
  écrire la ligne `end` marquée `error`, puis se propager inchangée (le code `memory` de `run()` reste intact).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Lecture du pic mémoire du Job | Mesure par `psutil`, `tracemalloc`, parcours de `/proc` | `QueryInformationJobObject` + `GetProcessMemoryInfo` via `ctypes` | Grandeur plafonnée par le Job (commit), voit les allocations natives d'OpenCASCADE, déjà la pile du projet |
| Création et plafond du Job de mesure du banc | Nouveau lanceur | `deskgate.jobobject.create_job` / `spawn_in_job` | Même sémantique que la production (suspendu, assigné, repris, sans breakaway) |
| Régression linéaire du coût BCF | Dépendance numérique | `numpy.polyfit` côté banc (numpy est déjà dans l'env du plugin) ou moindres carrés de 6 lignes en stdlib | Inutile d'ajouter `scipy` |
| Répartition interne de l'écriture BCF | Chronomètres insérés dans le paquet GPL | `cProfile` lancé en sous-processus de `deskgate-bcf`, `.prof` lu par `pstats` | Respecte la frontière GPL, aucune modification de `deskgate-bcf` |
| Rejeu du post-traitement | Copie du code de `_write_bcf` dans le banc | Extraction d'une fonction partagée par le job et le banc | Une seule vérité mesurée ; le test d'égalité des octets garde le banc fidèle |
| Statistiques de passes | Moyenne simple | Médiane de 3 passes (module `statistics`) | Décision du conseil ; robuste au bruit |

**Key insight:** la valeur de la phase est la **confiance dans les chiffres**. Chaque raccourci qui rend une mesure
non reproductible (code copié, grandeur mal choisie, Job pas comparable à la production) invalide les décisions des
phases 7 à 10.

## Runtime State Inventory

Phase de mesure, pas de renommage ni de migration : section omise (aucun état d'exécution renommé).

## Common Pitfalls

### Pitfall 1: Pic monotone pris pour un pic d'étape
**What goes wrong:** toutes les étapes après le pic global affichent le même `PeakJobMemoryUsed`, donc l'étape
d'images semble aussi gourmande que la détection.
**Why it happens:** `PeakJobMemoryUsed` ne redescend jamais ; `PeakPagefileUsage` non plus.
**How to avoid:** rapporter `commit_end_mb` (courant), `peak_exact` (vrai seulement si le pic a monté dans l'étape) et
`peak_mb` minorant sinon ; ne jamais soustraire des pics.
**Warning signs:** plusieurs étapes consécutives avec le même `job_peak_mb`.

### Pitfall 2: Échantillonneur Python aveugle pendant la détection
**What goes wrong:** `peak_mb` de `detect` sous-estimé.
**Why it happens:** `clash_*_many` garde le verrou de Python (mesuré : écart = durée de l'appel).
**How to avoid:** lecture exacte à la frontière (le pic monte pendant `detect`), `sample_gap_max_s` rapporté,
échantillonneur du pilote pour la référence.
**Warning signs:** `samples` très petit et `sample_gap_max_s` ≈ `seconds` pour une étape longue.

### Pitfall 3: Mesures perdues sur les jobs en échec
**What goes wrong:** les 7 paires échouées n'ont aucune donnée.
**Why it happens:** `ResultError` ne porte pas de résumé ; un Job tué ne laisse pas de `result.json`.
**How to avoid:** `stages.jsonl` incrémental (`begin` puis `end`, vidé à chaque ligne) et ligne `ctx.log` finale.
**Warning signs:** dossier de tâche d'un échec sans `stages.jsonl`.

### Pitfall 4: Job « courant » différent du Job de Deskgate
**What goes wrong:** on croit lire le plafond, on lit 0 ; on compare des pics de Jobs différents.
**Why it happens:** le lanceur de venv crée un Job imbriqué (flags `0x3000`).
**How to avoid:** déclarer `job_scope: "immediate"`, ne pas lire `JobMemoryLimit`, vérifier par un test que le pic lu
≥ la taille allouée par un enfant de test.
**Warning signs:** `JobMemoryLimit == 0` alors que `memory_mb` est fixé.

### Pitfall 5: Mesure qui change le comportement
**What goes wrong:** l'instrumentation modifie sorties, ordre des appels ou exceptions.
**Why it happens:** extraction de fonction mal faite, `try/finally` qui avale `MemoryError`, sortie dépendant du temps.
**How to avoid:** test d'égalité d'octets (`clashes.json`, `bcf-input.json`, PNG) entre le tag `v0.1.0` et la phase 6 ;
les 13 fichiers de tests BIM existants restent verts sans modification de leurs assertions ; `data` exclut toute mesure.
**Warning signs:** différence de `bcf-input.json` entre deux exécutions identiques.

### Pitfall 6: NaN ou infini dans le résumé
**What goes wrong:** `result.json` refusé (`allow_nan=False`), job en échec pour un simple chronomètre.
**How to avoid:** arrondir, remplacer toute valeur non finie par `null`, test dédié.

### Pitfall 7: Mesure faussée par le contexte machine
**What goes wrong:** durées non comparables (PC occupé, cache de fichiers froid/chaud, pagination au-delà de la RAM).
**How to avoid:** PC libre, 3 passes, médiane, première passe « froide » étiquetée, mémoire libre et charge consignées.

### Pitfall 8: Fuite de noms réels dans les artefacts commités
**What goes wrong:** nom de maquette ou de projet dans un rapport/test d'un dépôt public.
**How to avoid:** pilote qui anonymise par défaut ; relire le rapport avant commit ; données brutes hors dépôt
(`C:\BIM\recherche-6\`). Le nom de fichier de la grosse maquette contient des noms de client : ne jamais l'écrire.

### Pitfall 9: Coût de l'instrumentation non borné
**What goes wrong:** un échantillonneur à haute fréquence ou des appels dans une boucle chaude ralentissent le job.
**How to avoid:** lectures aux frontières d'étape seulement (quelques dizaines par job), échantillonneur 10 à 20 Hz,
compteurs d'images par addition de `perf_counter` (deux appels par image) ; test de surcoût : job instrumenté
≤ 2 % plus long que non instrumenté sur `mille_conflits.ifc` (borne à fixer par le plan).

## Code Examples

### Recorder d'étapes (forme recommandée, testable sans Windows réel)
```python
# Source : conception de cette recherche ; horloge et lecteurs de mémoire injectables pour les tests unitaires
from __future__ import annotations
import time
from contextlib import contextmanager
from typing import Callable, Iterator

class Recorder:
    def __init__(self, *, clock: Callable[[], float] = time.perf_counter,
                 commit: Callable[[], int] = process_commit, peak: Callable[[], int] = job_peak,
                 cpu: Callable[[], float] = job_cpu_seconds, sink=None) -> None: ...

    @contextmanager
    def stage(self, name: str) -> Iterator[None]:
        self._begin(name)                 # ligne `begin` dans stages.jsonl
        try:
            yield
        except BaseException:
            self._end(name, error=True)   # la ligne `end` est écrite puis l'exception continue
            raise
        else:
            self._end(name)

    def add(self, counter: str, seconds: float) -> None: ...   # sous-compteurs (draw_s, png_s, serialize_s…)
    def summary(self) -> dict: ...         # le dict `timings` (JSON strict, sans NaN)
```

Usage dans `clash.py` (principe) : `with rec.stage("detect"): results = self.tree.clash_intersection_many(...)` ;
dans `render.py` / `bcfjob.py`, un paramètre optionnel `stats: Recorder | None = None` pour les sous-compteurs, sans
changer les sorties.

### Lecture du Job immédiat depuis le plugin (essai du 2026-12-14)
```python
# NULL : Job immédiat du processus appelant ; aucun droit à demander ; peut renvoyer le Job du lanceur du venv
ok = k32.QueryInformationJobObject(None, 9, ctypes.byref(info), ctypes.sizeof(info), None)
# Source : https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-queryinformationjobobject
```

### Temps processeur du Job
```python
# classe 1 : JOBOBJECT_BASIC_ACCOUNTING_INFORMATION (déjà définie dans jobobject.py), unités de 100 ns
cpu_s = (info.TotalUserTime + info.TotalKernelTime) / 1e7
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Aucune mesure, seulement le pic à la sortie (verdict `memory_limit`) | Durée, CPU et mémoire par étape dans `summary.timings` + `stages.jsonl` | Phase 6 | Toute optimisation suivante est décidée sur chiffres |
| `psutil` / working set pour « la mémoire » | Mémoire engagée du Job (`PeakJobMemoryUsed`, `PrivateUsage`) | Décision du conseil 2026-12-14 | Grandeur plafonnée par le Job ; voit OpenCASCADE |

**Deprecated/outdated:** aucune API Windows obsolète utilisée ; `PagefileUsage` vaut zéro sous Windows 7 et avant
(sans objet : Windows 10/11 seulement), `PrivateUsage` reste la lecture sûre.

## Open Questions

1. **Définition de « toutes les paires du jeu » (critère 4)**
   - Known : seules la maquette CVC (531 Mo) et la maquette ARC (51 Mo) sont sur ce PC ; 7 paires sur 18 du run réel
     ont échoué après détection ; des dossiers de tâches réels plus anciens existent sous `C:\BIM\travail`.
   - Unclear : si le critère exige les 18 paires (impossible sans les maquettes du testeur) ou les paires rejouables ici.
   - Recommendation : planifier « paires rejouables avec les maquettes présentes » et consigner les autres comme
     « à mesurer chez le testeur » ; le critère de la phase 11 (MES-03) reste sur le jeu CVC.
2. **Schéma IFC de la maquette lourde** : le cadrage la dit IFC2X3, le nom de fichier sur disque annonce IFC4. Peut
   changer la triangulation et les sélecteurs. Recommendation : lire `FILE_SCHEMA` (en-tête, pas le contenu) via le
   banc et le consigner dans le rapport anonymisé.
3. **Échantillonnage générique côté runner** : non retenu ; à rouvrir si le pilote prouve qu'un pic de production est
   invisible au plugin. Aucune décision à prendre maintenant.
4. **`settings` : interrupteur de mesure ?** La mesure est cheap et toujours active ; proposer un réglage
   `timings_sampler_hz` (0 = pas d'échantillonneur) seulement si le test de surcoût l'exige.
5. **Paramètres exacts de la paire lourde** (sélecteurs, seuil) : à relever dans le dossier du run du 09/12 (pipeline
   JARVIS, hors dépôt). Le planificateur prévoit une tâche de relevé ; ne rien inventer.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Windows 11 (kernel32, psapi) | mesure mémoire, Job Objects | ✓ | build 10.0.26300 | — |
| `uv` | env de plugin, worktree éventuel | ✓ | 0.12.17 | — |
| Python (dev) | pilote, tests | ✓ | 3.14.4 (`.venv`) | — |
| Env de plugin `bim` et `bcf` | banc, tests `bim`/`proc` | ✓ | `.cache/plugin-envs/py314/{bim,bcf}` (IfcOpenShell 0.9.0.post1) | `uv sync` (tests/_support/plugin_envs.py) |
| `deskgate-bcf.exe` | écriture BCF | ✓ | `.cache/plugin-envs/py314/bcf/Scripts/` | — |
| Maquette CVC lourde | mesure de référence | ✓ | 531 Mo, `C:\BIM\depot` | maquettes synthétiques / dossiers de tâches réels plus anciens |
| Maquette ARC | paires CVC × ARC | ✓ | 51 Mo, `C:\BIM\depot` | — |
| Autres maquettes du run réel (SAN, SPK, ELE) | 18 paires complètes | ✗ | — | à obtenir du testeur ; hors phase 6 |
| RAM | plafond 24 Go | ⚠ | ~32 Go installés, ~11 Go libres à l'instant T | libérer le PC ; sinon réduire le plafond et le consigner |
| Processeurs | rendu/parallélisme | ✓ | 24 logiques | — |
| Disque | sorties du banc | ✓ | ~668 Go libres sur C: | — |
| Docker, n8n, runner | — | non requis | — | le pilote remplace le runner |

**Missing dependencies with no fallback:** aucune pour le périmètre « paires rejouables ici ».
**Missing dependencies with fallback:** maquettes du testeur (hors phase 6) ; RAM libre à garantir par l'humain.

## Intervention humaine (classement `gsd-file-manuelle`)

À inscrire par le planificateur, une seule fois, au moment du plan :
- **Mesure de référence sur la maquette de 531 Mo** (plusieurs heures possibles, jusqu'à 24 Go engagés sur un PC de
  ~32 Go) : l'exécution est automatisable par le pilote (aucune étape manuelle de mesure). Ce qui exige la
  présence de l'auteur : **choisir le créneau et libérer le PC**. Le plan peut l'exprimer soit en tâche automatique
  lancée en arrière-plan avec ses garde-fous, soit en `checkpoint:human-action` **B3** (« lancer la commande dans un
  PowerShell externe, PC libre ») si l'auteur veut garder la main sur la machine. Le résultat (rapport de référence)
  est **consommé** par la phase 7 (mesure intermédiaire comparée) et par le contenu des phases 8 et 9 : si un humain doit
  produire ou valider les chiffres, la tâche est **B1** (`consumer` = « phase 7, rapport de référence »).
  Recommandation : tâche pilote automatique + un seul point B1 de relecture du rapport anonymisé avant commit.
- Aucune modification de `runner.toml` n'est nécessaire (le pilote porte le plafond) : pas de geste B3 sous
  `%LOCALAPPDATA%` (virtualisé par l'application MSIX).
- Vérification visuelle : aucune (pas d'interface). Rien de différable côté UI.
- Relecture de non-fuite des noms (rapport anonymisé) : à faire par l'exécuteur, vérifiable par `grep` sur une liste de
  termes interdits fournie par l'auteur (ne pas la commiter).

## Validation Architecture

> `workflow.nyquist_validation` vaut `true` dans `.planning/config.json` : section requise.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.1 (`--strict-markers`, `--import-mode=importlib`, `pythonpath = ["tests"]`) |
| Config file | `pyproject.toml` (`[tool.pytest.ini_options]`) ; marqueurs `unit`, `bim`, `proc` |
| Quick run command | `uv run pytest -m "unit" plugins/bim/tests/test_stages.py -x` |
| Full suite command | `uv run pytest -m "not e2e"` (gate du profil : `uv sync --locked`, `ruff check`, `ruff format --check`, `pyright`, `pytest -m "not e2e"`, `uv build --all-packages`, `pytest -m e2e`) |

Contraintes d'infrastructure : l'environnement de dev n'a ni `deskgate_bim` ni `ifcopenshell` ; les modules purs sont
testés « chargés par chemin » (modèle `test_grouping.py`). Les tests `bim`/`proc` exécutent l'Engine réel avec les
environnements uv des plugins (`ClashEnv`, durée de l'ordre de la minute, `memory_mb` déjà paramétrable). Pyright ne
couvre que `src` et `tests` (pas `plugins/**`), ruff couvre `plugins/**` (règle `S` : `# noqa: S603` pour les
sous-processus à liste d'arguments).

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| MES-01 | `Recorder` enregistre, dans l'ordre, durée par étape, agrège les appels répétés, ferme l'étape sur exception et la relance (dont `MemoryError`) | unit (horloge et lecteurs injectés) | `uv run pytest plugins/bim/tests/test_stages.py -x` | ❌ Wave 0 |
| MES-01 | Un job réel avec `bcf: true` et `snapshots: true` donne `summary.timings.stages` contenant `open, select_a, triangulate_a, detect, prepare, write_clashes, context, titles, bcf_doc, triangulate_conflicts, images, bcf_write, finalize` dans l'ordre, `seconds >= 0`, somme ≤ `total_s` | proc/bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -k etapes -x` | ❌ Wave 0 |
| MES-01 | Étapes non exécutées absentes (`bcf: false` ; `snapshots: false` ; sans conflit) | proc/bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -k absentes -x` | ❌ Wave 0 |
| MES-02 | Pic : un enfant qui alloue 200 Mo dans une étape fait monter `job_peak_mb` d'au moins 200 et `peak_exact` vaut vrai ; une étape suivante plus petite a `peak_exact` faux et `commit_end_mb` plus bas | unit Windows (processus réel, `ctypes`) | `uv run pytest plugins/bim/tests/test_stages_windows.py -x` | ❌ Wave 0 |
| MES-02 | Échantillonneur : démarre/s'arrête proprement (thread joint), `sample_gap_max_s` calculé avec un lecteur factice, drapeau aveugle > 1 s | unit | `uv run pytest plugins/bim/tests/test_stages.py -k echantillonneur -x` | ❌ Wave 0 |
| MES-02 | Un job tué ou en échec laisse `stages.jsonl` avec une ligne `begin` sans `end` pour l'étape fatale | proc/bim (échec provoqué : `memory_mb` très bas) | `uv run pytest plugins/bim/tests/test_clash_timings.py -k echec -x` | ❌ Wave 0 |
| COMP-01 (préparé) | L'ensemble des clés de `summary` de v0.1.0 est inclus dans les clés actuelles (liste figée dans le test) ; `data` et `clashes.json` inchangés ; `summary.timings` < 16 Ko ; JSON sans NaN | bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -k compat -x` | ❌ Wave 0 |
| MES-01/02 | Équivalence de comportement avec le tag v0.1.0 : `clashes.json` et `bcf-input.json` identiques octet à octet sur `cinq_gaines`, `mille_conflits`, `contexte` | bim (env dédié au tag, voir recette worktree) | `uv run pytest plugins/bim/tests/test_equivalence_v010.py -x` | ❌ Wave 0 (peut être une vérification de plan manuelle si le coût de l'env est jugé trop élevé) |
| Critère 3 | Rejeu fidèle : `replay_post.py` sur le dossier d'un job réel de scène synthétique reproduit `bcf-input.json` identique octet à octet et sans appeler la détection | bim | `uv run pytest plugins/bim/tests/test_bench_replay.py -x` | ❌ Wave 0 |
| Critère 3 | `bcf_scaling.py` : sorties (N, secondes, Mo), pente `b` finie et positive, sur 3 tailles synthétiques, sans importer `deskgate_bcf` (test AST du banc) | bim | `uv run pytest plugins/bim/tests/test_bench_bcf.py -x` | ❌ Wave 0 |
| Critère 4 | Pilote : tue le Job au délai (`--timeout-s` court), range `stages.jsonl`/`jobsamples.jsonl`, rapport sans chemin ni nom de fichier | proc | `uv run pytest tests/proc/test_bench_driver.py -x` | ❌ Wave 0 |
| Règles | Cœur sans BIM, aucun `shell=True`, frontière GPL après ajout des scripts | unit (existant) | `uv run pytest tests/architecture -x` | ✅ |
| Surcoût | Job instrumenté ≤ borne (à fixer, ex. +2 %) sur `mille_conflits.ifc`, médiane de 3 passes | bim (non bloquant si instable : mesure consignée) | `uv run pytest plugins/bim/tests/test_clash_timings.py -k surcout` | ❌ Wave 0 |

### Sampling Rate
- **Par commit de tâche :** `uv run pytest -m unit plugins/bim/tests/test_stages.py tests/architecture -x` (< 30 s).
- **Par fusion de vague :** `uv run pytest plugins/bim/tests -m "bim or unit"` (inclut les 13 fichiers BIM existants, qui
  ne doivent pas changer d'assertion).
- **Phase gate :** gate complet du profil vert (`uv run pytest -m "not e2e"`, ruff, pyright, `uv build --all-packages`)
  avant `/gsd:verify-work`.

### Wave 0 Gaps
- [ ] `plugins/bim/tests/test_stages.py` — recorder, agrégation, exception, JSON strict, échantillonneur (chargé par chemin)
- [ ] `plugins/bim/tests/test_stages_windows.py` — pic réel (enfant qui alloue), `commit_end` après libération, job immédiat
- [ ] `plugins/bim/tests/test_clash_timings.py` — étapes, absentes, échec, compatibilité, taille, surcoût
- [ ] `plugins/bim/tests/test_bench_replay.py`, `test_bench_bcf.py`, `tests/proc/test_bench_driver.py`
- [ ] `plugins/bim/tests/test_equivalence_v010.py` (ou vérification de plan équivalente)
- [ ] Scène synthétique plus lourde pour les tests de pic (optionnelle ; `mille_conflits.ifc` suffit pour le chemin complet)
- [ ] Framework : aucun à installer.

**Déterminisme du test de mesure :** ne jamais asserter une durée ou un pic absolu ; asserter la **structure** (noms,
ordre, types, bornes `>= 0`, inégalités entre champs) et des relations (pic ≥ taille allouée par un enfant contrôlé,
`peak_exact` cohérent avec la montée de `job_peak_mb`). Les durées exactes ne sont testées qu'avec horloge factice.

## Sources

### Primary (HIGH confidence)
- Microsoft Learn, `QueryInformationJobObject` : https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-queryinformationjobobject (NULL = Job du processus appelant, Job immédiat si imbriqué ; droit `JOB_OBJECT_QUERY` pour une poignée nominale)
- Microsoft Learn, `JOBOBJECT_EXTENDED_LIMIT_INFORMATION` : https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_extended_limit_information (`PeakProcessMemoryUsed`, `PeakJobMemoryUsed`, `JobMemoryLimit` = mémoire virtuelle engagée)
- Microsoft Learn, `PROCESS_MEMORY_COUNTERS_EX` : https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-process_memory_counters_ex (`PrivateUsage` = `PagefileUsage` = Commit Charge ; `PeakPagefileUsage` = pic de commit du processus)
- Code du dépôt : `src/deskgate/jobobject.py`, `src/deskgate/engine.py`, `src/deskgate/core/worker_protocol.py`, `src/deskgate_sdk/run.py`, `plugins/bim/src/deskgate_bim/*.py`, `plugins/bim/bcf/src/deskgate_bcf/*.py`, `tests/_support/*`, `plugins/bim/tests/*`
- Essais locaux du 2026-12-14 (voir « Mesure mémoire » et « Verrou Python ») : NULL depuis un worker dans un Job, pic 314-315 Mo pour 300 Mo alloués, `PrivateUsage` 315 → 15 Mo après libération, Job immédiat distinct du Job de Deskgate, écarts de l'échantillonneur, écriture BCF à N sujets

### Secondary (MEDIUM confidence)
- Recherche web (2026) sur IfcOpenShell, itérateur et SWIG : rien d'établi sur le verrou ; seul l'essai local fait foi (https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.7.0/src/ifcopenshell-python/docs/ifcopenshell/geometry_iterator.rst?plain=true cité sur l'itérateur multicœur)
- `.arthemis/reports/llm-council-2.md`, `.arthemis/reports/cadrage-2.md` (décisions amont, pas des faits mesurés)

### Tertiary (LOW confidence)
- Extrapolation du coût d'écriture BCF à plusieurs milliers de sujets (une seule série de mesures sur 526 sujets, machine non dédiée)
- Généralisation du comportement du verrou à la maquette réelle (essai sur maquette synthétique)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — stdlib + `ctypes`, aucune dépendance nouvelle, signatures éprouvées par essai.
- Architecture: MEDIUM-HIGH — frontières lues dans le code ; Job immédiat et monotonie vérifiés ; verrou Python
  mesuré sur scène synthétique seulement.
- Pitfalls: HIGH pour les pièges mesurés (Job immédiat, monotonie, perte des mesures en échec), MEDIUM pour le surcoût
  et l'extrapolation BCF.

**Research date:** 2026-12-14
**Valid until:** 2027-01-13 (pile Windows stable ; revoir si IfcOpenShell est mis à jour au-delà de 0.9.0.post1)
