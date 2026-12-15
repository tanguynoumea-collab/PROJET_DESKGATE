---
created: 2026-12-14T08:26:23.350Z
title: Alléger le post-traitement de ifc.clash
area: exploitation
files:
  - plugins/bim/src/deskgate_bim/clash.py
  - plugins/bim/src/deskgate_bim/context.py
  - plugins/bim/src/deskgate_bim/render.py
  - plugins/bim/src/deskgate_bim/bcfdoc.py
  - plugins/bim/bcf/src/deskgate_bcf/writer.py
---

## Problem

Run terrain RUN-T1 : l'étape « contexte » construit un arbre BREP exact de tous les `IfcElement` des deux fichiers, alors que
l'arbre de détection est encore en mémoire ; HYD × SPK tombe en `memory_limit` avec 33 conflits seulement. Deux images
par sujet (objets seuls, puis contexte gris), alors que le pipeline JARVIS ne livre que l'image 1 (`snapshot.png`).
Les conflits à moins de 2 m sont réunis en un sujet (`group_radius`), sans contrôle de l'utilisateur.

## Solution

Décisions de l'auteur du 14/12/2026 : une seule image par sujet, objets du conflit seuls ; plus de calcul de contexte
gris ni de point de vue « contexte » dans le BCF ; un sujet par conflit (`group_radius = 0` par défaut, déjà géré par
`group_clashes`). Réf. analyse JARVIS, phase 1a.
