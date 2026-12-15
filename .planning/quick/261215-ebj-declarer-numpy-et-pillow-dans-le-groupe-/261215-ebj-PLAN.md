---
phase: quick-261215-ebj
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - pyproject.toml
  - uv.lock
autonomous: true
requirements: [QUICK-261215-EBJ]

must_haves:
  truths:
    - "Après `uv sync --locked` (environnement du dépôt remis au lock, aucun paquet ajouté à la main), `import numpy` et `from PIL import Image` réussissent dans `.venv` du dépôt"
    - "Après `uv sync --locked`, `deskgate_bim`, `ifcopenshell`, `ifcclash`, `shapely` et `bcf` restent ABSENTS de l'environnement du dépôt (find_spec renvoie None)"
    - "`uv run pyright` termine à 0 erreur (plus de `Import \"PIL\" could not be resolved` dans tests/fs/test_bench_sorties.py)"
    - "`uv run pytest tests/fs/test_bench_sorties.py plugins/bim/tests/test_geomcache.py plugins/bim/tests/test_meshstore.py -q` est vert"
    - "`uv run pytest -m \"not e2e\" --co -q` collecte sans aucune erreur (plus de ModuleNotFoundError numpy/PIL)"
    - "Dans uv.lock, aucune version de paquet ne change et aucun [[package]] n'est ajouté ni retiré : seul le bloc du paquet `deskgate` (dev-dependencies et requires-dev) gagne numpy et pillow"
  artifacts:
    - path: "pyproject.toml"
      provides: "Groupe dev racine complété par numpy et pillow"
      contains: "\"pillow==13.0.0\""
    - path: "uv.lock"
      provides: "Lock régénéré : numpy (2.4.6 pour Python < 3.12, 2.5.4 pour >= 3.12) et pillow 13.0.0 rattachés au groupe dev de `deskgate`"
      contains: "{ name = \"pillow\", specifier = \"==13.0.0\" }"
  key_links:
    - from: "pyproject.toml [dependency-groups] dev"
      to: "uv.lock [package.dev-dependencies] du paquet deskgate"
      via: "uv lock (versions déjà résolues conservées)"
      pattern: "numpy>=2\\.4,<3"
    - from: "tests/fs/test_bench_sorties.py et scripts/bench/sorties.py"
      to: "PIL / numpy de l'environnement racine"
      via: "uv sync --locked (default-groups = [\"dev\"])"
      pattern: "from PIL import Image"
    - from: "plugins/bim/tests/test_geomcache.py et test_meshstore.py"
      to: "plugins/bim/src/deskgate_bim/geomcache.py et meshstore.py (numpy au niveau module)"
      via: "importlib.util.spec_from_file_location, sans installer deskgate-bim"
      pattern: "spec_from_file_location\\(\"dg_(geomcache|meshstore)\""
---

<objective>
Déclarer `numpy` et `pillow` dans `[dependency-groups] dev` du `pyproject.toml` racine et régénérer
`uv.lock`, pour que l'environnement du dépôt synchronisé sur le lock (`uv sync --locked`) suffise
à collecter et lancer les tests qui importent numpy/PIL dans le processus pytest, à faire passer
pyright, et à faire tourner `scripts/bench/sorties.py`.

Purpose : constat du gate ARTHEMIS du cycle 2 (15/12). `uv sync --locked` retire numpy, pillow et
deskgate-bim, installés hors lock pendant les phases 8 à 11 ; d'où des ModuleNotFoundError à la
collecte (test_geomcache.py, test_meshstore.py, tests/fs/test_bench_sorties.py) et une erreur
pyright sur `PIL`. Correctif minimal : deux lignes de dépendance et le lock, AUCUN autre fichier.

Output : `pyproject.toml` et `uv.lock` modifiés, un commit `build(quick-261215-ebj): ...`.
</objective>

<execution_context>
@$HOME/.claude/get-shit-done/workflows/execute-plan.md
@$HOME/.claude/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@./CLAUDE.md
@AGENTS.md
@pyproject.toml
@plugins/bim/pyproject.toml

<interfaces>
<!-- Faits relevés dans le dépôt pendant la planification. Pas d'exploration supplémentaire nécessaire. -->

