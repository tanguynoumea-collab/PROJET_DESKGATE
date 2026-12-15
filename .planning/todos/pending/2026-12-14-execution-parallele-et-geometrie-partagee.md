---
created: 2026-12-14T08:26:23.350Z
title: Exécution parallèle et géométrie partagée entre paires
area: exploitation
files:
  - src/deskgate/engine.py
  - plugins/bim/src/deskgate_bim/clash.py
---

## Problem

Run terrain RUN-T1 : 18 paires en 4 h 34, une tâche à la fois (le moteur ne garde qu'un job courant). Le fichier CVC est
rouvert et retriangulé dans chacune des 6 paires qui le concernent.

## Solution

Une fois la mémoire par job maîtrisée et mesurée : plusieurs jobs en parallèle, nombre réglé d'après la mémoire
disponible ; ne plus retrianguler un même fichier pour chaque paire (regroupement des paires d'un fichier dans un job,
ou cache de géométrie), à décider sur mesure. Réf. analyse JARVIS, phases 3.2 et 3.3.
