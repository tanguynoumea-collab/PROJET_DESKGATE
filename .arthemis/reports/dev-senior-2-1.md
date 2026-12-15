# Rapport dev-senior — Deskgate, cycle 2 (AUDIT_SENIOR, version cible 0.2.0)

> **Mode automatique : phases 0 à 3 enchaînées, point de contrôle de la Phase 1 levé par l'auteur.** La cartographie
> (`ARCHITECTURE.md`, même dossier) n'a pas été validée par un humain avant le diagnostic.
>
> HEAD `25adabc` (code identique au dernier gate vert `13f9bcc`), branche `cycle/optimisation-post-traitement`.
> Lecture seule : rien n'a été écrit dans le dépôt ; `git status --porcelain` vide avant et après.
> Livrables : ce fichier, `ARCHITECTURE.md`, sorties d'outils et sondes dans
> le dossier temporaire de session (hors dépôt).
>
> Vérité-terrain (commandes reproductibles, sorties dans le dossier ci-dessus) :
> - `uvx radon==6.0.1 cc -s -n C` et `mi -s` sur `src`, `plugins/bim/src`, `plugins/bim/bcf/src` (`radon_cc.txt`,
>   `radon_mi.txt`) ;
> - `npx --yes jscpd@4 --min-lines 10` sur les mêmes dossiers : `Found 9 exact clones with 295(2.64%) duplicated
>   lines in 62 (3 formats) files` (`jscpd.txt`) ;
> - tests ciblés `uv run --locked pytest -p no:cacheprovider tests/architecture tests/plugins
>   tests/unit/test_architecture_doc.py tests/unit/test_compose.py tests/fs/test_depot_anonyme.py
>   tests/fs/test_engine_control_dir.py tests/proc/test_worker_cwd.py tests/proc/test_mcp_cwd.py
>   tests/fs/test_supervisor_restart.py tests/fs/test_sender_retry.py tests/fs/test_store_recovery.py` →
>   **`138 passed in 26.89s`** (`pytest_cible.txt`) ;
> - deux sondes jetables, interpréteur `.venv` du dépôt en `-I`, bases sous le scratchpad : `probe_repos.py`
>   (`probe_repos.txt`) et `probe_joblog.py` (`probe_joblog.txt`) ;
> - `git diff v0.1.0..HEAD` (code du cœur : +387 / −55 lignes ; `api/`, `jobs.py`, `sender.py`, `jobobject.py`,
>   `core/paths.py`, `core/redact.py`, `core/payload.py`, `core/callback_policy.py`, `scheduler.py`, `installer.py`
>   **inchangés** depuis la certification du cycle 1) ; comparaison des paquets de `uv.lock` entre `v0.1.0` et HEAD :
>   identiques (`diff` code 0).

## Synthèse

État général : le **runner reste solide** et les corrections de la phase 12.1 tiennent à la lecture comme aux tests
(dossier de contrôle privé, dossier courant privé du worker, de l'enfant de détection et du serveur MCP, racine
refusée si jonction, montage `travail` en lecture seule). Le cycle 2 a peu touché au cœur ; la dette est dans le
plugin et dans la distribution.

**Aucun finding BLOQUANT pour la publication 0.2.0**, sous six conditions de publication listées plus bas. En
revanche, à HEAD, **P4 et P5 ne sont pas tenus** : ils ne le deviennent que si la phase de publication absorbe ce que
son plan actuel ne contient pas (documentation « cible v0.2 », installation du runner hors lock), et P4 exige une
dérogation écrite pour le plugin.

Trois risques principaux :
1. **Mise à jour dans le mauvais ordre = corrections 12.1 annulées sans bruit** : plugins éditables mis à jour par
   `git pull`, runner 0.1.0 encore installé → `input.json` et fichiers de dialogue retombent dans le partage
   (DS2-ARCH-5).
2. **Verrous SQLite au repos non expliqués** depuis le 27/10 (item `sqlite-verrou-repos`, majeur, ouvert) ; le sender
   prend un verrou d'écriture chaque seconde et le mode WAL n'est jamais vérifié (DS2-ARCH-1).
3. **La documentation publique promet pour « v0.2 » ce que 0.2.0 ne livre pas** (≈ 25 mentions) (DS2-MAINT-1).

Trois forces : rappel en outbox écrit dans la même transaction que l'état terminal (`store.py:270-290`, `:246`) ;
isolement par ligne du sender et par tâche de l'engine (`sender.py:133-139`, `engine.py:250-257`) ; frontière du
cœur et frontière GPL vérifiées par outil et inchangées (aucun paquet ajouté au lock au cycle 2).

## Verdict par point d'audit