pyproject.toml racine, état actuel (ligne à modifier) :
```toml
[tool.uv]
default-groups = ["dev"]

[tool.uv.workspace]
members = ["plugins/bim", "plugins/bim/bcf"]

[dependency-groups]
dev = ["pytest>=9.1,<10", "pytest-timeout>=2.4", "psutil>=7.2", "ruff>=0.17,<0.18", "pyright>=1.1.414"]
```

plugins/bim/pyproject.toml :
```toml
dependencies = ["ifcopenshell==0.9.0.post1", "ifcclash==0.9.0", "pydantic>=2.14,<3", "pillow==13.0.0"]
```

uv.lock actuel (fourche numpy selon la version de Python, `requires-python = ">=3.11"`) :
- `numpy 2.4.6`, resolution-markers `python_full_version < '3.12'` (ligne ~755)
- `numpy 2.5.4`, resolution-markers `python_full_version >= '3.12'` (ligne ~837 ; roues cp312+ seulement)
- `pillow 13.0.0` (ligne ~937)
- numpy est tiré par ifcopenshell, ifcclash/bcf-client et shapely ; jamais par `deskgate` aujourd'hui.
- Bloc `deskgate` (ligne ~416) : `[package.dev-dependencies] dev = [psutil, pyright, pytest, pytest-timeout, ruff]`.

Environnement du dépôt : `.venv` en Python 3.14.4 (donc numpy 2.5.4 y sera installé) ; uv 0.12.17 ;
`core.autocrlf = true`.

Consignes AGENTS.md (lignes 122-128) : ne JAMAIS lancer `uv sync --all-packages` ; toujours définir
`UV_PROJECT_ENVIRONMENT` avant `uv sync --package ...` ; restaurer l'environnement du dépôt avec
`uv sync --locked`.

