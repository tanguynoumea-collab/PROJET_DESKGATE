---
created: 2026-12-14T08:26:23.350Z
title: Garde-fous des images BCF
area: exploitation
files:
  - plugins/bim/src/deskgate_bim/clash.py
  - plugins/bim/src/deskgate_bim/context.py
---

## Problem

Run terrain RUN-T1 : `MemoryError` est relancée par le contexte et par le rendu (`except MemoryError: raise`), si bien qu'une
étape qui ne sert qu'à l'illustration fait échouer tout le job, requalifié `memory_limit`, et jette une détection
réussie (`clashes.json` écrit). Aucun budget de temps propre aux images : SAN × SAN dépasse le délai du job.

## Solution

Demandes du rapport terrain retenues par l'auteur comme garde-fous : une image qui échoue (mémoire comprise) donne un
sujet sans image et un avertissement, jamais un job en échec ; budget de temps des images (au-delà, sujets restants
sans image) et plafond réglable. Filet de sécurité, pas mode de fonctionnement. Réf. analyse JARVIS, phase 1e.
