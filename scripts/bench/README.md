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
