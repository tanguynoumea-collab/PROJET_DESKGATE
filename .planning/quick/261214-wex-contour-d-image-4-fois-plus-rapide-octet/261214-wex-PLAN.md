---
phase: quick-261214-wex
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - plugins/bim/tests/envside/outline_probe.py
  - plugins/bim/tests/test_raster.py
  - plugins/bim/src/deskgate_bim/raster.py
autonomous: true
requirements: [QUICK-261214-WEX]

must_haves:
  truths:
    - "raster.apply_outline(index, width) produit, octet pour octet, la même image que l'ancienne règle sur toutes les entrées uint8 testées (aléatoires, vides, une ligne, une colonne, largeur 1, 2, 3, largeur plus grande que l'image, vue non contiguë)"
    - "raster.sides(index) renvoie le même tableau qu'avant pour les 256 valeurs possibles d'un pixel uint8"
    - "Le contour d'une image synthétique 3840x2160 est nettement plus rapide qu'avec l'ancienne règle (temps des deux règles imprimés par la sonde, sans seuil strict)"
    - "Les tests existants du contour (test_palette_et_contour) et du rendu restent verts"
    - "Aucune nouvelle dépendance, signature apply_outline(index, width) -> None inchangée, écriture en place dans index"
  artifacts:
    - path: "plugins/bim/src/deskgate_bim/raster.py"
      provides: "Table _SIDE_LUT, sides() par table, apply_outline() par recadrage et minimum en croix"
      contains: "_SIDE_LUT"
    - path: "plugins/bim/tests/envside/outline_probe.py"
      provides: "Sonde d'équivalence : ancienne règle recopiée (référence) contre raster.apply_outline, et chrono synthétique 3840x2160"
      contains: "def reference_outline"
    - path: "plugins/bim/tests/test_raster.py"
      provides: "Tests test_contour_equivalent_ancienne_regle, test_cotes_table, test_contour_chrono_synthetique"
      contains: "OUTLINE_PROBE"
  key_links:
    - from: "plugins/bim/src/deskgate_bim/render.py"
      to: "raster.apply_outline"
      via: "appel inchangé raster.apply_outline(index, raster.outline_width(index.shape[1]))"
      pattern: "raster\\.apply_outline\\(index, raster\\.outline_width"
    - from: "plugins/bim/tests/test_raster.py"
      to: "plugins/bim/tests/envside/outline_probe.py"
      via: "run_json(plugin_envs['bim'], OUTLINE_PROBE)"
      pattern: "run_json\\(plugin_envs\\[\"bim\"\\], OUTLINE_PROBE"
    - from: "plugins/bim/src/deskgate_bim/raster.py"
      to: "index (vue recadrée)"
      via: "sub = index[r0:r1, c0:c1] est une vue : sub[lo < s] = OUTLINE écrit en place dans index"
      pattern: "sub\\[lo < s\\] = OUTLINE"
---

<objective>
Rendre `raster.apply_outline` environ 4 fois plus rapide, avec une sortie identique octet pour octet.

Purpose : mesuré le 14/12/2026 sur des données réelles (hors dépôt), une image 3840x2160 coûte 179 ms
en série, dont 101 ms dans `apply_outline`, 69 ms dans le z-buffer, 4 ms de PNG. Un prototype validé sur
86 sujets réels (0 pixel différent) ramène le contour de 97,8 ms à 23,3 ms. Ce plan porte ce prototype
dans `raster.py` et verrouille l'équivalence exacte par un test.

Output : `raster.py` réécrit (table de côtés, recadrage, minimum en croix), une sonde d'équivalence
`outline_probe.py` qui recopie l'ancienne règle comme référence, trois tests dans `test_raster.py`.

Contexte de phase : phase 9 en cours (plan 09-08 suivant) ; le banc 09-07 a été fait avant ce correctif.
L'exécuteur ne rejoue PAS le banc et ne mesure rien sur données réelles : l'orchestrateur s'en charge.
</objective>

