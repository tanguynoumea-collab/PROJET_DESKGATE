# Audit saas-team-council — Deskgate — 2026-12-15

Audit complet (`/saas-council`), cycle ARTHEMIS 2, milestone GSD v0.2 (« Optimisation du post-traitement
ifc.clash »), commit audité `6972a2d` (code identique à `e731d9b`, dernier gate vert). Périmètre prioritaire :
diff `v0.1.0..HEAD` (82 fichiers, +17 000 lignes). Arbre propre pendant tout l'audit, aucun agent en écriture :
les portes outillées citées sont valides. Aucun auditeur n'a écrit dans le dépôt (`git status --porcelain` vide
vérifié par chaque agent).

---

## 1. Carte d'identité de l'audit

**Écosystème détecté** : Python ≥ 3.11, workspace uv (`deskgate`, `plugins/bim` = `deskgate-bim`,
`plugins/bim/bcf` = `deskgate-bcf` GPL-3), FastAPI + Uvicorn, SQLite WAL (migrations `PRAGMA user_version`,
`SCHEMA_VERSION` 2 inchangé au cycle 2), httpx2, SDK `mcp`, Typer, numpy (plugin), pytest, pyright, ruff. CI
GitHub Actions `windows-latest` (Python 3.11 et 3.13). n8n épinglé 2.43.8 (tag + digest). Pas de front web.

