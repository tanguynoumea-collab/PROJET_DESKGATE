# Requirements: Deskgate

**Defined:** 2026-12-14
**Core Value:** n8n délègue une tâche longue au PC Windows et reprend fiablement quand elle se termine, quel que soit le résultat (succès, échec, délai dépassé, annulation, redémarrage du runner).

## v1 Requirements

Milestone v0.2 : optimisation du post-traitement de `ifc.clash`, poussée au maximum, chaque gain prouvé par mesure.
Source : premier run réel (run terrain RUN-T1, 2026-12-09) et décisions de l'auteur du 2026-12-14.

### Mesure

- [x] **MES-01**: Le résumé d'un job `ifc.clash` donne la durée de chaque étape (ouverture, triangulation A et B, détection, préparation, triangulation des objets en conflit, images, titres, écriture du BCF)
- [x] **MES-02**: Le résumé d'un job `ifc.clash` donne le pic mémoire de chaque étape
- [x] **MES-03**: Une mesure de référence (avant optimisation) et une mesure finale sur un jeu lourd réel (CVC d'exécution de l'ordre de 25 000 éléments) sont consignées dans un rapport comparatif par étape

### BCF allégé

- [x] **BCF-01**: Chaque sujet du BCF porte une seule image, montrant les seuls objets du conflit (couleurs A et B), cadrée sur le conflit
- [x] **BCF-02**: Aucun contexte gris n'est calculé et le BCF ne porte plus de point de vue « contexte » ; il reste lisible dans BIMcollab Zoom (point de vue, sélection et coloration des deux objets)
- [x] **BCF-03**: Par défaut, un sujet par conflit (`group_radius = 0`) ; un regroupement n'a lieu que si l'appelant fixe `group_radius > 0`

### Performance

- [x] **PERF-01**: Après la détection, la géométrie n'est triangulée qu'une fois, pour les seuls objets en conflit, dédoublonnés
- [x] **PERF-02**: L'arbre de détection et les fichiers IFC sont libérés dès que le post-traitement n'en a plus besoin
- [x] **PERF-03**: Le rendu écarte, avant de dessiner, les objets et les triangles hors du cadre et ceux qui ne couvrent aucun pixel ; un réseau fin vu de loin reste visible (aucun triangle visible n'est perdu)
- [x] **PERF-04**: Les images sont rendues par lots vectorisés et réparties sur plusieurs cœurs (nombre réglable) ; une même entrée donne les mêmes images
- [x] **PERF-05**: Titres, références spatiales et écriture du BCF tiennent plusieurs milliers de sujets sans devenir l'étape la plus longue du post-traitement (mesuré)
- [x] **PERF-06**: Sur le jeu de référence, aucune paire n'échoue sous `memory_mb = 8192` et aucune n'atteint le délai de 3 600 s

### Garde-fous

- [x] **GARD-01**: Une erreur pendant la préparation ou le rendu d'une image (manque de mémoire compris) donne un sujet sans image et un avertissement, jamais un job en échec ; `clashes.json` et le BCF sont livrés
- [x] **GARD-02**: Un budget de temps des images, réglable (défaut 1 200 s par job), sert de fusible : au-delà, les sujets restants partent sans image et l'avertissement les liste ; le déterminisme des images est garanti sous le budget
- [x] **GARD-03**: Un plafond d'images par job, réglable, sans plafond par défaut ; quand il est fixé, les sujets imagés sont choisis dans un ordre stable (pénétration la plus forte d'abord, puis GUID) et un avertissement donne le nombre de sujets sans image

### Exécution

- [x] **EXE-01**: Le runner exécute plusieurs jobs en parallèle, nombre maximal réglable dans `runner.toml`, sans dépasser la mémoire allouée ; le cœur reste sans dépendance au BIM
- [x] **EXE-02**: Un même fichier IFC n'est plus triangulé une fois par paire (regroupement des paires d'un fichier dans un job, ou cache de géométrie) ; retenu ou écarté sur mesure, l'écart consigné avec son motif

### Compatibilité

- [x] **COMP-01**: `clashes.json`, le résumé et le rappel restent lisibles par n8n et par le pipeline de coordination existant : seuls des champs sont ajoutés, aucun n'est retiré ni renommé sans être documenté

### Socle

