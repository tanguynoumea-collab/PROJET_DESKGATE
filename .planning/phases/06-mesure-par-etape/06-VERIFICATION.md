---
phase: 06-mesure-par-etape
verified: 2026-12-14T00:00:00Z
status: human_needed
score: 4/4 must-haves verified
human_verification:
  - test: "06-D1 : relire docs/mesures/reference-v0.1.0.md et .json (anonymat, conditions machine)"
    expected: "Aucun nom de projet, client, personne ou fichier ; mémoire libre et durées plausibles"
    why_human: "Jugement d'anonymat et de représentativité ; bloque la publication seulement, pas la phase suivante"
---

# Phase 6 : Mesure par étape, rapport de vérification

**Objectif :** Chaque job `ifc.clash` dit où partent le temps et la mémoire, étape par étape, pour que toute optimisation suivante soit décidée sur mesure.
**Statut :** human_needed (tout l'automatisable est vérifié ; reste la relecture 06-D1)
**Re-vérification :** non, vérification initiale.

## Réalisation de l'objectif

### Vérités observables

| # | Vérité (critère de la feuille de route) | Statut | Preuve |
|---|---|---|---|
| 1 | Le résumé liste la durée de chaque étape | VÉRIFIÉ | `clash.py` : `rec.stage(...)` sur open, tree_init, select_a/b, triangulate_a/b, detect, prepare, write_clashes, context, titles, bcf_doc, triangulate_conflicts, images, bcf_write, finalize ; `out["summary"]["timings"] = rec.summary()` (clash.py:495). Tests `test_clash_timings.py` verts. Le rapport de référence montre ces étapes pour 4 paires réelles. |
| 2 | Pic mémoire par étape ; champs ajoutés sans retirer ni renommer | VÉRIFIÉ | Colonnes « commit fin », « pic plugin », « pic exact/minorant » du rapport ; `timings` est la seule clé ajoutée. La preuve d'équivalence compare `summary` et `data` en n'autorisant que `timings` comme écart. |
| 3 | Banc de rejeu du post-traitement depuis `clashes.json` + IFC, coût d'écriture BCF par sujet mesuré | VÉRIFIÉ | `plugins/bim/tests/test_bench_replay.py` et `test_bench_bcf.py` verts. Rapport : section « Banc de rejeu » (étapes, médiane de 3 passes) et « Écriture du BCF » (N de 50 à 3200, ajustement linéaire b = 25,6 ms/sujet, profil à N = 400). |
| 4 | Référence sur le code de la phase 6 prouvé équivalent à v0.1.0, plafond relevé, toutes paires rejouables mesurées, les autres consignées | VÉRIFIÉ | Équivalence : `scripts/bench/equivalence_v010.py` exécuté, 4 cas `identique: true` (conflits, `bcf-input.json`, images, membres BCF, `data`, `summary` hors `timings` ; 06-05-SUMMARY et dossier hors dépôt `equivalence/`). Plafond du Job 24 576 Mio, délai 10 800 s. 4 paires mesurées sur 4, section « Paires non rejouables » : 0. |

**Score :** 4/4

### Artefacts

| Artefact | Rôle | Statut |
|---|---|---|
| `plugins/bim/src/deskgate_bim/stages.py` | Enregistreur d'étapes | présent, câblé dans `clash.py` |
| `plugins/bim/src/deskgate_bim/clash.py` | Étapes + `summary.timings` | câblé |
| `scripts/bench/*` (pilote, campagne, rapport, équivalence) | Bancs et campagne | testés (tests/proc, tests/fs) |
| `docs/mesures/reference-v0.1.0.md` / `.json` | Rapport anonymisé | présent, données réelles (non vide) |

### Comportement vérifié

| Commande | Résultat |
|---|---|
| `uv run pytest` (liste VALIDATION : stages, stages_windows, clash_timings, bench_replay, bench_bcf, bench_driver, bench_campagne, bench_rapport, mesures_anonymes, architecture) | 88 passés, 0 échec |
| `uv run ruff check .` | All checks passed |
| `uv run pyright` | 0 erreur, 0 avertissement |

### Couverture des exigences

| Exigence | Plans | Statut | Preuve |
|---|---|---|---|
| MES-01 (durée par étape) | 06-01 à 06-07 | SATISFAITE | Voir vérités 1 et 4. La case cochée tôt (après 06-01) est désormais réellement justifiée par le câblage de 06-04 et la mesure réelle de 06-07. |
| MES-02 (pic mémoire par étape) | 06-01 à 06-07 | SATISFAITE | Voir vérité 2. |

MES-03 appartient à la phase 11 (en attente), non attendue ici. Aucune exigence orpheline pour la phase 6.

### Anti-patterns

Aucun bloquant relevé. Contrôle d'anonymat : aucun terme de la liste d'interdits hors dépôt n'apparaît dans le `.md` ; une seule occurrence dans le `.json` est un mot générique français (faux positif). Aucun chemin `C:\BIM\depot` ni `C:\BIM\travail` dans le rapport commité ni dans ce fichier. (Les anciens PLAN de la phase les citent déjà sous forme générique ; sans nom de client.)

### Limites notées (non bloquantes)

- Le pic reste « minorant » pour la plupart des étapes courtes ; l'échantillonneur du plugin est aveugle pendant les appels longs de détection, compensé par le pic pilote (documenté dans « Limites » du rapport).
- Une seule passe par paire (médiane de 3 passes seulement pour le rejeu).
- Les 4 paires partagent les mêmes fichiers source (variations de sélection) ; la représentativité large relève de la phase 11.

## Vérification humaine requise

### 1. 06-D1 : relecture du rapport anonymisé

**Test :** lire `docs/mesures/reference-v0.1.0.md` et `.json`.
**Attendu :** aucune donnée nominative ; conditions machine (mémoire libre minimale 950 Mio au départ des mesures) jugées représentatives, sinon relancer la campagne.
**Pourquoi humain :** jugement d'anonymat. Bloque la publication uniquement ; elle n'empêche pas d'enchaîner sur la phase 7. À inscrire dans la file des tâches manuelles différées.

## Synthèse

Les quatre critères sont atteints dans le code et par des mesures réelles. L'unique reliquat est 06-D1, différé par conception.

---

_Vérifié : 2026-12-14_
_Vérificateur : Claude (gsd-verifier)_
