# Roadmap: Deskgate

## Overview

Le milestone v0.1 (runner minimal) est livré : version produit 0.1.0, détail dans `milestones/v0.1-ROADMAP.md`.
Le milestone v0.2 optimise le post-traitement de `ifc.clash` (premier run réel RUN-T1, 2026-12-09) : mesurer d'abord,
alléger le BCF et rendre les images non fatales, puis triangulation unique, rendu rapide, preuve sur jeu lourd et
exécution parallèle. La feuille de route produit (v0.1 à v0.4) reste dans `ROADMAP.md` à la racine. Les findings
reportés attendent dans le backlog ci-dessous.

## Milestones

- ✅ **v0.1 Runner minimal** — Phases 1 à 5.4 (shipped 2026-10-27, version produit 0.1.0)
- 🚧 **v0.2 Optimisation du post-traitement ifc.clash** — Phases 6 à 12 (en cours)

## Phases

<details>
<summary>✅ v0.1 Runner minimal (Phases 1 à 5.4) — SHIPPED 2026-10-27</summary>

- [x] Phase 1: Fondations testables (5/5 plans) — completed 2026-10-20
- [x] Phase 2: Cœur d'exécution (9/9 plans) — completed 2026-10-20
- [x] Phase 3: Rappel fiable (8/8 plans) — completed 2026-10-20
- [x] Phase 4: Capacités v0.1 (7/7 plans) — completed 2026-10-20
- [x] Phase 5: Installation et intégration n8n (9/9 plans) — completed 2026-10-22
- [x] Phase 5.1: BCF exploitable dans BIMcollab et nommage des sujets (13/13 plans) — completed 2026-10-22
- [x] Phase 5.2: Corrections audit council 1, reprise du runner, chemins MCP, installation MSIX (10/10 plans) — completed 2026-10-22
- [x] Phase 5.3: Corrections audit council 1 passe 2 (2/2 plans) — completed 2026-10-22
- [x] Phase 5.4: Corrections audit senior 1, contrat data, sender, NaN, rétention, doc (9/9 plans) — completed 2026-10-25

</details>

### 🚧 v0.2 Optimisation du post-traitement ifc.clash (Phases 6 à 12)

- [x] **Phase 6: Mesure par étape** - Durée et pic mémoire de chaque étape, banc de rejeu du post-traitement, mesure de référence sous v0.1.0 (completed 2026-12-14)
- [x] **Phase 7: BCF allégé, images jamais fatales et garde-fous** - Une image par sujet sans contexte gris, un sujet par conflit, erreur d'image non fatale, budget de temps et plafond d'images, libération précoce de la mémoire (completed 2026-12-14)
- [x] **Phase 8: Triangulation unique et magasin de maillages** - Géométrie triangulée une seule fois pour les seuls objets en conflit, stockée dans un magasin compact lu en memmap (completed 2026-12-14)
- [x] **Phase 9: Rendu rapide** - Rendu qui écarte l'inutile sans perdre un triangle visible, par lots et sur plusieurs cœurs, reproductible (completed 2026-12-15)
- [x] **Phase 10: Exécution parallèle et géométrie partagée** - Plusieurs jobs en parallèle sans dépasser la mémoire, géométrie par fichier non répétée (completed 2026-12-15)
- [x] **Phase 11: Chaîne à l'échelle et preuve sur jeu de référence** - Titres, références et BCF tiennent des milliers de sujets ; rapport comparatif avant/après sur le jeu CVC lourd (completed 2026-12-15)
- [ ] **Phase 12: Gate, audits et publication 0.2.0** - Gate vert, council et dev-senior, version 0.2.0 publiée et vérifiée sur la machine cible

## Phase Details

