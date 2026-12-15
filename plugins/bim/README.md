# deskgate-bim : capacité `ifc.clash`

Détection de conflits (clash) entre éléments IFC avec `ifcclash` / IfcOpenShell (LGPL, utilisés comme
bibliothèques), regroupement par proximité et export BCF 2.1 optionnel. Le code de ce paquet est sous
licence MIT. Le sous-dossier `bcf/` (`deskgate-bcf`, GPL-3) n'est appelé **qu'en sous-processus**, avec
des fichiers JSON : `deskgate-bim` n'importe jamais `bcf-client`.

Installation des environnements et configuration de la capacité : voir [`AGENTS.md`](../../AGENTS.md)
§ 4 et le bloc d'exemples de `src/deskgate/runner.example.toml`.

## Paramètres

Tous les seuils sont en **mètres**, quelle que soit l'unité du fichier IFC. Un paramètre inconnu est
refusé (`invalid_params`).

| Nom | Type | Défaut | Rôle |
|---|---|---|---|
| `ifc_a` | chemin | obligatoire | Fichier IFC du côté A (chemin vu par n8n, converti par le runner) |
| `ifc_b` | chemin | absent | Fichier IFC du côté B ; sans lui, B vient de `ifc_a` |
| `selector_a` | texte | obligatoire | Sélecteur IfcOpenShell des éléments A |
| `selector_b` | texte | absent | Sélecteur du côté B ; sans lui (et sans `ifc_b`), A est comparé à lui-même |
| `mode` | `hard` ou `clearance` | obligatoire | Interférence ou distance minimale |
| `tolerance` | nombre (m, 0 à 1) | obligatoire en `hard` | Pénétration ignorée en dessous |
| `clearance` | nombre (m, > 0 à 10) | obligatoire en `clearance` | Distance minimale exigée |
| `group_radius` | nombre (m) | 0 | Un sujet par conflit ; > 0 regroupe les conflits voisins ; un appelant qui fixe `group_radius` garde son comportement |
| `max_clashes` | entier | aucun (illimité) | Plafond optionnel de paires conservées ; s'il est atteint, `truncated` vaut vrai |
| `include_openings` | booléen | `false` | `false` : les réservations `IfcOpeningElement` sont exclues des deux sélections |
| `snapshots` | booléen | `true` | Génère une image PNG par sujet |
| `max_snapshots` | entier | aucun | Nombre maximal d'images ; au-delà, sujets sans image choisis par pénétration décroissante puis GUID ; en `clearance`, plus grande violation `seuil − distance` d'abord |
| `snapshot_budget_s` | nombre | `1200` | Budget de temps de la préparation et du rendu des images (`null` = sans fusible) ; au-delà, les sujets restants partent sans image |
| `title_template` | texte | `{type_a} x {type_b}` | Gabarit du titre des sujets (voir « Titre des sujets ») |
| `mappings` | objet | vide | Tables de correspondance `building`, `storey`, `trade`, `type` |
| `threads` | entier | settings, sinon min(4, CPU) | Threads de calcul de la géométrie |
| `bcf` | booléen | `false` | Produit `conflits.bcf` |
| `bcf_author` | texte | `deskgate` | Auteur des sujets BCF |
| `bcf_project` | texte | `ifc.clash` + noms de fichiers | Nom du projet BCF |
| `created_at` | ISO 8601 | maintenant (UTC) | Horodatage des sujets ; l'injecter rend le BCF reproductible |
| `context_radius` | nombre (m) | obsolète | Accepté et ignoré (avertissement `params_obsolete`) |
| `max_context` | entier | obsolète | Accepté et ignoré (avertissement `params_obsolete`) |

En `hard`, `distance` est la profondeur de pénétration. En `clearance`, un contact est une distance 0.

## Titre des sujets

Le titre de chaque sujet BCF vient d'un gabarit `title_template` et de tables `mappings` fournis par le job :
Deskgate ne contient aucun libellé ni code métier. Champs admis dans le gabarit (liste fermée) :