| Point | Verdict | Preuves |
|---|---|---|
| **P1 Reprise fiable** | **Tenu avec réserves** | Tenu : écriture terminale et ligne `callbacks` dans une transaction gardée par `WHERE status=?` (`store.py:270-290`, `_callback_and_audit` `:246`) ; recovery au démarrage (`runtime.py:190`) et par le superviseur (`supervisor.py:181-221`, `runtime.py:217-222`) ; verdict non écrit gardé et rejoué (`engine.py:302-308`, `:310-325`) ; suivi isolé par tâche à N tâches (`engine.py:250-257`, `:477-491`) ; dossier de contrôle effacé dans un `finally` qui ne lève jamais (`engine.py:493-503`, `:786-798`) ; sender isolé par ligne (`sender.py:133-139`, DS-ARCH-2 fermé) ; abandon borné en code 6 (`supervisor.py:58-74`). Tests ciblés verts (138). Réserves : DS2-ARCH-1 (verrous au repos, cause inconnue) ; FIAB-01 à N > 1 (expérimental, défaut 1, reporté) ; DS2-SCAL-2 (400/422 réessayés 24 h, inchangé) ; FIAB-03 (`fut.result()` sans délai, `renderpool.py:391` : un rendu bloqué fait finir la tâche en `timeout` sans BCF ; état terminal et rappel toujours garantis par l'échéance de l'engine). |
| **P2 Frontières de sécurité** | **Tenu avec réserves** | Tenu : `git grep` de `shell=True`, `os.system`, `os.popen`, `BREAKAWAY_OK` → aucun usage (seulement la docstring `jobobject.py:4` et `:156`) ; tous les `Popen`/`run` en liste (`jobobject.py:188`, `clash.py:1423`, `bcfjob.py:44`, `scheduler.py:275,364`) ; Job créé `KILL_ON_JOB_CLOSE`, processus suspendu puis assigné (`jobobject.py:156-209`) ; chemins revalidés au lancement (`engine.py:347-366`) ; écoute `127.0.0.1` (`core/config.py:207`), jeton sauf `/health` (`api/middleware.py:52`) ; SEC-013 à 016 fermés : `input.json` privé (`engine.py:411-432`), dossier courant privé du worker (`engine.py:443`), de l'enfant (`clash.py:1422-1425`, `-P`) et du serveur MCP (`mcp_call.py:77-81`), racine jonction refusée (`engine.py:414`, `:804-815`, `:827-831`), `travail` en lecture seule (`n8n/docker-compose.yml:54-57`). Réserves : DS2-ARCH-2 (`job.log` lu à travers un lien et rendu par l'API, sonde) ; cache de géométrie (SEC-007/008) désactivé par défaut (`clash.py:52-53`) et réglable seulement par `runner.toml`, sans avertissement dans `plugins/bim/README.md:111-114` ; AM-3 (reporté). |
| **P3 Cœur générique et licences** | **Tenu** | `git grep -i -E "ifc|bcf|clash|deskgate_bim|snapshot|geometry" -- 'src/**/*.py'` → une occurrence, en commentaire (`store.py:680`) ; seul `plugins/bim/bcf/src/deskgate_bcf/writer.py:22-25` importe `bcf` ; ensemble des paquets de `uv.lock` identique à `v0.1.0` (aucune licence nouvelle) ; `tests/architecture` et `tests/plugins` (licences, `bcf` absent de l'environnement BIM, exclusion du sdist) verts. |
| **P4 Reprenabilité** | **Non tenu pour le plugin ; tenu avec réserves pour le runner** | Plugin : `clash.py - C (0.00)` (radon mi), 1 527 lignes, `render_phase D (28)`, `read_settings D (23)`, `detect_phase D (23)` ; séquence écrite trois fois (ARCH-001, reporté 999.13). Runner : docstrings fidèles (`engine.py:1-13`, `sender.py:1-14`, `supervisor.py:1-17`), mais `engine.py` passe de MI 16,14 à **11,48** et `_launch_inner` de C (14) à **C (16)** (DS2-ARCH-4). Documentation : `ARCHITECTURE.md:12` titre « État livré en v0.1 » une section qui décrit du code 0.2 ; ≈ 25 « cible v0.2 » deviennent faux à la publication (DS2-MAINT-1) ; pipeline `ifc.clash` non décrit (MAINT-003, reporté). |
| **P5 Prêt à distribuer** | **Non tenu à HEAD ; tenable à la publication sous conditions** | Tenu : n8n épinglé par tag et digest (`n8n/docker-compose.yml:29`), Postgres par digest (`:15`) ; plugins installés `uv sync --locked` (`AGENTS.md:105-111`) ; `scheduler.py` et `installer.py` inchangés depuis la certification ; `doctor` gagne deux contrôles (`doctor.py:115`, `:130`). Non tenu : runner installé par `uv tool install .` (`AGENTS.md:40`, `README.md:16`), qui **n'applique pas le lock** (`uv tool install --help` de uv 0.12.17 : aucune option `--locked`, seulement `-c/--constraints`) (DS2-MAINT-2) ; versions 0.1.0 partout et `__version__` des plugins en dur hors `fichiers_version` (`deskgate_bim/__init__.py:11`, `deskgate_bcf/__init__.py:4`) ; plugins éditables (LIV-001, prévu) ; `AGENTS.md:38` `<organisation>` ; `AGENTS.md:162` (« ne pas modifier sa configuration ») contredit `n8n/README.md:81` (monter `travail` en `:ro`) ; `README.md:11` « Statut : v0.1 » ; recette 12.1-D1 non jouée. |

## Conditions de publication (aucune n'est un finding bloquant, toutes sont nécessaires)

1. Jouer la recette **12.1-D1** (compose réel, `travail` en lecture seule, BCF lisible depuis n8n) : déjà déclarée
   « blocks: publication » par la phase 12.1 ; je la confirme.
2. Exécuter **LIV-001** et la **procédure de mise à jour** prévues, en imposant l'ordre « runner d'abord » et un
   contrôle de version (DS2-ARCH-5) : sans cela, une mise à jour partielle annule SEC-013 sans signal.
3. Ajouter au plan de publication **LIV-007 / DS2-MAINT-1** (renuméroter « cible v0.2 », titre de la section livrée,
   statut du README), aujourd'hui absent de la liste prévue.
4. Ajouter **DS2-MAINT-2** (installation du runner contrainte par le lock), ou consigner la dérogation à P5.
5. Consigner une **dérogation explicite à P4** pour le plugin (ARCH-001 reporté), puisque `AUDIT_POINTS.md` juge ce
   point « avant chaque publication ».
6. Consigner le sort de l'item **`sqlite-verrou-repos`** (majeur, ouvert depuis le 27/10, sa condition de levée est
   « cause identifiée et corrigée, ou renonciation consignée ») ; la proposition P2-04 donne de quoi l'instrumenter.

