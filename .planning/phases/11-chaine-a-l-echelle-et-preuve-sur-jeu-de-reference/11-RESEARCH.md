# Phase 11 : Chaîne à l'échelle et preuve sur jeu de référence - Recherche

**Recherche faite le :** 2026-12-15
**Domaine :** mesure et preuve (bancs `scripts/bench/`), écriture BCF à l'échelle (`deskgate-bcf`, GPL-3, en sous-processus), contrat de sortie d'`ifc.clash` (COMP-01)
**Confiance :** HAUTE pour l'analyse des mesures et les expériences locales ; MOYENNE pour la cause du surcoût à froid du cache (hypothèse de bruit étayée, non prouvée)

## Résumé

La phase 11 ne demande presque plus d'optimisation lourde : elle demande des **preuves**. Les mesures des phases 6 à 10
montrent déjà, sur les 4 paires rejouables de ce PC, que plus aucune paire n'échoue sous `memory_mb = 8192` ni
n'approche 3 600 s (série F : pic maximal 6 224 Mio, durée maximale 345 s). Elles montrent aussi que l'écriture du BCF
est l'étape « à l'échelle » qui compte : linéaire (exposant 0,77 sur 1 000 à 29 520 sujets, mesuré ici), mais deuxième
étape du post-traitement quand les images sont petites, et **première** dès que la triangulation des conflits devient
bon marché (cache chaud, paire à 3 690 sujets : `bcf_write` 13,8 s contre 5,9 s pour les images). Titres et
références spatiales sont négligeables et linéaires (0,18 ms par sujet).

Deux expériences locales tranchent l'essentiel. (1) Dans `deskgate-bcf`, chaque point de vue crée son propre
`XmlParserSerializer`, donc un nouveau `XmlContext` xsdata qui reconstruit les métadonnées de classe à chaque sujet :
**partager un seul gestionnaire divise par deux la construction du BCF** (6,4 s → 3,35 s à 3 690 sujets), contenu du
zip identique entrée par entrée (14 762 entrées, même empreinte). (2) Le surcoût « à froid » qui a fait écarter le
cache de géométrie en phase 10 **n'est pas dans l'écriture du cache** : elle coûte 0,06 ms par élément (0,45 à 0,6 s
pour 8 139 éléments), alors que le surcoût mesuré était de 12,5 s ; le même chemin de code varie de 22 à 26 % entre les
séries E et F de la phase 10. Il n'existe donc pas de « chemin d'écriture moins cher » crédible à construire : ce
candidat sort de la phase 11.

La preuve sur les **18 paires** du run terrain exige 6 maquettes absentes et les paramètres réels des 18 paires
(`input.json` du testeur) : geste humain, classé B3, isolé dans le dernier plan. Tout le reste (règles fixes, BCF
rapide, inventaire COMP-01, outillage d'inventaire des 18 paires, mesure finale et rapport MES-03 sur les 4 paires)
est planifiable et exécutable tout de suite.

**Recommandation principale :** cinq plans autonomes (règles fixes et outillage d'abord, BCF partagé, COMP-01,
inventaire des 18 paires, mesure finale MES-03 sur les 4 paires), puis un sixième plan bloquant B3 pour les 18 paires ;
le cache de géométrie reste désactivé et part au backlog avec la preuve que son verdict relève du bruit de mesure.

<user_constraints>
## Contraintes de l'utilisateur (pas de CONTEXT.md : mode auto intégral, options recommandées prises)

### Décisions verrouillées

Recopiées de `.arthemis/reports/cadrage-2.md`, `.arthemis/reports/llm-council-2.md`, `STATE.md` (Accumulated Context)
et des décisions de phases 6 à 10 :

- Optimisation poussée au maximum, pas jusqu'à « acceptable » ; chaque gain prouvé par mesure, étape par étape
  (cadrage 2, décision 1 et 4).
- Plus de contexte gris ; une image par sujet ; un sujet par conflit par défaut (`group_radius = 0`) ; regroupement
  seulement sur demande (cadrage 2, décisions 2 et 3).
- Image et point de vue restent compatibles avec le pipeline : `controler_bcf` lit tous les `.bcfv` et exige les deux
  objets du conflit ; la livraison n'utilise que `snapshot.png` (cadrage 2, décision 5 → COMP-01).
- Le pipeline JARVIS fixe aujourd'hui `group_radius = 2.0` lui-même (cadrage 2, décision 6, H3).
- Jeu de référence : la maquette CVC déjà sur le PC de l'auteur dès la phase 6 ; **les maquettes manquantes sont à
  obtenir du testeur pour prouver la paire du délai dépassé avant publication** (STATE, décision [Phase 6] du
  2026-12-14).
- Preuve finale (MES-03, PERF-06) après les jobs parallèles (conseil 2, ajustement 5).
- Règles de décision écrites et commitées **avant** la mesure, jamais réglées sur des données réelles ; une phrase de
  verdict produite par le générateur, jamais écrite à la main (motif des phases 8, 9, 10).
- Défauts livrés et verrouillés par test : `detection_process = "child"`, `render_engine = "zbuffer"`,
  `render_workers = 12` (le code et le README font foi ; la ligne « 4 » de STATE est périmée), `geometry_cache = false`,
  `geometry_cache_render = false`, `max_parallel_jobs = 1`, `snapshot_budget_s = 1200`, `max_snapshots` absent.
- Règle fixe EXE-02 de la phase 10 : **ne jamais la changer** (consigne de l'orchestrateur). Elle peut être réappliquée
  à une nouvelle mesure seulement si un changement de code crédible le justifie.
- Rapports dans `docs/mesures/` anonymes : aucun nom de maquette, de fichier, de chemin sous la racine BIM ;
  `jeu.json` et `interdits.txt` jamais commités (`scripts/bench/README.md`, `tests/fs/test_mesures_anonymes.py`).
- Exécution des plans séquentielle dans l'arbre principal, un exécuteur à la fois (STATE, [Phase 5]).

### Choix laissés à Claude

- Découpage des plans et vagues de la phase 11.
- Définition exacte du « post-traitement » et seuils de la règle PERF-05 (à figer avant mesure).
- Optimisations de l'écriture du BCF retenues (dans `deskgate-bcf`, paquet GPL).
- Forme de l'inventaire COMP-01 et du test qui garde « seuls des champs ajoutés ».
- Format du rapport comparatif final MES-03 (extension de `comparer.py`).
- Sort du candidat « écriture à froid du cache moins chère » (phase 11 ou plus tard).

### Idées reportées (HORS PÉRIMÈTRE)

- Regroupement maîtrisé des sujets (par règle, zone ou objet).
- Statut de run partiel, sélecteurs IFC2X3, géoréférencement, nommage des fichiers : pipeline JARVIS, cycle 20.
- Droits par plugin, exécuteur `cli`, manifestes ; verrous SQLite au repos (999.11) et backlog 999.1 à 999.10.
- Rendu par carte graphique.
- Passage du pipeline à une soumission simultanée des paires et à `group_radius = 0` (hors dépôt).
</user_constraints>

<phase_requirements>
## Exigences de la phase

| ID | Description | Ce que la recherche apporte |
|----|-------------|-----------------------------|
| PERF-05 | Titres, références spatiales et écriture du BCF tiennent plusieurs milliers de sujets sans devenir l'étape la plus longue du post-traitement (mesuré) | Analyse des séries 7 à 10 (§ Analyse à l'échelle) ; banc BCF jusqu'à 29 520 sujets (linéaire, 2,44 ms/sujet, pic 2 058 Mio) ; correctif du gestionnaire XML partagé (−48 % de construction, contenu identique) ; règle fixe PERF-05 à coder avant mesure |
| PERF-06 | Sur le jeu de référence, aucune paire n'échoue sous `memory_mb = 8192` et aucune n'atteint 3 600 s | Déjà vrai sur les 4 paires rejouables (séries E, F, G, G2) ; règle fixe PERF-06 à coder ; preuve des 18 paires = plan B3 (maquettes et paramètres du testeur) |
| MES-03 | Mesure de référence (avant) et mesure finale sur le jeu lourd réel, rapport comparatif par étape | Référence `docs/mesures/reference-v0.1.0.json` (4 paires, 24 Gio/3 h, `group_radius` 2) ; deux séries finales (rayon 2 pour le terme à terme, rayon 0 pour le défaut livré) ; section « Bilan final » à ajouter à `comparer.py` |
| COMP-01 | `clashes.json`, le résumé et le rappel restent lisibles par n8n et le pipeline : seuls des champs ajoutés, tout changement documenté | Inventaire v0.1.0 → HEAD (§ Inventaire COMP-01) ; règles de lecture réelles du pipeline relevées (lecture seule) ; test existant `test_compat_v010` à étendre aux clés imbriquées, test « contrat consommateur » à créer |
</phase_requirements>

## Contraintes du projet (depuis CLAUDE.md)

- Français partout (documents, messages, journaux, commits) ; identifiants de code et champs JSON en anglais.
- Règle 1 : `src/deskgate/` n'importe jamais `deskgate_bim` ni IfcOpenShell (tests d'architecture).
- Règle 2 : aucune commande libre, pas de `shell=True` ; `deskgate-bcf` appelé par liste fixe.
- Règle 3 : plugin en sous-processus dans un Job Object, jamais de breakaway (les mesures passent par `run_in_job.py`).
- Règle 4 : tout chemin validé contre les racines ; `_check_snapshots` de `deskgate-bcf` refuse un snapshot hors du
  dossier d'entrée (résolution des liens et jonctions) : toute optimisation de ce contrôle doit garder la garantie.
