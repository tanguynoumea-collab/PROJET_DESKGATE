# Pilote de banc `run_in_job.py`

Lance le worker réel du SDK (`src/deskgate_sdk/run.py`) ou un script quelconque dans un Job Object
Windows, avec un plafond mémoire et un délai passés **en arguments**. Il n'utilise ni le runner, ni
la base, ni n8n, et ne lit ni ne modifie `runner.toml`.

## Sous-commandes

```
uv run python scripts/bench/run_in_job.py worker --python <exe> --params <params.json> --out <dossier> \
    [--entry deskgate_bim.clash:run] [--settings <settings.json>] [--sys-path <dossier> ...] \
    [--memory-mb 24576] [--timeout-s 10800] [--sample-hz 10] [--label run]

uv run python scripts/bench/run_in_job.py script --python <exe> --out <dossier> \
    [--memory-mb 24576] [--timeout-s 10800] [--sample-hz 10] [--label run] -- <script.py> [arguments ...]
```

- `worker` : écrit `work/input.json` (contrat du worker) puis lance le worker du SDK. Le dossier
  `work/` doit être vide, sinon code de retour 2.
- `script` : lance `<script.py>` avec l'interpréteur donné, répertoire courant = dossier de sortie.

## Valeurs par défaut

Plafond mémoire 24 576 Mo (`--memory-mb 0` = sans plafond), délai 10 800 s, échantillonnage 10 Hz.

## Dossier de sortie

- `work/` : sorties brutes du worker (`input.json`, `result.json`, `job.log`, artefacts) ;
- `jobsamples.jsonl` : une ligne par échantillon (`t`, `t_wall`, `job_peak_mb`, `commit_sum_mb`,
  `processes`, `avail_mb`) ;
- `run.json` : résumé anonyme (statut `ok`, `error`, `timeout` ou `crash`, durée, pic du Job, limites,
  machine, git). Aucun chemin ni nom de fichier.

