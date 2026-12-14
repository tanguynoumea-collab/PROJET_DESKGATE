---
phase: 8
slug: triangulation-unique-et-magasin-de-maillages
status: approved
nyquist_compliant: true
wave_0_complete: true
created: 2026-12-14
---

# Phase 8 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Source : `08-RESEARCH.md` § Architecture de
> validation, alignée sur les plans 08-01 à 08-07.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1 (`--strict-markers`, `--import-mode=importlib`), marqueurs `unit`, `fs`, `proc`, `bim` |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`) |
| **Quick run command** | `uv run pytest plugins/bim/tests/test_meshstore.py plugins/bim/tests/test_snapshots.py plugins/bim/tests/test_stages.py tests/architecture -x -q` |
| **Full suite command** | `uv run pytest -m "not e2e"` |
| **Estimated runtime** | ~30 s (rapide) ; quelques minutes (suite complète) |

`test_meshstore.py` est marqué `fs` (vrai disque sous `tmp_path`) : la commande rapide ne filtre pas par marqueur.

---

## Sampling Rate

- **After every task commit:** quick run command, plus la commande `<automated>` de la tâche
- **After every plan wave:** `uv run pytest -m "not e2e"`, puis `uv run ruff check` et `uv run pyright`
- **Before `/gsd:verify-work`:** gate complet vert (08-07), campagne C et D, rapports, sorties et comparatif commités (anonymes, 08-06)
- **Max feedback latency:** 30 seconds (commande rapide)

---

## Per-Task Verification Map

| Plan/Tâche | Requirement | Behavior | Test Type | Automated Command | File Exists | Status |
|------------|-------------|----------|-----------|-------------------|-------------|--------|
| 08-01/T1 | PERF-01 | Magasin `deskgate-meshes` v1 : aller-retour exact, index trié, doublons, refus des cas invalides, memmap, effacement, écrivain cassé | fs | `uv run pytest plugins/bim/tests/test_meshstore.py -x -q` | ❌ W0 (créé par la tâche) | ⬜ pending |
| 08-01/T2 | PERF-01 | Format figé : `contract_constants()` = bloc JSON de `docs/contrats/deskgate-meshes-v1.md` (`test_contrat_documente`) ; `meshstore.py` numpy + stdlib ; aucun `shell=True` dans `plugins/bim/src` | fs, unit | `uv run pytest plugins/bim/tests/test_meshstore.py -k contrat tests/architecture -x -q` | ❌ W0 / ✅ à étendre | ⬜ pending |
| 08-02/T1 | PERF-01 | `sorties.py` : identité à l'octet, pixels différents, PNG absents, anonymat | fs | `uv run pytest tests/fs/test_bench_sorties.py -x -q` | ❌ W0 (créé par la tâche) | ⬜ pending |
| 08-02/T2 | Critère 3 | Règle fixe de la frontière dans `comparer.py` (4 critères, motif du premier en défaut, indéterminée) | fs | `uv run pytest tests/fs/test_bench_comparer.py -x -q` | ✅ à étendre | ⬜ pending |
| 08-02/T3 | PERF-01 | `campagne.py --setting`, ligne « Triangulation des conflits » de `rapport.py` | fs | `uv run pytest tests/fs/test_bench_campagne.py tests/fs/test_bench_rapport.py -x -q` | ✅ à étendre | ⬜ pending |
| 08-03/T1 | PERF-01 | Lots croissants, `OverBudget` au milieu d'un lot | unit | `uv run pytest plugins/bim/tests/test_snapshots.py -x -q` | ✅ à étendre | ⬜ pending |
| 08-03/T2 | PERF-01 | Maillages identiques par GUID (1 et 4 threads, lots et itérateur unique), un GUID écrit une fois, échéance par élément | bim | `uv run pytest plugins/bim/tests/test_triangulate.py -x -q` | ❌ W0 (créé par la tâche, sonde `envside/triangulate_probe.py`) | ⬜ pending |
| 08-03/T3 | PERF-01 / COMP-01 | Une passe `triangulate_conflicts`, compteurs, `keep_meshes`, PNG identiques entre deux runs, `render.py` sans IfcOpenShell | proc, bim | `uv run pytest plugins/bim/tests/test_clash_timings.py plugins/bim/tests/test_triangulate.py -x -q` | ✅ à étendre | ⬜ pending |
| 08-04/T1 | PERF-01 | `Recorder.absorb`, `line_extra`, `close(write_close=False)` | unit | `uv run pytest plugins/bim/tests/test_stages.py -x -q` | ✅ à étendre | ⬜ pending |
| 08-04/T2 | PERF-01 | Fumée du mode child (`cinq_gaines`, même `clashes.json` qu'en inline) ; mode inline inchangé | proc, bim | `uv run pytest plugins/bim/tests/test_detection_child.py -k fumee -x -q` | ❌ W0 (créé par la tâche) | ⬜ pending |
| 08-04/T3 | PERF-01 / COMP-01 | Identité child/inline, ordre des étapes par mode, codes relevés depuis l'enfant, progression, `OPENBLAS_NUM_THREADS = 1` (worker et enfant), mode explicite dans les tests existants | proc, bim | `uv run pytest plugins/bim/tests/test_detection_child.py plugins/bim/tests/test_clash_timings.py plugins/bim/tests/test_clash_snapshots.py -x -q` | ✅ à étendre | ⬜ pending |
| 08-05/T1 | PERF-01 / CLAUDE.md | Pannes injectées par `detection_test_fault` (`exit_before_result` → `detection_failed`, `exit_after_result` → BCF sans images, `hang` + délai → aucun PID survivant) | proc, bim | `uv run pytest plugins/bim/tests/test_detection_child.py -x -q` | ✅ à étendre | ⬜ pending |
| 08-05/T2 | PERF-01 | README du plugin (réglages, étapes, compteurs, erreurs, mesure incomplète) | unit | `uv run pytest tests/unit/test_text_bytes.py -q` + grep du plan | ✅ | ⬜ pending |
| 08-06/T1-T3 | Critères 1 à 3 | Mesure séries C et D, sorties comparées, comparatif et décision de la frontière | manuel-agent | voir « Manual-Only Verifications » ; `uv run pytest tests/fs/test_mesures_anonymes.py -q` | ✅ | ⬜ pending |
| 08-07/T1 | Critère 3 | Défaut de `detection_process` = verdict consigné (`test_detection_default.py`) | unit | `uv run pytest plugins/bim/tests/test_detection_default.py -x -q && uv run pytest -m "not e2e" -q` | ❌ W0 (créé par la tâche) | ⬜ pending |
| 08-07/T2 | Tous | Gate complet | tous | `uv run ruff check && uv run ruff format --check && uv run pyright && uv run pytest -m "not e2e" -q` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Fichiers de test créés par la tâche qui en a besoin (test écrit d'abord, `tdd="true"`) :

- [ ] `plugins/bim/tests/test_meshstore.py` (08-01/T1 ; verrou du format `test_contrat_documente` en 08-01/T2)
- [ ] `tests/fs/test_bench_sorties.py` (08-02/T1)
- [ ] `plugins/bim/tests/test_triangulate.py` + `envside/triangulate_probe.py` (08-03/T2)
- [ ] `plugins/bim/tests/test_detection_child.py` (fumée en 08-04/T2, complété en 08-04/T3 et 08-05/T1) + `envside/openblas_probe.py` (08-04/T3)
- [ ] `plugins/bim/tests/test_detection_default.py` (08-07/T1)
- [ ] extension de `tests/architecture/test_import_boundaries.py` à `plugins/bim/src` (08-01/T2)

Les pannes de l'enfant sont injectées par le réglage de capacité `detection_test_fault` (valeurs fermées, mode child
seulement) : ni enfant factice dans `envside/`, ni scène synthétique moyenne pour le test de délai (`hang` + délai
court suffit, PID lus dans `detect-pid.json`).

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Mesure séries C et D sur les 4 paires de référence | PERF-01, critères 1 et 3 | Maquettes réelles hors dépôt | Campagne lancée par l'orchestrateur en arrière-plan (08-06/T2), rapports, sorties et comparatif anonymes dans `docs/mesures/` (08-06/T3) |
| Aspect des images de la série D | PERF-01 | Jugement visuel | Différable 08-D1 (bloque la publication) |
| Relecture des rapports de la phase 8 | Critère 3 | Relecture humaine | Différable 08-D2 (bloque la publication) |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
