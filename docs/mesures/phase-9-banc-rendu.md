# Banc de rendu de la phase 9 (magasins de la série D)

## Balayage du nombre de processus

| N | statut | temps (s) | ms par image | pic du Job (Mio) |
|---|---|---|---|---|
| 1 | ok | 512.7 | 55.9 | 207 |
| 2 | ok | 384.9 | 42 | 386 |
| 4 | ok | 204.3 | 22.3 | 685 |
| 8 | ok | 132.2 | 14.4 | 1263 |
| 12 | ok | 120.1 | 13.1 | 1847 |

Octets identiques pour N = 1, 2, 4, 8, 12 : oui

Défaut de render_workers : 12 (plus petit nombre de processus à 10 % du meilleur temps).

Écart à H5 : tous les cœurs moins un donneraient 23 processus ; défaut mesuré 12.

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