Imports hors lock relevés (grep niveau module ET dans les fonctions, tests/ scripts/ plugins/*/tests,
hors `envside/`) :
- `tests/fs/test_bench_sorties.py:13` `from PIL import Image` (niveau module) : CORRIGÉ par ce plan.
- `scripts/bench/sorties.py:89-90` `import numpy as np` / `from PIL import Image` (paresseux, dans
  `pixels_differents`) : CORRIGÉ par ce plan.
- `plugins/bim/tests/test_geomcache.py:15` et `test_meshstore.py:14` `import numpy as np` ; et les
  modules chargés par importlib `plugins/bim/src/deskgate_bim/geomcache.py:26-27` et
  `meshstore.py:23-24` (`import numpy`, `from numpy.lib import format`) : CORRIGÉ par ce plan.
- `plugins/bim/tests/test_clash_snapshots.py:139` `from PIL import Image` DANS la fonction
  `test_processus_memes_png` (marqueurs `bim`, `proc`), exécutée dans le processus pytest racine :
  dépendait aussi de Pillow hors lock ; CORRIGÉ de fait par ce plan (à signaler dans le SUMMARY).
- Autres modules chargés par importlib depuis l'environnement racine (bcfdoc, grouping, naming,
  params via paquet factice, snapshots, stages ; scripts/bench campagne, comparer, parallele,
  rapport, anonymat ; scripts/recette) : aucun import hors lock (stdlib ou pydantic seulement).
- `plugins/bim/bench/render_bench.py` et `replay_post.py` importent `deskgate_bim` mais sont lancés
  par l'interpréteur du plugin (`plugin_envs["bim"]`) dans test_bench_render.py:49 et
  test_bench_replay.py : hors périmètre, rien à faire.
- `envside/` (bim et bcf) : exécutés par l'interpréteur du plugin, hors périmètre.
- Aucun import d'ifcopenshell, deskgate_bim, shapely, bcf, sklearn au niveau module ou dans une
  fonction exécutée par l'environnement racine : RIEN d'autre à signaler.
- pyright n'inclut que `src` et `tests` (pas `plugins/` ni `scripts/`).
</interfaces>
</context>

<tasks>

<task type="auto">
  <name>Tâche 1 : déclarer numpy et pillow dans le groupe dev racine et régénérer le lock sans bouger aucune version</name>
  <files>pyproject.toml, uv.lock</files>
  <action>
1. Avant toute modification, garder une copie de référence du lock :
   `cp uv.lock "$SCRATCH/uv.lock.avant"` (dossier scratchpad de la session), pour le diff de contrôle.
2. Dans `pyproject.toml` racine, remplacer UNIQUEMENT la ligne `dev = [...]` de `[dependency-groups]`
   par :
   ```toml
   dev = ["pytest>=9.1,<10", "pytest-timeout>=2.4", "psutil>=7.2", "ruff>=0.17,<0.18", "pyright>=1.1.414", "numpy>=2.4,<3", "pillow==13.0.0"]
   ```
   et ajouter juste au-dessus une ligne de commentaire en français :
   `# numpy, pillow : tests de modules purs du plugin BIM (importlib) et scripts/bench/sorties.py ; jamais deskgate-bim ici`
   Pourquoi `numpy>=2.4,<3` et non `>=2.5` : le lock est fourché (2.4.6 pour Python < 3.12, 2.5.4 pour
   >= 3.12, numpy 2.5 n'ayant que des roues cp312+) et `requires-python = ">=3.11"` ; une borne `>=2.5`
   rendrait la résolution impossible pour 3.11 ou changerait la fourche. `>=2.4,<3` est compatible avec
   les deux versions déjà résolues et laisse 2.5.4 dans le `.venv` du dépôt (Python 3.14).
   `pillow==13.0.0` : même épinglage que `plugins/bim/pyproject.toml`.
   Licences : numpy BSD-3, Pillow MIT-CMU, compatibles MIT (CLAUDE.md règle 9) ; aucun code GPL.
   Ne toucher à AUCUN autre fichier de code, ni à `plugins/bim/pyproject.toml`.
3. Lancer `uv lock` (sans `--upgrade`, sans `--upgrade-package` : uv conserve les versions verrouillées).
4. Contrôler le diff du lock :
   - `git diff --stat -- uv.lock pyproject.toml` : quelques lignes seulement (pas de réécriture complète
     due aux fins de ligne ; si c'est le cas, la cause est CRLF : rétablir LF et recommencer) ;
   - `git diff -U0 -- uv.lock | grep -E '^[-+](version|name) = '` doit être VIDE (aucune version ni
     aucun [[package]] ajouté ou retiré) ;
   - `git diff -U0 -- uv.lock` ne doit montrer que des ajouts dans le bloc `name = "deskgate"` :
     sous `[package.dev-dependencies] dev` les entrées numpy (deux, avec marqueurs 2.4.6/2.5.4) et
     pillow, et sous `[package.metadata.requires-dev] dev` les specifiers `>=2.4,<3` et `==13.0.0`.
   Si une autre version bouge : `git checkout -- uv.lock`, ne pas forcer, et le signaler (stop).
5. Ne PAS lancer `uv sync --all-packages` ni `uv sync --package ...` ; ne PAS `uv pip install`
   (AGENTS.md lignes 124-128).
  </action>
  <verify>
    <automated>uv lock --locked && git diff -U0 -- uv.lock | grep -cE '^[-+](version|name) = ' | grep -qx 0 && grep -q '"pillow==13.0.0"' pyproject.toml && grep -q '"numpy>=2.4,<3"' pyproject.toml && echo OK</automated>
  </verify>
  <done>pyproject.toml contient numpy et pillow dans le groupe dev ; `uv lock --locked` passe ; le diff
  du lock ne touche que le bloc `deskgate` (aucune ligne `version =` ni `name =` ajoutée ou retirée).</done>
</task>

<task type="auto">
  <name>Tâche 2 : vérifier dans l'environnement remis au lock puis committer</name>
  <files>pyproject.toml, uv.lock</files>
  <action>
1. `uv sync --locked` (remet `.venv` du dépôt exactement au lock : numpy et pillow doivent y entrer
   par le groupe dev, deskgate-bim ne doit PAS y entrer). Aucun paquet ajouté à la main ensuite.
2. Contrôle de l'environnement :
   `uv run python -c "import importlib.util as u; print({m: u.find_spec(m) is not None for m in ('numpy','PIL','deskgate_bim','ifcopenshell','ifcclash','shapely','bcf')})"`
   attendu : numpy True, PIL True, tous les autres False. Si deskgate_bim ou ifcopenshell est True :
   le lock ou la commande est faux, s'arrêter et le signaler.
3. `uv run pyright` : 0 erreur.
4. `uv run pytest tests/fs/test_bench_sorties.py plugins/bim/tests/test_geomcache.py plugins/bim/tests/test_meshstore.py -q` : vert.
5. `uv run pytest -m "not e2e" --co -q` : aucune erreur de collecte (ligne finale sans « error »).
   Ne PAS lancer la suite complète : l'orchestrateur relance la suite et le gate ensuite.
6. `uv run ruff check` et `uv run ruff format --check` sur le dépôt restent verts (aucun code touché).
7. Commit (seulement `pyproject.toml` et `uv.lock` ; jamais `.arthemis/**` ni `.planning/` dans ce
   commit), en enchaînant avec `&&` après les contrôles, jamais `;` :
   `git add pyproject.toml uv.lock && git commit -m "build(quick-261215-ebj): numpy et Pillow dans le groupe dev racine" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"`
   (sujet ≤ 72 caractères, en français). Vérifier `git show --stat HEAD` : deux fichiers.
8. Dans le SUMMARY, signaler : test_clash_snapshots.py:139 (`from PIL import Image` dans une fonction,
   processus pytest racine) dépendait lui aussi de Pillow hors lock et se trouve corrigé de fait ;
   aucun autre import hors lock (ifcopenshell, deskgate_bim, shapely, bcf) dans l'environnement racine.
  </action>
  <verify>
    <automated>uv sync --locked && uv run python -c "import importlib.util as u, sys; ok={m: u.find_spec(m) is not None for m in ('numpy','PIL','deskgate_bim','ifcopenshell','ifcclash','shapely','bcf')}; print(ok); sys.exit(0 if ok['numpy'] and ok['PIL'] and not any(ok[m] for m in ('deskgate_bim','ifcopenshell','ifcclash','shapely','bcf')) else 1)" && uv run pyright && uv run pytest tests/fs/test_bench_sorties.py plugins/bim/tests/test_geomcache.py plugins/bim/tests/test_meshstore.py -q && uv run pytest -m "not e2e" --co -q</automated>
  </verify>
  <done>Environnement remis au lock : numpy et PIL présents, deskgate_bim/ifcopenshell/ifcclash/shapely/bcf
  absents ; pyright 0 erreur ; les trois fichiers de tests verts ; collecte `not e2e` sans erreur ;
  commit `build(quick-261215-ebj): ...` avec Co-Authored-By, ne contenant que pyproject.toml et uv.lock.</done>
</task>

</tasks>

<verification>
- `uv lock --locked` passe (lock cohérent avec pyproject.toml).
- `git show HEAD -- uv.lock | grep -E '^[-+](version|name) = '` vide : aucune version déplacée.
- `uv sync --locked` puis : numpy, PIL importables ; deskgate_bim, ifcopenshell absents.
- `uv run pyright` : 0 erreur.
- `uv run pytest tests/fs/test_bench_sorties.py plugins/bim/tests/test_geomcache.py plugins/bim/tests/test_meshstore.py -q` vert.
- `uv run pytest -m "not e2e" --co -q` sans erreur de collecte.
</verification>

<success_criteria>
- Deux fichiers modifiés (pyproject.toml, uv.lock), aucun fichier de code.
- Le groupe dev racine déclare `numpy>=2.4,<3` et `pillow==13.0.0`.
- Le lock garde numpy 2.4.6 / 2.5.4 et pillow 13.0.0, sans autre changement de version.
- L'environnement du dépôt, synchronisé sur le lock seul, collecte et passe les tests visés, et pyright est à 0 erreur.
- deskgate-bim n'est jamais installé dans l'environnement racine ; `uv sync --all-packages` jamais lancé.
</success_criteria>

<output>
After completion, create `.planning/quick/261215-ebj-declarer-numpy-et-pillow-dans-le-groupe-/261215-ebj-SUMMARY.md`
</output>