## Findings par axe

Classement en plus du barème de la skill : **BLOQUANT 0.2.0** ou **non bloquant**. Aucun BLOQUANT.

### Axe 1 — Architecture

#### [DS2-ARCH-1] Verrous SQLite au repos : le sender prend un verrou d'écriture chaque seconde et le mode WAL n'est jamais vérifié
- **Axe** : architecture — **Point** : P1 — **Sévérité** : Hypothèse à vérifier (mécanisme certain, lien causal non prouvé) — **Non bloquant** (inchangé depuis 0.1.0, aucune régression au cycle 2)
- **Preuve** :
  - Sonde `probe_repos.py` (vrais `Sender.tick` et `Engine.tick`, base vide, `set_trace_callback`) :
    `sender au repos : 10 tours, BEGIN IMMEDIATE=10, COMMIT=10` ; `engine au repos : 10 tours, BEGIN=0`.
  - `store.py:555` : `with tx(conn):` englobe la recherche, même quand rien n'est dû ; `sender.py:95` `poll: float = 1.0`.
  - `store.py:173` : `conn.execute("PRAGMA journal_mode=WAL")`, résultat jamais lu ; aucun autre `journal_mode` dans
    `src/` ni dans `doctor.py`.
  - `.arthemis/state.json:129-138` : `sqlite-verrou-repos`, « 9 database is locked au repos sous 0.1.0 (sender recree,
    engine 1/5) », gravité majeur, statut ouvert, propriétaire ia.
- **Constat** : au repos, le sender demande le verrou d'écriture 86 400 fois par jour ; c'est lui qui reçoit
  `database is locked` si quoi que ce soit tient la base plus de 5 s (`store.py:134` `busy_timeout=5000`). L'erreur de
  l'engine (lecteur pur au repos) n'est explicable en WAL que par une récupération ou une remise à zéro du WAL, ou si
  la base n'est **pas** en WAL, ce que rien ne contrôle.
- **Pourquoi c'est un problème** : 5 erreurs consécutives tuent le sender (`sender.py:284-288`) ; 4 recréations en
  600 s arrêtent le runner en code 6, sans relance avant la prochaine session. Le constat de production existe ; la
  cause n'est pas instrumentée.
- **Refactoring proposé** : P2-04 (lecture avant écriture, iso-fonctionnel ; journaliser le mode effectif).

#### [DS2-ARCH-2] `job.log` est lu à travers un lien et rendu par `GET /jobs/{id}/logs`
- **Axe** : architecture (frontière) — **Point** : P2 — **Sévérité** : Mineur (mécanisme prouvé ; vecteur depuis le
  conteneur non prouvé) — **Non bloquant** (fermé pour le compose du dépôt par le montage en lecture seule)
- **Preuve** :
  - `jobs.py:195-202` : `path = Path(row.work_dir) / "job.log"`, `path.stat()`, `path.open("rb")`, sans contrôle de
    lien ni d'appartenance.
  - Sonde `probe_joblog.py` (vrai `JobsService.read_logs`) : `job.log` remplacé par un lien dur vers un fichier hors
    du partage → `nlink : 2`, `après lien dur : CONTENU HORS PARTAGE signature=*** ligne2`.
  - `ARCHITECTURE.md:205-208` affirme que l'altération de ces fichiers « ne donne au conteneur que ce que l'API lui
    donne déjà ».
  - `AGENTS.md:162` (n8n déjà installé : « ne pas modifier sa configuration ») contre `n8n/README.md:81` (« Monter de
    même le dossier des tâches en lecture seule »).
- **Constat** : le runner suit le lien ; la signature est masquée (`redact_signature`), le reste du fichier non. Un
  lien dur créé depuis le conteneur ne vise que des fichiers déjà visibles dans le partage ; le vrai vecteur serait un
  lien symbolique ou une jonction que Win32 suit, **non vérifié** depuis Docker Desktop.
- **Pourquoi c'est un problème** : la phrase d'`ARCHITECTURE.md` est trop forte pour `job.log` ; pour un n8n déjà
  installé avec `/data` en écriture (cas prévu par `AGENTS.md` §5), la garantie repose sur une hypothèse de plateforme.
- **Refactoring proposé** : P2-05 (ouverture sûre : refus d'un point d'analyse ou de `st_nlink > 1`, iso-fonctionnel
  pour un `job.log` normal) et correction des deux phrases de documentation.

