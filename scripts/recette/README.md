# Scripts de recette

Bibliothèque standard et `psutil` (environnement de développement). Aucun import de `deskgate`.
À lancer depuis la racine du dépôt, avec `UV_PYTHON` positionné :

```
uv run python scripts/recette/n8n_setup.py
uv run python scripts/recette/recette.py smoke --params-file <params.json>
uv run python scripts/recette/recette.py acc01 --params-file <params.json>
uv run python scripts/recette/recette.py acc02 --params-file <params.json> --kill-after-s 90
```

- `_commun.py` : lecture de `n8n/.env`, HTTP, docker compose du dépôt (projet `deskgate-n8n`, port 5679),
  lecture SQLite en lecture seule (jamais `callback_url`), provenance du runner, masquage de la signature.
- `n8n_setup.py` : propriétaire, identifiant `DeskgateToken0001` (jeton par stdin du conteneur), import et
  publication du workflow, contrôle INS-05 depuis le conteneur.
- `recette.py` : scénarios `smoke` (calcul court), `acc01` (calcul long, durée > 600 s) et `acc02`
  (arrêt brutal du runner pendant un calcul). Preuve JSON dans `%LOCALAPPDATA%\Deskgate\recette\`.

- `acc01 --min-duration-s N` : seuil de durée du verdict (défaut 600 ; 0 pour ne pas juger la durée).
- `bcf_check.py --bcf X.bcf --clashes clashes.json --template "{building}/{storey}/{trade_a}-{trade_b}/{type_a} x {type_b}" --allowed building=BaN,BaS --allowed trade_a=CVC --allowed trade_b=ARC --out preuve.json` : contrôle d'un BCF v3 réel
  (un point de vue par sujet, objets A en `FFE53935` et B en `FF1E88E5` seuls, aucune couleur grise ni sélection, image
  `snapshot.png` à la taille `--snapshot-size` (défaut 800x450) ou sujet listé dans `snapshots-skipped.json`, `Header/File`,
  un commentaire, un sujet par groupe de `clashes.json`, comptes de `summary.snapshots` cohérents, absence de
  `snapshots_unavailable`) et de `clashes.json` (complet, sans paire de réservation). Options `--skip-titles` (pas de
  contrôle des titres) et `--snapshot-size`. Code de sortie 1 si le verdict est faux.
  Ce contrôle est la preuve automatique de la lisibilité dans BIMcollab Zoom ; la relecture visuelle reste une
  vérification humaine différée (bloque la publication).

## Règles de secret

Les scripts n'écrivent ni jeton, ni clé d'API, ni mot de passe, ni signature (`signature=***`). La clé d'API
n8n est éphémère, créée en mémoire et supprimée en fin de scénario.

## Relance du runner

La tâche planifiée ne relance pas le runner après `taskkill` : `acc02` relance explicitement par
`schtasks /Run /TN Deskgate`.
