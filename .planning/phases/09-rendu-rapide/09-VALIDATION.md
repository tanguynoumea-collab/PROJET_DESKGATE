---
phase: 9
slug: rendu-rapide
status: approved
nyquist_compliant: true
wave_0_complete: true
created: 2026-12-14
---

# Phase 9 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Source : `09-RESEARCH.md` § Architecture de validation.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1 (`--strict-markers`, `--import-mode=importlib`), marqueurs `unit`, `fs`, `proc`, `bim` |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`) |
| **Quick run command** | `uv run pytest plugins/bim/tests/test_raster.py plugins/bim/tests/test_render.py plugins/bim/tests/test_snapshots.py tests/architecture -x -q` |
| **Full suite command** | `uv run pytest -m "not e2e"` |
| **Estimated runtime** | ~60 s (rapide) ; quelques minutes (suite complète) |

---

## Sampling Rate

- **After every task commit:** quick run command
- **After every plan wave:** `uv run pytest -m "not e2e"`, puis `uv run ruff check` et `uv run pyright`
- **Before `/gsd:verify-work`:** suite complète verte, puis la mesure de fin de phase
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

| Requirement | Behavior | Test Type | Automated Command | File Exists | Status |
|-------------|----------|-----------|-------------------|-------------|--------|
| PERF-03 | Élimination sans perte : octets identiques avec et sans élimination | bim | `uv run pytest plugins/bim/tests/test_raster.py -k invariance -x -q` | ❌ W0 | ⬜ pending |
| PERF-03 | Réseau fin vu de loin visible (règle des segments) | bim | `uv run pytest plugins/bim/tests/test_raster.py -k reseau_fin -x -q` | ❌ W0 | ⬜ pending |
| PERF-03 | Compteurs de rendu dans `summary.timings.counters` | proc/bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -k compteurs_rendu -x -q` | ✅ à étendre | ⬜ pending |
| Critère 3 | Oracle par rayons : 0 erreur pour le z-buffer ; bruit 1e-7 m sans effet | bim | `uv run pytest plugins/bim/tests/test_raster.py -k "oracle or bruit" -x -q` | ❌ W0 | ⬜ pending |
| PERF-04 | Octets identiques selon le nombre de processus ; échéance ; pool cassé non fatal | proc/bim | `uv run pytest plugins/bim/tests/test_render_pool.py -x -q` | ❌ W0 | ⬜ pending |
| PERF-04, règle 3 | Processus de rendu dans le Job du plugin (`TotalProcesses`) ; magasin sans manifeste en série | proc/bim | `uv run pytest plugins/bim/tests/test_render_pool.py -k "job or manifeste" -x -q` | ❌ W0 | ⬜ pending |
| PERF-04, critère 3 | Banc de rendu seul : octets selon N, sujets de référence contre l'oracle, `--out` non vide refusé | proc/bim | `uv run pytest plugins/bim/tests/test_bench_render.py -x -q` | ❌ W0 | ⬜ pending |
| PERF-04 | Rapport du banc : règle du défaut de `render_workers`, écart à H5, identité des octets, anonymat | fs | `uv run pytest tests/fs/test_bench_banc_rendu.py -q` | ❌ W0 | ⬜ pending |
| PERF-04, critère 3 | Défauts du code (`render_workers`, puis `render_engine`) égaux aux décisions des rapports commités ; README cohérent | unit | `uv run pytest plugins/bim/tests/test_render_default.py -q` | ❌ W0 | ⬜ pending |
| PERF-04 | Réglages `render_workers` et `render_engine` invalides refusés | proc/bim | `uv run pytest plugins/bim/tests/test_clash_errors.py -k render -x -q` | ✅ à étendre | ⬜ pending |
| PERF-04 | Job réel : mêmes PNG entre deux exécutions et selon le nombre de processus | proc/bim | `uv run pytest plugins/bim/tests/test_clash_snapshots.py -k processus -x -q` | ✅ à étendre | ⬜ pending |
| Contrat image | PNG valide, taille, ≤ 2 Mio, rouge et bleu présents | bim | `uv run pytest plugins/bim/tests/test_render.py -x -q` | ✅ à adapter | ⬜ pending |
| Critère 3 | Règle fixe du moteur (3 critères, motif) | fs | `uv run pytest tests/fs/test_bench_comparer.py -k moteur -x -q` | ❌ W0 | ⬜ pending |
| Règles | Modules de rendu sans IfcOpenShell, aucun `shell=True` ; rapports anonymes | unit/fs | `uv run pytest tests/architecture tests/fs/test_mesures_anonymes.py -x -q` | ✅ à étendre | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `plugins/bim/tests/envside/raster_probe.py` + `plugins/bim/tests/test_raster.py`
- [ ] `plugins/bim/tests/envside/render_pool_probe.py` + `plugins/bim/tests/test_render_pool.py`
- [ ] règle du moteur dans `scripts/bench/` et ses tests `tests/fs`
- [ ] `plugins/bim/bench/render_bench.py`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Une dizaine d'images z-buffer à côté de celles de la phase 7 et de la série D ; BCF ouvert dans BIMcollab Zoom (images en palette affichées, couleurs A et B justes) | PERF-03, critère 3 | Jugement visuel, logiciel tiers ; différable (`blocks: publication`) | Ouvrir les images et un BCF de la mesure de fin de phase |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
