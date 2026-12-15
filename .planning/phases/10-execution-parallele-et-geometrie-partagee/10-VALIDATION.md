---
phase: 10
slug: execution-parallele-et-geometrie-partagee
status: approved
nyquist_compliant: true
wave_0_complete: false
created: 2026-12-15
---

# Phase 10 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Source : `10-RESEARCH.md` § Architecture de validation.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1 (`--strict-markers`, `--import-mode=importlib`), marqueurs `unit`, `fs`, `proc`, `e2e`, `bim` |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`) |
| **Quick run command** | `uv run pytest tests/unit tests/architecture tests/fs/test_engine_tick.py tests/fs/test_store_queue.py plugins/bim/tests/test_geomcache.py -x -q` |
| **Full suite command** | `uv run pytest -m "not e2e"` puis `uv run pytest -m e2e` |
| **Estimated runtime** | ~60 s (rapide) ; quelques minutes (suite complète) |

---

## Sampling Rate

- **After every task commit:** quick run command
- **After every plan wave:** `uv run pytest -m "not e2e"`, puis `uv run ruff check` et `uv run pyright`
- **Before `/gsd:verify-work`:** suite complète (e2e comprise) verte, puis la mesure de fin de phase
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

| Requirement | Behavior | Test Type | Automated Command | File Exists | Status |
|-------------|----------|-----------|-------------------|-------------|--------|
| EXE-01 | Section `[execution]` : défaut 1, refus sans budget ou sans `memory_mb` | unit | `uv run pytest tests/unit/test_config_execution.py -x -q` | ❌ W0 | ⬜ pending |
| EXE-01 | Admission (place, budget, ordre d'arrivée) et part de cœurs | unit | `uv run pytest tests/unit/test_admission.py -x -q` | ❌ W0 | ⬜ pending |
| EXE-01 | Réclamation gardée `count(*) < N` ; engine multi-tâches | fs | `uv run pytest tests/fs/test_store_queue.py tests/fs/test_engine_tick.py -k "claim_job or peek or parallel" -x -q` | ✅ à étendre | ⬜ pending |
| EXE-01 (obligatoire) | Délai d'une tâche : arbre tué, aucun PID survivant, l'autre réussit | proc | `uv run pytest tests/proc/test_engine_timeout.py -k parallel -x -q` | ✅ à étendre | ⬜ pending |
| EXE-01 (obligatoire) | Redémarrage avec deux tâches `running` → toutes `interrupted` | e2e/fs | `uv run pytest tests/e2e/test_jobs_restart.py tests/fs/test_supervisor_restart.py -k parallel -x -q` | ✅ à étendre | ⬜ pending |
| Obligatoires | Chemins, signature masquée, jeton refusé : inchangés | fs/e2e | `uv run pytest tests/fs/test_paths_real.py tests/e2e/test_callback_secret.py tests/fs/test_routes_jobs.py -q` | ✅ | ⬜ pending |
| Critère 2 | Cœur sans BIM | unit | `uv run pytest tests/architecture -q` | ✅ | ⬜ pending |
| EXE-02 | Cache de géométrie : aller-retour, clés, éviction, écriture concurrente | bim | `uv run pytest plugins/bim/tests/test_geomcache.py -x -q` | ❌ W0 | ⬜ pending |
| EXE-02 | Conflits et PNG identiques cache désactivé / froid / chaud | bim | `uv run pytest plugins/bim/tests/test_clash_cache.py -x -q` | ❌ W0 | ⬜ pending |
| EXE-02 | Doublons inverses choisis de façon canonique | bim | `uv run pytest plugins/bim/tests/test_grouping.py -k canonique -x -q` | ✅ à étendre | ⬜ pending |
| COMP-01 | Champs du résumé seulement ajoutés | bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -x -q` | ✅ à étendre | ⬜ pending |
| Règles | Règles EXE-01 et EXE-02 fixées avant la mesure ; rapports anonymes | fs | `uv run pytest tests/fs/test_bench_comparer.py tests/fs/test_bench_parallele.py tests/fs/test_mesures_anonymes.py -q` | ✅ / ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/_support/jobs.py::make_config` accepte une table `[execution]`
- [ ] `tests/unit/test_config_execution.py`, `tests/unit/test_admission.py`
- [ ] `plugins/bim/tests/test_geomcache.py`, `plugins/bim/tests/test_clash_cache.py`
- [ ] `tests/fs/test_bench_parallele.py`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Relecture des rapports de la phase 10 (anonymat, décisions) | EXE-01, EXE-02 | Jugement humain ; différable (`blocks: publication`) | Lire `docs/mesures/phase-10-*.md` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
