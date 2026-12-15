# Note de cadrage : cycle 2 : 2026-12-14

Source : rapport de test terrain du run terrain RUN-T1 (run du testeur, 10/12/2026),
analyse du retour terrain (dépôt du pipeline, hors de ce dépôt), décisions de Tanguy du 14/12.

## Idées du cycle

- **Optimiser au maximum le post-traitement d'`ifc.clash`** : tout ce qui suit la détection (contexte, triangulation,
  images, titres, BCF) doit coûter le moins de temps et de mémoire possible ; aucun job ne doit plus échouer à cause
  des images. Chaque gain est prouvé par mesure, étape par étape.
- **Un BCF par conflit réel** : un sujet = une paire d'objets en conflit, comme dans les outils usuels ; le
  regroupement automatique non maîtrisé disparaît par défaut.
- **Une seule image par sujet** : objets du conflit seuls ; l'image et le point de vue « contexte gris » sont abandonnés.

## Périmètre

**IN** : mesure par étape (durée, pic mémoire) ; image unique sans contexte ; un sujet par conflit par défaut ;
triangulation unique des objets en conflit ; libération mémoire précoce ; rendu rapide (tri des triangles inutiles,
calcul par lots, plusieurs cœurs) ; garde-fous (image jamais fatale, budget de temps, plafond d'images) ; jobs en
parallèle et géométrie partagée entre paires, retenus ou écartés sur mesure ; publication 0.2.0.

**OUT** :
- regroupement maîtrisé des sujets (par règle, zone ou objet) : plus tard, au choix de l'utilisateur ;
- statut de run « partiel », sélecteurs IFC2X3, alerte de sélection vide côté pipeline, géoréférencement, nommage
  des fichiers, finitions Convergence : pipeline JARVIS, cycle 20 ;
- droits par plugin, exécuteur `cli`, manifestes `plugin.yaml` : feuille de route produit, plus tard ;
- verrous SQLite au repos (999.11) et backlog 999.1 à 999.10 : hors de ce cycle ;
- rendu par carte graphique : hors pile, seulement si la mesure l'exige.

## Décisions arrêtées

| # | Décision | Source | Écrite dans |
|---|---|---|---|
| 1 | Optimisation poussée au maximum, pas jusqu'à « acceptable » | Tanguy, 14/12 | PROJECT.md Key Decisions |
| 2 | Plus de contexte gris : ni calcul, ni image, ni point de vue « contexte » | Tanguy, 14/12 | PROJECT.md Key Decisions, BCF-02 |
| 3 | Un sujet par conflit par défaut (`group_radius = 0`) ; regroupement seulement sur demande | Tanguy, 14/12 | BCF-03 |
| 4 | Mesurer d'abord : instrumentation (phase 6) et mesure de référence avant toute optimisation | Tanguy (« en commençant par la mesure »), 14/12 | ROADMAP phase 6 |
| 5 | Image et viewpoint restent compatibles avec le pipeline : `controler_bcf` lit tous les `.bcfv` et exige les deux objets du conflit ; la livraison n'utilise que `snapshot.png` | lecture `PROJET JARVIS/pipeline/stack/sidecar/coord/conflits.py:200-247`, `paquets_livraison.py:133-142` | COMP-01 |
| 6 | Le pipeline JARVIS fixe aujourd'hui `group_radius = 2.0` lui-même : changer le défaut de Deskgate ne change rien chez lui tant que JARVIS ne passe pas à 0 (cycle 20, phase 2) | lecture `coord/configuration.py` (`group_radius: float = Field(2.0, …)`) | hypothèse H3 |

## Hypothèses assumées

| # | Hypothèse | Réversible ? | Coût si fausse | Todo GSD |
|---|---|---|---|---|
| H1 | La maquette CVC présente sur le PC de l'auteur (IFC2X3, 531 Mo, rangée dans le dossier de dépôt des maquettes) est celle du run terrain RUN-T1 ; elle suffit pour les paires CVC × CVC (HYD × HYD, la plus lourde) | oui | mesure de référence à refaire sur les fichiers du testeur | non |
| H2 | L'image unique garde le rendu actuel de l'image 1 (objets A et B en couleur, fond neutre), à taille identique | oui | une passe de rendu de plus | non |
| H3 | Le passage à un sujet par conflit ne sera visible dans Convergence qu'après le cycle 20 de JARVIS (réglage `group_radius = 0`) | oui | aucun, sinon le dire au testeur | non |
| H4 | Défauts des garde-fous : budget d'images 1 200 s par job, plafond 5 000 images par job, un seul job à la fois tant que la mesure n'a pas tranché EXE-01 | oui | valeurs à régler après mesure | oui |
| H5 | Les images sont rendues sur tous les cœurs moins un par défaut, sans dépasser la mémoire allouée au job | oui | réglage à revoir | non |
| H6 | Le volume par run augmente (environ 1 940 sujets au lieu de 742 sur le run terrain RUN-T1) : Deskgate doit le tenir (PERF-05), Convergence et l'IA du pipeline sont traités au cycle 20 | oui | ralentissement côté pipeline | non |

## Contexte SaaS (→ six faits de contexte du council)

| Fait | Valeur | Source |
|---|---|---|
| Modèle de tenancy | mono-tenant, un runner par PC | PROJECT.md § Constraints |
| Modèle d'authentification | jeton Bearer haché, un jeton ; droits par plugin hors cycle | PROJECT.md § Constraints, OUT ci-dessus |
| Données personnelles | aucune collectée ; maquettes IFC des projets restent sur le PC | PROJECT.md § Constraints |
| Facturation | sans objet, open source MIT | PROJECT.md § Constraints |
| Environnements | un seul : le PC de l'utilisateur (runner natif + n8n Docker) | PROJECT.md § Constraints |
| Stade | v0.1.0 publiée ; deux utilisateurs (l'auteur et un collègue), sur projets réels | rapport du run terrain RUN-T1 du 10/12 |

## Impact données

Migration nécessaire : non (aucune table SQLite touchée prévue ; EXE-01 peut ajouter un réglage, pas une colonne).
Destructive : non. Utilisateurs réels concernés : oui, deux PC ; le format du BCF change (un point de vue au lieu de
deux, plus de sujets). Retour arrière : réinstaller le tag v0.1.0.

## Conséquences sur le pipeline

Route fast possible : non (route `full`, cycle de fonctionnalités). Spécialistes du council : aucun conditionnel
(ni paiement, ni données personnelles, ni IA, ni pages publiques).

## Impact UI

Non : Deskgate n'a pas d'interface. Le BCF produit change d'aspect (une image), sans écran à concevoir.
`cycle.impact_ui = false`, `mode_design = null`, UX_DESIGN et DESIGN_REVIEW sautées.

## Critères de succès (→ REQ du milestone et DoD du cycle)

- Le résumé de tout job donne la durée et le pic mémoire de chaque étape.
- Mesure de référence prise avant optimisation, mesure finale après, rapport comparatif par étape.
- Sur le jeu de référence : aucune paire en échec sous 8 Go, aucun délai de 3 600 s atteint.
- Un sujet par conflit, une image par sujet, BCF lisible dans BIMcollab Zoom et par le pipeline.
- Aucune image ratée ne fait échouer un job.

## Questions ouvertes non bloquantes (→ /gsd:add-todo, revues à RETOUR_ROADMAP)

- H4 : valeurs par défaut du budget d'images et du plafond, à confirmer après la mesure finale.
