---
created: 2026-12-14T08:26:23.350Z
title: Mesurer chaque étape d'un job ifc.clash
area: exploitation
files:
  - plugins/bim/src/deskgate_bim/clash.py
  - src/deskgate/engine.py
---

## Problem

Premier usage réel de la v0.1.0 (run terrain RUN-T1, run du 09/12/2026, 8 IFC d'exécution, CVC de 25 926 éléments,
18 paires, 4 h 34, une tâche à la fois) : 7 paires en échec (6 `memory_limit` à l'étape « contexte » sous
`memory_mb = 8192`, 1 timeout à 3 600 s pendant le « rendu des images »). La progression dit l'étape d'arrêt, mais
aucun chiffre par étape n'existe : on ne sait pas mesurer ce que coûte chaque étape ni prouver un gain.

## Solution

Durée et pic mémoire de chaque étape (ouverture, triangulation A et B, détection, préparation, triangulation des
objets en conflit, images, titres, écriture du BCF) dans le résumé du job. Mesure de référence sur la CVC du run RUN-T1
(paires HYD × SPK, SAN × VEN, SAN × SAN, HYD × HYD) avant toute optimisation. Réf. JARVIS
`.arthemis/reports/retour-RUN-T1-analyse-2026-12-14.md`, étape 0.
