---
phase: 8
slug: triangulation-unique-et-magasin-de-maillages
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-14
---

# Phase 8 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Source : `08-RESEARCH.md` § Architecture de validation.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1 (`--strict-markers`, `--import-mode=importlib`), marqueurs `unit`, `fs`, `proc`, `bim` |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`) |
| **Quick run command** | `uv run pytest -m unit plugins/bim/tests/test_meshstore.py plugins/bim/tests/test_snapshots.py tests/plugins/test_contract_equality.py tests/architecture -x` |
| **Full suite command** | `uv run pytest -m "not e2e"` |
| **Estimated runtime** | ~30 s (rapide) ; quelques minutes (suite complète) |

---

## Sampling Rate

- **After every task commit:** quick run command
- **After every plan wave:** `uv run pytest -m "not e2e"`, puis `uv run ruff check` et `uv run pyright`
- **Before `/gsd:verify-work`:** gate complet vert, puis campagne C et D, rapports et comparatif commités (anonymes)
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Requirement | Behavior | Test Type | Automated Command | File Exists | Status |
|-------------|----------|-----------|-------------------|-------------|--------|
| PERF-01 | Magasin `deskgate-meshes` v1 : aller-retour exact, index trié, refus des cas invalides | unit | `uv run pytest plugins/bim/tests/test_meshstore.py -x` | ❌ W0 | ⬜ pending |
| PERF-01 | Format figé = `docs/contrats/deskgate-meshes-v1.md` | unit | `uv run pytest tests/plugins/test_contract_equality.py -x` | ❌ à étendre | ⬜ pending |
| PERF-01 | Lots croissants, ordre de priorité, échéance | unit | `uv run pytest plugins/bim/tests/test_snapshots.py -x` | ✅ à étendre | ⬜ pending |
| PERF-01 | Maillages identiques par GUID (threads, lots) ; un GUID écrit une fois | bim | `uv run pytest plugins/bim/tests/test_triangulate.py -x` | ❌ W0 | ⬜ pending |
| PERF-01 | Une seule triangulation après détection, compteurs, ordre des étapes par mode | proc/bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -x` | ✅ à étendre | ⬜ pending |
| PERF-01 / COMP-01 | Sorties identiques `child` contre `inline` ; clés du résumé inchangées | proc/bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -k "deterministe or compat" -x` | ✅ à étendre | ⬜ pending |
| PERF-01 | Enfant mort avant/après le point de reprise ; délai : aucun PID survivant | bim | `uv run pytest plugins/bim/tests/test_detection_child.py -x` | ❌ W0 | ⬜ pending |
| PERF-01 | Codes d'erreur relevés depuis l'enfant | proc/bim | `uv run pytest plugins/bim/tests/test_clash_errors.py -x` | ✅ | ⬜ pending |
| Règles | Aucun `shell=True` dans `plugins/bim/src`, frontières d'import | unit | `uv run pytest tests/architecture -x` | ✅ à étendre | ⬜ pending |
| Critère 3 | Règle fixe de la frontière dans `comparer.py`, `campagne.py --setting`, anonymat | fs | `uv run pytest tests/fs/test_bench_comparer.py tests/fs/test_bench_campagne.py -x` | ✅ à étendre | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `plugins/bim/tests/test_meshstore.py`
- [ ] `plugins/bim/tests/test_triangulate.py` + `envside/triangulate_probe.py`
- [ ] `plugins/bim/tests/test_detection_child.py` + enfant factice dans `envside/`
- [ ] scène synthétique moyenne pour le test de délai
- [ ] extension de `tests/architecture/test_import_boundaries.py` à `plugins/bim/src`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Mesure séries C et D sur les 4 paires de référence | PERF-01, critère 3 | Maquettes réelles hors dépôt | Campagne lancée par l'orchestrateur en arrière-plan, rapports anonymes dans `docs/mesures/` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