#### [DS2-ARCH-3] Cycle de vie du dossier de contrôle réparti sur quatre modules ; un engine recréé laisse le dossier
- **Axe** : architecture — **Point** : P4 (et hygiène P1) — **Sévérité** : Mineur — **Non bloquant**
- **Preuve** : chemin `locations.py:38-43` ; défaut recopié `engine.py:194-196` (`db_path.parent / "control"`) ;
  création, refus et effacement dans `engine.py:411-418`, `:493-503`, `:786-845` ; purge appelée par `runtime.py:199`
  seulement au démarrage ; contrôle `doctor.py:130-146`. Sonde `probe_repos.py` (`Engine.stop()` comme
  `supervisor.py:184`, `recover_interrupted`, engine neuf) : `après recover ['a1b2c3d4e5f6'] et engine neuf : dossier
  de contrôle présent : True, contenu : ['input.json']`.
- **Constat** : des utilitaires de système de fichiers (`_is_reparse_point`, `_remove_tree`, `purge_control_root`)
  vivent dans `engine.py` et `runtime` les importe de là ; la règle d'emplacement existe en deux copies ; après une
  recréation du thread, le dossier des tâches interrompues reste jusqu'au prochain démarrage du runner.
- **Pourquoi c'est un problème** : sans effet de sécurité (dossier privé, `input.json` sans secret), mais c'est le
  module le plus gros du cœur qui absorbe une responsabilité de plus ; un futur appelant d'`Engine` sans
  `control_root` dépend d'une égalité implicite `db_path.parent == home`.
- **Refactoring proposé** : P2-06 (module `control.py`).

#### [DS2-ARCH-4] La construction du lancement grossit dans `Engine._launch_inner` (reprend et aggrave DS-ARCH-4)
- **Axe** : architecture — **Point** : P4 — **Sévérité** : Mineur — **Non bloquant**
- **Preuve** : radon `M 340:4 Engine._launch_inner - C (16)` (cycle 1 : C (14)) ; `src\deskgate\engine.py - B (11.48)`
  (cycle 1 : B (16,14)) ; `engine.py:367-406` (réglages MCP, env du serveur visé, part de cœurs) mêlés aux effets
  `:407-450` (deux `mkdir`, refus de jonction, `input.json`, lanceur).
- **Constat** : chaque ajout du cycle (part de cœurs, dossier privé, échéance) est entré dans la même méthode.
- **Refactoring proposé** : P2-06 (`core/launch.py`, fonction pure `build_launch`).

#### [DS2-ARCH-5] Repli silencieux sur le dossier de travail : une mise à jour partielle annule SEC-013 sans signal
- **Axe** : architecture — **Point** : P2, P5 — **Sévérité** : Majeur — **Non bloquant à condition** que la phase de
  publication exécute LIV-001 et une procédure de mise à jour « runner d'abord » avec contrôle de version
- **Preuve** :
  - `deskgate_sdk/run.py:76` `self.control_dir = inp.get("control_dir") or inp["work_dir"]` ; `clash.py:1223-1227`
    (`control_dir_of` : « repli sur le dossier de travail (runner v0.1.0, banc) »).
  - `AGENTS.md:132-135` : plugins éditables, « un changement de code d'un plugin est donc pris au prochain job » ;
    `AGENTS.md:180-187` : la mise à jour ne nomme que le runner.
  - Runner 0.1.0 : `input.json` dans le dossier de travail et dossier courant du worker = dossier de travail (SEC-013,
    `audits/saas-council-2026-12-15.md:143-148`).
- **Constat** : après un `git pull` sans réinstallation du runner, le plugin 0.2 tourne sous un runner 0.1.0 :
  `input.json` reste dans le partage, les `detect-*.json` y retournent, et rien (ni `doctor`, ni le résumé) ne le dit.
- **Pourquoi c'est un problème** : la correction de sécurité majeure du cycle dépend de l'ordre d'une procédure
  manuelle suivie par deux utilisateurs dont le clone sert aussi au développement (LIV-001).
- **Refactoring proposé** : P2-01 (contrôle de version dans `doctor`, avertissement additif du plugin).

### Axe 2 — Logique dupliquée