### Phase 6: Mesure par étape
**Goal:** Chaque job `ifc.clash` dit où partent le temps et la mémoire, étape par étape, pour que toute optimisation suivante soit décidée sur mesure.
**Depends on:** Nothing (première phase du milestone ; v0.1 livré)
**Requirements:** MES-01, MES-02
**Success Criteria** (what must be TRUE):
  1. Le résumé d'un job `ifc.clash` terminé liste la durée de chaque étape : ouverture, triangulation A et B, détection, préparation, triangulation des objets en conflit, images, titres, écriture du BCF.
  2. Le même résumé donne, pour chaque étape, le pic mémoire atteint ; les champs de mesure sont ajoutés sans retirer ni renommer un champ existant.
  3. Un banc rejoue le seul post-traitement depuis `clashes.json` et les IFC, sans détection ni n8n, et le coût d'écriture du BCF par sujet est mesuré.
  4. Une mesure de référence est prise sur le code de la phase 6, prouvé équivalent à v0.1.0 (sorties identiques octet à octet), avec un plafond relevé (mémoire et délai), sur toutes les paires du jeu de référence rejouables sur ce PC ; les autres sont consignées « à mesurer chez le testeur ».
**Plans:** 7/7 plans complete

Plans:
- [x] 06-01-PLAN.md — Enregistreur d'étapes `stages.py` (durée, CPU, mémoire engagée, pic exact ou minorant, stages.jsonl)
- [x] 06-02-PLAN.md — Pilote de banc en Job Object à plafond relevé, échantillonneur de Job, run.json anonyme
- [x] 06-03-PLAN.md — Banc du coût d'écriture BCF par sujet (tailles, médiane, ajustement, profil)
- [x] 06-04-PLAN.md — ifc.clash mesuré étape par étape (summary.timings), postprocess extrait, sous-compteurs
- [x] 06-05-PLAN.md — Banc de rejeu du post-traitement et preuve d'équivalence avec v0.1.0
- [x] 06-06-PLAN.md — Campagne de référence (inventaire, mesure, bancs) et rapport anonymisé
- [x] 06-07-PLAN.md — Mesure de référence sur les paires rejouables, rapport dans docs/mesures