- [ ] **SOC-01**: Le gate du profil (`profil.gate[]`) passe vert sur toutes les cibles, journal dans `.arthemis/reports/gate-<date>.log`
- [ ] **SOC-02**: Les tests sont 100 % verts ; aucun test retiré ni ignoré sans décision datée dans `.arthemis/events.jsonl`
- [ ] **SOC-03**: Chaque finding critique du cycle est corrigé et re-vérifié ; aucun item `corrige_non_certifie` dans `items_ouverts[]`

### Audit

- [ ] **AUD-01**: Le council du profil a tourné (saas-team-council) ; rapport dans `profil.dir_audits` ; triage daté dans `checkpoints.triage`
- [ ] **AUD-02**: Les findings reportés sont au backlog GSD (`/gsd:add-backlog`) ou dans `items_ouverts[]` ; aucun finding bloquant ni critique ouvert
- [ ] **AUD-03**: dev-senior a relu le projet ; rapport dans `.arthemis/reports/dev-senior-<cycle>-<n>.md` ; zéro bloquant

### Publication

- [ ] **PUB-01**: La version est bumpée dans chaque fichier de `profil.fichiers_version[]` ; CHANGELOG généré depuis les SUMMARY du milestone, pas de mémoire
- [ ] **PUB-02**: Le go publication est daté et commité dans `checkpoints.go_publication` ; aucun item `uat` ou `action_humaine` qui retient la publication n'est ouvert
- [ ] **PUB-03**: Le tag `v0.2.0` est posé sur le commit livré, poussé, inscrit dans `livraisons[]` et dans la ligne `**Version produit :**` de MILESTONES.md
- [ ] **PUB-04**: Vérification 11a sur la machine cible : runner démarré par la tâche planifiée, `/health` répond, un job `ifc.clash` réel passe de bout en bout depuis n8n ; `exploitation.verification_11a` renseigné
- [ ] **PUB-05**: Plan de retour arrière écrit dans `exploitation.plan_retour_arriere` avant le go (réinstallation de v0.1.0, sort de la base et des artefacts)

## Future Requirements

- Regroupement maîtrisé des sujets (par règle, zone ou objet), choisi par l'utilisateur
- Verrous SQLite au repos (999.11), backlog 999.1 à 999.10
- Droits par plugin, exécuteur `cli`, manifestes `plugin.yaml` (feuille de route produit)

## Out of Scope

| Feature | Reason |
|---------|--------|
| Image ou point de vue avec contexte gris | Abandonné par l'auteur le 2026-12-14 : cause des `memory_limit`, image non livrée par le pipeline |
| Rendu par carte graphique | Hors pile actuelle (rendu logiciel Pillow + numpy) ; à reconsidérer seulement si la mesure l'exige |
| Statut de run partiel, sélecteurs IFC2X3, géoréférencement | Côté pipeline JARVIS (cycle 20), pas dans Deskgate |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| MES-01 | Phase 6 | Complete |
| MES-02 | Phase 6 | Complete |
| MES-03 | Phase 11 | Complete |
| BCF-01 | Phase 7 | Complete |
| BCF-02 | Phase 7 | Complete |
| BCF-03 | Phase 7 | Complete |
| PERF-01 | Phase 8 | Complete |
| PERF-02 | Phase 7 | Complete |
| PERF-03 | Phase 9 | Complete |
| PERF-04 | Phase 9 | Complete |
| PERF-05 | Phase 11 | Complete |
| PERF-06 | Phase 11 | Complete |
| GARD-01 | Phase 7 | Complete |
| GARD-02 | Phase 7 | Complete |
| GARD-03 | Phase 7 | Complete |
| EXE-01 | Phase 10 | Complete |
| EXE-02 | Phase 10 | Complete |
| COMP-01 | Phase 11 | Complete |
| SOC-01 | Phase 12 | Pending |
| SOC-02 | Phase 12 | Pending |
| SOC-03 | Phase 12 | Pending |
| AUD-01 | Phase 12 | Pending |
| AUD-02 | Phase 12 | Pending |
| AUD-03 | Phase 12 | Pending |
| PUB-01 | Phase 12 | Pending |
| PUB-02 | Phase 12 | Pending |
| PUB-03 | Phase 12 | Pending |
| PUB-04 | Phase 12 | Pending |
| PUB-05 | Phase 12 | Pending |

**Coverage:**
- v1 requirements: 29 total
- Mapped to phases: 29
- Unmapped: 0 ✓

---
*Requirements defined: 2026-12-14*
*Last updated: 2026-12-14 after initial definition*
