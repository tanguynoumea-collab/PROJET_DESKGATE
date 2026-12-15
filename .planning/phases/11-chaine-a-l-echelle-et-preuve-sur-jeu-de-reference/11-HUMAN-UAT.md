---
status: partial
phase: 11-chaine-a-l-echelle-et-preuve-sur-jeu-de-reference
source: [11-VERIFICATION.md, 11-06-PLAN.md, 11-07-PLAN.md]
started: 2026-12-15T10:20:00+01:00
updated: 2026-12-15T10:20:00+01:00
---

## Current Test

[awaiting human testing]

## Tests

### 1. 11-D1 : relecture des rapports de la phase 11 (anonymat, verdicts, bilan, portée)
id: 11-D1
kind: verify
blocks: publication
source: 11-06/T3, 11-07/T4
where: docs/mesures/phase-11-serie-h2.md, phase-11-serie-h0.md, phase-11-sorties.md, phase-11-final.md, phase-11-jeu-auteur.md, phase-11-contrat-auteur.md, phase-11-preuve-auteur.md
expected: Aucune donnée nominative ; verdicts PERF-05, PERF-06, contrat et bilan cohérents avec les chiffres ; la portée de la preuve PERF-06 (jeu de l'auteur, 10 paires sur 3 modèles, lots sanitaire, sprinkler et électricité non couverts, une tâche à la fois) est lisible.
result: pending

### 2. 11-D2 : preuve PERF-06 sur les lots sanitaire, sprinkler et électricité
id: 11-D2
kind: verify
blocks: none
source: 11-07/T4
where: chez l'auteur, si les maquettes de ces lots deviennent disponibles sur le PC de mesure
expected: Inventaire puis mesure de ces paires sous 8 192 Mio et 3 600 s avec la règle --preuve inchangée ; aucune paire en échec.
result: pending

## Summary

total: 2
passed: 0
issues: 0
pending: 2
skipped: 0
blocked: 0

## Gaps
