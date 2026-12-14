---
phase: 08-triangulation-unique-et-magasin-de-maillages
verified: 2026-12-14T21:00:00Z
status: human_needed
score: 3/3 must-haves verified
re_verification: false
human_verification:
  - test: "08-D1 : comparer visuellement les images de la série D à celles de la phase 7 (série B)"
    expected: "Les écarts (2 à 15 % des images, ombrage des faces latérales minces) sont acceptables ou à traiter en phase 9"
    why_human: "Jugement visuel ; bloque la publication"
  - test: "08-D2 : relire les rapports de mesure de la phase 8 et la décision de la frontière"
    expected: "Rapports lisibles, anonymes, décision « retenue » confirmée"
    why_human: "Relecture humaine ; bloque la publication"
---

# Phase 8 : Triangulation unique et magasin de maillages, rapport de vérification

**Objectif de la phase :** après la détection, la géométrie n'est triangulée qu'une fois, pour les seuls objets en conflit, et stockée dans un magasin compact relu par le rendu.
**Vérifié le :** 2026-12-14
**Statut :** human_needed (tout l'automatisable est vert ; deux éléments manuels différés, 08-D1 et 08-D2, bloquent la publication)
**Re-vérification :** non, vérification initiale

## Réalisation de l'objectif

### Vérités observables (critères de succès du ROADMAP)

| # | Vérité | Statut | Preuve |
|---|--------|--------|--------|
| 1 | Une seule triangulation après la détection, limitée aux objets en conflit dédoublonnés ; conflits, titres, BCF identiques | VERIFIE | `triangulate_phase` et `render_phase` dans `clash.py` ; étape `triangulate_conflicts` avec `calls == 1`, `mesh_duplicates == 0` (tests de `test_clash_timings.py`). Mesures série C/D : 1 passe par paire, maillages = objets en conflit, 0 doublon. Conflits 1114/2742/3690/1627 identiques à la référence (12/12) ; `clashes.json` et `bcf-input.json` identiques à la série B de la phase 7. |
| 2 | Format du magasin figé et documenté (float32 relatifs à une origine float64, faces int32, memmap) | VERIFIE | `docs/contrats/deskgate-meshes-v1.md` (138 lignes, bloc JSON de constantes) ; `meshstore.py` ; test `test_contrat_documente` compare `contract_constants()` au bloc du document ; section dans `docs/contrats/README.md`. |
| 3 | Frontière de processus retenue ou écartée sur mesure, écart et motif consignés | VERIFIE | `docs/mesures/phase-8-vs-v0.1.0.md` : « Frontière de processus : retenue (4 critères tenus) », règle fixe de `comparer.frontiere()` écrite avant la mesure. Défaut `DEFAULT_DETECTION_PROCESS = "child"` (clash.py:46), verrouillé par `test_detection_default.py` (lecture AST contre le JSON du comparatif). |

**Score :** 3/3

### Artefacts requis

| Artefact | Attendu | Statut | Détails |
|----------|---------|--------|---------|
| `plugins/bim/src/deskgate_bim/meshstore.py` | écrivain et lecteur memmap | VERIFIE | numpy + stdlib seuls (verrouillé par test d'architecture) |
| `plugins/bim/src/deskgate_bim/triangulate.py` | triangulation par lots | VERIFIE | importé par `clash.py` |
| `plugins/bim/src/deskgate_bim/detection.py` | enfant de détection | VERIFIE | lancé par `_run_child`, pannes testées |
| `plugins/bim/src/deskgate_bim/render.py` | rendu depuis le magasin | VERIFIE | plus de dépendance à IfcOpenShell |
| `docs/contrats/deskgate-meshes-v1.md` | contrat figé | VERIFIE | verrouillé par test |
| `docs/mesures/phase-8-*.md/json` | séries C, D, sorties, comparatif | VERIFIE | présents, sans nom de fichier IFC ni chemin ; test d'anonymat |
| `plugins/bim/tests/test_detection_default.py` | verrou du défaut | VERIFIE | présent |
| `scripts/bench/sorties.py`, `comparer.py` | outillage de mesure | VERIFIE | cités par les rapports |

### Liens clés

| De | Vers | Via | Statut |
|----|------|-----|--------|
| `clash.py` | `triangulate.py` / `meshstore.py` | `triangulate_phase` écrit au fil de l'eau | CABLE |
| `clash.py` `render_phase` | `render.py` | lecture memmap du magasin | CABLE |
| `clash.py` `_run_child` | `detection.py` | `python -m deskgate_bim.detection`, point de reprise `detect-result.json` | CABLE |
| `phase-8-vs-v0.1.0.json` | défaut du code | test AST | CABLE |

### Flux de données (niveau 4)

Les données traversent réellement : maillages issus d'IfcOpenShell, écrits dans le magasin (comptes `mesh_vertices`, `mesh_triangles`, magasin de 11 à 27 Mio mesuré), relus par le rendu ; PNG série D identiques à la série C (0 pixel d'écart). Statut : FLOWING.

### Vérifications comportementales

| Comportement | Commande | Résultat | Statut |
|--------------|----------|----------|--------|
| Défaut `child` | grep clash.py:46 | `DEFAULT_DETECTION_PROCESS = "child"` | PASS |
| Suite complète | `uv run pytest -m "not e2e" -q` | 1306 passés, 2 ignorés (privilège de lien symbolique), 33 désélectionnés | PASS |

### Couverture des exigences

| Exigence | Plans | Description | Statut | Preuve |
|----------|-------|-------------|--------|--------|
| PERF-01 | 08-01 à 08-07 (les 7 plans la déclarent) | Géométrie triangulée une seule fois, pour les seuls objets en conflit, dédoublonnés | SATISFAITE (code et mesure) | critères 1 à 3 ci-dessus. REQUIREMENTS.md la liste encore « Pending » (cases à cocher et tableau) : mise à jour de traçabilité à faire par l'orchestrateur. Aucune exigence orpheline pour la phase 8. |

### Anti-patrons

Aucun marqueur TODO/FIXME ni bouchon repéré dans les fichiers de la phase (les SUMMARY déclarent « Known Stubs : aucun » ; non contredit). Aucun chemin client ni nom de fichier réel dans `docs/mesures`, `docs/contrats`, `plugins/bim/README.md`.

### Vérification humaine requise (différée, bloque : publication)

1. **08-D1, comparaison visuelle des images.** Test : comparer les PNG de la série D à ceux de la phase 7. Attendu : écarts (317/410/446/93 images, jusqu'à ~210 000 pixels, ombrage des faces latérales minces) jugés acceptables ou renvoyés à la phase 9. Pourquoi humain : jugement visuel.
2. **08-D2, relecture des rapports de mesure.** Attendu : rapports clairs et anonymes, décision de la frontière confirmée. Pourquoi humain : relecture.

Aucun fichier `08-HUMAN-UAT.md` n'existe encore dans le dossier de la phase (il est écrit par le mod argos) : à créer.

### Synthèse des écarts

Aucun écart bloquant. Points notés : (a) écart de PNG contre la phase 7, consigné, non bloquant, reporté à la phase 9 et à 08-D1 ; (b) traçabilité REQUIREMENTS.md et case de la phase 8 du ROADMAP (« 6/7 plans executed », case non cochée) à régulariser par la clôture de phase ; (c) en série D, `triangulate_a` de paire-03 est plus lent (180,8 s contre 127,9 s en C) sans effet sur les critères de la règle fixe, à garder à l'œil.

---

_Vérifié le : 2026-12-14_
_Vérificateur : Claude (gsd-verifier)_