**Six faits de contexte** (source : `.arthemis/state.json` › `extension.web_saas.contexte_saas`, corrigé par l'audit) :

| Fait | Valeur |
|---|---|
| Tenancy | Mono-tenant : un runner par PC, pas de multi-utilisateurs |
| Authentification | **Un seul** jeton Bearer haché, écoute 127.0.0.1, contrôle Host. Les « droits par plugin » sont une cible non livrée (TEN-008) |
| Données personnelles | Aucune collectée ; l'audit local contient chemins et paramètres |
| Facturation | Sans objet (open source MIT) |
| Environnements | Un seul : le PC local (runner natif + n8n dans Docker Desktop, partage monté en lecture-écriture sur `/data`) |
| Stade | v0.1.0 publiée, deux utilisateurs sur projets réels → catégories 6 et 7 **non** plafonnées ; v0.2.0 non publiée |

**Roster exécuté** : Tier 1 `saas-architecte`, `saas-mainteneur`, `saas-tests`, `saas-tenancy` · Tier 2
`saas-securite`, `saas-fiabilite`, `saas-donnees` · Tier 3 `saas-livraison`, `saas-pertinence` · transversal
`saas-sceptique` · cross-challenge (5 paires) · arbitrage : 3 juges indépendants en aveugle (4 questions).

**Non activés, avec raison** :
- `saas-perfcout` : pas de bundle client ni de coût par requête ; la performance du cycle est mesurée par les
  bancs (`docs/mesures/phase-*`).
- `saas-billing` : aucune dépendance de paiement.
- `saas-conformite` : aucune donnée personnelle dans le schéma (`jobs`, `callbacks`, `audit`).
- `saas-ia` : aucun SDK de modèle.
- `saas-seo` : aucune page publique (seule route non authentifiée : `GET /health`).

**Outillage Phase 1** (exécution éphémère, rien d'installé dans le projet) : `uv run ruff check|format --check`,
`uv run pyright` (et, hors gate, pyright avec l'environnement du plugin), tests ciblés et `pytest-cov` sur
sous-ensembles (sorties hors projet), `uvx pip-audit` sur l'export du lock, `uvx semgrep` (security-audit,
secrets, python), `uvx radon`, `uvx vulture`, `npx jscpd`, `uv lock --check`, `uv build` hors projet, `gh`
en lecture (CI, PR, visibilité du dépôt), sondes Python dans le répertoire temporaire de session (store sur bases
jetables, Job Object tué en plein rendu, jonction NTFS contre l'éviction du cache, indices de faces corrompus
dans IfcOpenShell, `pathlib`). gitleaks et osv-scanner absents (replis : motifs + semgrep, pip-audit).

---

## 2. Verdict et résumé exécutif

| Sévérité | Nombre (après sceptique, cross-challenge, arbitrage, dédoublonnage) |
|---|---|
| Bloquant | **0** |
| Majeur | **3** |
| Mineur | **35** |
| Info | **26** |

80 findings bruts (77 des auditeurs + 3 du cross-challenge) → 64 uniques (16 doublons fusionnés, XC-001 versé
dans TEN-006). Sceptique : 0 invalidé, 12 abaissés (15,6 %, sous le seuil de 60 %), mais **8 Majeurs sur 9
abaissés** — voir la question d'auto-surveillance. Arbitrage : 1 angle mort promu Majeur (SEC-013), LIV-001
rétabli Majeur (2 juges sur 3).

**Verdict : aucun Bloquant → rien n'interdit la publication 0.2.0 ; trois Majeurs à trier**, dont un ancien
(présent depuis v0.1.0) que le cycle 2 a étendu.

1. **SEC-013** — le cœur écrit dans le dossier de travail, sous le partage monté en écriture dans n8n, le fichier
   `input.json` qui dit au worker quel code importer (`entry`, `sys_path`). Qui écrit ce fichier au bon moment
   exécute du code dans la session Windows. Défaut présent depuis v0.1.0, non examiné au cycle 1 ; le cycle 2
   ajoute un second canal du même type (TEN-005, TEN-006). Pas Bloquant : n8n 2.x interdit par défaut l'accès
   disque aux workflows, il faut compromettre ou reconfigurer le conteneur (arbitrage 3/3 : Majeur).
2. **ARCH-001** — `clash.py` (422 → 1 472 lignes, indice de maintenabilité minimal) est devenu un carrefour ;
   la séquence d'orchestration est écrite trois fois ; le point d'audit 4 n'est pas tenu pour le plugin.
3. **LIV-001** — les environnements de plugins sont installés en éditable vers le clone : un `git pull` change le
   code de production sans gate ni redémarrage, et toutes les versions restent 0.1.0 (point d'audit 5).

**Fait établi par l'orchestrateur** (documentation n8n, Context7 `/n8n-io/n8n-docs`) : depuis n8n 2.0,
`N8N_RESTRICT_FILE_ACCESS_TO` vaut par défaut `~/.n8n-files` et le nœud Execute Command est bloqué ; le compose
du dépôt ne change ni l'un ni l'autre. Ce fait fixe la sévérité de SEC-013 et TEN-005 (précondition : conteneur
compromis ou reconfiguré) et ouvre l'angle mort AM-2.

**Question d'auto-surveillance du sceptique** (portée : les Majeurs, 8 sur 9 abaissés) : « l'audit a-t-il
sur-déclaré les Majeurs, ou est-ce moi qui abaisse trop ? » Ses motifs sont vérifiables : dans 6 cas sur 8, le
constat existait déjà en v0.1.0, anticipe la phase de publication planifiée (PUB-01 à 05), ou compte deux fois le
défaut de reprenabilité porté par ARCH-001. Les constats eux-mêmes ne sont pas contestés. L'arbitrage a confirmé
ses abaissements de TEN-005, FIAB-01 et MAINT-003, et infirmé celui de LIV-001.

**Angles morts remontés par le sceptique** (règle de remontée §9) :

| # | Localisation | Catégorie §5.2 visée | Sort | Re-vérification |
|---|---|---|---|---|
| AM-1 | `src/deskgate/engine.py:406-410`, `src/deskgate_sdk/run.py:101-109` (`input.json` exécutable dans le partage) | 5 si chemin d'écriture démontré, à défaut 2 | Rôle compétent (Sécurité) déjà passé → **arbitrage** : promu **SEC-013, Majeur** (3/3) | `/saas-council-role securite` |
| AM-2 | `n8n/README.md:59-60` (lire `/data/travail/<job_id>/data.json` et le BCF depuis n8n) | hors liste (fonctionnel) | Avec le défaut n8n 2.x établi ci-dessus, cette procédure documentée échoue si `N8N_RESTRICT_FILE_ACCESS_TO` n'est pas posé. Non rejoué sur une instance réelle. | `/saas-council-role livraison` (essai réel n8n 2.43.8) |
| AM-3 | `plugins/bim/bcf/src/deskgate_bcf/cli.py:28-44` puis `writer.py:172` (contrôle puis lecture des PNG) | 2 au plus | Fenêtre entre contrôle et lecture ; jonction substituée possible ; très faible en pratique | `/saas-council-role securite` |

**Points non vérifiés (audit aveugle)** :
- Capacité réelle d'un workflow n8n 2.43.8 à écrire dans `/data` (documentation lue, pas d'essai) ; création d'une
  jonction NTFS depuis le conteneur.
- Installation réelle des deux utilisateurs (`%LOCALAPPDATA%\Deskgate`, `runner.toml` : lecture interdite) :
  exposition réelle de LIV-001, valeur réelle de `max_parallel_jobs`.
- Tests sous Python 3.11 et 3.13 (numpy 2.4.6) : jamais exécutés pour le code du cycle (LIV-002).
- Couverture de `clash.py`, `detection.py`, `triangulate.py` et des workers du pool de rendu (sous-processus).
- Comportement de l'itérateur IfcOpenShell sous plafond mémoire (sévérité de DATA-001).
- Cause racine du verrou SQLite au repos (backlog 999.11).
- Secrets par entropie (gitleaks absent).

---

## 3. Plan de remédiation priorisé

Ordre : sévérité × tier × rayon d'impact, regroupé par module. Les corrections d'audit passent par une phase GSD
insérée (règle ARTHEMIS), jamais en quick. Plusieurs lignes sont des **décisions de l'auteur** avant toute
correction.

| Rang | Module | IDs | Action | Classe (§11.3) |
|---|---|---|---|---|
| 1 | `engine.py`, `jobspec.py`, `deskgate_sdk/run.py`, `clash.py`, `detection.py`, `render.py`, `renderpool.py`, `n8n/docker-compose.yml` | **SEC-013**, TEN-005, TEN-006 (+XC-001), AM-3 | Sortir les fichiers de contrôle (`input.json`, `detect-*.json`) du partage : dossier privé du runner hors montage, ou monter `travail` en lecture seule dans n8n (n8n n'y fait que lire). Valider le document de sujets avant le rendu ; `resolve().is_relative_to(out_dir)` à l'écriture et à la suppression des PNG. Tests d'altération. | sensible (frontière de sécurité, contrat d'installation) |
| 2 | Distribution : `AGENTS.md`, `README.md`, `CHANGELOG.md`, `pyproject.toml` ×3, `__init__.py` ×2, `doctor.py`, `ci.yml` | **LIV-001**, XC-002, LIV-005, LIV-002, LIV-003, LIV-004, LIV-007, LIV-006 | Plugins installés en non éditable depuis le tag ; `doctor` signale un plugin éditable et l'écart de version ; `__version__` par `importlib.metadata` ; CI 3.11/3.13 verte sur une PR avant le go (et 3.14 dans la matrice) ; procédure de mise à jour 0.2.0 (checkout du tag, resync des plugins, `group_radius`) ; plan de retour arrière PUB-05 ; feuille de route publique renumérotée ; `numpy>=2.4,<3` dans le plugin. | mécanique (doc, CI) + sensible (installation) |
| 3 | Décisions produit avant v0.2 (auteur) | SEC-012, PER-011, PER-012 (+FIAB-01), cache : SEC-007, SEC-008, DATA-001, TEN-007, TEST-004, MAINT-008, DATA-005 ; PER-016, PER-017, PER-018 | Anonymiser le code du run terrain dans les fichiers suivis **avant** la PR vers `main` (dépôt public) ; `summary.timings` : contrat ou diagnostic ; parallélisme : expérimental ou retiré ; cache de géométrie : durcir (bornes des indices, jonctions, défaut hors partage) ou retirer ; garder ou retirer `render_engine`, `detection_process=inline`, contrats `bcf-write` v1/v2. | décision produit |
| 4 | `clash.py`, `detection.py`, `renderpool.py` (images jamais fatales) | FIAB-04, FIAB-05, FIAB-03, TEST-003, XC-003, TEST-002, TEST-005 | Borner le budget d'images par l'échéance de la tâche ; `try` autour de `progress(93)` et de l'écriture du harvest ; isoler le lot fautif au rejeu et délai dur sur `fut.result` ; tests du repli global par monkeypatch et fichiers synthétiques (sans nouveau crochet de production) ; code distinct pour le repli global ; sonde du pool en régime de fenêtre glissante ; tests de `_fill`. | mécanique |
| 5 | Plugin `ifc.clash` (reprenabilité), ARCHITECTURE.md, pyright | **ARCH-001** (+MAINT-001), MAINT-002, ARCH-002, ARCH-003, MAINT-003, MAINT-004, ARCH-004 | **D'abord** les tests du rang 4 et une mesure de couverture en sous-processus (TEST-006), **ensuite** : séquence d'orchestration unique, protocole d'enfant typé (`childproc.py`), `ClashSettings` validé une fois ; section « Processus d'une tâche ifc.clash » et corrections d'ARCHITECTURE.md ; pyright par environnement de plugin et sur `scripts/bench`. | conception |
| 6 | Cœur (parallélisme), si l'option est gardée | FIAB-01 | Transmettre `_running` et `_unsettled` au nouvel engine ; `recover_interrupted` avec identifiants à ne pas interrompre. | conception |
| 7 | Banc et nettoyage | MAINT-005, MAINT-006, MAINT-007, MAINT-010, PER-014, TEST-006 | Règles de `comparer.py` en modules ; `scripts/bench/_commun.py` ; compteur de disjoncteur unique ; code mort ; retirer `equivalence_v010.py` ; mesure de couverture périodique. | mécanique |

Infos : aucune action requise ; à relire au triage pour les décisions produit (TEN-008 fait de contexte, ARCH-008
précédent d'érosion, SEC-010 dépendance à rafraîchir, DATA-002 croissance de `summary`).

---

## 4. Findings détaillés

Format §8 condensé. Statuts : « validé » = validé par le sceptique ; « abaissé » = abaissé par le sceptique ;
« arbitré » = tranché par le council d'arbitrage ; « XC » = complété par le cross-challenge.

### Majeurs

```
ID            : SEC-013   (angle mort AM-1, promu par arbitrage 3/3)
Sévérité      : Majeur
Rôle émetteur : saas-sceptique (angle mort) ; qualifié par l'arbitrage (Sécurité, Tenancy)
Localisation  : src/deskgate/engine.py:406-410 ; src/deskgate_sdk/run.py:101-109 ; n8n/docker-compose.yml:50 ; src/deskgate/core/config.py:260-261
Preuve        : CITATION engine.py:406-410 (écriture de input.json : entry, sys_path, params, work_dir dans le dossier de la tâche) ;
                run.py:101-109 (sys.path.insert puis importlib.import_module(entry)) ; compose:50 (partage monté sur /data sans :ro) ;
                config.py:260-261 (work_root par défaut sous la première racine autorisée, donc sous le partage)
Constat       : Le canal de contrôle du worker est un fichier exécutable posé dans un dossier que le conteneur n8n peut écrire.
                Qui le remplace au bon moment fait importer son code dans la session Windows, hors de toute validation allowed_roots.
                Présent depuis v0.1.0 (engine.py:367-373 au tag) ; SEC-004 du cycle 1 a qualifié le partage en général sans examiner ce fichier.
Rayon d'impact: un utilisateur (la session Windows du PC)
Impact        : La frontière « conteneur n8n → session Windows », raison d'être de Deskgate, repose sur le seul défaut de n8n
                (accès disque restreint) ; un conteneur compromis ou reconfiguré exécute du code hôte.
Recommandation: Fichiers de contrôle dans un dossier privé du runner hors montage ; ou montage de travail en :ro dans n8n (n8n n'y fait que lire).
                Couvre aussi TEN-005 et TEN-006.
Applicabilité : Pas un réflexe multi-tenant : c'est la seule frontière d'autorisation du produit (règle 4, point d'audit 2).
                Pas Bloquant : aucun chemin d'entrée démontré (n8n 2.x : N8N_RESTRICT_FILE_ACCESS_TO=~/.n8n-files par défaut).
Statut challenge : arbitré (3/3 Majeur)
```

```
ID            : ARCH-001   (absorbe MAINT-001 et la part « séquence écrite deux fois » de MAINT-002 ; aggrave MNT-001 du cycle 1)
Sévérité      : Majeur
Rôle émetteur : saas-architecte (Tier 1), saas-mainteneur (Tier 1)
Localisation  : plugins/bim/src/deskgate_bim/clash.py (module entier) ; detection.py:21, :88, :95, :145, :168
Preuve        : OUTIL radon mi clash.py A (20,55) → C (0,00) ; cc render_phase D(25), read_settings D(23), detect_phase D(23) ;
                wc 422 → 1 472 lignes ; churn du cycle 16 commits ; 32 fonctions sur 55 sans docstring ; finish à 12 paramètres.
                CITATION read_settings appelée 5 fois (clash.py:698, :914, :966, :1461, detection.py:92) ; detection.py:88 clash._Progress,
                :95 clash._warner, :168 clash._plan.
Constat       : clash.py porte réglages, adaptateur de cache, sous-classe d'ifcclash, détection, triangulation, rendu, BCF, finalisation
                et protocole avec l'enfant. La séquence « détecter → document → maillages → images → BCF → finish » est écrite trois fois
                (_run_inline, _run_child, detection.main) ; l'enfant importe des symboles privés du parent.
Rayon d'impact: mainteneurs et contributeurs du plugin (aucun utilisateur directement)
Impact        : Ajouter une étape impose de toucher trois endroits dont un dans un autre processus ; point d'audit 4 non tenu pour le plugin.
Recommandation: D'abord des tests sur les replis et une mesure de couverture en sous-processus (TEST-003, TEST-006), puis une séquence
                unique paramétrée par la stratégie de détection, clasher.py, settings.py (ClashSettings), childproc.py typé.
Applicabilité : Défaut structurel mesuré sur le point chaud réel du dépôt ; plafonné à Majeur (hors §5.2).
Statut challenge : validé
```

```
ID            : LIV-001
Sévérité      : Majeur
Rôle émetteur : saas-livraison (Tier 3)
Localisation  : AGENTS.md:105-111, :132-135
Preuve        : CITATION AGENTS.md:132-134 (plugins installés en mode éditable, « pris au prochain job, sans redémarrage ») ;
                OUTIL .pth produit par la même commande → pointe vers plugins/bim/src du clone ; versions 0.1.0 partout (XC-002) ;
                gh run list : aucune CI sur la branche du cycle (LIV-002).
Constat       : Le code de plugin exécuté en production est l'arbre de travail du clone, pas une version installée. Un git pull ou un
                checkout change la production sans gate ni redémarrage ; rien n'indique quel code a tourné.
Rayon d'impact: un utilisateur (chaque PC dont le clone sert aussi au développement ; les deux utilisateurs suivent AGENTS.md)
Impact        : Mise à jour et retour arrière du plugin liés à l'état git ; un dépannage ou une recette ne sont pas attribuables.
Recommandation: `uv sync --locked --package … --no-editable` depuis un checkout du tag (ou un worktree de production figé) ; `doctor` signale
                un plugin éditable ; procédure « Mettre à jour » à resync obligatoire.
Applicabilité : Mode d'installation propre à ce dépôt ; point d'audit 5 (installation reproductible). Exposition réelle non vérifiée.
Statut challenge : abaissé par le sceptique, rétabli Majeur par arbitrage (2/3)
```

### Mineurs

| ID | Rôle | Localisation | Constat (preuve) | Recommandation | Statut |
|---|---|---|---|---|---|
| TEN-005 | tenancy | clash.py:1359-1381, detection.py:21,66-68,91 | `detect-input.json` (chemins IFC validés, réglages) écrit dans le partage, relu ~0,9 s plus tard par l'enfant sans revalidation (fenêtre mesurée phase-10) | Avec SEC-013 : canal privé ou empreinte vérifiée ; test d'altération | arbitré 3/3 Mineur |
| TEN-006 (+XC-001) | tenancy, XC | clash.py:1384, :1415-1421 ; render.py:176-177 ; renderpool.py:411-412 | En mode enfant, le document de sujets relu du partage nomme, écrit et supprime des PNG avant toute validation (sonde pathlib : absolu, UNC, `..\` sortent de `out_dir`) ; `writer.py:172` est, lui, gardé par `cli.py:28-45` | Valider le document contre le schéma v3 avant le rendu ; contrôle d'inclusion | validé, XC |
| ARCH-002 | architecte | clash.py:1188-1196, :1313-1326 ; detection.py:28-56, :149-182 | Protocole worker↔enfant en dicts implicites, `schema: 1` jamais vérifié ; ChildCtx hors `test_sdk_contract` | `childproc.py` typé, refus d'un schéma inconnu | validé |
| ARCH-003 | architecte | clash.py:499-579, :490, :696, :1083 | Pas de schéma unique des réglages ; 5 clés lues sans validation ; crochets de panne dans le contrat | `ClashSettings(extra="forbid")` | validé |
| ARCH-004 | architecte | engine.py:85, :393-395 ; renderpool.py:41-50 | `DESKGATE_CPU_SHARE` hors contrat versionné et hors ctx du SDK | Champ du contrat + `ctx.cpu_share` | validé |
| MAINT-002 | mainteneur | clash.py:1144-1185, :1350-1436 | Deux chemins d'orchestration maintenus (part séquence → ARCH-001, part protocole → ARCH-002) | Voir ARCH-001/002 | abaissé (double compte) |
| MAINT-003 (+ARCH-005, MAINT-009) | mainteneur | ARCHITECTURE.md:12-38, :115, :144, :168-170, §11-§12 | « Une tâche à la fois (v0.1) » alors que le parallélisme est livré ; modèle de processus non décrit ; arbre §12 faux ; README plugin:168-212 en partie | Section « Processus d'une tâche ifc.clash », corrections, références vérifiées par test | arbitré 2/3 Mineur |
| MAINT-004 (+ARCH-006) | mainteneur | pyproject.toml:45-46 ; ci.yml:16 | Plugin et banc hors pyright (2 417 → 12 451 lignes) ; 10 erreurs plugin, 15 banc hors gate | Pyright par environnement de plugin + `scripts/bench` | abaissé (préexistant) |
| MAINT-005 | mainteneur | comparer.py:1023-1353, :1389-1532 | `render_md` F(55) 330 l., `main` F(56) : règles de phase empilées | Un module par règle | validé |
| MAINT-006 | mainteneur | scripts/bench/*.py | Chargeur d'anonymat recopié 5 à 6 fois ; identifiants français (règle CLAUDE.md) | `scripts/bench/_commun.py` | validé |
| MAINT-007 | mainteneur | snapshots.py:105-224 ; renderpool.py:101-145, :298-328 | Règle du disjoncteur écrite 3 fois, paramétrage divergent | Compteur partagé | validé |
| MAINT-008 (+PER-013) | mainteneur | geomcache.py:29-103 ; meshstore.py:26-66 | Formats disque jumeaux ; cache désactivé mais câblé dans le chemin chaud (~1 150 l. code + tests) | Factoriser ; adaptateur unique ; échéance de retrait | validé |
| MAINT-010 (+PER-021) | mainteneur | renderpool.py:331, :335 ; raster.py:26 ; oracle.py:17 | Code mort (`generations`, `PALETTE_SIZE`, `SIDE_BACKGROUND`) | Retirer | validé |
| TEST-002 | tests | renderpool.py:388-389 ; render_pool_probe.py:29 | Fenêtre glissante du pool jamais exercée (N=14) | Sonde N ≥ 60, workers=2 | validé |
| TEST-003 | tests | clash.py:810-820, :1309-1347 | Repli global « image jamais fatale » non testé (branches `h["error"]` et `except`) | Monkeypatch + harvest synthétique (XC) | validé, XC |
| TEST-004 | tests | geomcache.py:259-298 | Gardes de structure du cache non testées (87 %) | Test paramétré par garde | validé |
| TEST-005 | tests | engine.py:265-270 | Branches de `_fill` (tête annulée, garde anti-boucle `last_refused`) non couvertes | Deux tests FakeLauncher | validé |
| TEST-006 | tests | clash.py, detection.py, triangulate.py, renderpool workers | Couverture inconnue (code BIM ×3,7) ; aggrave TST-003 | Mesure périodique en sous-processus | validé |
| SEC-007 | sécurité | geomcache.py:286-291 ; clash.py:356-386 | Indices de faces du cache passés au C++ sans bornes (sonde : exit 139, lecture hors tampon) | Bornes `start ≥ 0`, `0 ≤ faces < v_count` | validé |
| SEC-008 | sécurité | geomcache.py:381-392 | L'éviction suit les jonctions (sonde : `tmp-*` supprimé hors cache) ; règle 4 | Ignorer les points de réanalyse ; test jonction | validé |
| FIAB-01 (+DATA-004) | fiabilité | engine.py:686-691, :743-749 ; supervisor.py:14-16 | Avec N > 1, la mort du thread engine tue toutes les tâches en cours, verdicts en mémoire perdus (un état terminal et un rappel conservés) | Transmettre `_running`/`_unsettled` au nouvel engine | arbitré 3/3 Mineur |
| FIAB-03 | fiabilité | renderpool.py:376-407 | Lot fautif rejoué en tête du second pool ; `fut.result()` sans délai | Isoler le lot ; délai dur | validé |
| FIAB-04 | fiabilité | params.py:61 ; clash.py:1417-1422 ; engine.py:399-408 | Budget d'images (1 200 s) indépendant de l'échéance de la tâche ; BCF écrit après → délai dépassé sans livrable | Transmettre l'échéance, borner le budget | validé, XC |
| FIAB-05 (+DATA-007) | fiabilité | detection.py:118-127, :182 | Une exception après le point de reprise réécrit un résultat ok en échec (incohérent avec la mort de l'enfant, qui livre le BCF) | `try` autour de `progress` et du harvest | validé, XC |
| DATA-001 (+FIAB-02) | données | clash.py:327-333 ; triangulate.py:150-160 ; geomcache.py:189-199 | Élément non rendu par l'itérateur inscrit durablement « sans géométrie » ; départage des segments aléatoire | Ne pas cacher les négatifs ; départage déterministe | validé |
| LIV-002 | livraison | ci.yml:2, :8 | CI jamais déclenchée au cycle 2 (gh : dernier run 2026-10-27, aucune PR) ; gate local en 3.14 hors matrice | PR et CI verte 3.11/3.13 avant le go ; 3.14 dans la matrice | abaissé (processus), XC |
| LIV-003 (+ARCH-010) | livraison | AGENTS.md:180-187 ; README.md:14-19 ; CHANGELOG.md | Procédure de mise à jour sans checkout du tag ni resync des plugins ; défaut `group_radius` 2,0 → 0 absent du CHANGELOG | Procédure 0.2.0 ; section « Changement de comportement » | abaissé (relève de PUB) |
| LIV-004 (+DATA-003) | livraison | config.py:64, :213 | Retour 0.2 → 0.1.0 : base compatible, `runner.toml` avec `[execution]` refusé, workflows avec `max_snapshots`/`snapshot_budget_s` en `invalid_params` | Plan de retour arrière PUB-05 détaillé | validé |
| LIV-005 | livraison | deskgate_bim/__init__.py:11 ; deskgate_bcf/__init__.py:4 | `__version__` en dur hors `fichiers_version` | `importlib.metadata` | validé |
| LIV-006 (+ARCH-007) | livraison | plugins/bim/pyproject.toml:8 | numpy importé par 7 modules, non déclaré (transitif d'ifcopenshell) ; aggrave PER-008 | `numpy>=2.4,<3` | validé |
| LIV-007 | livraison | README.md:9, :13 ; AGENTS.md:100-103 ; ROADMAP.md:46-64 | La doc promet pour « v0.2 » des fonctions non livrées (`cli`, `plugin add`, coffre) | Renuméroter la feuille de route publique | validé |
| PER-011 | pertinence | plugins/bim/README.md:134-156, :264 ; stages.py:236 | `summary.timings` deviendra un contrat à la publication (« aucun champ retiré ») | Décider : diagnostic sans garantie, réglage, ou contrat | validé |
| PER-012 | pertinence | engine.py:252-265 ; admission.py ; phase-10-parallele.md | Parallélisme livré, jamais mesuré au-delà de 1, sans consommateur | Marquer expérimental ou retirer avant v0.2 | validé |
| PER-014 | pertinence | scripts/bench/equivalence_v010.py | Script obsolète déclaré, sans appelant ni test | Retirer avec sa section | validé |
| XC-002 | cross-challenge | pyproject.toml ×3 ; __init__.py ; doctor.py | Versions 0.1.0 partout sur la branche ; avec des plugins éditables, rien ne dit quel code a tourné | Bump ; `plugin_version` et `contract` dans summary ; `doctor` | XC |

### Info

| ID | Rôle | Localisation | Observation | Statut |
|---|---|---|---|---|
| TEN-007 (+SEC-009, ARCH-011) | tenancy | geomcache.py:76-77 ; clash.py:550-556 | Cache par défaut sous le partage, persistant, relu sans contrôle de contenu ; docstring de `read_settings` fausse | validé |
| TEN-008 | tenancy | middleware.py:44-68 ; config.py:209 | Un seul jeton ; « droits par plugin » non livrés ; test « jeton sans droit » sans objet | validé |
| ARCH-008 | architecte | doctor.py:87-111 ; test_import_boundaries.py:87 | Liste blanche ctypes élargie à `doctor.py` | abaissé |
| ARCH-009 (+PER-019) | architecte | store.py:364-369 ; engine.py:212-215 | `claim_next`, `running_job_id` : appelants de test seulement | validé |
| ARCH-012 | architecte | scripts/bench/* ; replay_post.py:101 | Le banc dépend d'API internes du cœur et d'un privé du plugin | validé |
| ARCH-013 | architecte | admission.py ; store.py:394-409 ; jobobject.py:163-165 | Constat positif : frontières tenues, PER-001 et SEC-001 du cycle 1 résolus | validé |
| MAINT-011 | mainteneur | jobobject.py:25-74 ↔ stages.py:39-91 | Duplication ctypes voulue sans test d'égalité des `_fields_` | validé |
| MAINT-012 | mainteneur | admission.py ; engine.py | Constat positif : évolution du cœur vers N tâches minimale et lisible | validé |
| TEST-001 | tests | renderpool.py:37 ; test_render_pool.py:96-139 | Arrêt au délai du pool non testé en propre (sonde : aucun survivant ; pool prouvé dans le Job) | abaissé |
| TEST-007 | tests | test_engine_tick.py:403 ; test_clash_cache.py:116 | Assertions en disjonction ; sondes qui renvoient des booléens | validé |
| TEST-008 | tests | engine.py:393-395 ↔ renderpool.py:44-59 | Part de cœurs jamais testée de bout en bout | validé |
| SEC-010 | sécurité | uv.lock (opentelemetry-api 1.45.1) | CVE ReDoS, chemin non démontré, déjà en v0.1.0 | validé |
| SEC-011 | sécurité | detection.py:126 ; clash.py:1398-1400 | Message d'exception brut dans `error_message` (prolonge SEC-006) | validé |
| SEC-012 | sécurité, XC | fichiers suivis de `.planning/` et `.arthemis/` | Le code du run terrain du testeur figure 22 fois dans 12 fichiers suivis d'une branche poussée d'un dépôt **public** ; absent de `main` | validé, XC — décision de l'auteur avant la PR |
| DATA-002 | données | clash.py:1471 ; store.py:709-711 | ~8 Ko de `timings` par tâche, non purgeables | abaissé |
| DATA-005 (+FIAB-06) | données | geomcache.py:32 ; config.py:122 | `RECENT_S` 4 h < `timeout_max` 12 h ; protection réelle par verrouillage Windows | validé |
| DATA-006 | données | clash.py:1189-1216 ; detection.py:100-127 | Six `detect-*.json` par tâche, dossiers jamais purgés (999.2) | validé |
| LIV-008 | livraison | ci.yml:11-12 | Version d'uv non épinglée en CI | validé |
| LIV-009 | livraison | runner.example.toml:52-101 | Gabarit juste ; renvoi aux réglages du plugin à ajouter | validé |
| PER-015 | pertinence | scripts/bench, plugins/bim/bench | Banc plus lourd que le cœur ; verdicts de phase figés | abaissé |
| PER-016 | pertinence | render.py:25, :70-82 | Moteur « peintre » exposé en réglage public | validé |
| PER-017 | pertinence | clash.py:44-48 ; test_contrat_consommateur.py:168 | `detection_process=inline` reste public ; le test de contrat l'utilise | validé |
| PER-018 | pertinence | deskgate_bcf/cli.py:17 | Contrats `bcf-write` v1 et v2 sans producteur dans HEAD | validé |
| PER-020 | pertinence | deskgate_bim/oracle.py | Module de vérification livré dans le paquet installé | validé |
| PER-022 | pertinence | clash.py:45, :513-543 ; README:106-107 | Crochets de panne dans le tableau public des réglages | validé |
| XC-003 | cross-challenge | clash.py:729, :1235 | Même avertissement pour une image ratée et pour le repli global | XC |

---

## Annexe — Écartés et ajustements

Aucun finding invalidé par le sceptique. Ajustements de périmètre :
- **TEN-006** : la partie `deskgate_bcf/writer.py:172` est écartée (gardée par `cli.py:28-45` et `uuid.UUID`, `writer.py:168`) ;
  seuls `render.py:176` et `renderpool.py:411` en mode enfant sont retenus.
- **Contradiction TEN-006 / Sécurité** : non contradictoires — producteur sûr (`uuid5`, `grouping.py:109`), consommateur exposé
  après l'aller-retour par le partage.
- **Fusions** (tête ⊃ absorbés) : ARCH-001 ⊃ MAINT-001 (+ part MAINT-002) ; ARCH-002 ⊃ part MAINT-002 ; MAINT-003 ⊃ ARCH-005,
  MAINT-009 (+ part ARCH-004) ; MAINT-004 ⊃ ARCH-006 ; LIV-006 ⊃ ARCH-007 ; DATA-001 ⊃ FIAB-02 ; DATA-005 ⊃ FIAB-06 ;
  FIAB-05 ⊃ DATA-007 ; LIV-004 ⊃ DATA-003 ; FIAB-01 ⊃ DATA-004 ; MAINT-010 ⊃ PER-021 ; ARCH-009 ⊃ PER-019 ;
  TEN-007 ⊃ SEC-009, ARCH-011 ; MAINT-008 ⊃ PER-013 ; LIV-003 ⊃ ARCH-010 ; TEN-006 ⊃ XC-001.
- **Arbitrage** (3 juges en aveugle) : Q1a `input.json` Majeur 3/3 (→ SEC-013) ; Q1b `detect-*.json` Mineur 3/3 (TEN-005) ;
  Q2 mort de l'engine à N > 1 Mineur 3/3 (FIAB-01) ; Q3 plugins éditables Majeur 2/3 (LIV-001) ; Q4 documentation du pipeline
  Mineur 2/3 (MAINT-003).

## Suivi des findings du cycle 1

Aggravés : MNT-001 (→ ARCH-001), ARC-003/MNT-004 (→ MAINT-004), TST-003 (→ TEST-006), PER-008 (→ LIV-006), DON-001
(→ DATA-002), FIA-001/DON-004 (→ FIAB-01, si N > 1), SEC-004 (→ SEC-013, TEN-005, TEN-007). Résolus : PER-001
(`required_files`), SEC-001 (`convert_mcp_arguments`, engine.py:337). Inchangés : MNT-005, MNT-006, MNT-008, TEN-001,
TEN-002, LIV-002 (c1), DON-002, ARC-007.