- Règle 7 : rappel ≤ 1 Mio ; gros résultats en artefacts (`data` allégé sous 900 000 octets, `clashes.json` complet).
- Règle 8 : déterminisme : mêmes entrées, mêmes sorties (le contenu du BCF est comparé entrée par entrée, pas le zip).
- Règle 10 : seul `plugins/bim/bcf/` (GPL-3) importe `bcf-client` ; aucun autre paquet n'importe `deskgate-bcf` ; les
  bancs MIT n'importent ni `bcf` ni `deskgate_bcf` (`bcf_scaling.py` le rappelle en tête).
- Pile : Python ≥ 3.11, uv, pas de nouvelle dépendance pour cette phase.
- Tests obligatoires inchangés (chemins hors racine, arbre tué au délai, `interrupted` au redémarrage, signature
  masquée, jeton sans droit).
- Commits `type(scope): sujet` ≤ 72 caractères, sujet en français ; `.arthemis/**` jamais mêlé au code ni à `.planning/`.
- `.planning/` n'est écrit que par les commandes GSD.
- Gate du profil : `uv sync --locked`, `ruff check`, `ruff format --check`, `pyright`, `pytest -m "not e2e"`,
  `uv build --all-packages`, `pytest -m e2e`.
- Mémoire de l'auteur : commit après lint avec `&&` (jamais `;`) ; vérifier `committed: true` avant tout amend.

## Ce qui est faisable maintenant, ce qui attend les maquettes

Fait vérifié : la racine BIM de ce PC ne contient que **deux** maquettes réelles (507,2 Mio et 48,7 Mio, plus des
copies et des petits fichiers de test). Les 3 224 tâches `ifc.clash` du dossier de travail ne donnent que 8
combinaisons de sélecteurs sur ces deux fichiers, **toutes à deux fichiers** : ce sont les tâches de l'auteur (recette
de la phase 5), pas les 18 paires du run terrain. Aucun `input.json` du testeur n'est présent. Conséquence : même les
paires du run terrain qui ne toucheraient que la maquette lourde ne sont pas rejouables avec leurs vrais paramètres.

| Critère / tâche | Besoin des maquettes manquantes ? | Faisable maintenant avec |
|---|---|---|
| SC1 / PERF-05 : job de plusieurs milliers de sujets, titres + références + BCF jamais l'étape la plus longue | Non | Paires à 2 742 et 3 690 sujets du jeu actuel (rayon 0) ; banc `bcf_scaling.py` jusqu'à ~30 000 sujets ; facultatif : paire d'échelle déclarée (voir Question ouverte 4) |
| SC2 / PERF-06 sur le jeu CVC rejouable (4 paires) | Non | Série finale sous 8 192 Mio / 3 600 s |
| SC2 / PERF-06 sur les 18 paires du run terrain (dont les 6 `memory_limit` et le délai dépassé) | **Oui** : 6 maquettes + 18 `input.json` | Rien (outillage préparable : inventaire `--source`, remap des chemins) |
| SC3 / MES-03 : rapport avant/après par étape sur le même jeu | Non | `reference-v0.1.0.json` (4 paires, code équivalent v0.1.0) contre les séries finales |
| SC4 / COMP-01 : seuls des champs ajoutés, changements documentés | Non | Diff v0.1.0..HEAD, tests sur petits IFC, contrôle des sorties réelles des 4 paires |
| Volet « 18 paires » de MES-03 (statuts avant/après) | **Oui** | Statuts « avant » connus seulement par le rapport terrain (7 échecs) ; pas de mesure par étape « avant » sur ces paires |

Classement selon `gsd-file-manuelle` : obtenir les fichiers du testeur est un geste humain sans CLI ni API (B3,
`checkpoint:human-action`, planifiable car connu au plan). Il ne bloque que le plan des 18 paires, placé en dernière
vague. Comme la phase 12 (publication) dépend de la phase 11 et que l'auteur a exigé la preuve de la paire du délai
avant publication, le `consumer` du `<blocking>` est « 11-06, publication ».

## Pile retenue

Aucune nouvelle dépendance. Tout s'appuie sur l'existant :

| Élément | Version | Rôle dans la phase |
|---|---|---|
| `scripts/bench/campagne.py`, `rapport.py`, `comparer.py`, `sorties.py`, `bcf_scaling.py`, `parallele.py`, `run_in_job.py` | dépôt | Mesure finale, rapports anonymes, règles fixes, comparaison de sorties |
| `bcf-client` | 0.9.0 (épinglé dans `plugins/bim/bcf/pyproject.toml`) | Écriture BCF ; `XmlParserSerializer` partagé (API publique `bcf.xml_parser`, constructeurs `BcfXml.create_new(..., xml_handler=)` et `VisualizationInfoHandler(..., xml_handler=)` vérifiés dans le code installé) |
| `xsdata` | 26.10 (transitif) | Sérialisation XML ; un `XmlContext` réutilisé met en cache les métadonnées de classe |
| `jsonschema` | `>=4,<5` | Validation du contrat `bcf-write-v3` (0,8 s à 3 690 sujets, gardée) |
| IfcOpenShell | 0.9.0.post1 | Inchangé |

## Analyse à l'échelle (PERF-05)

### Coût par sujet, défauts livrés (série F, phase 10, rayon 0, cache désactivé)

| paire | sujets | `titles` (s) | ms/sujet | `bcf_doc` (s) | `bcf_write` (s) | ms/sujet | `images` (s) | `triangulate_conflicts` (s) | étape la plus longue du post-traitement |
|---|---|---|---|---|---|---|---|---|---|
| paire-01 | 1 114 | 0,21 | 0,19 | 0,01 | 6,84 | 6,1 | 24,08 | 38,92 | `triangulate_conflicts` |
| paire-02 | 2 742 | 0,54 | 0,20 | 0,03 | 16,38 | 6,0 | 51,96 | 71,66 | `triangulate_conflicts` |
| paire-03 | 3 690 | 0,66 | 0,18 | 0,04 | 17,23 | 4,7 | 5,79 | 68,20 | `triangulate_conflicts` |
| paire-04 | 1 627 | 0,35 | 0,21 | 0,02 | 9,87 | 6,1 | 35,63 | 22,17 | `images` |

