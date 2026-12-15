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
# ou, avec des fichiers de tâche d'un autre PC : --source <fichiers de tâche> [--toutes-paires]
# (--travail ou --source, jamais les deux ; --depot est répétable, l'ordre donne la priorité)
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
  Depuis la phase 12.1, `input.json` n'est plus écrit dans le dossier de la tâche (dossier de contrôle privé du
  runner) : `--travail` ne retrouve que les tâches antérieures ; utiliser `--source` pour les autres.
- Une tâche sans `ifc_b` (paire interne à une maquette, auto-détection du plugin) est rejouable, avec
  `kind` `un_fichier` : un seul fichier, aucune clé `ifc_b`. Avant 11-07, elle était comptée non
  rejouable (écart voulu). Les paires d'évidement (`include_openings`) ne sont pas confondues avec les
  paires ordinaires au dédoublonnage.
- `mesurer` saute un run dont `run.json` existe : relancer la même commande reprend là où elle s'est
  arrêtée. Au-delà du budget, plus aucun run n'est lancé : le rapport marque les paires « non mesurée »
  ou « délai atteint à 3 h ».
- `rapport.py` refuse d'écrire (code 3) si un terme de `interdits.txt` (mot entier, sans la casse), un
  chemin ou un nom de fichier IFC apparaît. La règle est dans `anonymat.py`.
- Garde permanente : `tests/fs/test_mesures_anonymes.py` parcourt `docs/mesures/`.

### Inventaire depuis des fichiers de tâche d'un autre PC (--source)

```
uv run python scripts/bench/campagne.py inventaire --source <fichiers de tâche> --toutes-paires \
    --depot <dépôt prioritaire> --depot <dépôt> --out <campagne> --bcf-exe <deskgate-bcf.exe>
```

- `--source` lit tous les `*.json` du dossier, à toute profondeur, et ne garde que les tâches `ifc.clash` ;
  les fichiers illisibles ou d'une autre capacité sont ignorés.
- Chaque maquette est rattachée **par son nom de fichier** (sans la casse) : le premier `--depot` qui
  contient le nom l'emporte. Deux copies de tailles différentes dans ce dépôt = nom **ambigu**, jamais
  deviné ; deux copies de même taille : la première dans l'ordre lexical.
- Une paire dont une maquette est introuvable ou ambiguë n'est pas écrite : elle est comptée « non
  rejouable » (et « ambiguë » le cas échéant). `--toutes-paires` supprime le filtre sur la maquette la
  plus lourde.
