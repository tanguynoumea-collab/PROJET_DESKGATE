# Exécution parallèle de la phase 10 (P1, P2, P4)

Nombre de tâches en parallèle recommandé : 1 (makespan 885 s contre 885 s pour N = 1).

Règle : plus petit N valide dans 10 % du meilleur makespan valide.

Le pipeline de coordination soumet aujourd'hui les paires une par une (sous-workflow attendu) : le gain mesuré ici n'apparaîtra qu'après le passage du pipeline à une soumission simultanée (suite hors de ce dépôt). Chaque scénario part d'un cache de géométrie vide. La recommandation vaut pour la configuration livrée (défauts du cache de géométrie de la phase 10). Défaut du code : max_parallel_jobs = 1.

## Scénarios

| Scénario | Statut | Makespan (s) | Valide | Motif | Hausse du commit (Mio) | Budget (Mio) | Mémoire physique dispo. min. (Mio) | Conflits identiques à P1 |
|---|---|---|---|---|---|---|---|---|
| P1 | mesuré | 885.0 | oui | - | 6811 | 8192 | 5432 | oui |
| P2 | non mesuré | n/d | non | budget mémoire au-delà de la mémoire physique disponible | n/d | 16384 | n/d | non |
| P4 | non mesuré | n/d | non | budget mémoire au-delà de la mémoire physique disponible | n/d | 32768 | n/d | non |

### P1: tâches

| Tâche | Statut | Durée (s) | Pic (Mio) |
|---|---|---|---|
| paire-01 | succeeded | 156.6 | 4272 |
| paire-02 | succeeded | 237.5 | 4534 |
| paire-03 | succeeded | 345.2 | 6180 |
| paire-04 | succeeded | 141.5 | 3692 |

### P2: tâches

| Tâche | Statut | Durée (s) | Pic (Mio) |
|---|---|---|---|

### P4: tâches

| Tâche | Statut | Durée (s) | Pic (Mio) |
|---|---|---|---|

## Ordonnancement seul (cache de géométrie désactivé, information hors règle)

| Scénario | Statut | Makespan (s) | Valide |
|---|---|---|---|
| P1 | mesuré | 887.8 | oui |
| P2 | non mesuré | n/d | non |

La recommandation vaut pour la configuration livrée, jamais pour cette série.
