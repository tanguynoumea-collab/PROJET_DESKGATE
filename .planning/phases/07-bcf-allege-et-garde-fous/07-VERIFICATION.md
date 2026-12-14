---
phase: 07-bcf-allege-et-garde-fous
verified: 2026-12-14T00:00:00Z
status: human_needed
score: 6/6 critères vérifiés par le code et la mesure (le volet visuel du critère 1 reste différé)
re_verification: non
human_verification:
  - test: "07-D1 : ouvrir un .bcf de la mesure intermédiaire dans BIMcollab Zoom et parcourir quelques sujets"
    expected: "Une seule image cadrée sur le conflit par sujet, A rouge, B bleu, aucun contexte gris"
    why_human: "Logiciel graphique tiers. Différable, bloque la publication. Proxy automatique : bcf_check vrai sur 8 BCF réels."
  - test: "07-D2 : relecture des rapports docs/mesures/phase-7-*.md"
    expected: "Chiffres et décisions des phases 8 et 9 cohérents et lisibles"
    why_human: "Relecture humaine. Différable, bloque la publication."
---

# Phase 7 : BCF allégé, images jamais fatales et garde-fous. Rapport de vérification

**Objectif :** chaque sujet du BCF porte une seule image centrée sur le conflit, sans contexte gris ; aucune erreur d'image ne fait échouer le job, le temps et le nombre d'images sont bornés, la mémoire est rendue dès qu'elle ne sert plus.
**Statut :** human_needed (tout le vérifiable par machine est conforme ; reste la recette visuelle Zoom et la relecture, différées, bloquantes pour la publication)

## Vérités observables (6 critères du ROADMAP)

| # | Critère | Statut | Preuve |
|---|---------|--------|--------|
| 1 | Une image par sujet, couleurs A et B, plus de point de vue « contexte », aucun contexte gris calculé | VÉRIFIÉ (volet Zoom : humain) | `context.py` supprimé, plus aucune occurrence `context_guids` dans `plugins/bim/src` ; contrat `bcf-write-v3` en trois copies (verrouillées par test d'égalité) qui refuse le contexte ; étape `context` absente des mesures ; `bcf_check` vrai sur 8 BCF réels (A `FFE53935`, B `FF1E88E5`) |
| 2 | Un sujet par conflit sans `group_radius` ; regroupement seulement si > 0 | VÉRIFIÉ | `params.py:59` `group_radius` défaut 0.0 ; série B : sujets = conflits (1114/2742/3690/1627) |
| 3 | Erreur d'image (MemoryError comprise) = sujet sans image + avertissement, job réussi | VÉRIFIÉ | `clash.py:324` `except Exception` (MemoryError en est une) : libère, écrit le BCF sans image ; `test_clash_snapshots.py` (erreur injectée par `snapshot_size` [0,0]), `test_snapshots.py` ; limite : la MemoryError réelle n'est pas injectable dans le job réel, prouvée au niveau module |
| 4 | Budget 1 200 s par défaut, plafond sans défaut, ordre pénétration puis GUID, avertissements | VÉRIFIÉ | `params.py:60-61` (`max_snapshots` None, `snapshot_budget_s` 1200) ; avertissements `snapshots_capped`, `snapshots_budget_exceeded`, `snapshots_unavailable` + `snapshots-skipped.json` ; `snapshots.py` + 27 tests. Fusible non déclenché en mesure réelle (0 paire) : couvert par tests à horloge injectée |
| 5 | Arbre et IFC libérés, mesure par étape | VÉRIFIÉ | étapes `release_detection` et `release_ifc` (`clash.py:175,187,441,259,404,510`), sonde weakref `test_release.py` ; mesure : `release_ifc` recule d'environ 417 Mio sur 4 paires, `release_detection` sans recul mesurable (-1 à 5 Mio), consigné et décision phase 8 |
| 6 | Mesure intermédiaire consignée, décide les phases 8 et 9 | VÉRIFIÉ | `docs/mesures/phase-7-{serie-a,serie-b,vs-v0.1.0}.{md,json}` ; conflits identiques 8/8 ; 8 runs ok sous 8 192 Mio / 3 600 s ; section « Décisions proposées pour les phases 8 et 9 » présente |

**Score : 6/6**

## Artefacts clés

| Artefact | Statut |
|----------|--------|
| `docs/contrats/bcf-write-v3.json` + 2 copies, `deskgate_bcf/writer.py`/`cli.py` | présents, câblés (v1 et v2 inchangés) |
| `plugins/bim/src/deskgate_bim/snapshots.py` | substantiel, câblé dans `clash._render_snapshots` |
| `bcfdoc.py`, `render.py` (`render_topic`), `clash.py` | v3, une image par sujet |
| `scripts/recette/bcf_check.py`, `scripts/bench/comparer.py`, `campagne.py` | présents, testés |
| `plugins/bim/tests/test_release.py`, `test_clash_snapshots.py`, `test_snapshots.py` | présents |

## Couverture des exigences

| Exigence | Plans | Statut | Preuve |
|----------|-------|--------|--------|
| BCF-01 | 07-01, 04, 05 | SATISFAITE (visuel Zoom différé) | image unique, bcf_check |
| BCF-02 | 07-01, 04, 05 | SATISFAITE (visuel Zoom différé) | contrat v3, plus de contexte |
| BCF-03 | 07-02, 07, 08 | SATISFAITE | défaut 0, série B |
| GARD-01 | 07-02, 06 | SATISFAITE | filet `except Exception` |
| GARD-02 | 07-02, 06, 08 | SATISFAITE | budget 1 200 s, avertissement |
| GARD-03 | 07-02, 06 | SATISFAITE | plafond, ordre stable |
| PERF-02 | 07-03, 07, 08 | SATISFAITE | étapes release, mesure 417 Mio |

Les 7 identifiants sont réclamés par les plans ; aucun orphelin.

## Anti-motifs

Aucun TODO ni stub bloquant relevé dans les fichiers modifiés. Les paramètres `context_radius` et `max_context` sont conservés comme obsolètes avec l'avertissement `params_obsolete` (volontaire, rétrocompatible). Aucun nom de client ni chemin de machine dans `docs/mesures/` (contrôle par grep).

## Écarts et points d'attention (non bloquants)

1. Les frontmatters des SUMMARY ont `requirements-completed: []` et `.planning/REQUIREMENTS.md` montre encore BCF-01..03, GARD-01..03 et PERF-02 en « Pending » / cases décochées : à cocher par la clôture de phase (outil GSD), pas par ce rapport.
2. `07-VALIDATION.md` : statut `draft`, cases de validation non cochées et colonnes de statut « pending » : à mettre à jour à la clôture.
3. GARD-01 sur MemoryError réelle : preuve indirecte (erreur d'image injectée + test de module).
4. Libération de la détection : sans effet mesurable (constat consigné, déjà converti en décision de la phase 8).

## Vérification humaine requise (différée, bloque la publication)

1. 07-D1 : ouverture d'un BCF dans BIMcollab Zoom (une image cadrée, A rouge, B bleu, pas de gris).
2. 07-D2 : relecture des rapports de mesure.

## Suite de tests

Voir le résultat de `uv run pytest -m "not e2e" -q` dans le message de retour.

---

_Vérifié : 2026-12-14_
_Vérificateur : Claude (gsd-verifier)_