`jscpd` : 9 clones, 295 lignes (2,64 %). Six sont les contrats `bcf-write` v1 à v3 recopiés de part et d'autre de la
frontière GPL (**duplication voulue**, égalité testée par `tests/plugins/test_contract_equality.py`) ; deux sont les
structures ctypes `jobobject.py:25-74` ↔ `stages.py:42-91` (**voulue** : le plugin n'importe pas le cœur ; MAINT-011
propose un test d'égalité des `_fields_`) ; le dernier est DS-DUP-2. La séquence d'orchestration écrite trois fois
dans le plugin (ARCH-001) est une duplication structurelle que `jscpd` ne voit pas.

#### [DS2-DUP-1] Duplications du cycle 1 toujours ouvertes
- **Axe** : duplication — **Point** : P2, P4 — **Sévérité** : Mineur — **Non bloquant**
- **Preuve** : DS-DUP-1 aiguillage des chemins `jobs.py:117-136` ↔ `engine.py:347-363` ; DS-DUP-2 jscpd
  `src\deskgate\engine.py [697:30 - 710:19]` ↔ `src\deskgate\sender.py [263:56 - 276:20]` ; DS-DUP-3 codes de sortie
  `runtime.py:49-53`, `supervisor.py:32` ↔ `scheduler.py:332-338`.
- **Constat** : inchangées ; DS-DUP-1 reste la plus coûteuse : l'exécuteur `cli` devra être ajouté aux deux endroits.
- **Refactoring proposé** : P2-07.

### Axe 3 — Goulots de performance

#### [DS2-PERF-1] Conclusion d'une tâche : jusqu'à 7 s bloquantes dans le thread engine
- **Axe** : performance — **Point** : P1 (indirect) — **Sévérité** : Mineur (coût mécanique certain, impact à N = 1
  négligeable) — **Non bloquant**
- **Preuve** : `_reap` attend `proc.wait(WAIT_AFTER_KILL_S)` = 5 s au plus (`engine.py:86`, `:546-551`) puis
  `_release` boucle jusqu'à `RELEASE_WAIT_S` = 2 s avec `time.sleep(0.05)` (`engine.py:87`, `:493-497`), dans le tour.
- **Constat** : à N tâches qui finissent ensemble, le tour dure jusqu'à 7 s × N ; le seuil `stale` de l'engine est
  30 s (`core/health.py:15`). Sans conséquence à N = 1 (défaut) ; pèse sur l'option expérimentale.
- **Refactoring proposé** : aucun avant une décision sur le parallélisme (PER-012) ; le noter dans 999.13 avec FIAB-01.

### Axe 4 — Risques de scalabilité (croissance des données)

#### [DS2-SCAL-1] Dossiers de tâche jamais purgés ; une tâche tuée y laisse aussi `meshes/`
- **Axe** : scalabilité — **Point** : P5 — **Sévérité** : Mineur — **Non bloquant**
- **Preuve** : effacement du magasin seulement sur le chemin normal (`clash.py:779`, `:783-788`) ; un `timeout`, une
  annulation ou `memory_limit` passent par `TerminateJobObject` (`engine.py:518-523`) ; aucun code de purge des
  dossiers de travail dans `src/` (`cli.py:88` `purge` ne touche que `data`). Tailles mesurées par l'auteur :
  `mesh_store_bytes` de 1,1 à 14,7 Mo (`docs/mesures/phase-10-serie-f.json`, `phase-11-jeu-auteur.json`).
- **Constat** : DS-SCAL-2 du cycle 1, élargi par le cycle 2 (`meshes/`, `snapshots/`, `bcf-input.json`).
- **Refactoring proposé** : suggestion produit S2 (purge des dossiers, 999.8).

#### [DS2-SCAL-2] Les réponses 400 et 422 restent réessayées 24 h
- **Axe** : scalabilité — **Point** : P1 — **Sévérité** : Mineur — **Non bloquant**
- **Preuve** : `core/callback_policy.py:69` `if status in (401, 403, 404):` (fichier inchangé depuis `v0.1.0`).
- **Constat** : DS-SCAL-3 du cycle 1, inchangé ; ≈ 290 essais et autant de lignes d'audit avant abandon.
- **Refactoring proposé** : P-07 du cycle 1, toujours valable (non iso-fonctionnel, décision de l'auteur).

### Axe 5 — Maintenabilité

#### [DS2-MAINT-1] La documentation publique annonce pour « v0.2 » ce que 0.2.0 ne livre pas
- **Axe** : maintenabilité — **Point** : P4, P5 — **Sévérité** : Majeur (critère de publication explicite) —
  **Non bloquant** si ajouté à la phase de publication (il n'est pas dans la liste prévue)
- **Preuve** : `ARCHITECTURE.md:12` « État livré en v0.1 » (la section décrit le dossier de contrôle et le
  parallélisme, code 0.2) ; `ARCHITECTURE.md:88-96` (huit fonctions « cible v0.2 »), `:126-131`, `:194-195`, `:234`,
  `:267`, `:277-278`, `:347`, `:353-354`, `:385`, `:411`, `:415` ; `README.md:8-9` (« ligne de commande en v0.2 »),
  `README.md:11` « Statut : v0.1 » ; `AGENTS.md:102-103` (« `deskgate plugin add` arrive en v0.2 »). Correspond à
  LIV-007 (validé par le council, rang 2), absent de 999.13 et de la liste de publication transmise.
- **Constat** : à la pose du tag `v0.2.0`, toutes ces phrases deviennent fausses ; le test `test_architecture_doc`
  vérifie les références, pas les numéros de version.
- **Refactoring proposé** : P2-02 (documentaire).

#### [DS2-MAINT-2] Le runner s'installe hors du lock
- **Axe** : maintenabilité (distribution) — **Point** : P5 — **Sévérité** : Majeur (critère P5 « versions figées par
  le lock » non tenu pour le runner) — **Non bloquant** (même situation qu'en 0.1.0, publiée ; casse visible et
  réversible) ; à ajouter à la phase de publication ou à consigner en dérogation
- **Preuve** : `AGENTS.md:40` et `README.md:16` `uv tool install .` ; `uv tool install --help` (uv 0.12.17) n'offre que
  `-c, --constraints <CONSTRAINTS>`, aucune option `--locked` ; bornes ouvertes `pyproject.toml:6`
  (`mcp>=2.3,<3`, `httpx2>=2.15,<3`, `pydantic>=2.14,<3`, `platformdirs>=4.13`) ; backlog 999.3 depuis le cycle 1.
- **Constat** : chaque installation ou `uv tool install --force .` résout de nouveau les dépendances du runner ; la
  combinaison installée chez l'utilisateur n'est pas celle du gate.
- **Refactoring proposé** : P2-03.

#### [DS2-MAINT-3] Guide d'installation inexact sur deux points
- **Axe** : maintenabilité — **Point** : P5 — **Sévérité** : Mineur — **Non bloquant**
- **Preuve** : `AGENTS.md:38` `git clone https://github.com/<organisation>/deskgate.git` (DS-MAINT-2 du cycle 1,
  backlog 999.8) ; `AGENTS.md:162` contre `n8n/README.md:81` (voir DS2-ARCH-2).
- **Refactoring proposé** : P2-02.

#### [DS2-MAINT-4] Plugin `ifc.clash` non reprenable en 10 minutes (rappel d'ARCH-001, reporté)
- **Axe** : maintenabilité — **Point** : P4 — **Sévérité** : Majeur — **Non bloquant** (pas d'effet sur le
  comportement ; reporté par décision de l'auteur, 999.13)
- **Preuve** : radon `clash.py - C (0.00)` ; `F 665:0 render_phase - D (28)`, `F 499:0 read_settings - D (23)`,
  `F 977:0 detect_phase - D (23)`, `F 1395:0 _run_child - C (17)` ; 1 527 lignes ; aussi `triangulate.py`
  `triangulate_batch - D (26)`, `renderpool.py` `_pooled - D (23)`, `geomcache.py` `evict - D (22)`.
- **Constat** : non re-débattu ; je n'ajoute que la conséquence formelle : P4 ne peut pas être déclaré tenu pour
  0.2.0, il faut une dérogation écrite.

#### [DS2-MAINT-5] Petits restes du cycle 1 et version des plugins en dur
- **Axe** : maintenabilité — **Point** : P1 (indirect), P4, P5 — **Sévérité** : Mineur — **Non bloquant**
- **Preuve** : DS-MAINT-3, `COMMIT` hors du `try` (`store.py:143-152`, inchangé) ; DS-MAINT-5, docstrings fausses
  (`jobobject.py:3-4`, `instance.py:3`), aggravées : `doctor.py` importe aussi `ctypes` depuis le cycle 2
  (`doctor.py:8`, ARCH-008) ; LIV-005, `__version__ = "0.1.0"` en dur (`deskgate_bim/__init__.py:11`,
  `deskgate_bcf/__init__.py:4`) alors que `profil.fichiers_version` ne liste que les trois `pyproject.toml`
  (`.arthemis/state.json:16-20`).
- **Refactoring proposé** : P2-07.

## Suivi des constats ouverts des rapports dev-senior du cycle 1

| ID | Sort à HEAD | Preuve |
|---|---|---|
| DS-ARCH-1, DS2-2, DS3-1, DS3-2 | fermés (certifiés au cycle 1), fichiers inchangés | `git diff v0.1.0..HEAD` vide sur `core/payload.py` ; `mcp_call.py` : seul `cwd` change |
| DS-ARCH-2 | fermé, inchangé | `sender.py:133-139` |
| DS-ARCH-3 | fermé, inchangé ; documenté | `ARCHITECTURE.md:61-62` |
| DS-ARCH-4 | **aggravé** → DS2-ARCH-4 | radon C (14) → C (16) |
| DS-ARCH-5 (file sans durée de vie en file) | ouvert, inchangé ; atténué seulement si N > 1 | `store.py:386-409` |
| DS-DUP-1, DS-DUP-2, DS-DUP-3 | ouverts → DS2-DUP-1 | voir ce finding |
| DS-DUP-4 (MNT-002) | ouvert, 999.1 | `store.py` inchangé sur ce point |
| DS-PERF-3 (ligne `events.jsonl` > 1 Mio) | ouvert, 999.5 | `engine.py:560-562` |
| DS-SCAL-2 | ouvert, **élargi** → DS2-SCAL-1 | `clash.py:779-788` |
| DS-SCAL-3 | ouvert → DS2-SCAL-2 | `callback_policy.py:69` |
| DS-MAINT-1, DS2-3 | fermés au cycle 1 ; **rechute** à la publication → DS2-MAINT-1 | `ARCHITECTURE.md:12`, `:88-96` |
| DS-MAINT-2 | ouvert, 999.8 → DS2-MAINT-3 | `AGENTS.md:38` |
| DS-MAINT-3, DS-MAINT-5 | ouverts → DS2-MAINT-5 (DS-MAINT-5 aggravé) | `store.py:143-152`, `doctor.py:8` |
| DS-MAINT-4 | = LIV-001, prévu en publication ; conséquence nouvelle → DS2-ARCH-5 | `AGENTS.md:132-135` |
| DS2-1 (`NaN` dans `params` de `POST /jobs`) | ouvert, 999.8 | `jobs.py:144` `json.dumps(req.params, ensure_ascii=False)` sans `allow_nan=False` |
| DS2-4, DS4-1, DS4-2, DS4-3, DS3-3 | ouverts, 999.8 à 999.10 | fichiers inchangés |

Aucun constat ouvert du cycle 1 n'a été aggravé jusqu'à devenir bloquant.

## Plan de refactoring priorisé (propositions, rien n'est appliqué)

Ordre : Majeur puis Mineur, regroupé par zone. P2-01 à P2-03 relèvent de la phase de publication ; les autres du
backlog.

### P2-01 — Version du runner vue par le plugin et par `doctor` (DS2-ARCH-5) — effort S
- **Diff proposé** (additif, pas strictement iso-fonctionnel : un avertissement de plus) :
  ```diff
  # plugins/bim/src/deskgate_bim/clash.py (control_dir_of)
   private = getattr(ctx, "control_dir", None)
   if isinstance(private, str) and private:
       return Path(private)
  +rec_warn(ctx, "control_dir_missing",
  +         "Runner antérieur à 0.2.0 : fichiers de dialogue dans le dossier de travail (partage).")
   return Path(ctx.work_dir)
  # src/deskgate/doctor.py : nouveau contrôle
  +def check_plugin_runner_skew(cfg) -> Check:
  +    # lit importlib.metadata.version("deskgate-bim") dans l'environnement du plugin (python de la capacité,
  +    # sous-processus `python -c`), compare à __version__ du runner ; avertit si plugin > runner
  ```
  Côté procédure (`AGENTS.md` « Mettre à jour ») : réinstaller le runner **avant** les plugins, puis `deskgate doctor`.
- **Preuve d'iso-fonctionnalité attendue** : sorties de `ifc.clash` inchangées avec un runner 0.2 (le repli n'est pas
  pris) ; `test_sorties_identiques_child_inline` vert ; nouveau test : `ctx` sans `control_dir` → avertissement présent.
- **Risque résiduel** : l'avertissement ne protège pas, il signale ; la protection reste la procédure (LIV-001).

### P2-02 — Documentation alignée sur 0.2.0 (DS2-MAINT-1, DS2-MAINT-3, partie doc de DS2-ARCH-2) — effort S à M
- Renommer `ARCHITECTURE.md:12` en « État livré en 0.2 » et `:86` en « Absent en 0.2 (cible) » ; remplacer chaque
  « cible v0.2 » par la version réellement visée ou « cible (non planifiée) » ; `README.md:8-11`, `AGENTS.md:102-103`.
- `AGENTS.md:38` : URL réelle du dépôt ; `AGENTS.md:162` : aligner sur `n8n/README.md:81` (monter `travail` en `:ro`).
- `ARCHITECTURE.md:205-208` : restreindre l'affirmation aux fichiers lus comme JSON, ou citer la garde de P2-05.
- **Preuve attendue** : `tests/unit/test_architecture_doc.py` vert ; ajouter un test qui refuse « cible v0.2 » quand
  la version du paquet est ≥ 0.2 (verrou de rechute).

### P2-03 — Installer le runner sous les contraintes du lock (DS2-MAINT-2) — effort S
- **Proposition** (à vérifier sur uv 0.12.17 avant de documenter) : produire depuis le lock un fichier de contraintes
  du seul paquet `deskgate`, par exemple `uv export --frozen --no-dev --package deskgate --no-emit-workspace
  --no-hashes -o constraints.txt`, puis `uv tool install . -c constraints.txt` (`-c` existe, sortie d'aide ci-dessus).
  Versionner ce fichier, ou l'ajouter à la procédure et à la CI.
- **Preuve attendue** : `uv tool install` dans un dossier jetable donne exactement les versions de `uv.lock`
  (comparaison `uv tool list --show-paths` + `pip freeze` de l'environnement de l'outil).
- **Risque résiduel** : options d'export à confirmer ; ne change pas le code.

### P2-04 — Instrumenter les verrous au repos (DS2-ARCH-1) — effort S
- **Diff proposé** (iso-fonctionnel) :
  ```diff
  # src/deskgate/store.py
   def claim_due_callback(conn, now, *, max_window_s):
       stamp = iso(now)
  +    # Lecture sans verrou d'écriture : au repos, aucun BEGIN IMMEDIATE.
  +    if conn.execute(
  +        "SELECT 1 FROM callbacks WHERE state='pending' AND next_attempt_at <= ? AND not_before <= ? LIMIT 1",
  +        (stamp, stamp),
  +    ).fetchone() is None:
  +        return None
       with tx(conn):
           while True:   # inchangé : la recherche est refaite sous verrou
  # open_db
  -        conn.execute("PRAGMA journal_mode=WAL")
  +        mode = conn.execute("PRAGMA journal_mode=WAL").fetchone()[0]
  +        if str(mode).lower() != "wal":
  +            logger.warning("Base hors WAL (mode %s) : lecteurs et écrivains se bloqueront.", mode)
  ```
  Et dans `doctor` : afficher le mode journal effectif de la base (lecture seule).
- **Preuve d'iso-fonctionnalité attendue** : `tests/fs/test_sender_*.py`, `test_store_recovery.py`,
  `tests/e2e/test_callback_*.py` verts ; reprendre `probe_repos.py` : `BEGIN IMMEDIATE=0` au repos ; une ligne due est
  toujours réclamée au même tour (la recherche sous verrou reste l'autorité).
- **Risque résiduel** : si la cause est externe (antivirus, sauvegarde), la fréquence baisse mais le phénomène peut
  rester ; le journal du mode tranche au moins l'hypothèse « base hors WAL ».

### P2-05 — Lire `job.log` sans suivre de lien (DS2-ARCH-2) — effort S
- **Diff proposé** :
  ```diff
  # src/deskgate/jobs.py (read_logs)
   path = Path(row.work_dir) / "job.log"
   try:
  -    size = path.stat().st_size
  +    st = path.lstat()
  +    if not stat.S_ISREG(st.st_mode) or st.st_nlink > 1 or (
  +        getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
  +        raise OSError("journal de tâche refusé")
  +    size = st.st_size
   except OSError:
       return {"text": "", "offset": 0, "next_offset": 0, "size": 0, "complete": False}
  ```
  (et vérifier, après `open`, que `os.fstat(fh.fileno()).st_ino == st.st_ino` pour fermer la fenêtre).
- **Test à écrire d'abord** : reprendre `probe_joblog.py` en test `tests/fs/` (lien dur → texte vide) ; tests
  existants de `GET /jobs/{id}/logs` verts (fichier normal : `st_nlink == 1`).
- **Risque résiduel** : un journal légitime en lien dur n'existe pas dans le flux du runner (`jobobject.py:187` crée
  le fichier) ; aucun.

### P2-06 — Sortir le dossier de contrôle et la construction du lancement de l'engine (DS2-ARCH-3, DS2-ARCH-4) — effort M
- `src/deskgate/control.py` : `root(home)`, `create(root, job_id)` (refus de point d'analyse), `remove(path)`,
  `purge(root)`, `is_reparse_point(path)`, repris **à l'identique** d'`engine.py:411-418`, `:786-845` ; `runtime`,
  `doctor` et l'engine l'importent ; le défaut `db_path.parent / "control"` disparaît au profit d'un paramètre
  obligatoire (les tests passent déjà `control_root`). Option : appeler `purge` après une recréation de l'engine
  (superviseur), une fois les anciens Jobs fermés.
- `src/deskgate/core/launch.py` : `build_launch(cap, params, config, runner_python, cpu_count) -> LaunchPlan`, pure,
  reprenant `engine.py:367-406` ; P-06 du cycle 1, élargi.
- **Tests de caractérisation d'abord** : figer `input.json` et `LaunchSpec.env` pour une capacité `python` et une
  `mcp` à deux serveurs ; `tests/fs/test_engine_control_dir.py`, `test_engine_tick.py`, `test_engine_launch_params.py`,
  `tests/proc/test_worker_cwd.py`, `test_mcp_cwd.py`, `tests/architecture` verts. Radon attendu : `_launch_inner` ≤ B.
- **Risque résiduel** : faible, zone couverte.

### P2-07 — Petites corrections iso-fonctionnelles (DS2-DUP-1, DS2-MAINT-5) — effort S
- `core/paths.convert_params(kind, …)` appelé par `jobs.py` et l'engine (P-05 du cycle 1).
- `core/exit_codes.py` importé par `runtime`, `supervisor`, `scheduler` (P-09 du cycle 1).
- `store.tx` : `COMMIT` dans un `try` avec `ROLLBACK` supprimé si déjà fermé.
- Docstrings `jobobject.py:3-4`, `instance.py:3` renvoyant à `test_import_boundaries.py`.
- `__version__` des plugins par `importlib.metadata` (LIV-005), ou ajout des deux `__init__.py` à
  `profil.fichiers_version`.

## Suggestions produit hors périmètre

- **S1 — Durée de vie en file** (DS-ARCH-5, inchangé) : une tâche restée `queued` au-delà du Wait n8n calcule pour
  personne.
- **S2 — Purge des dossiers de tâche** (DS2-SCAL-1) dans la commande `purge`, avec la rétention de la base.
- **S3 — 400/422 comme refus confirmés** (DS2-SCAL-2).
- **S4 — Cache de géométrie** : tant que SEC-007/008 sont ouverts, écrire dans `plugins/bim/README.md:111-114` qu'il
  ne faut pas l'activer avec un dossier dans le partage, ou refuser `geometry_cache_dir` sous une racine autorisée.
- **S5 — Refus de `NaN` en entrée** de `POST /jobs` (DS2-1 du cycle 1).

## Ce qui n'a pas pu être vérifié

- **Suite complète, couverture** : non relancées (consigne) ; je m'appuie sur le gate vert à `13f9bcc`
  (1688 + 35, 2 ignorés) et sur 138 tests ciblés verts à HEAD.
- **n8n 2.43.8 réel, recette 12.1-D1** : aucun conteneur lancé ; montage `travail` en lecture seule vérifié seulement
  par `docker compose config` (test du dépôt).
- **Création, depuis un conteneur Docker Desktop, d'un lien que Win32 suit** dans un montage `C:\…` : conditionne la
  sévérité réelle de DS2-ARCH-2, d'AM-3 et des canaux de fichiers restants.
- **Cause des verrous SQLite au repos** (DS2-ARCH-1) : mécanisme sondé, cause non trouvée ; mode journal de la base
  réelle non lu (lecture de `%LOCALAPPDATA%\Deskgate` interdite).
- **`deskgate doctor` et la tâche planifiée** sur la machine réelle : non exécutés (consigne) ; `scheduler.py` et
  `installer.py` inchangés depuis leur certification au cycle 1.
- **Options exactes de `uv export`** pour P2-03 : non essayées.
- **pyright sur le plugin et le banc** (MAINT-004) : non lancé.
- **Python 3.11 et 3.13** pour le code du cycle 2 : la CI n'a pas tourné sur la branche (LIV-002, prévu en publication).