| Champ | Valeur brute |
|---|---|
| `building` | nom de l'`IfcBuilding` de l'élément principal A |
| `storey` | nom du niveau dont la cote encadre le point du conflit |
| `trade_a` / `trade_b` | nom de fichier de la maquette A / B, sans extension |
| `type_a` / `type_b` | nom du type d'objet IFC de l'élément principal, sinon sa classe |

Tables de `mappings` : `building`, `storey`, `trade` (sert `trade_a` et `trade_b`, clé = nom de fichier sans
extension) et `type` (sert `type_a` et `type_b`). Pour `type`, les clés sont essayées dans l'ordre
`<ClasseType>:<NomType>`, `<NomType>`, `<Classe>/<PREDEFINI>`, `<Classe>`, sur la classe du type, la classe de
l'élément puis ses surclasses.

Règles :

- champ inconnu ou accolade orpheline dans le gabarit : erreur `invalid_params` ;
- valeur absente d'une table fournie : valeur brute et avertissement `mapping_missing` ;
- champ introuvable : « ? » et avertissement `naming_incomplete` ;
- les tables ne changent que le texte : GUID et regroupement restent identiques ;
- un « / » dans une valeur est remplacé par « - » ; pas de suffixe « (+N) ».

Les paramètres complets du projet pilote PIC sont dans `n8n/examples/ifc-clash-params.json`. Extrait :

```json
{
  "title_template": "{building}/{storey}/{trade_a}-{trade_b}/{type_a} x {type_b}",
  "mappings": {
    "building": { "Jura": "BaJ", "Tour": "BaT" },
    "storey": { "J_10_P00": "P00", "J_11_P01": "P01" },
    "trade": { "PIC-EXE-AW-CVC-MNQ-BaJ-SUP-30701-IFC4": "CVC", "PIC_REV_HRS_ARC_MNQ_BaJ_SUP_30400": "ARC" },
    "type": { "IfcDuctSegment": "Gaine", "IfcCovering/CEILING": "Faux-plafond" }
  }
}
```

Ce qui donne par exemple `BaJ/P01/CVC-ARC/Gaine x Faux-plafond`.

## Sélecteurs

Syntaxe de sélecteur d'IfcOpenShell. Exemples :

- `IfcWall` : tous les murs ;
- `IfcWall, IfcSlab` : murs et dalles ;
- `IfcDuctSegment` : gaines.

Un sélecteur invalide donne `invalid_selector`. Un sélecteur qui ne retient aucun élément avec
géométrie n'est pas une erreur : un avertissement `selection_a_empty` ou `selection_b_empty` est ajouté.

## Réglages de capacité

Posés dans les `settings` de la capacité, jamais dans les paramètres de la tâche.

