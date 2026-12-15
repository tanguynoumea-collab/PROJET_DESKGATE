---
phase: 11-chaine-a-l-echelle-et-preuve-sur-jeu-de-reference
verified: 2026-12-15T00:00:00Z
status: human_needed
score: 4/4 must-haves verified (SC2 sur le jeu de l'auteur seulement, portée réduite décidée le 15/12)
human_verification:
  - test: "11-D1 : relire les rapports docs/mesures/phase-11-final.md et phase-11-preuve-auteur.md"
    expected: "Les verdicts et la portée (cas B) sont acceptés avant publication"
    why_human: "Lecture éditoriale du rapport ; bloque la publication (phase 12)"
  - test: "11-D2 : mesurer les lots SAN, SPK, ELE et le parallélisme chez le testeur"
    expected: "Aucune paire en échec sous 8192 Mio / 3600 s sur les 18 paires"
    why_human: "Fichiers du testeur indisponibles ; ne bloque rien"
---

# Phase 11 : rapport de vérification

**But :** toute la chaîne de post-traitement tient l'échelle, le gain est prouvé par un rapport avant/après, n8n n'est pas cassé.
**Statut :** human_needed. **Re-vérification :** non.

## Vérités observables

| # | Vérité (critère de succès) | Statut | Preuve |
|---|---|---|---|
| 1 | Titres, références spatiales, BCF jamais l'étape la plus longue (milliers de sujets) | VERIFIE | phase-11-final.md : « Échelle PERF-05 (serie-h0) : tenu », 2 paires d'au moins 2 000 sujets, étape la plus longue triangulate_conflicts, exposant du banc BCF 0,92 |
| 2 | Aucune paire n'échoue sous 8192 Mio ni n'atteint 3600 s | VERIFIE, portée réduite | final : 4 paires, pic 6224 Mio, 342 s max (h0), 6214 Mio / 296 s (h2). preuve-auteur : 10 paires sur 3 maquettes, pic 6227 Mio, 427 s. Conflits identiques à la référence (8/8 et 10/10). Pas les 18 paires du testeur ; SAN/SPK/ELE non couverts ; valable pour max_parallel_jobs = 1 |
| 3 | Rapport comparatif par étape référence/finale dans le dépôt | VERIFIE | phase-11-final.md/.json (avant 172a558ec6, plafond 24576 / 10800 s, contre 3a2225337e, 8192 / 3600 s), par étape et par paire ; MES-03 |
| 4 | clashes.json, résumé et rappel lisibles par n8n, seuls des champs ajoutés | VERIFIE | plugins/bim/README.md section « Compatibilité v0.1.0 → v0.2 » (tableau des changements) ; test_contrat_consommateur.py, test_compat_v010 (test_clash_timings.py), test_codes_avertissement_v010_documentes ; rapport phase-11-contrat-auteur : contrat respecté (10 paires) |

Score : 4/4. Réserve sur la vérité 2 : preuve sur le jeu de l'auteur, pas sur le jeu du testeur.

## Artefacts

| Artefact | Statut |
|---|---|
| docs/mesures/phase-11-{final,preuve-auteur,jeu-auteur,contrat-auteur,sorties,serie-h0,serie-h2}.md/.json | présents, générés, anonymisés (aucun chemin client vu dans les extraits lus) |
| scripts/bench (campagne, comparer, sorties, rapport) et tests tests/fs | présents, tests verts |
| plugins/bim/bcf (écrivain XML partagé) et empreintes figées V1, V2, V3, V3_20 dans test_bcf_v3.py | présents, tests verts |
| Compteur titles_spatial_s dans clash.py | présent, testé |

## Vérification ponctuelle

`uv run pytest` sur les 6 jeux ciblés (bench campagne/comparer/sorties/rapport, mesures anonymes, contrat consommateur, bcf/tests) : **241 passés, 0 échec** (81 s). Suite complète non relancée (dernier run : 1591 passés / 2 ignorés).

## Exigences

| Exigence | Statut |
|---|---|
| PERF-05 | SATISFAITE (cochée) |
| MES-03 | SATISFAITE (cochée) |
| COMP-01 | SATISFAITE (cochée) |
| PERF-06 | SATISFAITE sur le jeu de l'auteur (cas B), à cocher ; REQUIREMENTS.md : encore `[ ]` / Pending (l'orchestrateur doit le cocher) ; portée à inscrire en clair |

Aucune exigence orpheline.

## Points d'attention (non bloquants)

- Dans phase-11-preuve-auteur.md, les colonnes « avant » et « jeu-auteur » sont identiques : la comparaison est faite du jeu contre lui-même, la preuve est donc un verdict absolu (seuils), pas un gain mesuré sur ces 10 paires. Le gain avant/après vient de phase-11-final.md (4 paires).
- Parallélisme non rejoué (max_parallel_jobs = 1), consigné dans les rapports. Le but de phase mentionne « y compris avec des jobs en parallèle » : couvert seulement par la phase 10.
- Pas d'anti-patron bloquant relevé ; pas de TODO exploré en profondeur.

## Humain requis

1. 11-D1 : relire les rapports ; bloque la publication.
2. 11-D2 : mesure chez le testeur (SAN/SPK/ELE, 18 paires, parallélisme) ; ne bloque rien.

_Vérificateur : Claude (gsd-verifier)_