Règle : les dossiers de sortie sont **hors dépôt** (par exemple `C:\BIM\recherche-6\`). Seuls des
rapports anonymisés sont commités.

## Campagne de référence

Enchaînement : `inventaire` → `mesurer` → `banc` → `rapport`. Le dossier de campagne est **hors dépôt**
(par exemple `C:\BIM\recherche-6\`). `jeu.json` (contient des chemins) et `interdits.txt` ne sont
**jamais commités** ; seuls `docs/mesures/*.md` et `docs/mesures/*.json`, produits par `rapport.py`,
le sont.

```
uv run python scripts/bench/campagne.py inventaire --travail <dossier des tâches> --depot <dépôt IFC> \
    --out <campagne> [--min-mo 400] [--bcf-exe <deskgate-bcf.exe>]
uv run python scripts/bench/campagne.py mesurer --out <campagne> --python <python du plugin bim> \
    [--memory-mb 24576] [--timeout-s 10800] [--passes 1] [--budget-h 6]
uv run python scripts/bench/campagne.py banc --out <campagne> --python <python du plugin bim> \
    [--bcf-exe <deskgate-bcf.exe>] [--passes 3] [--bcf-sizes 50,100,...,3200] [--budget-h 2]
uv run python scripts/bench/rapport.py --out <campagne> --dest docs/mesures/<nom> \
    --interdits <campagne>/interdits.txt --titre "Mesure de référence v0.1.0"
uv run python scripts/bench/rapport.py --check docs/mesures/<nom>.md --interdits <campagne>/interdits.txt
```

- `inventaire` ne retient que les paires **rejouables sur ce PC** (la maquette lourde et ses fichiers
  compagnons) ; leurs paramètres sont relus dans les `input.json` des dossiers de tâches existants,
  jamais inventés. Étiquettes `paire-01`, `paire-02`, … ; sortie standard : comptes seulement.
- `mesurer` saute un run dont `run.json` existe : relancer la même commande reprend là où elle s'est
  arrêtée. Au-delà du budget, plus aucun run n'est lancé : le rapport marque les paires « non mesurée »
  ou « délai atteint à 3 h ».
- `rapport.py` refuse d'écrire (code 3) si un terme de `interdits.txt` (mot entier, sans la casse), un
  chemin ou un nom de fichier IFC apparaît. La règle est dans `anonymat.py`.
- Garde permanente : `tests/fs/test_mesures_anonymes.py` parcourt `docs/mesures/`.

## Rejeu du post-traitement

`plugins/bim/bench/replay_post.py` rejoue le post-traitement (contexte, titres, images, BCF) à partir du
`clashes.json` d'un dossier de tâche, sans refaire la détection. Lancé par la campagne sous le pilote :

```
uv run python scripts/bench/run_in_job.py script --python <python du plugin bim> --out <dossier> -- \
    plugins/bim/bench/replay_post.py --task-dir <dossier de tâche> --out <dossier>/sortie \
    [--bcf-exe <deskgate-bcf.exe>] [--group-radius R]
```

La campagne lance 3 passes puis une passe `--group-radius 0` (un sujet par conflit).

## Coût d'écriture du BCF

`bcf_scaling.py` mesure durée et pic mémoire de l'écriture pour N sujets (médiane de 3 passes), ajuste
`t(N) = a + b·N` et profile une taille :

```
uv run python scripts/bench/bcf_scaling.py --input <bcf-input.json> --bcf-exe <deskgate-bcf.exe> \
    --out <dossier> --sizes 50,100,200,400,800,1600,3200 --passes 3 --profile-at 400
```

## Équivalence avec v0.1.0

Obsolète depuis la phase 7 : les sorties diffèrent volontairement (un point de vue, contrat v3, un
sujet par conflit). La non-régression de la détection est l'égalité des conflits par paire vérifiée
par `comparer.py` (voir la section précédente).

`equivalence_v010.py` rejoue une même entrée avec le code du tag v0.1.0 et avec le code courant, et
compare `clashes.json`, `bcf-input.json` et `conflits.bcf` :

```
uv run python scripts/bench/equivalence_v010.py --out <dossier hors dépôt> --python <python du plugin bim> \
    --bcf-exe <deskgate-bcf.exe> [--tag v0.1.0]
```

## Mesure intermédiaire de la phase 7

Deux séries, chacune dans un dossier de campagne **hors dépôt** (par exemple `C:\BIM\recherche-7\serie-a` et
`serie-b`). Copier `jeu.json` et `interdits.txt` depuis la campagne de référence : `jeu.json` n'est jamais
recopié ni modifié par `mesurer`.

```
# série A : mêmes paramètres que la référence (rayon de groupe d'origine), comparable terme à terme
uv run python scripts/bench/campagne.py mesurer --out <serie-a> --python <python du plugin bim> \
    --memory-mb 8192 --timeout-s 3600 --bcf-exe <deskgate-bcf.exe> --param group_radius=2
# série B : un sujet par conflit
uv run python scripts/bench/campagne.py mesurer --out <serie-b> --python <python du plugin bim> \
    --memory-mb 8192 --timeout-s 3600 --bcf-exe <deskgate-bcf.exe> --param group_radius=0
uv run python scripts/bench/rapport.py --out <serie-a> --dest docs/mesures/serie-a \
    --interdits <serie-a>/interdits.txt --titre "Mesure intermédiaire, série A"
uv run python scripts/bench/rapport.py --out <serie-b> --dest docs/mesures/serie-b \
    --interdits <serie-b>/interdits.txt --titre "Mesure intermédiaire, série B"
uv run python scripts/bench/comparer.py --avant docs/mesures/reference-v0.1.0.json \
    --apres serie-a=docs/mesures/serie-a.json --apres serie-b=docs/mesures/serie-b.json \
    --dest docs/mesures/comparatif-phase-7 --interdits <serie-a>/interdits.txt
```

- `--param CLE=VALEUR` (répétable) impose un paramètre à toutes les paires ; la valeur est du JSON
  (`group_radius=0`, `snapshots=false`, `snapshot_budget_s=null`), sinon du texte. Les valeurs imposées
  sont écrites dans `params.json` du run et dans `campagne-etat.json` (`params_imposes`).
- `--bcf-exe` remplace `bcf_executable` dans les réglages de chaque run.
- `comparer.py` lit seulement des JSON anonymes de `docs/mesures/`. Il écrit un comparatif par étape
  (durée, mémoire engagée), l'égalité des conflits par paire, les étapes supprimées (`context`) et
  ajoutées (`release_detection`, `release_ifc`), le recul mémoire après les étapes `release_*`, et les
  décisions proposées pour les phases 8 et 9 par règles fixes (recul d'au moins 256 Mio, seuil EXE-02
  de 40 %, part dominante des images, fusible d'images déclenché). Il refuse d'écrire (code 3) un
  terme interdit, un chemin ou un nom de fichier IFC. La phase 11 le réutilise (MES-03).

## Mesure de la phase 8

Deux séries sur les paires de référence, chacune dans un dossier de campagne **hors dépôt** (`<serie-c>` et
`<serie-d>`), avec `jeu.json` et `interdits.txt` copiés depuis la campagne de référence. Un sujet par conflit
dans les deux séries ; seule la frontière de processus de détection change.

```
# série C (témoin) : détection dans le processus du plugin
uv run python scripts/bench/campagne.py mesurer --out <serie-c> --python <python du plugin bim> \
    --bcf-exe <deskgate-bcf.exe> --memory-mb 8192 --timeout-s 3600 --passes 1 --budget-h 1 \
    --param group_radius=0 --setting detection_process=inline
# série D (essai) : détection dans un processus enfant, magasins de maillages conservés pour la phase 9
uv run python scripts/bench/campagne.py mesurer --out <serie-d> --python <python du plugin bim> \
    --bcf-exe <deskgate-bcf.exe> --memory-mb 8192 --timeout-s 3600 --passes 1 --budget-h 1 \
    --param group_radius=0 --setting detection_process=child --setting keep_meshes=true
uv run python scripts/bench/rapport.py --out <serie-c> --dest docs/mesures/phase-8-serie-c \
    --interdits <serie-c>/interdits.txt --titre "Mesure de la phase 8, série C"
uv run python scripts/bench/rapport.py --out <serie-d> --dest docs/mesures/phase-8-serie-d \
    --interdits <serie-d>/interdits.txt --titre "Mesure de la phase 8, série D"
# sorties : D contre C, puis D contre la série B de la phase 7
uv run python scripts/bench/sorties.py --comparer serie-c=<serie-c> serie-d=<serie-d> \
    --comparer serie-b=<serie-b> serie-d=<serie-d> --dest docs/mesures/phase-8-sorties \
    --interdits <serie-d>/interdits.txt
uv run python scripts/bench/comparer.py --avant docs/mesures/phase-7-serie-b.json \
    --apres serie-c=docs/mesures/phase-8-serie-c.json --apres serie-d=docs/mesures/phase-8-serie-d.json \
    --frontiere serie-c:serie-d --sorties docs/mesures/phase-8-sorties.json \
    --dest docs/mesures/phase-8-vs-phase-7 --interdits <serie-d>/interdits.txt
```

- `--setting CLE=VALEUR` (répétable) impose un réglage de capacité à tous les runs ; la valeur est du JSON
  (`keep_meshes=true`), sinon du texte (`detection_process=child`). Les réglages imposés sont écrits dans
  `settings.json` du run et dans `campagne-etat.json` (`reglages_imposes`), **jamais** dans `runner.toml`.
- Règle fixe de la frontière (codée dans `comparer.py` avant la mesure), quatre critères évalués dans l'ordre :
  1. sorties identiques entre la série D et la série C ;
  2. gain de mémoire engagée du worker pendant l'étape `images` d'au moins 256 Mio ;
  3. surcoût de l'enfant d'au plus 5 s, mesuré dans le même run ;
  4. pic du Job de la série D au plus égal à celui de la série C plus 256 Mio.

  La frontière est retenue si les quatre tiennent ; sinon elle est écartée, avec pour motif le premier critère
  en défaut. Une valeur absente donne le verdict « indéterminée ».
- `sorties.py` n'écrit que des étiquettes de paire et des comptes (fichiers identiques, différents, absents,
  pixels différents) : aucun chemin, aucun nom de fichier.

## Mesure de la phase 9

Le banc de rendu, puis deux séries (E et E2) sur les paires de référence, chacune dans un dossier **hors dépôt**
(`<banc>`, `<serie-e>`, `<serie-e2>`), avec `jeu.json` et `interdits.txt` copiés depuis la campagne de référence.
`<serie-d>` est la série D de la phase 8 (magasins de maillages conservés). Aucune autre suite de tests ne tourne
pendant une mesure.

```
# banc de rendu : balayage du nombre de processus, N = 1, 2, 4, 8, 12 (une commande par N)
uv run python scripts/bench/run_in_job.py script --python <python du plugin bim> --out <banc>/w<N> \
    --memory-mb 8192 --timeout-s 3600 -- plugins/bim/bench/render_bench.py --serie <serie-d> \
    --out <banc>/w<N>/sortie --workers <N> --engine zbuffer
# sujets de référence contre l'oracle
uv run python scripts/bench/run_in_job.py script --python <python du plugin bim> --out <banc>/references \
    --memory-mb 8192 --timeout-s 3600 -- plugins/bim/bench/render_bench.py --serie <serie-d> \
    --out <banc>/references/sortie --references 10 --echantillons 2000
uv run python scripts/bench/banc_rendu.py --banc <banc> --dest docs/mesures/phase-9-banc-rendu \
    --interdits <banc>/../interdits.txt --titre "Banc de rendu de la phase 9 (magasins de la série D)"
# série E : défaut de render_workers
uv run python scripts/bench/campagne.py mesurer --out <serie-e> --python <python du plugin bim> \
    --bcf-exe <deskgate-bcf.exe> --memory-mb 8192 --timeout-s 3600 --passes 1 --budget-h 1 \
    --param group_radius=0 --setting detection_process=child --setting render_engine=zbuffer
# série E2 : même chose avec trois processus de rendu
uv run python scripts/bench/campagne.py mesurer --out <serie-e2> --python <python du plugin bim> \
    --bcf-exe <deskgate-bcf.exe> --memory-mb 8192 --timeout-s 3600 --passes 1 --budget-h 1 \
    --param group_radius=0 --setting detection_process=child --setting render_engine=zbuffer \
    --setting render_workers=3
uv run python scripts/bench/rapport.py --out <serie-e> --dest docs/mesures/phase-9-serie-e \
    --interdits <serie-e>/interdits.txt --titre "Mesure de la phase 9, série E"
uv run python scripts/bench/rapport.py --out <serie-e2> --dest docs/mesures/phase-9-serie-e2 \
    --interdits <serie-e2>/interdits.txt --titre "Mesure de la phase 9, série E2"
uv run python scripts/bench/sorties.py --comparer serie-e=<serie-e> serie-e2=<serie-e2> \
    --comparer serie-d=<serie-d> serie-e=<serie-e> --dest docs/mesures/phase-9-sorties \
    --interdits <serie-e>/interdits.txt
uv run python scripts/bench/comparer.py --avant docs/mesures/phase-8-serie-d.json \
    --apres serie-e=docs/mesures/phase-9-serie-e.json --apres serie-e2=docs/mesures/phase-9-serie-e2.json \
    --moteur serie-e --sorties docs/mesures/phase-9-sorties.json \
    --banc docs/mesures/phase-9-banc-rendu.json --dest docs/mesures/phase-9-vs-phase-8 \
    --interdits <serie-e>/interdits.txt
```

- Règles fixes, codées avant la mesure.
  - Défaut de `render_workers` : le plus petit N dont le temps est à 10 % au plus du meilleur temps du balayage.
  - Moteur, trois critères évalués dans l'ordre :
    1. 0 erreur d'objet du z-buffer contre l'oracle sur 10 sujets de référence (5 divergents et 5 à pas fixe,
       au moins 2 000 échantillons chacun, hors coplanaires |Δz| < 1e-6 m et segments) ;
    2. étape `images` de chaque paire de la série E au plus égale à 50 % de la série D ;
    3. pic du Job de la série E au plus égal à celui de D plus 1 024 Mio, et sous `memory_mb`.

    « À corriger » si le critère 1 échoue, peintre retenu si le 2 ou le 3 échoue, « indéterminé » si une valeur
    manque.
- `sorties.py` répondra « PNG différents » entre D et E (moteur, palette, ombrage quantifié). Les preuves sont
  l'identité entre E et E2, `clashes.json` et `bcf-input.json` identiques à ceux de D, et l'oracle.
- Avec `render_workers > 1`, `images_project_s`, `images_draw_s` et `images_png_s` sont des sommes sur les
  processus : leurs parts peuvent dépasser 100 %.
- L'élimination retire peu de triangles (2,6 à 4 % mesurés par la recherche) : le gain de l'étape images vient
  surtout du PNG en palette et du parallélisme.