| Réglage | Type | Défaut | Rôle |
|---|---|---|---|
| `detection_process` | `"inline"` ou `"child"` | `"child"` (décision mesurée de la phase 8, `docs/mesures/phase-8-vs-v0.1.0.md`) | Détection et préparation dans un sous-processus qui meurt avant le rendu |
| `keep_meshes` | booléen | `false` | Garde le magasin `meshes/` du dossier de tâche, pour les bancs |
| `render_engine` | `"zbuffer"` ou `"painter"` | `"zbuffer"` (règle fixe de la phase 9, `docs/mesures/phase-9-vs-phase-8.md`) | Moteur de rendu : z-buffer exact, peintre en repli |
| `render_workers` | entier de 1 à 64 | `12` (banc de la phase 9, `docs/mesures/phase-9-banc-rendu.md`) | Processus de rendu des images ; borné par cœurs − 1 ; en série sous 2 × N sujets |
| `png_mode` | `"palette"` ou `"rgb"` | `"palette"` | Images en palette (8 bits) ; `"rgb"` en repli si un lecteur BCF refuse la palette |
| `render_test_fault` | texte fermé | absent | Réservé aux tests ; ne jamais poser en production (render_workers ≥ 2) |
| `detection_test_fault` | texte fermé | absent | Réservé aux tests ; ne jamais poser en production (mode `child` seulement) |
| `threads` | entier | min(4, CPU) | Threads de calcul de la géométrie, si le paramètre `threads` est absent |
| `snapshot_size` | `[largeur, hauteur]` | `[800, 450]` | Taille des images |
| `timings_sampler_hz` | nombre | `10` | Fréquence de l'échantillonneur mémoire (0 = sans, maximum 50) |
| `geometry_cache` | booléen | `false` (mesure de la phase 10, `docs/mesures/phase-10-vs-phase-9.md`) | Cache disque de géométrie pour l'arbre de détection : un fichier déjà maillé n'est plus retriangulé |
| `geometry_cache_render` | booléen | `false` (mesure de la phase 10, `docs/mesures/phase-10-vs-phase-9.md`) | Cache des maillages des objets en conflit, relus à la place de la triangulation avant les images |
| `geometry_cache_dir` | chemin absolu | `<dossier des tâches>/_cache/geometrie` | Dossier du cache ; réglage de la capacité, jamais un paramètre de tâche |
| `geometry_cache_max_mb` | entier | `8192` | Plafond souple, éviction des clés les moins récemment utilisées au début de chaque job |
| `bcf_executable` | chemin absolu | obligatoire avec `bcf` | Exécutable `deskgate-bcf` |
| `data_max_bytes` | entier | taille du rappel | Seuil au-delà duquel les paires partent dans l'artefact |

Un réglage invalide donne l'erreur `invalid_settings`.

## Sortie

- `summary` : `clashes`, `groups`, `truncated` (vrai seulement si le plafond `max_clashes` est atteint),
  `pairs_omitted`, `groups_omitted`, `warnings`, `warning_details`, `mode`, `unit`, seuil
  (`tolerance` ou `clearance`), `ifcopenshell`, `bcf` (booléen), `bcf_topics` (entier) et `snapshots`
  (`requested`, `rendered`, `no_geometry`, `failed`, `capped`, `over_budget`). Avec un sujet par conflit,
  `data_pairs_omitted` apparaît vite : lire `clashes.json`, toujours complet.
- `data` : `counts`, `truncated`, puis `groups` (`id`, `centre`, `count`, `clashes` = paires). L'`id`
  d'un groupe est un UUID v5 déterministe. Si le résultat dépasse la taille du rappel, les paires sont
  omises (`pairs_omitted`, puis `groups_omitted` si les groupes eux-mêmes sont retirés) et l'artefact
  porte tout. `counts.openings_excluded` compte les réservations exclues.
- Artefacts : `clashes.json` (`kind: clashes`, toujours) et `conflits.bcf` (`kind: bcf`, si `bcf: true`
  et au moins un conflit) et `snapshots-skipped.json` (`kind: snapshots_skipped`, seulement si des sujets
  sont sans image). Sans conflit, l'avertissement `bcf_skipped_no_clash` est ajouté.
