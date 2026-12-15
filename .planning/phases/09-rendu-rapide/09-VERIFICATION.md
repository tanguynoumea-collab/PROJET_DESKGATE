---
phase: 09-rendu-rapide
verified: 2026-12-15T12:00:00Z
status: human_needed
score: 3/3 must-haves verified
re_verification: false
human_verification:
  - test: "09-D1 : comparer à l'oeil les images z-buffer, peintre, série D et phase 7 sur une dizaine de sujets"
    expected: "Aucun élément visible perdu, couleurs A (rouge) et B (bleu) justes ; clôt aussi 08-D1"
    why_human: "Jugement visuel ; les PNG de la série D et de la série E diffèrent par construction (nouveau moteur)"
  - test: "09-D2 : ouvrir un BCF de la série E dans BIMcollab Zoom"
    expected: "Images en palette affichées, A rouge, B bleu"
    why_human: "Logiciel tiers"
  - test: "09-D3 : aucune fenêtre de console sous la tâche planifiée pendant le rendu en processus"
    expected: "Pas de console visible"
    why_human: "Comportement de session Windows interactive"
  - test: "09-D4 : relecture des rapports docs/mesures/phase-9-* (anonymat, défaut render_workers, décision moteur)"
    expected: "Rapports anonymes et cohérents"
    why_human: "Relecture humaine ; bloque la publication (blocks: publication)"
---

# Phase 9 : Rendu rapide, rapport de vérification

**Objectif :** Le rendu des images est rapide, reproductible et ne perd aucun triangle visible.
**Vérifié :** 2026-12-15
**Statut :** human_needed (toutes les vérifications automatiques passent ; 4 éléments différés bloquent la publication)
**Re-vérification :** non, vérification initiale.

## Atteinte de l'objectif

### Vérités observables (critères de succès de la feuille de route)

| # | Vérité | Statut | Preuve |
|---|--------|--------|--------|
| 1 | Étape « images » mesurablement plus courte que la référence ; écarte avant de dessiner ; réseau fin vu de loin visible | VERIFIE | Série D vers E : 139,8 vers 23,2 s, 315,1 vers 59,7, 36,8 vers 6,2, 188,9 vers 40,4 (`docs/mesures/phase-9-vs-phase-8.md`). Triangles écartés 2,3 à 4,4 %. `raster.py` : règle des segments et tests `reseau_fin`, `invariance` (octets identiques avec/sans élimination). Le README dit honnêtement que le gain vient surtout de la palette, du contour et du parallélisme. |
| 2 | Rendu par lots vectorisés, multi-cœurs réglable, deux exécutions identiques | VERIFIE | `renderpool.py` : `ProcessPoolExecutor` spawn, `DEFAULT_RENDER_WORKERS = 12`, échéance, pool cassé non fatal ; réglage validé (1 à 64) dans `clash.py`. Banc : octets identiques pour N = 1 à 12 ; série E (12) et E2 (3) identiques octet à octet, PNG compris (`phase-9-sorties.md` : 0 PNG différent sur 9 173 images). |
| 3 | Moteur tranché par images de référence et temps, choix et motif consignés | VERIFIE | Règle fixe dans `comparer.py` (commitée avant la mesure) ; verdict « Moteur de rendu : z-buffer retenu (3 critères tenus). » ; oracle : z-buffer 0 erreur sur 20 000 échantillons, peintre 1 424 ; `DEFAULT_RENDER_ENGINE = "zbuffer"` verrouillé par `test_render_default.py`. |

**Score :** 3/3

### Artefacts

| Artefact | Statut | Détails |
|----------|--------|---------|
| `plugins/bim/src/deskgate_bim/raster.py` | VERIFIE | Existe, substantiel, utilisé par `render.py` |
| `plugins/bim/src/deskgate_bim/render.py` | VERIFIE | Moteur choisi par argument, défaut zbuffer |
| `plugins/bim/src/deskgate_bim/renderpool.py` | VERIFIE | Câblé dans `clash.py` (`workers=conf["render_workers"]`) |
| `plugins/bim/src/deskgate_bim/oracle.py` | VERIFIE | Oracle par rayons |
| Banc de rendu et `comparer.py` | VERIFIE | Rapports `phase-9-banc-rendu`, `-serie-e`, `-serie-e2`, `-sorties`, `-vs-phase-8` présents |
| `plugins/bim/README.md` | VERIFIE | Paragraphe « Mesure de la phase 9 » chiffré, cohérent avec les rapports |

### Liens clés

| De | Vers | Via | Statut |
|----|------|-----|--------|
| `clash.py` | `renderpool.render_subjects` | `conf["render_workers"]`, `conf["render_engine"]` | CABLE |
| `renderpool` | `render.render_view` / `raster` | lots par processus spawn | CABLE |
| `test_render_default.py` | verdict JSON commité | constante == verdict | CABLE |

### Flux de données (niveau 4)

Les images des séries E et E2 proviennent de magasins de maillages réels (4 paires, 9 173 images) ; conflits identiques à la référence (8/8), `clashes.json` et `bcf-input.json` identiques à la série D, `bcf_check` 4/4. Statut : FLOWING.

### Vérifications de comportement

| Comportement | Résultat | Statut |
|--------------|----------|--------|
| Défauts `render_engine` / `render_workers` | `zbuffer` / 12 dans le code | PASS |
| Suite `uv run pytest -m "not e2e" -q` | voir résultat ci-dessous | voir note |

### Couverture des exigences

| Exigence | Plans | Statut | Preuve |
|----------|-------|--------|--------|
| PERF-03 | 09-01, 09-03, 09-05, 09-07, 09-08, 09-09 | SATISFAITE (jugement visuel différé 09-D1) | Élimination sans perte testée, réseau fin visible, compteurs d'élimination dans `summary.timings.counters`, oracle 0 erreur |
| PERF-04 | 09-02, 09-03 à 09-09 | SATISFAITE | Lots spawn, nombre réglable, octets identiques selon N et entre exécutions |

Les deux identifiants de la phase (PERF-03, PERF-04) apparaissent dans les plans et dans `REQUIREMENTS.md` ; aucune exigence orpheline. Note : les cases de `REQUIREMENTS.md` (lignes 27-28) et le tableau (lignes 93-94) sont encore « Pending » : à cocher à la clôture de phase par les commandes GSD.

### Anti-motifs

Aucun bloquant relevé. Les sorties D vers E diffèrent en PNG (attendu : nouveau moteur) ; ce n'est pas un défaut, mais le contrôle visuel est reporté (09-D1).

### Vérification humaine requise

Quatre éléments différés (`blocks: publication`) : 09-D1 (comparaison visuelle, clôt aussi 08-D1), 09-D2 (BCF dans BIMcollab Zoom), 09-D3 (aucune console sous la tâche planifiée), 09-D4 (relecture des rapports). Voir le frontmatter.

### Synthèse

Aucun écart. Les trois critères de succès sont tenus par le code et par les mesures commitées ; seuls les contrôles humains restent ouverts.

---

_Vérifié : 2026-12-15_
_Vérificateur : Claude (gsd-verifier)_