<execution_context>
@$HOME/.claude/get-shit-done/workflows/execute-plan.md
@$HOME/.claude/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@./CLAUDE.md
@plugins/bim/src/deskgate_bim/raster.py
@plugins/bim/tests/test_raster.py
@plugins/bim/tests/envside/raster_probe.py

<interfaces>
Extraits du code actuel. L'exécuteur les utilise tels quels, sans exploration.

plugins/bim/src/deskgate_bim/raster.py (constantes, lignes 22-31) :
```python
BACKGROUND = 0
A_BASE = 1
B_BASE = 65
OUTLINE = 129
PALETTE_SIZE = 130
SIDE_A = 1
SIDE_B = 2
```

plugins/bim/src/deskgate_bim/raster.py (lignes 476-508, code ACTUEL = règle de référence) :
```python
def sides(index: np.ndarray) -> np.ndarray:
    """Côté par pixel : 0 fond (et contour), 1 pour A (1..64), 2 pour B (65..128)."""
    out = np.zeros(index.shape, dtype=np.uint8)
    out[(index >= A_BASE) & (index < B_BASE)] = SIDE_A
    out[(index >= B_BASE) & (index < OUTLINE)] = SIDE_B
    return out


def outline_width(width: int) -> int:
    """Largeur du contour en pixels : un pixel par 1 920 de large, au moins un."""
    return max(1, round(width / 1920))


def apply_outline(index: np.ndarray, width: int) -> None:
    """Contour en place : objet/fond côté objet, A/B côté B seulement, sur `width` pixels."""
    side = sides(index)
    mark = np.zeros(index.shape, dtype=bool)
    h, w = side.shape
    for step in range(1, width + 1):
        for axis, size in ((0, h), (1, w)):
            if step >= size:
                continue
            cur_lo = [slice(None), slice(None)]
            nb_lo = [slice(None), slice(None)]
            cur_lo[axis], nb_lo[axis] = slice(step, None), slice(None, size - step)
            cur_hi = [slice(None), slice(None)]
            nb_hi = [slice(None), slice(None)]
            cur_hi[axis], nb_hi[axis] = slice(None, size - step), slice(step, None)
            for cur, nb in ((tuple(cur_lo), tuple(nb_lo)), (tuple(cur_hi), tuple(nb_hi))):
                p, q = side[cur], side[nb]
                edge = (p != 0) & (q != p) & ((q == 0) | (q < p))
                mark[cur] |= edge
    index[mark] = OUTLINE
```

Appelants (à NE PAS modifier) :
- `plugins/bim/src/deskgate_bim/render.py:134` : `raster.apply_outline(index, raster.outline_width(index.shape[1]))` ; `index` est `frame.index`, toujours `uint8` (z-buffer : tampon `np.uint8` ; peintre : image PIL mode « L »).
- `raster.sides(...)` est utilisé par `plugins/bim/tests/envside/raster_probe.py`, `plugins/bim/tests/envside/render_probe.py` et `plugins/bim/bench/render_bench.py` : la fonction reste publique, même nom, même résultat (`uint8`, valeurs 0/1/2).

tests/_support/plugin_envs.py :
```python
def run_json(python: Path, script: Path, *args: str, timeout: float = 300) -> object:
    """Exécute `python -I script args` (sans PYTHONPATH ni dossier courant) et décode le JSON."""
```
Les sondes `envside/*.py` tournent dans l'env uv du plugin bim (numpy disponible, paquet
`deskgate_bim` installé depuis les sources du dépôt) ; l'env de test racine n'importe pas numpy :
toute logique numpy du test vit donc dans la sonde, le test ne fait qu'asserter son JSON.
</interfaces>

