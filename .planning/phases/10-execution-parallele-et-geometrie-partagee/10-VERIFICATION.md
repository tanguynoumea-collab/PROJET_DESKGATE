---
phase: 10-execution-parallele-et-geometrie-partagee
verified: 2026-12-15T00:00:00Z
status: human_needed
score: 3/3 must-haves verified
human_verification:
  - test: "10-D1 : deux jobs ifc.clash réels en parallèle depuis n8n (après 10-D2)"
    expected: "Les deux jobs avancent ensemble, sous le budget mémoire déclaré, et n8n reprend sur les deux"
    why_human: "Nécessite n8n, la configuration de l'auteur et de la mémoire libre ; bloque la publication"
  - test: "10-D2 : reporter [execution] et memory_mb dans la configuration de l'auteur, lancer deskgate doctor, relancer la tâche planifiée"
    expected: "doctor ok sur la section Exécution ; budget sous la mémoire réellement libre"
    why_human: "Fichier hors dépôt, geste sur le poste de l'auteur ; ne bloque rien"
  - test: "10-D3 : relecture des rapports docs/mesures/phase-10-*.md (anonymat, décisions, écart au conseil)"
    expected: "Aucun nom de client, de modèle ou de chemin réel ; décisions cohérentes"
    why_human: "Jugement humain ; bloque la publication"
---

# Phase 10 : Exécution parallèle et géométrie partagée, rapport de vérification

**Objectif :** Plusieurs jobs tournent en parallèle sans dépasser la mémoire allouée, et un même IFC n'est plus triangulé à chaque paire.
**Vérifié le :** 2026-12-15
**Statut :** human_needed (les contrôles automatiques passent ; restent les différés 10-D1, 10-D2, 10-D3)
**Re-vérification :** non, vérification initiale

## Atteinte de l'objectif

### Vérités observables (critères de succès de la feuille de route)

| # | Vérité | Statut | Preuve |
|---|--------|--------|--------|
| 1 | Le nombre maximal de jobs en parallèle se règle dans `runner.toml` ; plusieurs jobs avancent ensemble sans dépasser la mémoire allouée | VÉRIFIÉ (par les tests ; gain réel non mesuré) | `max_parallel_jobs` (défaut 1, 1 à 16) dans `src/deskgate/core/config.py`, validation : `memory_mb` obligatoire si N > 1 ; `core/admission.py` (budget mémoire FIFO, part de cœurs) ; `engine.py` multi-tâches ; `doctor.py` ; tests avec de vrais sous-processus en parallèle : délai, annulation, plafond mémoire, redémarrage (`test_delai_tue_l_arbre_parallele`, `test_annulation_parallele`, `test_memory_limit_parallele`, `test_engine_mort_recree_parallele`) |
| 2 | Le cœur reste sans dépendance au BIM | VÉRIFIÉ | `tests/architecture` verts (exécutés : 78 réussis avec les tests ciblés) |
| 3 | Un même IFC n'est plus triangulé une fois par paire, ou l'option est écartée sur mesure avec l'écart et son motif consignés | VÉRIFIÉ (branche « écartée sur mesure ») | Cache de géométrie livré (`geomcache`, usages détection et rendu), verdicts « écarté » pour les deux usages (critère 3 de la règle fixe : surcoût à froid de la première paire, 68,5 s contre 55,3 s et 49,3 s contre 38,9 s), consignés dans `docs/mesures/phase-10-vs-phase-9.md` et le SUMMARY 10-11 ; défauts `false`, verrouillés par `plugins/bim/tests/test_geometry_cache_default.py` ; regroupement `pairs[]` écarté (contrat COMP-01) avec son motif |

**Score :** 3/3

### Jugement sur le critère 1

