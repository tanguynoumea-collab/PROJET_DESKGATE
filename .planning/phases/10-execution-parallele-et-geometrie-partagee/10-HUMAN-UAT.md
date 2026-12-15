---
status: partial
phase: 10-execution-parallele-et-geometrie-partagee
source: [10-VERIFICATION.md, 10-02-PLAN.md, 10-12-PLAN.md]
started: 2026-12-15T05:40:00+01:00
updated: 2026-12-15T05:40:00+01:00
---

## Current Test

[awaiting human testing]

## Tests

### 1. 10-D2 : reporter [execution] et memory_mb dans la configuration de l'auteur
id: 10-D2
kind: action
blocks: none
source: 10-12/T3
where: runner.toml du runner installé (dossier de données de Deskgate de l'auteur), édité depuis un PowerShell hors de l'application Claude
expected: Ajouter memory_mb à chaque capacité (mcp.call compris), puis une table [execution] avec le nombre recommandé par docs/mesures/phase-10-parallele.md et un memory_budget_mb sous la mémoire réellement libre ; deskgate doctor sans échec ni avertissement d'exécution ; /health répond ; la tâche planifiée tourne avec la nouvelle configuration.
result: pending

### 2. 10-D1 : deux jobs réels avancent ensemble depuis n8n avec max_parallel_jobs = 2
id: 10-D1
kind: verify
blocks: publication
source: 10-02/T2
where: runner démarré par la tâche du Planificateur, configuration complétée par 10-D2, deux jobs ifc.clash soumis depuis n8n à quelques secondes d'intervalle
expected: Les deux jobs sont running en même temps, tous deux succeeded, deux rappels reçus par n8n, aucun memory_limit. À faire après 10-D2, avec assez de mémoire libre pour deux jobs.
result: pending

### 3. 10-D3 : relecture des rapports de la phase 10 (anonymat, décisions, écart au conseil)
id: 10-D3
kind: verify
blocks: publication
source: 10-12/T3
where: docs/mesures/phase-10-serie-f.md, phase-10-serie-g.md, phase-10-serie-g2.md, phase-10-sorties.md, phase-10-vs-phase-9.md, phase-10-parallele.md
expected: Aucune donnée nominative ; décisions du cache et du nombre de tâches cohérentes avec les chiffres ; écart au conseil et suite hors dépôt du pipeline consignés.
result: pending

## Summary

total: 3
passed: 0
issues: 0
pending: 3
skipped: 0
blocked: 0

## Gaps