- `summary.timings` (schéma 1) : **Diagnostic, sans garantie de stabilité** : noms d'étapes, compteurs, champs et
  valeurs peuvent changer d'une version à l'autre ; aucun workflow ne doit en dépendre. Mesure par étape, ajoutée au résumé ; jamais dans `data` ni dans
  `clashes.json`. `stages` liste dans l'ordre réel les étapes exécutées (`open`, `tree_init`, `select_a`,
  `triangulate_a`, `select_b`, `triangulate_b`, `detect`, `release_detection`, `prepare`, `write_clashes`,
  `titles`, `bcf_doc`, `triangulate_conflicts`, `release_ifc`, `images`, `bcf_write`, `finalize`) en mode `inline` ; en mode
  `child`, les étapes de `open` à `triangulate_conflicts` sont mesurées dans le sous-processus (lignes
  `stages.jsonl` marquées `"proc": "detection"`) et `release_ifc` disparaît (la fin du sous-processus rend la
  mémoire) ; une étape absente n'a pas tourné. Champs d'étape : `seconds`, `cpu_s` (GetProcessTimes), `job_cpu_s`, `commit_start_mb`,
  `commit_end_mb`, `job_peak_mb`, `peak_mb`, `peak_exact`, `samples`, `sample_gap_max_s`,
  `sampler_blind`, `error`. La mémoire est la mémoire **engagée** en Mio (jamais le working set) ;
  `peak_exact` faux signifie que `peak_mb` est un minorant ; `job_scope: "immediate"` (le Job lu peut
  être celui du lanceur du venv). `counters` : `images`, `meshes`, `images_project_s`, `images_draw_s`,
  `images_png_s`, `bcf_topics`, `bcf_serialize_s`, `bcf_subprocess_s`, `conflict_elements`,
  `mesh_duplicates`, `triangulate_iterators`, `mesh_vertices`, `mesh_triangles`, `mesh_store_bytes`,
  `detection_process_s`, `detection_overhead_s`, `detection_start_commit_mb`, `detection_peak_commit_mb`,
  `images_triangles`, `images_triangles_culled`, `images_triangles_thin`, `images_objects_culled`,
  `images_workers`, `images_batches`, `images_pool_broken`, `titles_spatial_s` (temps des références
  spatiales : étages, bâtiment, en-têtes de fichier ; compris dans l'étape `titles`) et, avec le cache de
  géométrie actif, `geometry_cache_hits_a`, `geometry_cache_misses_a`, `geometry_cache_hits_b`,
  `geometry_cache_misses_b`, `geometry_cache_bytes_written`, `geometry_cache_errors`, `render_cache_hits`,
  `render_cache_misses` (avec plusieurs processus, `images_project_s`,
  `images_draw_s` et `images_png_s` sont des sommes sur les processus) ; `derived` : `image_ms`,
  `bcf_ms_per_topic`. Les valeurs ne sont pas déterministes. En mode `child`, `peak_job_mb` lu par le plugin est un maximum
  par processus (Job du lanceur du venv) : le pic du Job qui fait foi est celui du runner ou du pilote de banc.
- `stages.jsonl` (dossier de la tâche, non déclaré comme artefact) : lignes `begin`, `end` et `close`
  écrites pendant le job ; un job en échec le garde, avec l'étape fatale (`error: true`), et `job.log`
  reçoit une ligne `timings:`. Réglage de capacité facultatif `timings_sampler_hz` (défaut 10,
  0 = sans échantillonneur, maximum 50).

Avertissements possibles : `clashes_truncated`, `data_pairs_omitted`, `data_groups_omitted`,
`mapping_missing`, `naming_incomplete`, `naming_unavailable`, `snapshots_unavailable`,
`selection_a_empty`, `selection_b_empty`, `snapshots_capped`, `snapshots_budget_exceeded`,
`params_obsolete`, `bcf_skipped_no_clash`. `snapshots_unavailable` couvre « sans géométrie » et « erreur de
préparation ou de rendu, manque de mémoire compris » : aucune erreur d'image ne fait échouer le job.
`snapshots_aborted` : repli global : la préparation ou le rendu des images s'est arrêté pour tous les sujets
restants.

## Magasin de maillages

Les objets en conflit sont triangulés une seule fois, puis écrits dans le dossier `meshes/` de la tâche
(format `docs/contrats/deskgate-meshes-v1.md`). Le magasin n'est jamais un artefact : il est effacé en fin
de job, sauf avec `keep_meshes`. Les fichiers de dialogue du mode `child` (`detect-*.json`) et
`render-subjects.json` sont écrits dans le dossier de contrôle privé de la tâche (`ctx.control_dir`, hors du
partage), effacé par le runner à la fin de la tâche ; avec un runner qui ne fournit pas ce dossier (v0.1.0), ils
restent dans le dossier de la tâche. Le document de sujets est validé avant le rendu ; un PNG n'est écrit ou
supprimé que dans `snapshots/`. Depuis 12.1, `input.json` vit dans le dossier de contrôle privé du runner : passer `--input <fichier>` à `replay_post.py` et `render_bench.py` pour une tâche du runner ; les séries de `run_in_job.py` gardent `work/input.json`.

## Cache de géométrie

Deux usages indépendants, chacun désactivé par défaut : `geometry_cache` (arbre de détection) et
`geometry_cache_render` (maillages des objets en conflit). La clé d'un fichier est l'empreinte SHA-256 de son
contenu, la version d'IfcOpenShell, les réglages de géométrie et l'usage : jamais le chemin ni la date, donc
un fichier renommé ou copié reste reconnu. Les segments sont immuables et publiés d'un bloc ; des jobs
parallèles n'ont besoin d'aucun verrou. Les sorties sont identiques octet pour octet, cache désactivé, froid
ou chaud (`clashes.json`, images, `bcf-input.json`). Un cache illisible, corrompu ou plein n'arrête jamais le
job : l'élément est simplement retriangulé et `geometry_cache_errors` le compte. Le résumé ne gagne que des
champs (`geometry_cache_*`, `render_cache_*` dans `timings.counters`, étapes `geometry_cache_key` et
`geometry_cache_write`). Le dossier du cache peut être supprimé à la main à tout moment, runner arrêté ou non
(un fichier ouvert par un job en cours est simplement gardé) ; aucune commande de purge dans cette version.

Verdicts de la mesure de la phase 10 (`docs/mesures/phase-10-vs-phase-9.md`), qui laissent les deux défauts à `false` :

- Cache de géométrie, usage détection : écarté (critère 3 : surcoût à froid supérieur à 5 % + 2 s (paire-01 : 68.5 s contre 55.3 s)). À chaud, les étapes passent de 195.7 s à 128.9 s sur la plus lourde paire et de 53.3 s à 4.2 s sur la dernière.
- Cache de géométrie, usage rendu : écarté (critère 3 : surcoût à froid supérieur à 5 % + 2 s (paire-01 : 49.3 s contre 38.9 s)). À chaud, les étapes passent de 68.2 s à 5.1 s, puis de 22.2 s à 0.1 s.

Le gain à chaud est réel, mais le premier passage coûte l'écriture du cache : les réglages restent disponibles en option pour un poste qui rejoue les mêmes fichiers.

La variable `DESKGATE_CPU_SHARE`, posée par le runner, borne `render_workers` et `threads` à la part de
cœurs réservée à la tâche.

## Déterminisme et limites

Le budget des images est aussi borné par l'échéance de la tâche moins une réserve pour le BCF
(`max(60 s, 0,02 s par sujet)`) : près de l'échéance, les sujets restants partent sans image et le BCF est
livré.

Mêmes entrées, même binaire, même machine : mêmes images tant que le budget `snapshot_budget_s` n'est pas
atteint ; au-delà, l'ensemble des sujets imagés dépend de la vitesse de la machine. En mode `child`, un
plantage natif pendant la détection donne `detection_failed` ; après le point de reprise, `clashes.json` et
le BCF sont livrés et les sujets partent sans image ; ses étapes manquent alors dans `summary.timings` (son
résumé n'est jamais écrit), seules les lignes déjà écrites dans `stages.jsonl` en gardent la trace. En mode
`inline`, un plantage natif reste fatal. Les images sont rendues depuis le magasin (float32 relatif) : elles
peuvent différer de celles de la phase 7 ; les images sont identiques à l'octet quel que soit
`render_workers` (réduction `minimum` commutative), même binaire, même machine, sous le budget ; au-delà du
budget, l'ensemble des sujets imagés dépend aussi du nombre de processus. Faces coplanaires de A et de B,
A gagne (indice de triangle le plus bas). Les triangles qui ne couvrent aucun centre de pixel sont tracés en
segment d'un pixel (un réseau fin vu de loin reste visible). Un contour gris foncé de `max(1, round(W / 1920))`
pixels sépare A et B et entoure les objets. Les images diffèrent de celles des phases 7 et 8 (moteur, palette,
ombrage quantifié en 64 niveaux) ; l'écart de 210 000 pixels de la phase 8 venait d'une égalité du peintre que
le z-buffer supprime. Un processus de rendu qui meurt donne des sujets sans image (« processus de rendu »),
jamais un job en échec. Le défaut de `render_workers` vient du banc de la phase 9 : le plus petit nombre de processus à 10 % du meilleur temps, bien en deçà de l'hypothèse H5 (tous les cœurs moins un), car le gain s'arrête avant et la mémoire du Job croît avec le nombre de processus.

### Mesure de la phase 9

Sur quatre paires de référence (1 114, 2 742, 3 690 et 1 627 conflits, identiques à la référence), l'étape
`images` passe de 139,8 / 315,1 / 36,8 / 188,9 s (série D, peintre) à 23,2 / 59,7 / 6,2 / 40,4 s (série E,
z-buffer, palette, 12 processus), soit 20,8 / 21,8 / 1,7 / 24,8 ms par image, et la durée totale par paire de
246,9 / 465,5 / 338,9 / 280,7 s à 152,0 / 234,9 / 306,9 / 147,3 s. Le contour d'image, rendu environ 4 fois plus
rapide à octets identiques avant cette mesure, est compris dans ces chiffres. Avec 3 processus (série E2), les
images restent identiques à l'octet mais l'étape dure environ 2 fois plus (44,3 / 113,5 / 12,0 / 69,8 s). Le défaut
de `render_workers` est 12, bien en deçà de l'hypothèse H5 (23 processus, tous les cœurs moins un).
Moteur : « Moteur de rendu : z-buffer retenu (3 critères tenus). » Triangles écartés avant dessin : 2,3 % à
4,4 % selon la paire. Note honnête : l'élimination retire peu de triangles parce que la caméra est cadrée sur le
conflit ; le gain vient du PNG en palette, du contour plus rapide et du parallélisme. Détail dans
`docs/mesures/phase-9-vs-phase-8.md` et `docs/mesures/phase-9-banc-rendu.md`.

## Conventions BCF

Un sujet par groupe de conflits (un seul conflit par défaut ; son GUID est celui du groupe), de type `Clash`,
statut `Open`, caméra en perspective cadrée sur le centre du groupe. Chaque sujet a un seul point de vue,
sans sélection : les objets du conflit seuls, A en rouge (`FFE53935`), B en bleu (`FF1E88E5`), visibilité
par défaut fausse. Le contexte gris du v0.1 est retiré en v0.2. Les couleurs sont au format ARGB.

Contrat d'écriture `bcf-write-v3` : un PNG (`snapshot.png`) et un commentaire par sujet ; le point de vue
s'écrit `viewpoint.bcfv` (nom conventionnel lu par BIMcollab Zoom). Chaque `markup.bcf` porte un `Header`
avec un `File` par maquette distincte : `Filename` = nom du fichier IFC (jamais le chemin), `IfcProject` =
GlobalId de son `IfcProject`. Les caméras sont en coordonnées monde IFC. Les images sont rendues par logiciel
(numpy, z-buffer, PNG en palette par Pillow) ; leur taille se règle par `settings.snapshot_size` de la capacité (défaut `[800, 450]`).

## Erreurs classées

| Code | Cause |
|---|---|
| `invalid_params` | Paramètres absents, inconnus ou hors bornes |
| `ifc_not_found` | Fichier IFC introuvable |
| `ifc_unreadable` | Fichier IFC illisible |
| `invalid_selector` | Sélecteur invalide |
| `invalid_settings` | Réglage de capacité invalide |
| `detection_failed` | Sous-processus de détection interrompu avant son résultat ; requalifié `memory_limit` par le runner si le plafond est atteint |
| `memory` | Mémoire insuffisante pendant le calcul |
| `bcf_unavailable` | `settings.bcf_executable` absent, relatif ou inexistant |
| `bcf_contract_error` | Document refusé par `deskgate-bcf` (code 2) |
| `bcf_write_failed` | Échec ou délai dépassé de l'écriture du BCF |
| `memory_limit` | Attribué par le runner quand le plafond `memory_mb` du Job Object est atteint |

Déclarer aussi `required_files = ["bcf_executable"]` dans la capacité : `deskgate doctor` signale alors un exécutable absent avant le premier calcul.

## Compatibilité v0.1.0 → v0.2

Aucun champ de `summary` (hors `summary.timings`, diagnostic sans garantie de stabilité, exclu de cette règle), `data`, `clashes.json` ni du rappel n'est retiré ni renommé ; le corps du rappel est inchangé
(`job_id`, `capability`, `status`, `duration_s`, `summary`, `data`, `artifacts`, `error`). Seuls des champs sont
ajoutés ; les changements de comportement sont listés ici.

| Surface | Changement | Nature |
|---|---|---|
| `summary` | `timings` ajouté (schéma 1 : `stages`, `counters`, `derived`) | ajout (diagnostic, hors contrat) |
| `summary` | `snapshots` ajouté (`requested`, `rendered`, `no_geometry`, `failed`, `capped`, `over_budget`) | ajout |
| `summary.warnings` | codes ajoutés : `snapshots_capped`, `snapshots_budget_exceeded`, `snapshots_aborted`, `params_obsolete` ; `snapshots_unavailable` couvre aussi une erreur d'image non fatale | ajout de valeurs |
| `summary.warnings` | `context_unavailable` n'est plus produit (plus de point de vue « contexte ») ; le code reste réservé | retrait d'un cas |
| `data`, `clashes.json` | clés de haut niveau, de groupe, de conflit et de `counts` identiques à v0.1.0 | aucun |
| `data`, `clashes.json` | doublon inverse d'une paire : la paire conservée est la plus petite selon le JSON trié | comportement |
| `data`, `clashes.json` | sans `group_radius`, un groupe par conflit (v0.1.0 : 2,0), donc plus de groupes | comportement |
| artefacts | `snapshots-skipped.json` (`kind: snapshots_skipped`), seulement si des sujets n'ont pas d'image | ajout |
| dossier de la tâche | `stages.jsonl`, non déclaré comme artefact | ajout interne |
| dossier de contrôle | `detect-*.json` et `render-subjects.json` déplacés hors du partage (`ctx.control_dir`) | interne |
| BCF | un seul point de vue par sujet (`viewpoint.bcfv`, `snapshot.png`), contrat `bcf-write-v3` | changement voulu |
| paramètres | `max_snapshots` et `snapshot_budget_s` ajoutés ; `context_radius` et `max_context` acceptés et ignorés avec `params_obsolete` | ajout et obsolescence |
| réglages de capacité | `detection_process`, `keep_meshes`, `render_engine`, `render_workers`, `png_mode`, `geometry_cache*`, `timings_sampler_hz` ajoutés | ajout |
| `runner.toml` | section `[execution]` ajoutée (`max_parallel_jobs`, budget mémoire), défaut 1 | ajout |

Pour retrouver le regroupement de v0.1.0 : `group_radius = 2.0`.

`clashes.json` reste complet même quand `data` est allégé : le lire pour toutes les paires.

## Licence

MIT pour `src/deskgate_bim/`. `bcf/` est GPL-3 et n'est appelé que par chemin d'exécutable, en
sous-processus.
