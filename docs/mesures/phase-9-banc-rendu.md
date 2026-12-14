# Banc de rendu de la phase 9 (magasins de la série D)

## Balayage du nombre de processus

| N | statut | temps (s) | ms par image | pic du Job (Mio) |
|---|---|---|---|---|
| 1 | ok | 941.2 | 102.6 | 229 |
| 2 | ok | 682.2 | 74.4 | 454 |
| 4 | ok | 485.9 | 53 | 840 |
| 8 | ok | 461.7 | 50.3 | 1575 |
| 12 | ok | 461.1 | 50.3 | 2301 |

Octets identiques pour N = 1, 2, 4, 8, 12 : oui

Défaut de render_workers : 4 (plus petit nombre de processus à 10 % du meilleur temps).

Écart à H5 : tous les cœurs moins un donneraient 23 processus ; défaut mesuré 4.

## Exactitude contre l'oracle

| moteur | sujets | échantillons | exclus | erreurs d'objet |
|---|---|---|---|---|
| zbuffer | 10 | 20000 | 0 | 0 |
| painter | 10 | 20000 | 0 | 1424 |

Par paire :

| paire | moteur | sujets | échantillons | erreurs d'objet |
|---|---|---|---|---|
| paire-01 | zbuffer | 2 | 4000 | 0 |
| paire-01 | painter | 2 | 4000 | 29 |
| paire-02 | zbuffer | 5 | 10000 | 0 |
| paire-02 | painter | 5 | 10000 | 714 |
| paire-04 | zbuffer | 3 | 6000 | 0 |
| paire-04 | painter | 3 | 6000 | 681 |
