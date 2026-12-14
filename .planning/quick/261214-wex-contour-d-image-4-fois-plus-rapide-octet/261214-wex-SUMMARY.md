---
phase: quick-261214-wex
plan: 01
subsystem: bim-raster
tags: [perf, raster, contour]
key-files:
  modified:
    - plugins/bim/src/deskgate_bim/raster.py
    - plugins/bim/tests/test_raster.py
  created:
    - plugins/bim/tests/envside/outline_probe.py
metrics:
  completed: 2026-12-14
---

# Quick 261214-wex : contour d'image 4 fois plus rapide, octets identiques

`raster.apply_outline` passe par une table de côtés de 256 octets, un recadrage sur la boîte des pixels non nuls élargie de `width`, et un minimum en croix sur les côtés d'origine. La sortie est identique octet pour octet à l'ancienne règle.

## Constat d'origine

Une image 3840x2160 coûtait 179 ms en série, dont 101 ms de contour. Un prototype validé sur 86 sujets réels (0 pixel différent) ramenait le contour de 97,8 à 23,3 ms.

## Commits

- 27aedd9 : `test(quick-261214-wex)` sonde d'équivalence (ancienne règle recopiée en référence) et trois tests.
- 90975ea : `perf(quick-261214-wex)` réécriture de `sides` et `apply_outline`.

## Mesures (image synthétique 3840x2160, moyenne de 5)

| Règle | Temps |
| --- | --- |
| Ancienne | 102,7 ms |
| Nouvelle | 24,9 ms |

Soit environ 4,1 fois plus rapide. Avant la réécriture, la sonde donnait 100,6 ms contre 101,8 ms (même règle).

## Équivalence

Plus de 300 cas comparés octet pour octet : images vides, un pixel, une ligne, une colonne, largeurs 1 à 4, largeur plus grande que l'image, damiers, objets aux bords, blocs aléatoires, bruit sur 0..128 et sur 0..255, vues non contiguës (transposée, tranche, sans écriture hors de la tranche). `sides` est identique sur les 256 valeurs uint8.

## Deviations from Plan

Aucune.

## Reste à faire (orchestrateur)

La mesure sur données réelles et le rejeu éventuel du banc 09-07 reviennent à l'orchestrateur.

## Self-Check: PASSED
