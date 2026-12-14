---
phase: 07-bcf-allege-et-garde-fous
plan: 01
subsystem: bcf
tags: [bcf, contrat, gpl, deskgate-bcf]
requires: []
provides:
  - contrat bcf-write-v3 (un point de vue, sans contexte) en trois copies identiques
  - deskgate-bcf accepte les versions 1, 2 et 3
affects: [07-04]
tech-stack:
  added: []
  patterns: [contrat versionné en trois copies verrouillées par test d'égalité]
key-files:
  created:
    - docs/contrats/bcf-write-v3.json
    - plugins/bim/src/deskgate_bim/contracts/bcf-write-v3.json
    - plugins/bim/bcf/src/deskgate_bcf/schemas/bcf-write-v3.json
    - plugins/bim/bcf/tests/test_bcf_v3.py
  modified:
    - docs/contrats/README.md
    - tests/plugins/test_contract_equality.py
    - plugins/bim/bcf/src/deskgate_bcf/writer.py
    - plugins/bim/bcf/src/deskgate_bcf/cli.py
    - plugins/bim/bcf/tests/conftest.py
    - plugins/bim/bcf/tests/test_bcf_cli.py
key-decisions:
  - "v3 refuse context_guids et colors.context par le schéma (additionalProperties false)"
  - "v1 et v2 inchangés : mêmes sorties, mêmes tests"
requirements-completed: []
metrics:
  duration: ~30 min
  completed: 2026-12-14
---

# Phase 7 Plan 01 : contrat bcf-write-v3 Summary

Contrat `bcf-write-v3` (un seul point de vue, couleurs A et B, aucun contexte) en trois copies identiques, et `deskgate-bcf` (GPL-3) qui l'écrit sans toucher aux sorties v1 et v2.

## Tâches

1. Contrat v3 en trois copies, README, test d'égalité : `f4e819e`
2. Écriture v3 dans `writer.py` et `cli.py`, 7 tests v3 + 4 tests CLI : `8827ecc`

## Vérification

- Suite complète : 1159 réussis, 2 ignorés (liens symboliques, mode développeur désactivé : préexistant).
- `ruff check` et `ruff format --check` sur `plugins/bim/bcf` : propres. Tests d'architecture verts (frontière GPL inchangée).
- L'environnement de test `.cache/plugin-envs/py314/bcf` pointe bien sur `plugins/bim/bcf/src` (installation éditable).

## Deviations from Plan

None - plan executed exactly as written. (Les fichiers du paquet ont des fins de ligne CRLF dans la copie de travail ; les modifications les ont conservées.)

## Known Stubs

Aucun.

## Self-Check: PASSED