Le critère dit « plusieurs jobs avancent ensemble sans dépasser la mémoire allouée ». Il est satisfait comme capacité et comme garantie : l'admission refuse une tâche dont le budget déclaré dépasse le reste du budget global, chaque tâche reste plafonnée par son Job Object, et des tests avec de vrais processus parallèles prouvent le délai, l'annulation, le plafond mémoire et la reprise après redémarrage. Il n'exige pas un gain mesuré. Réserve honnête : sur des données réelles, seul P1 a été mesuré (885 s, hausse du commit 6811 Mio sous 8192) ; P2 et P4 sont « non mesuré » (budget N x 8 Gio au-delà de la mémoire physique libre, vérification préalable). La recommandation « 1 » vient de l'absence de scénario valide, pas d'un gain parallèle nul mesuré (le SUMMARY 10-12 le dit). Aucun cas réel de deux jobs lourds ensemble n'a donc été vu sous plafond : c'est le différé 10-D1.

### Jugement sur le critère 3

La branche « écartée sur mesure » est correctement remplie : règles fixes validées avant la mesure (b3d8ceb, c5d1961 pour EXE-02 ; 67e3a1b, 2f91ba9 pour EXE-01, présents dans l'historique), séries F, G et G2 sur 4 paires, conflits identiques 12/12, sorties identiques octet à octet, verdicts motivés, écart au conseil d'approche (prémisse réfutée, regroupement écarté) consigné. Nuance à garder visible : le gain à chaud est important (par exemple triangulate_b de 28 s à 1,5 s, triangulate_conflicts de 43 s à 0,1 s) ; l'écartement vient d'un surcoût à froid sur la première paire à cache vide, selon la règle fixée avant la mesure. Le code du cache reste livré, désactivé, activable par réglage.

### Artefacts requis

| Artefact | Attendu | Statut | Détails |
|----------|---------|--------|---------|
| `src/deskgate/core/config.py`, `core/admission.py`, `engine.py`, `doctor.py` | Réglage, admission, moteur multi-tâches | VÉRIFIÉ | Présents, câblés, testés |
| `plugins/bim` geomcache et usages detect/render | Cache de géométrie | VÉRIFIÉ | README du plugin documente réglages et défauts |
| `docs/mesures/phase-10-*.md/json` | Rapports F, G, G2, sorties, parallèle, comparatif | VÉRIFIÉ | Présents ; contrôle d'anonymat automatique sans trouvaille (grep de chemins et de noms .ifc vide) ; relecture humaine différée |
| Bancs `comparer.py` (--cache), `parallele.py` | Règles fixes avant mesure | VÉRIFIÉ | Commits antérieurs aux séries |

### Exigences

| Exigence | Plan | Statut | Preuve |
|----------|------|--------|--------|
| EXE-01 | 10-01 à 10-04, 10-10, 10-12 | SATISFAITE (gain réel non mesuré, 10-D1) | Voir critère 1 |
| EXE-02 | 10-05 à 10-09, 10-11, 10-12 | SATISFAITE par décision sur mesure (écartée, motif consigné) | Voir critère 3 |

Aucune exigence orpheline : REQUIREMENTS.md ne rattache que EXE-01 et EXE-02 à la phase 10 (cases encore « Pending » dans le tableau, à cocher par l'orchestrateur).

### Tests exécutés

- Ciblés (architecture, admission, config `[execution]`, défauts du cache, délai/annulation/mémoire parallèles, redémarrage) : 78 réussis.
- Suite complète `pytest -m "not e2e"` : lancée ; le SUMMARY 10-12 annonce 1505 réussis, 2 ignorés. Si ma relance n'a pas fini à la remise du rapport, ce chiffre reste celui du SUMMARY, non reconfirmé par moi.

### Anti-motifs

Aucun bloquant relevé. Information : P2 et P4 « non mesuré » est un manque de mesure, pas un défaut de code.

### Points hors dépôt à connaître

Le pipeline de coordination soumet les paires une par une ; le gain du parallélisme n'apparaîtra qu'après son passage à une soumission simultanée (suite hors de ce dépôt, consignée dans le rapport).

### Résumé

Aucun écart bloquant. Phase atteinte au sens des trois critères ; statut `human_needed` à cause des différés 10-D1 (preuve réelle depuis n8n, bloque la publication), 10-D2 (config de l'auteur) et 10-D3 (relecture d'anonymat, bloque la publication).

---

_Vérifié : 2026-12-15_
_Vérificateur : Claude (gsd-verifier)_