Avec le cache chaud (série G2), paire-03 : `triangulate_conflicts` 0,27 s, `images` 5,88 s, **`bcf_write` 13,83 s**
(étape la plus longue). Avec le cache à moitié chaud (série G), paire-03 : `bcf_write` 13,8 s > `images` 5,83 s >
`triangulate_conflicts` 5,07 s. **SC1 tient aujourd'hui seulement parce que la triangulation des conflits est lente** ;
dès qu'elle ne l'est plus, le BCF passe en tête sur une paire à images 800 × 450.

Constats :

- **Aucune étape super-linéaire** parmi titres, références et BCF. Titres : 0,18 à 0,21 ms/sujet de 1 114 à 3 690
  sujets (le cache par GUID de `topic_titles` évite toute relecture). `bcf_doc` : ~0,01 ms/sujet. BCF : linéaire.
- Les **références spatiales** (étages par `storey_levels` une fois par fichier, bâtiment par `building_name` par
  sujet, en-têtes `project_refs` par fichier) sont mesurées **dans** l'étape `titles` : aucun compteur dédié. Pour que
  PERF-05 « références spatiales » soit mesuré au sens littéral, ajouter un compteur additif `titles_spatial_s`
  (somme des appels `storey_levels` + `building_name` + `project_refs`) dans `summary.timings.counters`.
- `building_name` n'est pas mis en cache par élément : coût linéaire, négligeable (remontée par attributs inverses).
- La taille des images dépend du réglage hérité `snapshot_size` : 3 des 4 paires du jeu portent `[3840, 2160]` dans
  leurs réglages (hérités des `input.json` de la phase 5), paire-03 le défaut 800 × 450. C'est pourquoi paire-03 rend
  3 690 images en 5,8 s et pourquoi son BCF pèse relativement plus. Le défaut livré est 800 × 450 : **le cas paire-03
  est le cas représentatif du défaut**.

### Banc BCF jusqu'à 29 520 sujets (exécuté pendant la recherche, hors dépôt)

`bcf_scaling.py` sur le `bcf-input.json` v3 de paire-03 (série F), une passe, Job Object, code actuel :

| N | durée (s) | ms/sujet | pic du Job (Mio) | BCF (Ko) |
|---|---|---|---|---|
| 1 000 | 4,92 | 4,92 | 822 | 3 492 |
| 3 690 | 14,51 | 3,93 | 939 | 12 975 |
| 7 380 | 18,10 | 2,45 | 1 099 | 25 950 |
| 14 760 | 36,06 | 2,44 | 1 419 | 51 900 |
| 29 520 | 72,04 | 2,44 | 2 058 | 103 800 |

Ajustement `t = a + b·N` : a = 3,07 s, b = 2,31 ms/sujet, exposant 0,77 (pas de super-linéarité, seuil 1,15).
Mémoire : ~0,043 Mio par sujet + ~780 Mio fixes ; à 30 000 sujets le sous-processus BCF reste sous 2,1 Gio, compté dans
le Job mais seul vivant à ce moment (la détection enfant est terminée, le pool de rendu fermé).

Les points 1 000 et 3 690 sont plus lents par sujet que les suivants : ce sont eux qui lisent pour la première fois des
PNG fraîchement copiés (les tailles suivantes dupliquent les mêmes fichiers). Voir Piège 2.

### Décomposition d'une écriture à 3 690 sujets (hors profileur)

| poste | durée (s) | part |
|---|---|---|
| imports (`bcf`, `xsdata`, `ifcopenshell` tiré par `bcf-client`) | 0,37 | 4 % |
| lecture JSON | 0,02 | 0 % |
| validation `jsonschema` (contrat v3) | 0,83 | 9 % |
| `_check_snapshots` (résolution, `stat`, 8 octets lus par PNG) | 1,20 | 13 % |
| construction et sauvegarde (`writer.write`) | 6,46 | 73 % |

Profil cProfile (gonflé ×2 par le profileur) : 68 % dans la sérialisation xsdata, dont 84 873 appels à
`context.build` et 36 912 à `typing.get_type_hints` : les métadonnées de classe sont reconstruites **à chaque point de
vue**. Cause lue dans le code installé : `writer._build` crée `VisualizationInfoHandler(...)` sans `xml_handler`, donc
`XmlParserSerializer()` neuf, donc `XmlContext()` neuf, par sujet.

**Expérience (hors dépôt) :** un seul `XmlParserSerializer` passé à `BcfXml.create_new` et à chaque
`VisualizationInfoHandler` : `writer.write` 6,36 s → **3,35 s** (deux répétitions, écart < 1 %), 14 762 entrées du zip,
**même empreinte de contenu** (noms et octets). Les fichiers `.bcf` diffèrent seulement par l'horodatage des en-têtes
zip (déjà le cas entre deux exécutions du code actuel ; `test_v3_determinisme` compare déjà les entrées, pas le zip).