- `--bcf-exe` est obligatoire (l'exécutable d'origine n'existe pas ici). Les réglages d'origine
  (`snapshot_size`, `threads`, …) sont conservés.
- La sortie standard ne porte que des comptes (`paires`, `non_rejouables`, `ambigues`). `interdits.txt`
  contient aussi les noms et les dossiers des chemins d'origine ; `jeu.json` garde ces chemins sous
  `chemins_origine` et reste hors dépôt.

## Rejeu du post-traitement

`plugins/bim/bench/replay_post.py` rejoue le post-traitement (contexte, titres, images, BCF) à partir du
`clashes.json` d'un dossier de tâche, sans refaire la détection. Lancé par la campagne sous le pilote :

```
uv run python scripts/bench/run_in_job.py script --python <python du plugin bim> --out <dossier> -- \
    plugins/bim/bench/replay_post.py --task-dir <dossier de tâche> --out <dossier>/sortie \
    [--bcf-exe <deskgate-bcf.exe>] [--group-radius R] [--input <fichier>]
```

Depuis 12.1, `input.json` vit dans le dossier de contrôle privé du runner : passer `--input <fichier>` à `replay_post.py` et `render_bench.py` pour une tâche du runner ; les séries de `run_in_job.py` gardent `work/input.json`.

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
# pour une tâche du runner, ajouter --input <fichier> (voir la note de replay_post ci-dessus)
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

## Mesure de la phase 10

Trois séries (F, G, G2) sur les paires de référence, chacune dans un dossier **hors dépôt** (`<serie-f>`,
`<serie-g>`, `<serie-g2>`), avec `jeu.json` et `interdits.txt` copiés depuis la campagne de référence. `<serie-e>` est la
série E de la phase 9. `<cache-g>` est le dossier de cache de la série G (vide au départ). Aucune autre suite de tests
ne tourne pendant une mesure.

```
# série F : témoin, cache de géométrie désactivé (même code, même session que G et G2)
uv run python scripts/bench/campagne.py mesurer --out <serie-f> --python <python du plugin bim> \
    --bcf-exe <deskgate-bcf.exe> --memory-mb 8192 --timeout-s 3600 --passes 1 --budget-h 1 \
    --param group_radius=0 --setting detection_process=child --setting render_engine=zbuffer \
    --setting geometry_cache=false --setting geometry_cache_render=false
# série G : cache activé, dossier de cache vide au départ
uv run python scripts/bench/campagne.py mesurer --out <serie-g> --python <python du plugin bim> \
    --bcf-exe <deskgate-bcf.exe> --memory-mb 8192 --timeout-s 3600 --passes 1 --budget-h 1 \
    --param group_radius=0 --setting detection_process=child --setting render_engine=zbuffer \
    --setting geometry_cache=true --setting geometry_cache_render=true --setting geometry_cache_dir=<cache-g>
# série G2 : second passage sur le cache de G (gain plafond, information hors règle)
uv run python scripts/bench/campagne.py mesurer --out <serie-g2> --python <python du plugin bim> \
    --bcf-exe <deskgate-bcf.exe> --memory-mb 8192 --timeout-s 3600 --passes 1 --budget-h 1 \
    --param group_radius=0 --setting detection_process=child --setting render_engine=zbuffer \
    --setting geometry_cache=true --setting geometry_cache_render=true --setting geometry_cache_dir=<cache-g>
# rapports anonymes (code 3 = fuite : corriger le générateur, jamais le rapport)
uv run python scripts/bench/rapport.py --out <serie-f> --dest docs/mesures/phase-10-serie-f \
    --interdits <serie-f>/interdits.txt --titre "Mesure de la phase 10, série F (cache de géométrie désactivé)"
# idem pour <serie-g> (phase-10-serie-g) et <serie-g2> (phase-10-serie-g2)
# identité des sorties : F/G, F/G2, puis E/F
uv run python scripts/bench/sorties.py --comparer serie-f=<serie-f> serie-g=<serie-g> \
    --comparer serie-f=<serie-f> serie-g2=<serie-g2> --comparer serie-e=<serie-e> serie-f=<serie-f> \
    --dest docs/mesures/phase-10-sorties --titre "Sorties de la phase 10" --interdits <serie-f>/interdits.txt
# comparatif par étape et décision du cache par usage
uv run python scripts/bench/comparer.py --avant docs/mesures/phase-9-serie-e.json \
    --apres serie-f=docs/mesures/phase-10-serie-f.json --apres serie-g=docs/mesures/phase-10-serie-g.json \
    --apres serie-g2=docs/mesures/phase-10-serie-g2.json --cache serie-f:serie-g \
    --sorties docs/mesures/phase-10-sorties.json --dest docs/mesures/phase-10-vs-phase-9 \
    --titre "Phase 10 contre la série E de la phase 9" --interdits <serie-f>/interdits.txt
```

### Banc parallèle (plan 10-12)

```
# trio livré (cache activé par la configuration livrée), budget 1,5 h
uv run python scripts/bench/parallele.py mesurer --jeu <parallele>/jeu.json --out <parallele> \
    --python <python du plugin bim> --bcf-exe <deskgate-bcf.exe> --n 1,2,4 --budget-h 1.5
# P1 et P2 sans cache (information sur l'ordonnancement seul), budget 1 h
uv run python scripts/bench/parallele.py mesurer --jeu <parallele>/jeu.json --out <parallele-sans-cache> \
    --python <python du plugin bim> --bcf-exe <deskgate-bcf.exe> --n 1,2 --budget-h 1 \
    --setting geometry_cache=false --setting geometry_cache_render=false
uv run python scripts/bench/parallele.py rapport --out <parallele> --sans-cache <parallele-sans-cache> \
    --dest docs/mesures/phase-10-parallele --interdits <parallele>/interdits.txt
```

Gardes du banc : pré-vol de la mémoire physique libre ; chien de garde à 1 024 Mio de mémoire physique disponible,
qui n'arrête que le runner de banc, par son PID (jamais un autre processus, jamais le runner de l'auteur).

### Règles fixes (écrites avant toute mesure, jamais réglées sur des données réelles)

