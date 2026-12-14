# Magasin de maillages deskgate-meshes v1

## Rôle

Fichier intermédiaire du dossier de tâche (`work_dir/meshes/`), écrit par la triangulation des objets en
conflit et lu par le rendu. Il est effacé en fin de job, sauf réglage `keep_meshes = true`, et n'est jamais
déclaré comme artefact. Les modules de rendu le lisent sans IfcOpenShell : `np.load` suffit.

## Fichiers

| Fichier | Contenu | dtype / forme |
|---|---|---|
| `verts.npy` | sommets relatifs à l'origine de leur élément, en mètres | `<f4`, `(V, 3)`, ordre C |
| `faces.npy` | triangles, indices locaux à l'élément (0 à `v_count`-1) | `<i4`, `(F, 3)` |
| `index.npy` | une ligne par élément, triée par GUID | tableau structuré `INDEX_DTYPE` |
| `manifest.json` | écrit en dernier, remplacement atomique (`.tmp` puis `os.replace`) | JSON strict |

Les deux premiers fichiers sont des `.npy` standard (en-tête de 128 octets), écrits au fil de l'eau : l'en-tête est
réécrit à la fermeture, une fois le nombre de lignes connu.

## Index

```python
INDEX_DTYPE = np.dtype([
    ("guid", "S22"),              # GlobalId IFC, ASCII
    ("origin", "<f8", (3,)),      # coin minimal de la boîte, monde, mètres
    ("bbox_max", "<f8", (3,)),    # coin maximal de la boîte, monde, mètres
    ("v_start", "<i8"), ("v_count", "<i8"),
    ("f_start", "<i8"), ("f_count", "<i8"),
])
```

## Manifeste

```text
{"format": "deskgate-meshes", "version": 1, "unit": "m", "complete": true,
 "elements": 4161, "vertices": 1234567, "triangles": 2345678,
 "arrays": {"verts": "verts.npy", "faces": "faces.npy", "index": "index.npy"},
 "ifcopenshell": "0.9.0.post1", "geometry_settings": {"use-world-coords": true}}
```

## Règles

1. Sommet monde = `origin` (float64) + `verts[v_start : v_start + v_count]` converti en float64. Les faces sont locales.
2. `origin` est le coin minimal de la boîte : il n'existe pas de champ `bbox_min`. Un élément sans sommet est conservé
   (maillage présent mais vide), avec `origin = bbox_max = 0` et des comptes nuls.
3. Un GUID apparaît au plus une fois : le premier fichier gagnant.
4. La disposition des données dans `verts.npy` et `faces.npy` suit l'ordre d'arrivée (non déterministe avec plusieurs
   threads) ; le contenu par GUID est déterministe et l'index est trié, donc la lecture l'est aussi.
5. Le lecteur refuse un dossier sans `manifest.json`, un `format` ou une `version` inattendus, et des formes
   incohérentes (comptes du manifeste, tableaux, index).
6. `complete: false` signale une triangulation interrompue (budget) : les éléments présents sont complets.
7. L'index se charge en mémoire (environ 104 octets par élément) ; seuls `verts` et `faces` sont en memmap.

## Évolution

Un tableau ajouté (par exemple un tableau de nuances par face) est listé dans `arrays` et ignoré des lecteurs qui ne
le connaissent pas. Toute autre modification crée `version: 2`.

## Lecture

```python
index = np.load(dossier / "index.npy")                         # en mémoire
verts = np.load(dossier / "verts.npy", mmap_mode="r")          # memmap
faces = np.load(dossier / "faces.npy", mmap_mode="r")
i = np.searchsorted(index["guid"], b"<GlobalId>")              # index trié
r = index[i]
monde = r["origin"] + verts[r["v_start"] : r["v_start"] + r["v_count"]].astype("<f8")
```

Sous Windows, un fichier encore mappé ne s'efface pas : fermer le lecteur et relâcher les vues avant l'effacement.

## Précision

Les sommets float32 relatifs à une origine float64 se reconstruisent avec une erreur de l'ordre de 1e-10 m en pratique
(moins de 1e-6 m vérifié par test, même à plusieurs millions de mètres de l'origine). Jusqu'à un pixel d'écart est
possible contre le rendu float64 absolu de la phase 7.

## Constantes (verrouillées par test)

```json
{
  "format": "deskgate-meshes",
  "version": 1,
  "unit": "m",
  "dir": "meshes",
  "manifest": "manifest.json",
  "header_bytes": 128,
  "verts_dtype": "<f4",
  "faces_dtype": "<i4",
  "arrays": {
    "verts": "verts.npy",
    "faces": "faces.npy",
    "index": "index.npy"
  },
  "index_fields": [
    [
      "guid",
      "|S22",
      []
    ],
    [
      "origin",
      "<f8",
      [
        3
      ]
    ],
    [
      "bbox_max",
      "<f8",
      [
        3
      ]
    ],
    [
      "v_start",
      "<i8",
      []
    ],
    [
      "v_count",
      "<i8",
      []
    ],
    [
      "f_start",
      "<i8",
      []
    ],
    [
      "f_count",
      "<i8",
      []
    ]
  ]
}
```