Estimation après correctif : ~5,9 s hors Job à 3 690 sujets (au lieu de ~9,0 s), soit ~1,6 ms/sujet pour la
construction. Restent : validation 0,8 s (gardée, c'est le contrat), contrôle des snapshots 1,2 s, imports 0,4 s.

### Leviers sur `deskgate-bcf`, par ordre de rapport gain/risque

1. **Gestionnaire XML partagé** (2 lignes dans `writer._build`) : −3,1 s à 3 690 sujets, contenu identique. À faire.
2. **PNG lus une seule fois** : `_check_snapshots` lit 8 octets puis `writer` relit tout le fichier ; garder les octets
   lus par le contrôle (au plus 2 Mio par image) supprime une ouverture par sujet. Gain faible (~0,3 s), risque nul.
   Facultatif.
3. **Résolution unique du dossier des snapshots** dans `_check_snapshots` (au lieu d'un `resolve()` par fichier) :
   gain ~1 s, mais touche la garantie de la règle 4 (lien ou jonction qui sort du dossier). Ne le faire qu'avec
   `os.scandir` + `DirEntry.is_symlink()` / `is_junction()` et résolution complète des entrées suspectes, tests de refus
   existants verts. Facultatif, à écarter si le temps manque.
4. Compression zip des PNG (DEFLATE sur des PNG déjà compressés, `InMemoryZipFile` de `bcf-client`) : non réglable
   sans réécrire `BcfXml.save`. **Écarté** (ce serait réécrire la bibliothèque).
5. Écriture XML à la main, hors xsdata : **écarté** (ce serait remplacer `bcf-client`, choix d'architecture du projet).

## Cache de géométrie à froid : hors de la phase 11

Question posée : une écriture à froid moins chère permettrait-elle de réappliquer la règle fixe EXE-02 (inchangée) à
une nouvelle mesure ? Réponse : **non, pas dans la phase 11** ; item de backlog.

Preuves :

- Expérience (hors dépôt, venv du plugin, même session) sur la maquette de 48,7 Mio, 8 139 éléments, itérateur et
  réglages de détection réels :

  | mode | boucle (s) | coût d'écriture propre (s) |
  |---|---|---|
  | arbre seul | 32,01 / 31,76 | - |
  | arbre + extraction des tableaux | 30,45 | 0,35 |
  | arbre + écriture complète du cache (`_write_shape`, `close`) | 29,24 / 30,12 | 0,45 + 0,14 / 0,48 + 0,06 |

  L'écriture coûte ~0,06 ms par élément ; la boucle varie de ±5 % d'un passage à l'autre, plus que l'écriture.
- Surcoûts qui ont fait écarter le cache (paire-01, série G contre F) : `triangulate_a` +7,6 s (~15 000 éléments),
  `triangulate_b` +4,9 s (8 070), `triangulate_conflicts` +10,4 s (1 187 éléments). Le coût intrinsèque prévu par
  l'expérience est ~1 s, ~0,5 s et < 0,1 s : **plus de 85 % du surcoût mesuré n'est pas l'écriture**.
- Bruit entre séries au même chemin de code, cache désactivé (E phase 9 contre F phase 10) : paire-02 `triangulate_a`
  51,09 → 62,25 s (+22 %), `triangulate_conflicts` 57,02 → 71,66 s (+26 %) ; paire-01 `triangulate_conflicts`
  43,05 → 38,92 s (−10 %). Le critère 3 de la règle (1,05 × témoin + 2 s, sur un seul passage) est plus étroit que ce
  bruit.

Conclusion : il n'y a pas de changement de code crédible à mesurer ; relancer la mesure du même code jusqu'à ce que la
règle passe serait un tirage, pas une preuve. Le verdict « écarté » de la phase 10 reste. **Item de backlog recommandé**
(texte prêt) : « Cache de géométrie : surcoût à froid de 12,5 s (détection) et 10,4 s (rendu) non expliqué par
l'écriture (0,06 ms par élément mesuré en recherche 11) ; bruit entre séries de 22 à 26 % au même code. Pour un cycle
ultérieur : protocole à passages répétés et règle nouvelle, décidés avant la mesure. Gain à chaud mesuré : jeu de 4
paires 856 s → 554 s (départ froid) → 281 s (chaud). » Effet de bord à garder en tête : activer le cache rend le BCF
étape la plus longue sur paire-03 (G2), donc le correctif BCF est un préalable de toute future activation.

## Inventaire COMP-01 (v0.1.0 → HEAD)

Relevé par `git diff v0.1.0..HEAD` et lecture du code. Le rappel (`src/deskgate/core/payload.py::build_callback`)
**n'a pas changé** depuis v0.1.0 : `job_id`, `capability`, `status`, `duration_s`, `summary`, `data`, `artifacts`,
`error`, repli `minimal` au-delà de 1 Mio.

| Surface | Changement depuis v0.1.0 | Nature | Garde actuelle | Doc actuelle |
|---|---|---|---|---|
| `summary` | `timings` (schéma 1 : `stages[]`, `counters`, `derived`, …) | ajout | `test_compat_v010` (ensemble des clés de haut niveau) | README du plugin § Sortie |
| `summary` | `snapshots` (`requested`, `rendered`, `no_geometry`, `failed`, `capped`, `over_budget`) | ajout | `test_compat_v010` | README § Sortie |
| `summary.warnings` | codes nouveaux : `snapshots_capped`, `snapshots_budget_exceeded`, `params_obsolete` ; `snapshots_unavailable` élargi (erreur d'image non fatale) | ajout de valeurs | tests des garde-fous (phase 7) | README § Sortie |
| `data` / `clashes.json` | clés de haut niveau et d'un conflit inchangées | aucun | `test_compat_v010` (`set(data) == V010_DATA_KEYS`, `clashes == data`) | README |
| `data` / `clashes.json` | choix canonique du doublon inverse dans `prepare` (le plus petit selon le JSON trié) | comportement | `test_grouping` (canonique) | à documenter dans le changelog |
| `clashes.json` | sans `group_radius`, un groupe par conflit (défaut 2,0 → 0) : beaucoup plus de groupes | comportement (BCF-03) | `test_un_sujet_par_conflit_par_defaut` | README § Paramètres |
| artefacts | `snapshots-skipped.json` (`kind: snapshots_skipped`), seulement si des sujets sont sans image | ajout | tests phase 7 | README |
| dossier de tâche | `stages.jsonl`, `detect-*.json` (non déclarés comme artefacts) | ajout interne | tests phase 6, 8 | README |
| BCF | un seul point de vue par sujet (`viewpoint.bcfv` + `snapshot.png`), plus de point de vue « contexte » ; contrat `bcf-write-v3` | changement voulu (BCF-01/02) | `test_bcf_v3.py`, proxy `bcf_check` (07-05) | README § Conventions BCF, `docs/contrats/` |
| paramètres | `max_snapshots`, `snapshot_budget_s` (défaut 1 200) ajoutés ; `context_radius`, `max_context` acceptés, ignorés, avertissement | ajout + obsolescence | `test_params` | README § Paramètres |
| réglages de capacité | `detection_process`, `keep_meshes`, `render_engine`, `render_workers`, `png_mode`, `geometry_cache*`, `timings_sampler_hz` | ajout | tests de défaut verrouillés | README § Réglages (la liste des compteurs omet `geometry_cache_*` et `render_cache_*` : à compléter) |
| `runner.toml` | `[execution]` : `max_parallel_jobs`, budget mémoire | ajout (défaut 1) | `tests/unit/test_execution_default.py` | `runner.example.toml` |

Règles de lecture réelles du pipeline (lues en lecture seule dans le dépôt du pipeline, à reproduire en test **par
réécriture**, jamais par import ni copie de code) :

1. `clashes.json` : `unit == "m"` ; refus si `truncated`, `pairs_omitted` ou `groups_omitted` est vrai ; `groups` est
   une liste de groupes à `id` texte et `clashes` non vide, chaque conflit avec `a_global_id` et `b_global_id` texte non
   vides ; `counts.clashes` égal au nombre total de paires lues. (Deskgate écrit toujours `clashes.json` complet,
   drapeaux faux, même quand `data` est allégé : à verrouiller à l'échelle.)
2. Artefacts : exactement un `kind: clashes`, au plus un `kind: bcf`, chemins conteneur
   `/data/travail/<job_id>/clashes.json` et `/data/travail/<job_id>/conflits.bcf` ; les autres `kind` sont ignorés.
3. BCF : `Guid` de chaque `Topic` == nom de son dossier == `id` d'un groupe ; tout groupe a son sujet ; composants des
   `.bcfv` (exceptions et coloration) ⊂ GUID des paires du groupe, et chaque élément des paires présent.
4. `summary` lu comme dictionnaire ouvert : `warnings` et `warning_details` (codes de nommage et de sélection vide).
   L'enveloppe de sortie de paire côté pipeline est fermée (`extra="forbid"`), mais construite champ par champ par le
   sous-workflow n8n : un champ ajouté au rappel ne la casse pas tant qu'il n'est pas recopié.

Exemple n8n du dépôt (`n8n/examples/ifc-clash.json`) : lit `body.status`, `body.job_id`, `body.duration_s`,
`body.summary`, `body.artifacts`, `body.error` : tous présents et inchangés.

Ce qui manque pour fermer COMP-01 :

- étendre `test_compat_v010` aux clés **imbriquées** : clés d'un groupe (`id`, `centre`, `count`, `clashes`), d'un
  conflit (`a_global_id`, `b_global_id`, `a_ifc_class`, `b_ifc_class`, `a_name`, `b_name`, `type`, `p1`, `p2`,
  `distance`), de `counts` (`selection_a`, `selection_b`, `clashes`, `returned`, `groups`, `openings_excluded`), et la
  liste des codes d'avertissement de v0.1.0 toujours produits dans les mêmes cas ;
- un test « contrat consommateur » (marqueur `bim`) qui applique les règles 1 à 3 ci-dessus à la sortie d'un vrai job
  sur petit IFC, y compris avec `data_max_bytes` minuscule (`data` allégé, `clashes.json` complet et accepté) ;
- un contrôle des mêmes règles sur les sorties réelles des séries finales (comptes seulement, aucun nom) ;
- une section « Compatibilité v0.1.0 → v0.2 » écrite une fois (README du plugin ou `docs/contrats/README.md`), reprise
  telle quelle par le CHANGELOG de la phase 12.

## Architecture recommandée des plans

### Découpage et vagues

| Plan | Vague | Autonome | Contenu | Exigences |
|---|---|---|---|---|
| 11-01 | 1 | oui | Règles fixes et outillage **avant toute mesure** : `comparer.py --echelle SERIE` (PERF-05), `--preuve SERIE` (PERF-06), section « Bilan final » (MES-03) ; `sorties.py` : comparaison du **contenu** des BCF (entrées et octets, hors horodatage zip) et contrôle `--contrat` des sorties (règles 1 à 3 du pipeline, comptes seulement) ; tests sur JSON synthétiques | PERF-05, PERF-06, MES-03, COMP-01 |
| 11-02 | 1 | oui | `deskgate-bcf` : gestionnaire XML partagé (+ PNG lus une fois, facultatif) ; empreinte de contenu figée **avant** le changement comme test de non-régression ; compteur `titles_spatial_s` dans le plugin BIM | PERF-05 |
| 11-03 | 1 | oui | COMP-01 : `test_compat_v010` étendu aux clés imbriquées, test « contrat consommateur », section « Compatibilité v0.1.0 → v0.2 », liste des compteurs du README complétée | COMP-01 |
| 11-04 | 1 | oui | Inventaire des 18 paires préparé sans les maquettes : `campagne.py inventaire --source <dossier d'input.json> --toutes-paires` + rattachement des chemins par nom de fichier (et taille) dans `--depot`, paires non rattachées comptées « non rejouables » ; tests avec des `input.json` et IFC factices | PERF-06 |
| 11-05 | 2 | oui | Mesure finale sur les 4 paires : séries H2 (rayon 2) et H0 (défauts livrés), banc BCF après correctif, rapports, sorties H0 contre F, `comparer.py` → `docs/mesures/phase-11-final` avec verdicts PERF-05, PERF-06 (jeu rejouable) et bilan MES-03 ; différé de relecture | MES-03, PERF-05, PERF-06 (partiel), COMP-01 (sorties réelles) |
| 11-06 | 3 | **non** | `checkpoint:human-action` B3 (6 maquettes + 18 `input.json` du testeur), puis inventaire `--source`, mesure des 18 paires sous 8 192 / 3 600, rapport, verdict `--preuve`, contrôle `--contrat` | PERF-06 |

11-01 à 11-04 sont indépendants (fichiers disjoints : bancs, paquet GPL et compteur, tests et doc du plugin, campagne) ;
11-05 dépend de 11-01 et 11-02 (règles avant mesure ; mesure du code livré) et de 11-03 (contrôle des sorties). 11-06
dépend de 11-01, 11-04 et 11-05. Règle de vagues de `gsd-file-manuelle` respectée : le seul plan bloquant est en
dernière vague, minimal (préparation idempotente, checkpoint, tâches qui consomment les fichiers).

### Structure des fichiers touchés

```
plugins/bim/bcf/src/deskgate_bcf/writer.py     # gestionnaire XML partagé (GPL)
plugins/bim/bcf/tests/test_bcf_v3.py           # + empreinte de contenu figée
plugins/bim/src/deskgate_bim/spatial.py|clash.py  # compteur titles_spatial_s (additif)
plugins/bim/tests/test_clash_timings.py        # compat imbriquée, compteur
plugins/bim/tests/test_contrat_consommateur.py # nouveau (règles 1 à 3)
plugins/bim/README.md                          # Compatibilité v0.1.0 → v0.2, compteurs complétés
scripts/bench/comparer.py                      # --echelle, --preuve, bilan final
scripts/bench/sorties.py                       # contenu BCF, --contrat
scripts/bench/campagne.py                      # inventaire --source, --toutes-paires, rattachement
scripts/bench/README.md                        # protocole de la phase 11
tests/fs/test_bench_comparer.py|test_bench_sorties.py|test_bench_campagne.py
docs/mesures/phase-11-*.md|.json               # rapports anonymes (11-05, 11-06)
```

### Motif 1 : gestionnaire XML partagé dans `deskgate-bcf`

```python
# Source : code installé de bcf-client 0.9.0 (bcf/xml_parser.py, bcf/v2/bcfxml.py, bcf/v2/visinfo.py)
from bcf.xml_parser import XmlParserSerializer

def _build(doc, target, base=None):
    handler = XmlParserSerializer()                 # un seul XmlContext pour tout le BCF
    bcf = BcfXml.create_new(doc["project"], xml_handler=handler)
    ...
    vh = VisualizationInfoHandler(
        mdl.VisualizationInfo(guid=g, components=make(t, doc["colors"]), **cam),
        snapshot=octets,
        xml_handler=handler,                        # au lieu d'un XmlParserSerializer() par sujet
    )
```

`add_topic` passe déjà `self._xml_handler` aux `TopicHandler` : seuls `create_new` et `VisualizationInfoHandler`
manquent. Vérification : empreinte (sha256 des noms et octets de chaque entrée) d'un document v3 fixe calculée avec le
code actuel et figée dans le test **avant** le changement, puis identique après.

### Motif 2 : règle PERF-05 (`comparer.py --echelle SERIE`), à commiter avant la mesure

- Post-traitement = étapes `titles`, `bcf_doc`, `triangulate_conflicts`, `release_ifc`, `images`, `bcf_write`,
  `finalize` présentes dans la paire (même ensemble que `campagne.POST_STAGES`, `context` retiré).
- Paires éligibles : mesurées, `bcf_topics ≥ 2 000` (« plusieurs milliers »).
- Critère 1 : pour chaque paire éligible, l'étape la plus longue du post-traitement n'est ni `titles`, ni `bcf_doc`,
  ni `bcf_write`.
- Critère 2 : linéarité. Banc BCF de la série (s'il est fourni) : exposant ≤ 1,15 (`SUPERLINEAR_K` existant) ; titres :
  ms/sujet de la plus grande paire éligible ≤ 1,5 × ms/sujet de la plus petite paire mesurée à ≥ 1 000 sujets.
- Verdict « tenu » si 1 et 2 tiennent, « non tenu » au premier critère en défaut (paire et étape citées),
  « indéterminé » si aucune paire éligible ou valeur absente. Phrase produite par le générateur.

### Motif 3 : règle PERF-06 (`comparer.py --preuve SERIE`), à commiter avant la mesure

- Conditions de la série : `memory_mb == 8192` et `timeout_s == 3600`, sinon « indéterminé ».
- Toutes les paires du jeu mesurées (aucune « non mesurée » ni « coupée par budget ») et `non_rejouables == 0` ;
  sinon « indéterminé » avec le compte.
- Pour chaque paire : statut mesuré (`run.json` `ok`), aucune erreur (`memory_limit`, `crash`, `timeout`),
  `peak_job_mb < 8192`, durée totale `< 3600`.
- Verdict « tenu » ou « non tenu (paire-NN : motif) ».

### Motif 4 : bilan final MES-03 (`comparer.py`, section ajoutée)

Reprend le format existant (conditions, conflits identiques, étapes par paire, totaux) et ajoute :

- par paire : durée totale avant → après, gain en %, pic du Job avant → après, sujets BCF ;
- sur le jeu : somme des durées, pic maximal, nombre de paires qui auraient dépassé 8 192 Mio sous le code de
  référence (3 sur 4 : pics 8 276, 8 483, 8 715 Mio) ;
- par étape : somme sur le jeu avant → après, étapes supprimées (`context`) et ajoutées (`release_*`) ;
- un rappel en tête que les plafonds diffèrent (référence 24 576 Mio / 10 800 s, série finale 8 192 Mio / 3 600 s) et
  que la référence a 152 à 526 sujets par paire (rayon 2) contre 1 114 à 3 690 (rayon 0) pour H0 ;
- les phrases de verdict PERF-05 et PERF-06.

### Anti-motifs

- **Relancer une mesure pour faire passer une règle** : interdit (bruit de 22 à 26 % entre séries). Une série par
  configuration, verdict tel quel.
- **Éditer un rapport à la main** : `rapport.py`/`comparer.py` produisent les phrases ; code 3 = corriger le générateur.
- **Comparer les `.bcf` à l'octet** : l'horodatage zip change à chaque écriture ; comparer les entrées.
- **Importer le code du pipeline JARVIS dans un test** : réécrire les règles de lecture (dépôt séparé, autre licence
  possible, couplage).
- **`--setting` dans la série finale** : la preuve vaut pour les défauts livrés ; seuls `--bcf-exe` et `--param
  group_radius=…` sont imposés.

## Ne pas réinventer

| Problème | Ne pas construire | Utiliser | Pourquoi |
|---|---|---|---|
| Mesure sous plafond | un nouveau pilote | `run_in_job.py` via `campagne.py mesurer` | Job Object identique au runner, reprise, budget, `run.json` anonyme |
| Rapport anonyme | un nouveau générateur | `rapport.py` + `anonymat.py` | refus code 3, garde permanente `test_mesures_anonymes.py` |
| Comparatif par étape | un nouveau script | `comparer.py` (nouvelles options) | format, conflits identiques, étapes supprimées et ajoutées déjà gérés |
| Coût BCF à l'échelle | un banc neuf | `bcf_scaling.py --sizes …` | duplication déterministe des sujets, Job par exécution, ajustement, profil |
| Identité des sorties | un diff maison | `sorties.py` (+ contenu BCF) | comptes seulement, pixels si octets différents |
| Écriture XML BCF | un sérialiseur maison | `bcf-client` avec gestionnaire partagé | le projet a choisi la bibliothèque officielle ; le gain vient du cache xsdata |
| Exécution parallèle | un banc neuf | `parallele.py` (pré-vol mémoire, chien de garde) | seulement si la mémoire libre le permet (Piège 6) |

## Pièges

### Piège 1 : bruit de mesure plus large que les seuils
**Ce qui arrive :** deux séries au même chemin de code diffèrent de 22 à 26 % sur une étape (E contre F).
**Prévention :** règles PERF-05 et PERF-06 formulées en **inégalités larges ou en rangs** (étape la plus longue,
pic < plafond, durée < délai), jamais en gain fin entre deux passages ; aucune relance.
**Signe :** un verdict qui bascule d'une série à l'autre sans changement de code.

### Piège 2 : première lecture des PNG frais
**Ce qui arrive :** relire 3 690 PNG fraîchement écrits coûte 4,3 à 4,5 s la première fois, 0,32 s la seconde
(expérience hors dépôt, deux répétitions) ; c'est très probablement l'analyse antivirus à l'ouverture. Dans un job,
`bcf_subprocess_s` vaut 13 à 17 s à 3 690 sujets contre ~9 s hors job sur des fichiers déjà lus.
**Prévention :** ne pas comparer un banc BCF hors job à `bcf_write` dans un job ; dans le rapport, citer
`bcf_ms_per_topic` des séries. Ne rien changer à la configuration antivirus de l'auteur (décision de l'utilisateur,
hors dépôt) ; au plus, une phrase dans le README.
**Signe :** ms/sujet du banc plus bas aux grandes tailles qu'aux petites (fichiers dupliqués déjà lus).

### Piège 3 : réglages hérités des `input.json`
**Ce qui arrive :** `jeu.json` recopie les `settings` des tâches d'origine (`threads: 4`, `snapshot_size: [3840,
2160]` pour 3 paires) ; ils s'appliquent à toutes les séries.
**Prévention :** garder ces réglages (comparabilité avec les phases 6 à 10) et les **écrire** dans les conditions du
rapport final ; pour les 18 paires, les réglages viennent du runner du testeur : les relever (comptes et valeurs non
identifiantes) dans le rapport.

### Piège 4 : référence à rayon 2, série livrée à rayon 0
**Ce qui arrive :** la référence v0.1.0 a 152 à 526 sujets par paire ; la v0.2 par défaut 1 114 à 3 690.
**Prévention :** deux séries finales, H2 (`--param group_radius=2`, terme à terme avec la référence et avec la série A
de la phase 7) et H0 (`--param group_radius=0`, défaut livré, PERF-05). Le pipeline envoie aujourd'hui 2,0 : H2 est
aussi ce que verra le testeur tant que le cycle 20 n'est pas passé.

### Piège 5 : `inventaire` ne garde que les paires de la maquette la plus lourde
**Ce qui arrive :** `campagne.py inventaire` filtre sur le fichier le plus lourd du dépôt et sur des chemins qui
existent ; les `input.json` du testeur portent des chemins de son PC ; les 18 paires incluent des paires sans la CVC.
**Prévention :** 11-04 ajoute `--source` (dossier d'`input.json`), `--toutes-paires` et un rattachement par nom de
fichier (et taille) dans `--depot` ; les paires non rattachées sont comptées, jamais inventées ; la sortie standard ne
donne que des comptes ; `interdits.txt` dérivé comme aujourd'hui (noms, dossiers, en-têtes, projet, sélecteurs,
tables).

### Piège 6 : parallélisme non mesurable sur ce PC
**Ce qui arrive :** mémoire physique disponible ~10,4 à 13 Gio ; P2 demande 2 × 8 192 + 1 024 Mio.
**Prévention :** la preuve finale vaut pour la configuration livrée (N = 1, recommandation verrouillée). Un passage P2
n'est tenté que si le pré-vol de `parallele.py` l'accepte ; sinon « non mesuré », comme en phase 10. Le constat réel
de deux jobs en parallèle reste le différé 10-D1.

### Piège 7 : `data` allégé contre `clashes.json` complet
**Ce qui arrive :** à des milliers de sujets, `data` du rappel est allégé (`pairs_omitted`, voire `groups_omitted`) ;
le pipeline refuse un `clashes.json` qui porterait ces drapeaux.
**Prévention :** le test « contrat consommateur » vérifie que `clashes.json` garde `truncated`, `pairs_omitted`,
`groups_omitted` faux et `counts.clashes` égal au total des paires, même quand `data` est allégé.

### Piège 8 : anonymat avec 6 nouvelles maquettes
**Prévention :** `inventaire` régénère `interdits.txt` à partir des 8 maquettes et des 18 `input.json` ; `rapport.py`
et `comparer.py` refusent (code 3) ; relecture humaine différée (bloque la publication, comme 06-D1 à 10-D3).

### Piège 9 : fichiers du testeur déposés par l'application Claude
**Ce qui arrive :** l'application MSIX virtualise `%LOCALAPPDATA%` et `%APPDATA%` (STATE, [Phase 5]).
**Prévention :** les fichiers vont sous la racine BIM (non virtualisée), déposés par l'auteur ; les campagnes écrivent
hors dépôt, sous la racine BIM, comme aux phases 6 à 10.

### Piège 10 : délai du sous-processus BCF
`write_bcf` coupe à 1 800 s : à 2,4 ms/sujet, la limite est très loin (~700 000 sujets). Rien à faire ; le citer.

## Exemples de code vérifiés

### Empreinte de contenu d'un BCF (test de non-régression du correctif)

```python
# Source : expérience de recherche 11 ; même principe que test_v3_determinisme
import hashlib, zipfile

def empreinte_bcf(chemin) -> str:
    h = hashlib.sha256()
    with zipfile.ZipFile(chemin) as z:
        for nom in sorted(z.namelist()):
            h.update(nom.encode("utf-8"))
            h.update(z.read(nom))
    return h.hexdigest()
```

### Règle PERF-05 (squelette)

```python
POST = ("titles", "bcf_doc", "triangulate_conflicts", "release_ifc", "images", "bcf_write", "finalize")
CIBLES = {"titles", "bcf_doc", "bcf_write"}
SUJETS_MIN = 2000

def plus_longue(pair):
    st = {s["name"]: s.get("seconds") for s in pair.get("stages", [])}
    vals = [(st[n], n) for n in POST if isinstance(st.get(n), int | float)]
    return max(vals)[1] if vals else None   # None -> « indéterminé »
```

## État de l'art (mesures de ce PC)

| Mesure | Référence v0.1.0 (rayon 2, 24 Gio / 3 h) | Phase 10 série F (rayon 0, 8 Gio / 1 h, défauts) |
|---|---|---|
| Durée totale du jeu (4 paires) | 4 508 s | 856 s |
| Pic du Job maximal | 8 715 Mio (3 paires sur 4 > 8 192) | 6 224 Mio |
| Sujets BCF du jeu | 1 688 | 9 173 |
| BCF ms/sujet (dans le job) | 39 à 58 | 4,7 à 6,1 |
| Images | 3 376, 588 ms/image | 9 173, 12,8 ms/image |

## Protocole de mesure de fin de phase (11-05, puis 11-06)

Règles commitées avant (11-01). Aucune autre suite de tests pendant une mesure. Mémoire libre vérifiée avant chaque
série (≥ 9 216 Mio). Dossiers hors dépôt ; `jeu.json` et `interdits.txt` copiés depuis la campagne de référence.

```
# banc BCF après correctif (information PERF-05)
uv run python scripts/bench/bcf_scaling.py --input <serie-h0>/runs/paire-03/pass-1/work/bcf-input.json \
    --bcf-exe <deskgate-bcf.exe> --out <banc-bcf> --sizes 1000,3690,7380,14760,29520 --passes 3 --profile-at 1000
# série H2 : terme à terme avec la référence (rayon du pipeline actuel)
uv run python scripts/bench/campagne.py mesurer --out <serie-h2> --python <python du plugin bim> \
    --bcf-exe <deskgate-bcf.exe> --memory-mb 8192 --timeout-s 3600 --passes 1 --budget-h 1 --param group_radius=2
# série H0 : défauts livrés (un sujet par conflit), aucun --setting
uv run python scripts/bench/campagne.py mesurer --out <serie-h0> --python <python du plugin bim> \
    --bcf-exe <deskgate-bcf.exe> --memory-mb 8192 --timeout-s 3600 --passes 1 --budget-h 1 --param group_radius=0
uv run python scripts/bench/rapport.py --out <serie-h2> --dest docs/mesures/phase-11-serie-h2 \
    --interdits <serie-h2>/interdits.txt --titre "Mesure finale, série H2 (rayon 2)"
uv run python scripts/bench/rapport.py --out <serie-h0> --dest docs/mesures/phase-11-serie-h0 \
    --interdits <serie-h0>/interdits.txt --titre "Mesure finale, série H0 (défauts livrés)"
# sorties : H0 contre F (clashes.json, bcf-input.json, PNG et contenu BCF identiques attendus) ; contrat pipeline
uv run python scripts/bench/sorties.py --comparer serie-f=<serie-f> serie-h0=<serie-h0> \
    --contrat serie-h0=<serie-h0> --contrat serie-h2=<serie-h2> \
    --dest docs/mesures/phase-11-sorties --interdits <serie-h0>/interdits.txt
# comparatif MES-03 et verdicts
uv run python scripts/bench/comparer.py --avant docs/mesures/reference-v0.1.0.json \
    --apres serie-h2=docs/mesures/phase-11-serie-h2.json --apres serie-h0=docs/mesures/phase-11-serie-h0.json \
    --echelle serie-h0 --preuve serie-h0 --preuve serie-h2 --sorties docs/mesures/phase-11-sorties.json \
    --dest docs/mesures/phase-11-final --titre "Mesure finale contre la référence v0.1.0" \
    --interdits <serie-h0>/interdits.txt

# 11-06, après le geste humain : 18 paires
uv run python scripts/bench/campagne.py inventaire --source <dossier des input.json du testeur> --toutes-paires \
    --depot <dépôt IFC> --out <campagne-18> --bcf-exe <deskgate-bcf.exe>
uv run python scripts/bench/campagne.py mesurer --out <campagne-18> --python <python du plugin bim> \
    --bcf-exe <deskgate-bcf.exe> --memory-mb 8192 --timeout-s 3600 --passes 1 --budget-h 3
uv run python scripts/bench/rapport.py --out <campagne-18> --dest docs/mesures/phase-11-jeu-18 \
    --interdits <campagne-18>/interdits.txt --titre "Preuve sur les 18 paires du run terrain"
uv run python scripts/bench/sorties.py --contrat jeu-18=<campagne-18> --dest docs/mesures/phase-11-contrat-18 \
    --interdits <campagne-18>/interdits.txt
uv run python scripts/bench/comparer.py --avant docs/mesures/phase-11-jeu-18.json \
    --apres jeu-18=docs/mesures/phase-11-jeu-18.json --preuve jeu-18 \
    --dest docs/mesures/phase-11-preuve-18 --interdits <campagne-18>/interdits.txt
```

Paramètres des 18 paires : ceux des `input.json` du testeur, sans `--param` (ils portent le rayon du pipeline,
2,0) ; une seconde série à rayon 0 est facultative (budget). Durée attendue : run terrain 4 h 34 sous v0.1.0 ; le
rapport de la phase 10 donne un facteur ~5 sur le jeu de 4 paires ; budget de 3 h prudent.

## Disponibilité de l'environnement

| Dépendance | Requise par | Disponible | Version | Repli |
|---|---|---|---|---|
| uv | toutes les commandes | ✓ | 0.12.17 | - |
| Environnements des plugins (py314 : bim, bcf) | mesures, tests `bim` | ✓ | Python 3.14.4, IfcOpenShell 0.9.0.post1, bcf-client 0.9.0, xsdata 26.10 | - |
| `deskgate-bcf.exe` du venv de dev | `--bcf-exe` | ✓ | 0.1.0 (éditable) | - |
| Maquette lourde et maquette compagnon | 11-05 | ✓ | 507,2 et 48,7 Mio | - |
| 6 autres maquettes du run terrain | 11-06 | ✗ | - | aucun : geste humain B3 |
| 18 `input.json` du run terrain | 11-06 | ✗ | - | régénération des paramètres par le pipeline à partir des 8 maquettes (lancement d'un run par l'auteur), moins direct |
| Mémoire physique libre ≥ 9 Gio | une série N = 1 | ✓ (10,4 Gio au moment de la recherche) | - | fermer des applications |
| Mémoire physique libre ≥ 17,4 Gio | P2 facultatif | ✗ | - | « non mesuré » |
| Disque | campagnes (~1,5 Gio par phase) | ✓ | 653 Gio libres | - |

**Manquant sans repli :** les 6 maquettes et les paramètres réels des 18 paires (plan 11-06 seulement).

## Architecture de validation

### Cadre de test

| Propriété | Valeur |
|---|---|
| Cadre | pytest 9.1 (`--strict-markers`, `--import-mode=importlib`), marqueurs `unit`, `fs`, `proc`, `e2e`, `bim` |
| Configuration | `pyproject.toml` (`[tool.pytest.ini_options]`, `testpaths = ["tests", "plugins"]`) |
| Commande rapide | `uv run pytest tests/fs/test_bench_comparer.py tests/fs/test_bench_sorties.py tests/fs/test_bench_campagne.py tests/fs/test_mesures_anonymes.py -x -q` |
| Commande `bim` | `uv run pytest plugins/bim/tests/test_clash_timings.py plugins/bim/tests/test_contrat_consommateur.py plugins/bim/bcf/tests -x -q` |
| Suite complète | `uv run pytest -m "not e2e"` puis `uv run pytest -m e2e` (gate du profil) |

### Exigences → tests

| Exigence | Comportement | Type | Commande | Existe ? |
|---|---|---|---|---|
| PERF-05 | Règle `--echelle` : étape la plus longue hors titres/BCF, seuil 2 000 sujets, linéarité, « indéterminé » | fs | `uv run pytest tests/fs/test_bench_comparer.py -k echelle -x -q` | ❌ W0 |
| PERF-05 | Gestionnaire XML partagé : contenu du BCF identique à l'empreinte figée avant le changement | bim | `uv run pytest plugins/bim/bcf/tests/test_bcf_v3.py -k empreinte -x -q` | ❌ W0 |
| PERF-05 | Refus des snapshots hors dossier, liens et jonctions, inchangé | bim | `uv run pytest plugins/bim/bcf/tests/test_bcf_cli.py -x -q` | ✅ |
| PERF-05 | Compteur `titles_spatial_s` présent, positif | bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -k compteurs -x -q` | ✅ à étendre |
| PERF-06 | Règle `--preuve` : plafonds exigés, statut, pic, durée, paires non mesurées | fs | `uv run pytest tests/fs/test_bench_comparer.py -k preuve -x -q` | ❌ W0 |
| PERF-06 | `inventaire --source --toutes-paires` : rattachement par nom, non rejouables comptés, aucun nom en sortie | fs | `uv run pytest tests/fs/test_bench_campagne.py -k source -x -q` | ❌ W0 |
| MES-03 | Bilan final : gains par paire et par étape, plafonds différents signalés, anonymat | fs | `uv run pytest tests/fs/test_bench_comparer.py -k final -x -q` | ❌ W0 |
| MES-03 | Rapports `docs/mesures/phase-11-*` anonymes | fs | `uv run pytest tests/fs/test_mesures_anonymes.py -q` | ✅ |
| COMP-01 | Clés de haut niveau et imbriquées de v0.1.0 présentes, ajouts limités à `timings` et `snapshots` | bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -k compat -x -q` | ✅ à étendre |
| COMP-01 | Règles de lecture du pipeline (clashes.json, artefacts, BCF) sur un vrai job, y compris `data` allégé | bim | `uv run pytest plugins/bim/tests/test_contrat_consommateur.py -x -q` | ❌ W0 |
| COMP-01 | `sorties.py --contrat` et contenu BCF comparé (comptes seulement) | fs | `uv run pytest tests/fs/test_bench_sorties.py -k "contrat or bcf" -x -q` | ❌ W0 |
| COMP-01 | Rappel inchangé (forme, repli `minimal`) | fs/e2e | `uv run pytest tests/fs/test_engine_summary_cap.py tests/e2e/test_callback_flow.py -q` | ✅ |
| Obligatoires | Chemins hors racine, arbre tué, `interrupted`, signature masquée, jeton refusé | fs/proc/e2e | inchangés (gate) | ✅ |
| Architecture | Cœur sans BIM ; bancs MIT sans `bcf` | unit | `uv run pytest tests/architecture tests/plugins -q` | ✅ |

Manuel seulement : relecture des rapports `docs/mesures/phase-11-*` (anonymat, verdicts) ; ouverture d'un BCF de la
série H0 dans BIMcollab Zoom (déjà couverte par 07-D1/09-D2, rien de neuf si le contenu est identique à F).

### Fréquence d'échantillonnage

- **Après chaque commit de tâche :** commande rapide (ou `bim` pour 11-02 et 11-03).
- **Après chaque vague :** `uv run pytest -m "not e2e"`, `uv run ruff check`, `uv run ruff format --check`, `uv run pyright`.
- **Avant `/gsd:verify-work` :** gate complet vert, puis mesure de fin de phase (11-05) ; 11-06 après le geste humain.

### Manques de la vague 0

- [ ] `tests/fs/test_bench_comparer.py` : rapports JSON synthétiques pour `--echelle`, `--preuve`, bilan final.
- [ ] `tests/fs/test_bench_sorties.py` : campagnes factices avec `conflits.bcf` (zip) et sorties contraires au contrat.
- [ ] `tests/fs/test_bench_campagne.py` : dossier d'`input.json` factices à chemins étrangers, dépôt factice.
- [ ] `plugins/bim/bcf/tests/test_bcf_v3.py` : empreinte figée calculée avec le code **avant** le correctif.
- [ ] `plugins/bim/tests/test_contrat_consommateur.py` : nouveau, sur `mur_gaine.ifc` / `cinq_gaines.ifc`.

## Questions ouvertes (avec réponse recommandée)

1. **Le cache de géométrie à froid entre-t-il dans la phase 11 ?**
   Ce qu'on sait : l'écriture coûte 0,06 ms par élément ; le surcoût mesuré est > 85 % du bruit ou d'effets de bord.
   Recommandation : **non**, item de backlog (texte au § Cache), défauts `false` inchangés, règle EXE-02 intacte.

2. **MES-03 se ferme-t-il sur les 4 paires ou attend-il les 18 ?**
   Ce qu'on sait : la référence par étape « avant » n'existe que pour les 4 paires (le run terrain n'avait pas
   d'instrumentation). Recommandation : **MES-03 se ferme en 11-05 sur les 4 paires** ; les 18 paires ajoutent en
   11-06 un tableau de statuts avant (rapport terrain : 7 échecs) / après, sans mesure par étape « avant » (rejouer le
   code de la phase 6 sur 18 paires à plafond relevé coûterait plusieurs heures sans servir une exigence).

3. **PERF-06 est-il fermé par 11-05 ?**
   Recommandation : 11-05 donne le verdict sur le jeu rejouable ; **PERF-06 n'est marqué complet qu'après 11-06**
   (décision de l'auteur : prouver la paire du délai dépassé avant publication).

4. **Faut-il une paire d'échelle au-delà de 3 690 sujets ?**
   Ce qu'on sait : « plusieurs milliers » est atteint par deux paires (2 742 et 3 690) ; le banc BCF couvre 29 520
   sujets. Recommandation : **non** dans le chemin principal ; si le planificateur veut renforcer, une paire déclarée
   dans le plan (paramètres fixés avant mesure, jamais tirés d'un `input.json`), étiquetée « échelle », hors jeu de
   référence.

5. **Que faire si le testeur ne fournit pas les fichiers ?**
   Recommandation : le plan 11-06 reste ouvert (bloquant B3) ; l'auteur peut requalifier depuis `/argos`. Repli
   possible, décision de l'auteur seulement : faire passer les 18 paires par le pipeline sur le PC du testeur avec la
   v0.2 et en récupérer les dossiers de tâche (résumés et `stages.jsonl`) ; ce repli exige un geste chez le testeur, donc reste humain.

6. **Le correctif BCF change-t-il le contrat ?**
   Non : même entrée v3, même contenu de BCF ; seule la version du paquet `deskgate-bcf` sera montée en phase 12.

## Sources

### Primaires (HAUTE)
- Code du dépôt : `plugins/bim/src/deskgate_bim/{clash,spatial,naming,bcfjob,grouping,snapshots,triangulate,geomcache,renderpool}.py`,
  `plugins/bim/bcf/src/deskgate_bcf/{writer,cli}.py`, `src/deskgate/core/payload.py`, `scripts/bench/*.py`.
- Code installé de `bcf-client` 0.9.0 et `xsdata` 26.10 (venv `bcf` du dépôt) : `bcf/xml_parser.py`,
  `bcf/v2/bcfxml.py`, `bcf/v2/topic.py`, `bcf/v2/visinfo.py`, `bcf/inmemory_zipfile.py`.
- `docs/mesures/` : `reference-v0.1.0`, `phase-7-*`, `phase-8-*`, `phase-9-*`, `phase-10-*` (`.md` et `.json`).
- `git diff v0.1.0..HEAD` (cœur, paramètres, regroupement, résumé).
- Expériences de recherche (hors dépôt, dossier de recherche de la phase 11) : décomposition et profil de
  `deskgate-bcf` à 3 690 sujets ; gestionnaire partagé (empreinte identique) ; `bcf_scaling.py` 1 000 à 29 520
  sujets ; première lecture de PNG frais ; coût d'écriture du cache de géométrie sur 8 139 éléments.

### Secondaires (MOYENNE)
- Règles de lecture du pipeline, lues en lecture seule dans le dépôt du pipeline (`coord/conflits.py`,
  `coord/coordination.py`, `coord/contrat.py`) ; susceptibles d'évoluer au cycle 20.
- Attribution du surcoût de première lecture à l'antivirus : déduite du motif (×13 entre première et seconde lecture),
  non vérifiée par les journaux du système.

### Tertiaires (BASSE)
- Durée attendue des 18 paires (extrapolation du facteur ~5 mesuré sur 4 paires).

## Métadonnées

**Confiance :**
- Pile : HAUTE (aucune nouvelle dépendance ; API vérifiées dans le code installé).
- Analyse PERF-05 : HAUTE (mesures commitées + bancs exécutés).
- Correctif BCF : HAUTE (expérience répétée, contenu identique).
- Verdict sur le cache à froid : MOYENNE (le coût de l'écriture est mesuré, la cause du reste est inférée).
- COMP-01 : HAUTE pour Deskgate, MOYENNE pour les règles du pipeline (code externe vivant).

**Date :** 2026-12-15
**Valable jusqu'au :** 2027-01-15 (code stable ; revoir si le pipeline change sa lecture des sorties au cycle 20)
