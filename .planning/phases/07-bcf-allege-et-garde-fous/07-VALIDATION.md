---
phase: 7
slug: bcf-allege-et-garde-fous
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-14
---

# Phase 7 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Source : `07-RESEARCH.md` § Validation Architecture (table complète, tests existants à modifier, proxy BIMcollab Zoom).

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1 (`--strict-markers`, `--import-mode=importlib`), marqueurs `unit`, `fs`, `proc`, `bim` |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`) |
| **Quick run command** | `uv run pytest -m unit plugins/bim/tests/test_params.py plugins/bim/tests/test_bcfdoc.py plugins/bim/tests/test_snapshots.py tests/plugins/test_contract_equality.py tests/architecture -x` |
| **Full suite command** | `uv run pytest -m "not e2e"` |
| **Estimated runtime** | ~30 s (rapide) ; quelques minutes (suite complète) |

---

## Sampling Rate

- **After every task commit:** quick run command
- **After every plan wave:** `uv run pytest plugins/bim plugins/bim/bcf tests/plugins tests/unit/test_bcf_check.py -m "bim or unit or proc"`, puis `uv run ruff check` et `uv run pyright`
- **Before `/gsd:verify-work`:** gate complet du profil vert, plus la mesure intermédiaire
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Requirement | Behavior | Test Type | Automated Command | File Exists | Status |
|-------------|----------|-----------|-------------------|-------------|--------|
| BCF-01 | Une seule image par sujet (`snapshot.png`), PNG valide | bim/proc | `uv run pytest plugins/bim/tests/test_clash_bcf.py -x` | ✅ à réécrire | ⬜ pending |
| BCF-01 | Pixels « only » inchangés, plus de contexte | bim | `uv run pytest plugins/bim/tests/test_render.py -x` | ✅ à adapter | ⬜ pending |
| BCF-02 | Document v3 sans contexte ; writer v3 un seul point de vue ; contrat v3 en trois copies | unit/bim | `uv run pytest plugins/bim/tests/test_bcfdoc.py plugins/bim/bcf/tests/test_bcf_content.py tests/plugins/test_contract_equality.py -x` | ✅ à adapter | ⬜ pending |
| BCF-02 | Proxy Zoom : structure du `.bcf` | unit | `uv run pytest tests/unit/test_bcf_check.py -x` | ✅ à réécrire | ⬜ pending |
| BCF-03 | Défaut `group_radius == 0`, rayon > 0 regroupe | unit/bim | `uv run pytest plugins/bim/tests/test_params.py plugins/bim/tests/test_clash_limits.py -x` | ✅ à compléter | ⬜ pending |
| GARD-01 | Erreur d'image (MemoryError comprise) non fatale, disjoncteur, PNG trop gros | unit/bim | `uv run pytest plugins/bim/tests/test_snapshots.py plugins/bim/tests/test_clash_bcf.py -k "rendu_impossible or gros" -x` | ❌ W0 | ⬜ pending |
| GARD-02 | Budget de temps fusible, liste des sujets sans image | unit/bim | `uv run pytest plugins/bim/tests/test_snapshots.py plugins/bim/tests/test_clash_bcf.py -k budget -x` | ❌ W0 | ⬜ pending |
| GARD-03 | Plafond : ordre stable (pénétration puis GUID) | unit/bim | `uv run pytest plugins/bim/tests/test_snapshots.py plugins/bim/tests/test_clash_bcf.py -k plafond -x` | ❌ W0 | ⬜ pending |
| PERF-02 | Libération de l'arbre et des IFC (weakref), étapes `release_*` | bim | `uv run pytest plugins/bim/tests/test_release.py plugins/bim/tests/test_clash_timings.py -x` | ❌ W0 | ⬜ pending |
| Critère 6 | Comparateur de rapports, anonymat | fs | `uv run pytest tests/fs/test_bench_comparer.py tests/fs/test_mesures_anonymes.py -x` | ❌ W0 | ⬜ pending |
| Règles | Cœur sans BIM, aucun `shell=True`, frontière GPL | unit | `uv run pytest tests/architecture -x` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `plugins/bim/tests/test_snapshots.py` — GARD-01, GARD-02, GARD-03
- [ ] `plugins/bim/tests/test_release.py` + `plugins/bim/tests/envside/release_probe.py` — PERF-02
- [ ] `tests/fs/test_bench_comparer.py` — comparateur de rapports
- [ ] cas `schema_version: 3` dans `plugins/bim/bcf/tests/`
- [ ] `docs/contrats/bcf-write-v3.json` et ses deux copies

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Un `.bcf` de test s'ouvre dans BIMcollab Zoom : une image cadrée par sujet, A rouge et B bleu, aucun contexte gris | BCF-01, BCF-02 | Logiciel graphique tiers ; différable (`blocks: publication`) | Ouvrir le `.bcf` produit par la mesure intermédiaire dans BIMcollab Zoom et parcourir quelques sujets |
| Recul de la mémoire engagée sur jeu réel | PERF-02 | Mesure sur maquettes réelles hors dépôt | Lire le rapport de la mesure intermédiaire dans `docs/mesures/` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
