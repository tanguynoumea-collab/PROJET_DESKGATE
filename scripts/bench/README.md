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

`equivalence_v010.py` rejoue une même entrée avec le code du tag v0.1.0 et avec le code courant, et
compare `clashes.json`, `bcf-input.json` et `conflits.bcf` :

```
uv run python scripts/bench/equivalence_v010.py --out <dossier hors dépôt> --python <python du plugin bim> \
    --bcf-exe <deskgate-bcf.exe> [--tag v0.1.0]
```