Équivalence (raisonnement à reprendre en docstring, une ou deux lignes) : avec des côtés 0/1/2, l'ancienne
règle marque `p` ssi `p != 0` et il existe un voisin `q` (même ligne ou même colonne, distance 1..width,
dans l'image) avec `q != p` et (`q == 0` ou `q < p`), c'est-à-dire `q < p`. Donc : marqué ssi le minimum
des voisins en croix est strictement inférieur au côté du pixel. Le fond (côté 0) n'est jamais marqué ;
un pixel non nul est à au moins `width` du bord de la boîte des pixels non nuls élargie de `width`, donc
recadrer sur cette boîte (bornée à l'image) ne change aucun voisinage utile.
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: Sonde et tests d'équivalence du contour contre l'ancienne règle</name>
  <files>plugins/bim/tests/envside/outline_probe.py, plugins/bim/tests/test_raster.py</files>
  <behavior>
    - test_contour_equivalent_ancienne_regle : sur tous les cas de la sonde, `raster.apply_outline` et la référence donnent des tableaux identiques (`tobytes()` égaux) ; le nombre de cas est >= 300 ; au moins un cas a des pixels marqués (la comparaison n'est pas vide).
    - test_cotes_table : `raster.sides` sur un tableau des 256 valeurs uint8 est identique à la référence `reference_sides`.
    - test_contour_chrono_synthetique : sur l'image synthétique 3840x2160, les deux sorties sont identiques ; les temps moyens (ms) des deux règles sont présents, positifs, et imprimés (record_property + print) ; aucun seuil de temps asserté.
  </behavior>
  <action>
Créer `plugins/bim/tests/envside/outline_probe.py` (en-tête `# SPDX-License-Identifier: MIT`, docstring
« Sonde du contour : exécutée par `python -I` dans l'env bim ; imprime un JSON. », même style que
`raster_probe.py` ; imports `json`, `time`, `numpy as np`, `from deskgate_bim import raster`). Contenu :

1. `reference_sides(index)` et `reference_outline(index, width)` : recopie LITTÉRALE du code actuel de
   `sides` et `apply_outline` (bloc `<interfaces>`), en remplaçant les constantes par `raster.A_BASE`,
   `raster.B_BASE`, `raster.OUTLINE`, `raster.SIDE_A`, `raster.SIDE_B`. Commentaire : « Règle d'origine
   (avant le quick 261214-wex), gardée comme référence. » Ne jamais appeler `raster.sides` dans la référence.

2. `cases()` : liste de `(nom, index uint8, width)`, générateur `np.random.default_rng(2612)` (déterministe) :
   - fixes : image vide 50x40 tout fond (largeurs 1, 2, 3) ; (1, 1) valeur 5 ; (1, 1) valeur 70 ;
     une seule ligne (1, 37) et une seule colonne (37, 1) avec segments 0 / A / B ; (2, 5) avec width 3
     (largeur plus grande que la hauteur) ; (3, 3) plein A ; plein B 20x30 (aucun fond) ; damier A/B 16x16 ;
     objets collés aux quatre bords de l'image ; les trois bandes de `raster_probe.outline_cases`
     (`strip1` width 1, `strip2` width 2, sa transposée width 2).
   - aléatoires « en blocs » (cas réalistes) : >= 240 images, hauteur et largeur tirées dans 1..96,
     width dans {1, 2, 3} (et 4 pour un cas sur 10) ; fond 0 puis 1 à 8 rectangles aléatoires (pouvant
     déborder des bords), chacun rempli d'une valeur tirée dans 1..64 (A) ou 65..128 (B), parfois
     une seule valeur par rectangle, parfois un bruit d'ombrage A ou B dans le rectangle.
   - aléatoires « bruit » : >= 40 images, valeurs uniformes dans {0} ∪ 1..64 ∪ 65..128, et >= 10 images
     avec des valeurs dans tout 0..255 (couvre 129 = OUTLINE déjà présent et 130..255, côté 0 dans les deux règles).
   - vue non contiguë : un cas où l'entrée est `big.T` (ordre Fortran) et un cas `big[3:-3, 5:-5]`
     (tranche d'un tableau plus grand) ; pour ces cas, comparer aussi que `big` hors de la tranche n'est
     pas modifié par la nouvelle règle.
   Pour chaque cas : `ref = idx.copy(); reference_outline(ref, w)` ; `new = <même vue construite à
   l'identique>; raster.apply_outline(new, w)` ; comparer `np.array_equal` ET `ref.tobytes() == np.ascontiguousarray(new).tobytes()` ;
   vérifier aussi que `raster.apply_outline` retourne `None`. Collecter `cas`, `identiques`,
   `premier_ecart` (nom du premier cas différent ou `None`), `pixels_marques` (somme des pixels == OUTLINE
   ajoutés par la référence).

3. `sides_check()` : `v = np.arange(256, dtype=np.uint8).reshape(16, 16)` ; renvoie
   `bool(np.array_equal(raster.sides(v), reference_sides(v)))` et le dtype de `raster.sides(v)` (attendu `"uint8"`).

4. `chrono()` : image synthétique 3840x2160 uint8, fond 0, environ 60 rectangles A/B déterministes
   (rng seed 7) avec ombrage (valeurs variées) occupant une zone centrale ; `w = raster.outline_width(3840)` (= 2).
   Mesurer `time.perf_counter()` sur 5 répétitions pour chaque règle (copie fraîche de l'image à chaque
   répétition, hors chrono) ; renvoyer `identiques` (bool), `ancien_ms`, `nouveau_ms` (moyennes, arrondies à 0,1).

5. `main()` imprime `json.dumps({"equivalence": {...}, "cotes": {...}, "chrono": {...}})`.

Dans `plugins/bim/tests/test_raster.py` : ajouter `OUTLINE_PROBE = Path(__file__).resolve().parent / "envside" / "outline_probe.py"`,
une fixture `outline_probe` de portée module (`run_json(plugin_envs["bim"], OUTLINE_PROBE, timeout=300)`,
`assert isinstance(out, dict)`), et les trois tests du bloc `<behavior>`. Pour le chrono :
`record_property("contour_ancien_ms", ...)`, `record_property("contour_nouveau_ms", ...)` et un `print`
lisible ; assertions limitées à `identiques is True` et temps > 0. Ne pas toucher aux tests existants.

À ce stade `raster.py` n'est pas modifié : les trois tests passent déjà (test de caractérisation, la
nouvelle règle = l'ancienne). C'est attendu : ils verrouillent l'équivalence avant la réécriture de la tâche 2.

Fins de ligne LF uniquement (aucun `\r`), commentaires et messages en français, identifiants en anglais
sauf noms de tests et clés JSON déjà en français dans ce fichier (suivre `raster_probe.py`). Aucun chemin
hors dépôt, aucun nom de maquette ou de projet réel.

Commit : `test(quick-261214-wex): équivalence octet à octet du contour d'image`
(après `uv run ruff check plugins/bim/tests && uv run ruff format --check plugins/bim/tests && git commit ...`,
enchaînés par `&&`).
  </action>
  <verify>
    <automated>uv run pytest plugins/bim/tests/test_raster.py -q -k "contour or cotes"</automated>
  </verify>
  <done>
    - `outline_probe.py` existe, contient `def reference_outline` et `def reference_sides`, n'importe que `json`, `time`, `numpy`, `deskgate_bim.raster`.
    - `uv run pytest plugins/bim/tests/test_raster.py -q` vert (anciens et nouveaux tests), >= 300 cas d'équivalence.
    - `uv run ruff check plugins/bim/tests` et `uv run ruff format --check plugins/bim/tests` sans erreur.
    - Commit `test(quick-261214-wex): …` créé, ne touche que les deux fichiers de la tâche.
  </done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Contour par table de côtés, recadrage et minimum en croix</name>
  <files>plugins/bim/src/deskgate_bim/raster.py</files>
  <behavior>
    - Les trois tests de la tâche 1 restent verts (octets identiques, 256 valeurs de `sides`).
    - `test_palette_et_contour` reste vert (bandes largeur 1, 2, verticale).
    - Le chrono synthétique montre `nouveau_ms` nettement inférieur à `ancien_ms` (attendu de l'ordre de 4x ; constat, pas une assertion).
  </behavior>
  <action>
Dans `plugins/bim/src/deskgate_bim/raster.py`, juste après les constantes (après `NO_WINNER`/`_CULL_SLACK`,
avant `Mesh = ...`), ajouter la table module :

```python
_SIDE_LUT = np.zeros(256, dtype=np.uint8)  # côté par valeur d'indice uint8 : 0 fond et contour
_SIDE_LUT[A_BASE:B_BASE] = SIDE_A
_SIDE_LUT[B_BASE:OUTLINE] = SIDE_B
```

Réécrire `sides` (même nom, même docstring complétée « par table de 256 octets ; `index` en uint8 ») :
`return _SIDE_LUT[index]`. Le résultat est un nouveau tableau uint8 de même forme (indexation avancée =
copie), identique à l'ancien pour toute valeur 0..255.

Réécrire `apply_outline(index: np.ndarray, width: int) -> None` (signature et docstring de tête inchangées ;
ajouter deux lignes de docstring sur l'équivalence : « marqué ssi le minimum des côtés voisins en croix
(±1..width par axe) est strictement inférieur au sien : équivalent exact de l'ancienne règle
(p != 0, q != p, q == 0 ou q < p) ; calcul recadré sur la boîte des pixels non nuls élargie de width. »).
Corps, porté du prototype validé :

```python
    side = _SIDE_LUT[index]
    rows = np.flatnonzero(side.any(axis=1))
    if rows.size == 0:
        return  # aucun objet : rien à tracer
    cols = np.flatnonzero(side.any(axis=0))
    h, w = side.shape
    r0, r1 = max(0, int(rows[0]) - width), min(h, int(rows[-1]) + 1 + width)
    c0, c1 = max(0, int(cols[0]) - width), min(w, int(cols[-1]) + 1 + width)
    s = side[r0:r1, c0:c1]
    lo = s.copy()  # minimum courant, toujours comparé à `s` d'origine (jamais à `lo`)
    hh, ww = s.shape
    for step in range(1, width + 1):
        if step < hh:
            np.minimum(lo[step:], s[:-step], out=lo[step:])
            np.minimum(lo[:-step], s[step:], out=lo[:-step])
        if step < ww:
            np.minimum(lo[:, step:], s[:, :-step], out=lo[:, step:])
            np.minimum(lo[:, :-step], s[:, step:], out=lo[:, :-step])
    sub = index[r0:r1, c0:c1]  # vue de `index` : l'affectation écrit en place
    sub[lo < s] = OUTLINE
```

Points de vigilance (POURQUOI) :
- Les voisins se lisent TOUJOURS dans `s` (côtés d'origine), jamais dans `lo` : lire `lo` propagerait le
  minimum au-delà de `width` (contour trop épais).
- `sub` doit rester une vue de `index` (tranche basique, pas d'indexation avancée), sinon le contour
  n'est pas écrit dans l'image appelante. Ne pas faire `index = ...` ni `np.ascontiguousarray(index)`.
- `int(...)` sur les bornes : évite les bornes numpy signées/non signées surprenantes.
- `lo` est un tableau `uint8` d'une seule copie recadrée : pas de tableau booléen pleine image par pas
  (c'est le coût de l'ancienne version).
- `sides()` n'est plus appelée par `apply_outline` mais reste publique (sondes et banc l'utilisent).
- Aucune nouvelle dépendance, aucun import ajouté, rien dans `src/deskgate` (règle 1 de CLAUDE.md).

Lancer ensuite les tests du contour et du rendu, puis noter les deux temps imprimés par
`test_contour_chrono_synthetique` (`uv run pytest plugins/bim/tests/test_raster.py -q -s -k chrono`)
pour le SUMMARY.

Commit : `perf(quick-261214-wex): contour d'image 4 fois plus rapide, octets identiques`
(≤ 72 caractères ; après `uv run ruff check plugins/bim && uv run ruff format --check plugins/bim && git commit ...`,
enchaînés par `&&`).

SUMMARY (`261214-wex-SUMMARY.md`) : temps synthétique ancien/nouveau sur l'image 3840x2160 de la sonde,
nombre de cas d'équivalence, rappel du constat d'origine (179 ms par image en série dont 101 ms de contour ;
prototype 97,8 → 23,3 ms sur 86 sujets réels, 0 pixel différent) SANS chemin réel ni nom de maquette ni
de projet (dépôt public). Indiquer que la mesure sur données réelles et le rejeu éventuel du banc 09-07
reviennent à l'orchestrateur.
  </action>
  <verify>
    <automated>uv run pytest plugins/bim/tests/test_raster.py plugins/bim/tests/test_render.py plugins/bim/tests/test_render_default.py tests/architecture -q</automated>
  </verify>
  <done>
    - `raster.py` contient `_SIDE_LUT`, `sides()` = `_SIDE_LUT[index]`, `apply_outline` recadrée avec `sub[lo < s] = OUTLINE` ; signature `apply_outline(index: np.ndarray, width: int) -> None` inchangée.
    - `uv run pytest plugins/bim/tests/test_raster.py plugins/bim/tests/test_render.py plugins/bim/tests/test_render_default.py tests/architecture -q` vert.
    - `uv run ruff check plugins/bim` et `uv run ruff format --check plugins/bim` sans erreur ; aucun `\r` dans `raster.py`.
    - Chrono synthétique : `nouveau_ms` < `ancien_ms`, les deux valeurs reportées dans le SUMMARY.
    - Commit `perf(quick-261214-wex): …` créé, ne touche que `raster.py`.
  </done>
</task>

</tasks>

<verification>
- `uv run pytest plugins/bim/tests/test_raster.py plugins/bim/tests/test_render.py plugins/bim/tests/test_render_default.py tests/architecture -q` vert.
- `uv run pytest plugins/bim/tests/test_raster.py -q -s -k chrono` imprime les deux temps, sorties identiques.
- `git diff main...HEAD --stat` limité aux trois fichiers du plan (plus le SUMMARY).
- `grep -n "_SIDE_LUT\|sub\[lo < s\] = OUTLINE" plugins/bim/src/deskgate_bim/raster.py` trouve la table et l'écriture en place.
- `grep -c $'\r' plugins/bim/src/deskgate_bim/raster.py plugins/bim/tests/envside/outline_probe.py plugins/bim/tests/test_raster.py` vaut 0 pour chaque fichier.
- Aucun chemin hors dépôt ni nom de maquette dans les fichiers modifiés ni dans le SUMMARY.
</verification>

<success_criteria>
- Équivalence octet pour octet prouvée par >= 300 cas (dont image vide, une ligne, une colonne, largeur 1/2/3, largeur > image, vues non contiguës, valeurs 0..255).
- `sides()` identique sur les 256 valeurs, toujours publique.
- Contour synthétique 3840x2160 plus rapide (attendu ~4x), temps consignés dans le SUMMARY.
- Tests existants du contour et du rendu verts ; aucune dépendance ajoutée ; deux commits atomiques `test(...)` puis `perf(...)`.
</success_criteria>

<output>
After completion, create `.planning/quick/261214-wex-contour-d-image-4-fois-plus-rapide-octet/261214-wex-SUMMARY.md`
</output>