- **EXE-02, cache de géométrie, par usage (détection, rendu)** : quatre critères dans l'ordre, par usage. (1) Sorties
  identiques entre témoin et essai (`clashes.json`, `bcf-input.json` ; PNG en plus pour le rendu). (2) Somme des
  étapes de l'usage de l'essai au plus 0,80 fois celle du témoin. (3) Première paire de l'essai au plus 1,05 fois
  le témoin + 2 s (surcoût à froid). (4) Pic du Job au plus témoin + 256 Mio et sous `memory_mb`. Verdict « retenu »
  si les quatre tiennent, « écarté » au premier qui échoue, « indéterminé » si une valeur manque. La phrase et son
  motif sont produits par `comparer.py` (`--cache TEMOIN:ESSAI`), jamais écrits à la main.
- **EXE-01, nombre de tâches en parallèle** : un N est valide si (a) toutes les tâches finissent `succeeded`, aucune
  `memory_limit` ; (b) le `clashes.json` de chaque paire est identique octet pour octet à celui de P1 ; (c) la hausse
  de la mémoire engagée reste au plus égale au budget (N x `memory_mb`) ; (d) la mémoire physique disponible ne
  descend jamais sous 1 024 Mio. Un scénario « non mesuré » ou « interrompu pour protection » n'est pas valide ; P1
  non valide donne « indéterminé ». Recommandation : le plus petit N valide dont le makespan est au plus 1,10 fois le
  meilleur makespan valide.

### Notes

- Chaque série part de son propre dossier de cache (F n'en a pas, G part d'un dossier vide) ; G2 relit celui de G.
- G2 est une information (gain plafond du cache chaud) : elle n'entre pas dans la règle.
- F contre E : `clashes.json` et images identiques attendus (seuls le cœur et le choix canonique des doublons ont
  changé) ; un écart est une donnée, consignée telle quelle.
- Le pipeline soumet les paires en série : le cache sert d'abord entre la détection et le rendu d'une même paire, et
  entre deux passages.
- La recommandation du nombre de tâches vaut pour la configuration livrée (défauts du cache fixés en 10-12) : P1 et
  P2 sans cache ne sont qu'une information sur l'ordonnancement seul, hors règle.

## Mesure de la phase 11

Deux séries sur les paires rejouables de la campagne de référence, chacune dans un dossier **hors dépôt** (`<serie-h2>`,
`<serie-h0>`), avec `jeu.json` et `interdits.txt` copiés depuis la campagne de référence ; `<serie-f>` est la série F de
la phase 10. Les deux séries partent sans `runs/` (aucune reprise d'une mesure d'une autre session). Aucune autre suite
de tests ne tourne pendant une mesure ; mémoire physique libre vérifiée avant chaque série (au moins 9 216 Mio).
`<python-bim>` est le Python du plugin `bim` en installation éditable, `<bcf-exe>` le `deskgate-bcf.exe` éditable.

```
# séries H2 puis H0, puis banc BCF sur l'entrée réelle de la plus grande paire de H0 (une seule commande chaînée)
uv run python scripts/bench/campagne.py mesurer --out <serie-h2> --python <python-bim> \
    --bcf-exe <bcf-exe> --memory-mb 8192 --timeout-s 3600 --passes 1 --budget-h 1 --param group_radius=2 && \
uv run python scripts/bench/campagne.py mesurer --out <serie-h0> --python <python-bim> \
    --bcf-exe <bcf-exe> --memory-mb 8192 --timeout-s 3600 --passes 1 --budget-h 1 --param group_radius=0 && \
uv run python scripts/bench/bcf_scaling.py --input <serie-h0>/runs/paire-03/pass-1/work/bcf-input.json \
    --bcf-exe <bcf-exe> --out <serie-h0>/banc/bcf-scaling --sizes 1000,3690,7380,14760,29520 --passes 3 --profile-at 1000
# rapports anonymes (code 3 = fuite : corriger le générateur, jamais le rapport)
uv run python scripts/bench/rapport.py --out <serie-h2> --dest docs/mesures/phase-11-serie-h2 \
    --interdits <serie-h0>/interdits.txt --titre "Mesure finale de la phase 11, série H2 (rayon 2)"
uv run python scripts/bench/rapport.py --out <serie-h0> --dest docs/mesures/phase-11-serie-h0 \
    --interdits <serie-h0>/interdits.txt --titre "Mesure finale de la phase 11, série H0 (défauts livrés)"
# sorties : H0 contre F, puis contrat du pipeline des deux séries
uv run python scripts/bench/sorties.py --comparer serie-f=<serie-f> serie-h0=<serie-h0> \
    --contrat serie-h0=<serie-h0> --contrat serie-h2=<serie-h2> \
    --dest docs/mesures/phase-11-sorties --titre "Sorties de la phase 11" --interdits <serie-h0>/interdits.txt
# comparatif MES-03 et verdicts PERF-05 / PERF-06 (jeu rejouable)
uv run python scripts/bench/comparer.py --avant docs/mesures/reference-v0.1.0.json \
    --apres serie-h2=docs/mesures/phase-11-serie-h2.json --apres serie-h0=docs/mesures/phase-11-serie-h0.json \
    --echelle serie-h0 --preuve serie-h2 --preuve serie-h0 --final \
    --parallele docs/mesures/phase-10-parallele.json --sorties docs/mesures/phase-11-sorties.json \
    --dest docs/mesures/phase-11-final --titre "Mesure finale de la phase 11 contre la référence v0.1.0" \
    --interdits <serie-h0>/interdits.txt
```

