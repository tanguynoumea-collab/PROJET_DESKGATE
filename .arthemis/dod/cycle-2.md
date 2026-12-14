# Definition of Done : deskgate, cycle 2 (milestone GSD v0.2, version cible 0.2.0)

> Instanciée le 2026-12-14 à l'ouverture du cycle, gelée à la clôture. Modèle : `arthemis-orchestrator/assets/dod_template.md`.

## Marqueurs (les seuls admis)

- `- [ ]` : à faire. `- [x] … (preuve: <sha|chemin|REQ>)` : fait. `- [~] renoncé le <AAAA-MM-JJ> : <motif>` : renoncé, jamais fait.

## Socle commun

- [ ] Toutes les phases 6 à 12 ont un SUMMARY par PLAN, VERIFICATION `passed` ou `human_needed` soldé, aucun UAT pending (preuve: liste des SUMMARY et statuts des VERIFICATION)
- [ ] Aucun `*-UAT.md` ni `*-HUMAN-UAT.md` en `testing`, `partial` ou `diagnosed` ; aucun `result: pending` (preuve: grep collé)
- [ ] Aucune VERIFICATION en `gaps_found` sans phase de gaps exécutée (preuve: sha du SUMMARY de gaps)
- [ ] Gate du profil vert : chaque commande de `profil.gate[]` exécutée, code 0, journal dans `.arthemis/reports/gate-2-<phase>.log` (preuve: chemin du journal)
- [ ] Tests 100 % verts ; aucun test retiré ou ignoré sans décision datée (preuve: extrait du journal de gate)
- [ ] Aucun secret introduit dans le code ou le dépôt (preuve: grep collé)
- [ ] Aucun item `finding` en `corrige_non_certifie` (preuve: extrait de state.json)
- [ ] REQUIREMENTS.md : chaque exigence du milestone `[x]` ou Dropped daté (preuve: table Traceability)

## Socle web_saas (adapté : runner local mono-tenant)

- [ ] Les 8 portes du GATE vertes ou NON COUVERTES avec motif et item `porte_non_couverte` (installation figée · types · lint · tests · build · E2E · migrations · budgets) (preuve: `.arthemis/reports/gate-2-<phase>.log`)
- [ ] Toute nouvelle clé de configuration (`runner.toml` ou paramètre de job) est documentée et a une valeur par défaut sûre ; aucun secret dans les journaux (preuve: tests/unit/test_runner_example.py vert au gate)
- [ ] Frontière GPL et frontière du cœur intactes : aucun paquet hors `plugins/bim/bcf/` n'importe `bcf` ni `deskgate_bcf` ; `core/` sans dépendance au BIM (preuve: tests/architecture/test_import_boundaries.py vert au gate)
- [ ] Contrat de sortie compatible : `clashes.json`, résumé et rappel lisibles par le pipeline de coordination existant, champs ajoutés seulement (preuve: test de contrat ou relecture de COMP-01)
- [ ] Plan de retour arrière écrit dans `exploitation.plan_retour_arriere` (réinstallation de v0.1.0, sort de la base et des artefacts) (preuve: extrait de state.json)

## Par fonctionnalité du cycle

- [ ] Mesure par étape disponible dans le résumé de tout job `ifc.clash` (preuve: sha de la phase 6)
- [ ] Mesure de référence prise sur le jeu lourd réel avant toute optimisation (preuve: rapport sous `.arthemis/reports/`)
- [ ] Gains constatés par étape entre la mesure de référence et la mesure finale, publiés dans un rapport comparatif (preuve: rapport sous `.arthemis/reports/`)

## Par exigence du milestone

- [ ] **MES-01** : le résumé d'un job donne la durée de chaque étape (preuve: REQ)
- [ ] **MES-02** : le résumé d'un job donne le pic mémoire de chaque étape (preuve: REQ)
- [ ] **MES-03** : mesures de référence et finale sur jeu lourd réel, rapport comparatif (preuve: REQ et chemin du rapport)
- [ ] **BCF-01** : une seule image par sujet, objets du conflit seuls, cadrée sur le conflit (preuve: REQ)
- [ ] **BCF-02** : aucun contexte gris calculé, plus de point de vue « contexte », BCF lisible dans BIMcollab Zoom (preuve: REQ)
- [ ] **BCF-03** : un sujet par conflit par défaut, regroupement seulement sur `group_radius > 0` (preuve: REQ)
- [ ] **PERF-01** : une seule triangulation des objets en conflit après la détection (preuve: REQ)
- [ ] **PERF-02** : arbre de détection et fichiers IFC libérés au plus tôt (preuve: REQ)
- [ ] **PERF-03** : triangles hors cadre ou sous le pixel écartés avant le dessin (preuve: REQ)
- [ ] **PERF-04** : rendu par lots vectorisés, sur plusieurs cœurs, images reproductibles (preuve: REQ)
- [ ] **PERF-05** : titres, références et BCF tiennent des milliers de sujets (preuve: REQ)
- [ ] **PERF-06** : jeu de référence sans échec sous 8 Go ni délai de 3 600 s atteint (preuve: REQ)
- [ ] **GARD-01** : une image ratée ne fait jamais échouer un job (preuve: REQ)
- [ ] **GARD-02** : budget de temps des images, réglable, avec avertissement (preuve: REQ)
- [ ] **GARD-03** : plafond d'images par job, réglable, avec avertissement (preuve: REQ)
- [ ] **EXE-01** : jobs en parallèle, nombre réglable, sous la mémoire allouée (preuve: REQ)
- [ ] **EXE-02** : géométrie d'un fichier partagée entre ses paires, retenue ou écartée sur mesure (preuve: REQ)
- [ ] **COMP-01** : sorties lisibles par n8n et le pipeline, ajouts seulement (preuve: REQ)
- [ ] **SOC-01** : gate du profil vert (preuve: chemin du journal)
- [ ] **SOC-02** : tests 100 % verts, aucun test retiré sans décision datée (preuve: chemin du journal)
- [ ] **SOC-03** : findings critiques corrigés et re-vérifiés (preuve: state.json)
- [ ] **AUD-01** : saas-team-council passé, triage daté (preuve: rapport sous audits/)
- [ ] **AUD-02** : findings reportés au backlog, aucun bloquant ouvert (preuve: ROADMAP backlog)
- [ ] **AUD-03** : dev-senior a relu, zéro bloquant (preuve: `.arthemis/reports/dev-senior-2-<n>.md`)
- [ ] **PUB-01** : version bumpée, CHANGELOG depuis les SUMMARY (preuve: sha release(v0.2.0))
- [ ] **PUB-02** : go publication daté dans checkpoints.go_publication (preuve: sha)
- [ ] **PUB-03** : tag v0.2.0 posé, poussé, inscrit dans livraisons[] (preuve: sha du tag)
- [ ] **PUB-04** : vérification 11a sur la machine cible avec un job `ifc.clash` réel depuis n8n (preuve: rapport de publication)
- [ ] **PUB-05** : plan de retour arrière écrit avant le go (preuve: state.json)

## Clôture

À la CLOTURE_MILESTONE, ARTHEMIS relit ce fichier ligne par ligne, puis le gèle.