### Phase 7: BCF allégé, images jamais fatales et garde-fous
**Goal:** Chaque sujet du BCF porte une seule image centrée sur le conflit, sans contexte gris ; aucune erreur d'image ne fait échouer le job, le temps et le nombre d'images sont bornés, et la mémoire est rendue dès qu'elle ne sert plus.
**Depends on:** Phase 6
**Requirements:** BCF-01, BCF-02, BCF-03, GARD-01, GARD-02, GARD-03, PERF-02
**Success Criteria** (what must be TRUE):
  1. Ouvert dans BIMcollab Zoom, chaque sujet montre une seule image cadrée sur le conflit, avec les deux objets aux couleurs A et B ; le BCF ne contient plus de point de vue « contexte » et aucun contexte gris n'est calculé.
  2. Sans `group_radius`, le BCF compte un sujet par conflit ; un regroupement n'a lieu que si l'appelant fixe `group_radius > 0`.
  3. Une erreur (manque de mémoire compris) pendant la préparation ou le rendu d'une image donne un sujet sans image et un avertissement ; `clashes.json` et le BCF sont livrés et le job n'échoue pas.
  4. Le budget de temps des images (réglable, défaut 1 200 s par job) sert de fusible : au-delà, les sujets restants partent sans image et l'avertissement les liste. Le plafond d'images (réglable, sans plafond par défaut), une fois fixé, choisit les sujets imagés dans un ordre stable (pénétration la plus forte d'abord, puis GUID) et l'avertissement donne le nombre de sujets sans image.
  5. L'arbre de détection et les fichiers IFC sont libérés dès que le post-traitement n'en a plus besoin ; la mesure par étape le montre.
  6. Une mesure intermédiaire en fin de phase sur le jeu de référence est consignée et décide le contenu des phases 8 et 9.
**Plans:** 8/8 plans complete

Plans:
- [x] 07-01-PLAN.md — Contrat bcf-write-v3 (trois copies) et deskgate-bcf à un seul point de vue
- [x] 07-02-PLAN.md — Module pur snapshots.py (priorité, plafond, échéance, disjoncteur) et paramètres (group_radius 0, max_snapshots, snapshot_budget_s)
- [x] 07-03-PLAN.md — Outillage de mesure : campagne à paramètres imposés, images dans le rapport, comparateur par étape
- [x] 07-04-PLAN.md — Image unique : document v3, rendu d'une image par sujet, suppression du contexte gris
- [x] 07-05-PLAN.md — Proxy BIMcollab Zoom : bcf_check pour un point de vue par sujet
- [x] 07-06-PLAN.md — Garde-fous branchés : erreurs d'image non fatales, budget, plafond, summary.snapshots
- [x] 07-07-PLAN.md — Libération précoce (release_detection, release_ifc) prouvée par weakref, documentation
- [x] 07-08-PLAN.md — Mesure intermédiaire séries A et B, comparatif contre v0.1.0, décisions des phases 8 et 9

### Phase 8: Triangulation unique et magasin de maillages
**Goal:** Après la détection, la géométrie n'est triangulée qu'une fois, pour les seuls objets en conflit, et stockée dans un magasin compact relu par le rendu.
**Depends on:** Phase 7
**Requirements:** PERF-01
**Success Criteria** (what must be TRUE):
  1. Sur un job réel, la mesure par étape montre une seule triangulation après la détection, limitée aux objets en conflit dédoublonnés ; conflits, titres et BCF restent identiques pour une même entrée.
  2. Le format du magasin de maillages (sommets float32 relatifs à une origine float64, faces int32, lu en memmap) est figé et documenté pour la phase 9.
  3. La frontière de processus de détection est retenue ou écartée sur mesure, avec l'écart et son motif consignés.
**Plans:** 7/7 plans complete

Plans:
- [x] 08-01-PLAN.md — Magasin deskgate-meshes v1 (écrivain au fil de l'eau, lecteur memmap) et contrat figé verrouillé par test
- [x] 08-02-PLAN.md — Outillage de mesure : comparaison des sorties, règle fixe de la frontière, --setting, compteurs du rapport
- [x] 08-03-PLAN.md — Triangulation unique par lots croissants vers le magasin, rendu depuis le magasin, keep_meshes
- [x] 08-04-PLAN.md — Frontière de processus de détection derrière detection_process (enfant, absorption des étapes)
- [x] 08-05-PLAN.md — Pannes de l'enfant, arrêt de l'arbre au délai, README du plugin
- [x] 08-06-PLAN.md — Mesure séries C et D, sorties comparées, comparatif et décision de la frontière
- [x] 08-07-PLAN.md — Défaut de detection_process fixé par la mesure, verrou par test, gate complet

### Phase 9: Rendu rapide
**Goal:** Le rendu des images est rapide, reproductible et ne perd aucun triangle visible.
**Depends on:** Phase 8
**Requirements:** PERF-03, PERF-04
**Success Criteria** (what must be TRUE):
  1. L'étape « images » est mesurablement plus courte qu'à la référence : le rendu écarte, avant de dessiner, les objets et les triangles hors du cadre et ceux qui ne couvrent aucun pixel ; un réseau fin vu de loin reste visible.
  2. Les images sont rendues par lots vectorisés sur plusieurs cœurs (nombre réglable), et deux exécutions d'une même entrée donnent les mêmes images.
  3. Le moteur de rendu (z-buffer cible, peintre vectorisé en repli) est tranché par images de référence sur une dizaine de sujets réels et par le temps mesuré, le choix et son motif consignés.
**Plans:** 9/9 plans complete

Plans:
- [x] 09-01-PLAN.md — Z-buffer numpy par segments (raster.py), élimination sans perte, règle des segments, oracle par rayons
- [x] 09-02-PLAN.md — Règle fixe du moteur dans comparer.py (oracle, temps, mémoire), avant la mesure
- [x] 09-03-PLAN.md — render.py sur raster : z-buffer ou peintre, PNG en palette, contour, compteurs d'élimination
- [x] 09-04-PLAN.md — renderpool.py : rendu par lots en processus spawn, échéance, disjoncteur, pool cassé non fatal
- [x] 09-05-PLAN.md — Branchement dans le job, réglages render_workers/render_engine/png_mode, tests de bout en bout, README
- [x] 09-06-PLAN.md — Banc de rendu seul et sujets de référence, rapport du banc et règle du défaut de render_workers
- [x] 09-07-PLAN.md — Protocole, banc (balayage 1 à 12 et références), défaut de render_workers fixé et verrouillé
- [x] 09-08-PLAN.md — Séries E et E2, sorties comparées, comparatif et décision du moteur
- [x] 09-09-PLAN.md — Défaut du moteur fixé par la mesure, verrou par test, README chiffré, gate complet

### Phase 10: Exécution parallèle et géométrie partagée
**Goal:** Plusieurs jobs tournent en parallèle sans dépasser la mémoire allouée, et un même IFC n'est plus triangulé à chaque paire.
**Depends on:** Phase 9
**Requirements:** EXE-01, EXE-02
**Success Criteria** (what must be TRUE):
  1. Le nombre maximal de jobs en parallèle se règle dans `runner.toml` ; plusieurs jobs avancent ensemble sans dépasser la mémoire allouée.
  2. Le cœur du runner reste sans dépendance au BIM (tests d'architecture verts).
  3. Un même fichier IFC n'est plus triangulé une fois par paire, ou l'option est écartée sur mesure avec l'écart et son motif consignés.
**Plans:** 12/12 plans complete

Plans:
- [x] 10-01-PLAN.md — Table [execution] validée au chargement (memory_mb obligatoire si N > 1), admission pure, exemple commenté
- [x] 10-02-PLAN.md — Réclamation gardée en base et Engine multi-tâches, FIFO strict par budget mémoire déclaré
- [x] 10-03-PLAN.md — DESKGATE_CPU_SHARE dans l'environnement des workers, avertissement de doctor, architecture livrée
- [x] 10-04-PLAN.md — Tests obligatoires avec deux tâches réelles en parallèle (délai, annulation, mémoire, redémarrage)
- [x] 10-05-PLAN.md — Module geomcache : clé par contenu, segments immuables, lecture memmap, éviction, écriture concurrente
- [x] 10-06-PLAN.md — Choix canonique des doublons dans prepare, pool de rendu borné par la part de cœurs
- [x] 10-07-PLAN.md — Usage detect du cache : arbre reconstruit depuis le cache, réglages, compteurs, identité au bit près
- [x] 10-08-PLAN.md — Usage render du cache : maillages des conflits relus, PNG identiques, COMP-01, README du plugin
- [x] 10-09-PLAN.md — Règle fixe EXE-02 dans comparer.py (--cache), deux verdicts, avant la mesure
- [x] 10-10-PLAN.md — Banc parallele.py (vrai runner isolé) et règle fixe EXE-01, avant la mesure
- [x] 10-11-PLAN.md — Séries F, G, G2, sorties comparées, comparatif et décision du cache par usage
- [x] 10-12-PLAN.md — Défauts du cache fixés, scénarios P1/P2/P4, recommandation du nombre de tâches verrouillée, gate complet

### Phase 11: Chaîne à l'échelle et preuve sur jeu de référence
**Goal:** Sur le jeu lourd réel, toute la chaîne de post-traitement tient l'échelle, y compris avec des jobs en parallèle, et le gain est prouvé par un rapport comparatif avant/après sans casser n8n.
**Depends on:** Phase 10
**Requirements:** PERF-05, PERF-06, MES-03, COMP-01
**Success Criteria** (what must be TRUE):
  1. Un job de plusieurs milliers de sujets voit titres, références spatiales et écriture du BCF terminer sans qu'aucune de ces étapes soit la plus longue du post-traitement (mesuré).
  2. Sur le jeu CVC d'exécution d'environ 25 000 éléments, aucune paire n'échoue sous `memory_mb = 8192` et aucune n'atteint le délai de 3 600 s.
  3. Un rapport comparatif par étape, mesure de référence (avant optimisation) contre mesure finale sur ce même jeu, est consigné dans le dépôt.
  4. `clashes.json`, le résumé et le rappel restent lisibles par n8n et par le pipeline de coordination existant : seuls des champs sont ajoutés, tout changement documenté.
**Plans:** 7/7 plans complete

Plans:
- [x] 11-01-PLAN.md — Règles fixes de comparer.py avant toute mesure : --echelle (PERF-05), --preuve (PERF-06), --final (bilan MES-03)
- [x] 11-02-PLAN.md — sorties.py : contenu du BCF comparé par entrée et contrôle --contrat du pipeline
- [x] 11-03-PLAN.md — deskgate-bcf : gestionnaire XML partagé, empreinte de contenu figée avant le correctif
- [x] 11-04-PLAN.md — Compteur titles_spatial_s, compatibilité v0.1.0 imbriquée, contrat consommateur, section Compatibilité
- [x] 11-05-PLAN.md — campagne.py inventaire --source --toutes-paires (outillage des 18 paires)
- [x] 11-06-PLAN.md — Mesure finale sur les 4 paires (H2, H0, banc BCF), sorties, bilan contre la référence
- [x] 11-07-PLAN.md — Preuve PERF-06 sur le jeu de l'auteur (10 paires sur 3 maquettes, hors lots SAN, SPK et ELE)

### Phase 12: Gate, audits et publication 0.2.0
**Goal:** Le cycle est vérifié, audité et publié en version 0.2.0, avec retour arrière prévu et vérification sur la machine cible.
**Depends on:** Phase 11
**Requirements:** SOC-01, SOC-02, SOC-03, AUD-01, AUD-02, AUD-03, PUB-01, PUB-02, PUB-03, PUB-04, PUB-05
**Success Criteria** (what must be TRUE):
  1. Le gate du profil est vert sur toutes les cibles et les tests sont 100 % verts, sans test retiré ni ignoré sans décision datée.
  2. Le council et dev-senior ont tourné, aucun finding critique ou bloquant n'est ouvert, les findings reportés sont au backlog.
  3. La version 0.2.0 est bumpée avec un CHANGELOG issu des SUMMARY, un plan de retour arrière est écrit, le go de publication est daté, et le tag `v0.2.0` est posé et poussé.
  4. Sur la machine cible, le runner démarré par la tâche planifiée répond sur `/health` et un job `ifc.clash` réel passe de bout en bout depuis n8n (vérification 11a).
**Plans:** TBD

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 6. Mesure par étape | 0/7 | Complete    | 2026-12-14 |
| 7. BCF allégé, images jamais fatales et garde-fous | 0/? | Complete    | 2026-12-14 |
| 8. Triangulation unique et magasin de maillages | 6/7 | Complete    | 2026-12-14 |
| 9. Rendu rapide | 0/? | Complete    | 2026-12-15 |
| 10. Exécution parallèle et géométrie partagée | 12/12 | Complete    | 2026-12-15 |
| 11. Chaîne à l'échelle et preuve sur jeu de référence | 7/7 | Complete    | 2026-12-15 |
| 12. Gate, audits et publication 0.2.0 | 0/? | Not started | - |

## Backlog

### Phase 12.1: Corrections d'audit du cycle 2 : fichiers de contrôle hors du partage, images jamais fatales, anonymisation (INSERTED)

**Goal:** Plus aucun fichier de contrôle lu par un processus Deskgate ne vit dans un dossier que n8n peut écrire (input.json et fichiers de dialogue du plugin dans un dossier privé du runner, PNG et document de sujets sous garde, travail en lecture seule dans le compose) ; aucune erreur d'image ne fait échouer une tâche ifc.clash ni ne lui fait dépasser son échéance ; la documentation ne promet ni parallélisme mesuré ni stabilité de summary.timings ; aucun nom, chemin ni identifiant réel dans les fichiers suivis (audit du 2026-12-15 : SEC-013, TEN-005, TEN-006, XC-001, FIAB-04, FIAB-05, XC-003, TEST-003, PER-011, PER-012, SEC-012).
**Requirements**: TBD
**Depends on:** Phase 12
**Plans:** 8/8 plans complete

Plans:
- [x] 12.1-01-PLAN.md — Cœur : input.json dans un dossier de contrôle privé, échéance dans le contrat worker, nettoyage, purge, doctor, bancs du plugin avec --input
- [x] 12.1-02-PLAN.md — Plugin : fichiers de dialogue hors du partage, document de sujets validé, PNG écrits et supprimés sous garde
- [x] 12.1-03-PLAN.md — Images jamais fatales : budget borné par l'échéance, panne après reprise non fatale, snapshots_aborted, tests des replis
- [x] 12.1-04-PLAN.md — Compose en lecture seule, parallélisme expérimental et timings diagnostic
- [x] 12.1-05-PLAN.md — Anonymisation de tous les fichiers suivis (noms, chemins et identifiants réels), garde permanente
- [x] 12.1-06-PLAN.md — Gate complet du profil (7 commandes) et garde d'anonymat
- [x] 12.1-07-PLAN.md — Fermeture d'écart : dossier courant du worker hors du partage (SEC-015), racine de contrôle jonction refusée et purge filtrée (SEC-014), gate
- [x] 12.1-08-PLAN.md — Fermeture d'écart : serveur MCP stdio lancé dans le dossier de contrôle privé (SEC-016), doc et gate

### Phase 999.1: Rappel : source unique des etats, plafond 1 Mio unique, index des rappels dus (MNT-002, ARC-005, DON-002) (BACKLOG)

**Goal:** [Captured for future planning]
**Requirements:** TBD
**Plans:** 0 plans

Plans:
- [ ] TBD (promote with /gsd:review-backlog when ready)

### Phase 999.2: Base : retention et purge, sauvegarde avant migration (DON-001, DON-003) (BACKLOG)

**Goal:** [Captured for future planning]
**Note:** Revue 2026-10-27 : DON-001 en partie couvert par `deskgate purge` (v0.1.0, DS-SCAL-1) ; restent la purge des dossiers de tâche et la sauvegarde avant migration.
**Requirements:** TBD
**Plans:** 0 plans

Plans:
- [ ] TBD (promote with /gsd:review-backlog when ready)

### Phase 999.3: Installation et CI : contraintes du lock, versions des plugins, test obligatoire saute (LIV-002, LIV-004, TST-001) (BACKLOG)

**Goal:** [Captured for future planning]
**Note:** Revue 2026-10-27 : LIV-004 fermé en v0.1 (plugins bumpés en 0.1.0, ajoutés à `fichiers_version`).
**Requirements:** TBD
**Plans:** 0 plans

Plans:
- [ ] TBD (promote with /gsd:review-backlog when ready)

### Phase 999.4: Plugin BIM : decoupage de clash, typage, test IfcElement (MNT-001, MNT-003, MNT-005, MNT-009, ARC-003, TST-002) (BACKLOG)

**Goal:** [Captured for future planning]
**Requirements:** TBD
**Plans:** 0 plans

Plans:
- [ ] TBD (promote with /gsd:review-backlog when ready)

### Phase 999.5: Noyau : test AST, champ data, mcp_call, typage doctor, events.jsonl (ARC-002, ARC-004, MNT-006, MNT-008, FIA-004) (BACKLOG)

**Goal:** [Captured for future planning]
**Note:** Revue 2026-10-27 : ARC-004 fermé en v0.1 (`data` exposé dans le rappel et GET, DS-ARCH-1).
**Requirements:** TBD
**Plans:** 0 plans

Plans:
- [ ] TBD (promote with /gsd:review-backlog when ready)

### Phase 999.6: Docs et perimetre : ARCHITECTURE, ROADMAP et README, contrat bcf v1, hotes de rappel (PER-003, PER-004, PER-005, SEC-003) (BACKLOG)

**Goal:** [Captured for future planning]
**Note:** Revue 2026-10-27 : PER-003 et PER-004 fermés en v0.1 (`ARCHITECTURE.md` « État livré » et marquage cible, DS-MAINT-1).
**Requirements:** TBD
**Plans:** 0 plans

Plans:
- [ ] TBD (promote with /gsd:review-backlog when ready)

### Phase 999.7: Diagnostic et doc : refus d'init documente, sonde MSIX indeterminee, progression perdue sous verrou, racine C:\BIM en dur (LIVR-N2-003, FIAB-N2-001, PER-N2-001) (BACKLOG)

**Goal:** [Captured for future planning]
**Requirements:** TBD
**Plans:** 0 plans

Plans:
- [ ] TBD (promote with /gsd:review-backlog when ready)

### Phase 999.8: Suites certification senior : NaN dans params de POST /jobs, lien de clonage AGENTS.md:38, rappel de purge et dossiers de tache (DS2-1, DS2-3, DS-MAINT-2, DS2-4, DS-SCAL-2) (BACKLOG)

**Goal:** [Captured for future planning]
**Requirements:** TBD
**Plans:** 0 plans

Plans:
- [ ] TBD (promote with /gsd:review-backlog when ready)

### Phase 999.9: Verrou de doc lexical contournable : test_architecture_doc par mots-cles, a renforcer (DS3-3) (BACKLOG)

**Goal:** [Captured for future planning]
**Requirements:** TBD
**Plans:** 0 plans

Plans:
- [ ] TBD (promote with /gsd:review-backlog when ready)

### Phase 999.10: Suites re-certification D5 : purge qui charge tout le texte des candidats, verrou long pendant la purge, truncated metier ifc.clash non signale dans n8n/README (DS4-1, DS4-2, DS4-3) (BACKLOG)

**Goal:** [Captured for future planning]
**Requirements:** TBD
**Plans:** 0 plans

Plans:
- [ ] TBD (promote with /gsd:review-backlog when ready)

### Phase 999.11: Verrous SQLite au repos : 9 database is locked sans tache ni veille sous 0.1.0, sender recree, engine 1/5 ; cause a trouver (sqlite-verrou-repos, 11a v0.1.0) (BACKLOG)

**Goal:** [Captured for future planning]
**Requirements:** TBD
**Plans:** 0 plans

Plans:
- [ ] TBD (promote with /gsd:review-backlog when ready)

### Phase 999.12: Cache de géométrie : surcoût à froid inexpliqué, protocole à passages répétés (BACKLOG)

**Goal:** [Captured for future planning]
**Requirements:** TBD
**Plans:** 0 plans

Plans:
- [ ] TBD (promote with /gsd:review-backlog when ready)

### Phase 999.13: Dette du cycle 2 reportée au triage de l'audit du 2026-12-15 (BACKLOG)

**Goal:** [Captured for future planning] Source : audits/saas-council-2026-12-15.md. ARCH-001 découper clash.py (séquence d'orchestration unique, childproc typé, ClashSettings) APRÈS les tests de repli et une mesure de couverture en sous-processus (TEST-002 à TEST-006, XC-003) ; cache de géométrie à durcir ou retirer (SEC-007, SEC-008, DATA-001, TEN-007, TEST-004, MAINT-008) ; FIAB-01 si le parallélisme est gardé ; FIAB-03 pool de rendu ; MAINT-003 documentation du pipeline ; MAINT-004 pyright du plugin et du banc ; MAINT-005 à 007, MAINT-010, PER-014 (banc et code mort) ; AM-3 fenêtre entre contrôle et lecture des PNG dans deskgate-bcf.
**Requirements:** TBD
**Plans:** 0 plans

Plans:
- [ ] TBD (promote with /gsd:review-backlog when ready)

### Phase 999.14: Relecture dev-senior du cycle 2 : propositions non bloquantes (BACKLOG)

**Goal:** [Captured for future planning] Source : .arthemis/reports/dev-senior-2-1.md. P2-04 verrous SQLite au repos (lire avant BEGIN IMMEDIATE dans claim_due_callback, journaliser le mode journal effectif ; DS2-ARCH-1, item sqlite-verrou-repos) ; P2-05 GET /jobs/{id}/logs sans suivre de lien (DS2-ARCH-2) ; P2-06 module control.py et core/launch.py, purge après recréation de l'engine (DS2-ARCH-3, DS2-ARCH-4) ; P2-07 convert_params unique, core/exit_codes.py, ROLLBACK sur COMMIT en échec, docstrings ctypes (DS2-DUP-1, DS2-MAINT-5) ; DS2-PERF-1 attente bloquante de 7 s par conclusion ; DS2-SCAL-1 purge des dossiers de tâche ; DS2-SCAL-2 400/422 réessayés 24 h.
**Requirements:** TBD
**Plans:** 0 plans

Plans:
- [ ] TBD (promote with /gsd:review-backlog when ready)
