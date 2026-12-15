---
status: partial
phase: 09-rendu-rapide
source: [09-VERIFICATION.md, 09-08-PLAN.md]
started: 2026-12-15T01:30:00+01:00
updated: 2026-12-15T01:30:00+01:00
---

## Current Test

[awaiting human testing]

## Tests

### 1. 09-D1 : images z-buffer des 10 sujets de référence contre la série D et la phase 7 (clôt aussi 08-D1)
id: 09-D1
kind: verify
blocks: publication
source: 09-03/T2
where: dossier de banc hors dépôt de la phase 9, sous-dossier references/sortie/references/ ; liste des sujets dans references.json du banc ; snapshots de la série B de la phase 7 (dossier de campagne hors dépôt)
expected: Z-buffer : même conflit, même cadrage, A rouge et B bleu, contour gris visible, zone d'interpénétration juste, dessus de dalle là où le peintre montrait la tranche. Le verdict vaut aussi pour 08-D1.
result: pending

### 2. 09-D2 : BCF de la série E ouvert dans BIMcollab Zoom, images en palette affichées
id: 09-D2
kind: verify
blocks: publication
source: 09-03/T2
where: BIMcollab Zoom, conflits.bcf de la paire 01 (3840x2160) et de la paire 03 (800x450) de la série E (dossier de campagne hors dépôt de la phase 9)
expected: Chaque sujet affiche son image en palette, couleurs A rouge et B bleu justes, contour visible ; sinon passer png_mode à "rgb" par gap.
result: pending

### 3. 09-D3 : aucune fenêtre de console sous la tâche planifiée pendant le rendu en processus
id: 09-D3
kind: verify
blocks: publication
source: 09-04/T2
where: runner démarré par la tâche du Planificateur, job ifc.clash lancé depuis n8n avec au moins 2 x render_workers sujets
expected: Aucune fenêtre qui clignote ; job succeeded ; summary.timings.counters.images_workers supérieur à 1.
result: pending

### 4. 09-D4 : relecture des rapports de la phase 9 (anonymat et décisions)
id: 09-D4
kind: verify
blocks: publication
source: 09-08/T2
where: docs/mesures/phase-9-banc-rendu.md, phase-9-serie-e.md, phase-9-serie-e2.md, phase-9-sorties.md, phase-9-vs-phase-8.md
expected: Aucune donnée nominative ; défaut de render_workers, écart à H5 et décision du moteur cohérents avec les chiffres.
result: pending

## Summary

total: 4
passed: 0
issues: 0
pending: 4
skipped: 0
blocked: 0

## Gaps