Preuve sur le run du testeur (plan 11-07), après le geste humain. `<terrain>` contient `maquettes\` et `taches\` ;
`<campagne-18>` est le dossier de la campagne.

```
uv run python scripts/bench/campagne.py inventaire --source <terrain>/taches --toutes-paires \
    --depot <terrain>/maquettes --out <campagne-18> --bcf-exe <bcf-exe>
# mesure sans --param : les paramètres sont ceux des fichiers de tâche
uv run python scripts/bench/campagne.py mesurer --out <campagne-18> --python <python-bim> \
    --bcf-exe <bcf-exe> --memory-mb 8192 --timeout-s 3600 --passes 1 --budget-h 3
uv run python scripts/bench/rapport.py --out <campagne-18> --dest docs/mesures/phase-11-jeu-18 \
    --interdits <campagne-18>/interdits.txt --titre "Preuve sur les 18 paires du run terrain"
uv run python scripts/bench/sorties.py --contrat jeu-18=<campagne-18> --dest docs/mesures/phase-11-contrat-18 \
    --interdits <campagne-18>/interdits.txt
uv run python scripts/bench/comparer.py --avant docs/mesures/phase-11-jeu-18.json \
    --apres jeu-18=docs/mesures/phase-11-jeu-18.json --preuve jeu-18 \
    --dest docs/mesures/phase-11-preuve-18 --interdits <campagne-18>/interdits.txt
```

### Règles fixes (commitées en 11-01, avant toute mesure)

- **PERF-05, échelle** : paires d'au moins 2 000 sujets ; étape la plus longue du post-traitement, hors `titles`,
  `bcf_doc` et `bcf_write` ; ms par sujet au plus 1,5 fois celui de la plus petite paire d'au moins 1 000 sujets ;
  exposant du banc BCF au plus 1,15 ; compteur `titles_spatial_s` exigé (absent : « indéterminé »).
- **PERF-06, preuve** : plafonds de 8 192 Mio et 3 600 s exigés ; chaque paire mesurée sans erreur, pic sous
  8 192 Mio, durée sous 3 600 s ; aucune paire non mesurée ni non rejouable ; un échec prime sur le reste.
- **Bilan final** : sommes sur les paires mesurées des deux côtés ; les plafonds différents de la référence
  (24 576 Mio, 10 800 s) sont signalés.
- Les phrases `Échelle PERF-05`, `Preuve PERF-06`, `Bilan final` et `Contrat du pipeline` sont produites par les
  générateurs, jamais écrites à la main.

### Notes

- Une série par configuration, **aucune relance** pour faire passer une règle : le bruit entre séries au même code
  est de 22 à 26 %. Un run en erreur, en dépassement de délai ou planté est une donnée.
- H2 reprend le rayon de la référence et du pipeline actuel ; H0 est le défaut livré (un sujet par conflit).
- Les réglages hérités `threads` et `snapshot_size` (3 paires en 3 840 x 2 160) sont conservés pour la comparabilité.
- Le banc BCF, joué hors job, n'est pas l'étape `bcf_write` d'un job (première lecture des PNG).
- Le cache de géométrie reste désactivé (décision de la phase 10, au backlog).
- Le parallélisme n'est pas rejoué : la preuve vaut pour la configuration livrée (`max_parallel_jobs = 1`).
- Aucun `--setting` : la preuve vaut pour les défauts livrés.
