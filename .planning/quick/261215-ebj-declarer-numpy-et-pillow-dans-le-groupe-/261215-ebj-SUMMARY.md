# Quick 261215-ebj : numpy et Pillow dans le groupe dev racine

**Résultat :** `numpy>=2.4,<3` et `pillow==13.0.0` déclarés dans `[dependency-groups] dev` ; lock régénéré sans bouger aucune version (numpy 2.4.6 / 2.5.4, pillow 13.0.0). Commit `build(quick-261215-ebj)`, deux fichiers : `pyproject.toml`, `uv.lock`.

## Lock
+5 lignes, 0 retrait : deux entrées numpy (marqueurs 2.4.6 / 2.5.4) et pillow sous dev-dependencies de `deskgate`, et les deux specifiers sous requires-dev. Aucun `[[package]]` ajouté ou retiré.

## Contrôles (après `uv sync --locked`)
- find_spec : numpy et PIL présents ; deskgate_bim, ifcopenshell, ifcclash, shapely, bcf absents.
- pyright : 0 erreur.
- test_bench_sorties, test_geomcache, test_meshstore : 56 réussis.
- `pytest -m "not e2e" --co` : 1599/1634 collectés, sans erreur.
- ruff check et format : verts.

## Remarque
`plugins/bim/tests/test_clash_snapshots.py:139` (`from PIL import Image` dans une fonction, processus pytest racine) dépendait aussi de Pillow hors lock : corrigé de fait. Aucun autre import hors lock dans l'environnement racine.

## Écarts
Aucun.
