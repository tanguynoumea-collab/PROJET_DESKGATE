---
created: 2026-12-14T08:26:23.350Z
title: Triangulation unique et rendu rapide des images
area: exploitation
files:
  - plugins/bim/src/deskgate_bim/render.py
  - plugins/bim/src/deskgate_bim/clash.py
---

## Problem

Run terrain RUN-T1, SAN × SAN : détection en 6 min, puis 54 min de rendu pour 147 groupes avant le délai de 3 600 s. Après la
détection, la géométrie est retriangulée (contexte, puis `render.harvest`) ; le rendu (`_project`, `_layer`) traite et
dessine chaque triangle un par un en Python, sans écarter les triangles hors champ, sur un seul cœur, et dessine deux
fois les objets du conflit.

## Solution

Objectif de l'auteur : réduire temps et mémoire au maximum, pas jusqu'à un seuil « acceptable ». Une seule triangulation
des seuls objets en conflit (dédoublonnés) ; libérer l'arbre de détection et les fichiers dès que possible ; écarter en
bloc les triangles hors cadre et sous le pixel ; rasterisation vectorisée par lots ; images en parallèle sur plusieurs
cœurs ; compression ajustée ; mesurer titres et écriture du BCF à des milliers de sujets. Chaque piste gardée sur
mesure. Réf. analyse JARVIS, phases 1b à 1d.
