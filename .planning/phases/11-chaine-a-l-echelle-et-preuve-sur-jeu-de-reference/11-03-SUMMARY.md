---
phase: 11-chaine-a-l-echelle-et-preuve-sur-jeu-de-reference
plan: 03
subsystem: bcf
tags: [bcf, performance, xsdata, empreinte]
requires: []
provides:
  - "deskgate-bcf : un seul XmlParserSerializer pour tout le BCF"
  - "test_bcf_v3.py : empreintes de contenu figées (v1, v2, v3, v3 à 20 sujets)"
affects: [11-06]
tech-stack:
  added: []
  patterns: ["empreinte sha256 des noms et octets des entrées du zip"]
key-files:
  created: []
  modified:
    - plugins/bim/bcf/src/deskgate_bcf/writer.py
    - plugins/bim/bcf/tests/test_bcf_v3.py
key-decisions:
  - "Empreintes figées et commitées avant la modification de writer.py"
  - "Contrat bcf-write-v3, interface et version du paquet inchangés"
requirements-completed: []
duration: 35min
completed: 2026-12-15
---

# Phase 11 Plan 03 : Gestionnaire XML partagé dans deskgate-bcf Summary

`writer._build` passe un unique `XmlParserSerializer` à `BcfXml.create_new` et à chaque `VisualizationInfoHandler` : le contenu du BCF est identique à l'octet près, la construction à 3 690 sujets passe de 9,37 s à 6,38 s.

## Réalisé

- Tâche 1 (46487c5) : fonction `empreinte_bcf` et quatre tests `test_empreinte_*` (v1, v2, v3, v3 dupliqué à 20 sujets), constantes calculées avec le code d'avant, stables sur deux relances.
- Tâche 2 (6aae67e) : correctif de `writer.py` (import, une instance, deux `xml_handler=handler`). Les quatre constantes n'ont pas bougé.

## Mesure d'information (3 passes, 3 690 sujets, contrat v3, hors dépôt)

| | Médiane | ms par sujet |
|---|---|---|
| Avant | 9,37 s | 2,54 |
| Après | 6,38 s | 1,73 |

Gain d'environ 32 %. Moins que les 48 % de la recherche (6,4 s vers 3,35 s) : machine plus chargée ici. Le banc de 11-06 fait foi.

## Leviers écartés

- PNG gardés en mémoire entre le contrôle et l'écriture (environ 0,3 s) : pic mémoire du sous-processus BCF proportionnel au nombre de sujets.
- Résolution unique du dossier des snapshots (environ 1 s) : touche la garantie de la règle 4.
- Compression zip et XML écrit à la main : reviendrait à réécrire `bcf-client`.

## Écarts au plan

Aucun. Aucun fichier hors `writer.py` et `test_bcf_v3.py` modifié (hors documents de suivi).

## Intervention humaine

Aucune : pas de checkpoint, pas d'item différé. Aucune exigence cochée (contribution à PERF-05 tracée dans le plan).

## Vérification

- Référence avant changement : `pytest -m "not e2e"` 1547 réussis, 2 ignorés (liens symboliques), 35 désélectionnés.
- `plugins/bim/bcf/tests` : 44 verts ; `plugins/bim -m "bim or unit or proc or fs"` : 415 verts ; `tests/architecture` : 34 verts.
- ruff check, ruff format --check et pyright global à 0 erreur. (Un pyright limité au sous-dossier du plugin remonte des imports `bcf` non résolus : l'environnement du plugin est séparé, sans lien avec ce plan.)
- Règle 10 : seul `plugins/bim/bcf/` importe `bcf`.

## Known Stubs

Aucun.
