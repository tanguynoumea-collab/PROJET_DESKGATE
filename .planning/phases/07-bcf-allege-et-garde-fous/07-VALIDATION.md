---
phase: 7
slug: bcf-allege-et-garde-fous
status: approved
nyquist_compliant: true
wave_0_complete: true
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
| **Quick run command** | `uv run pytest -m unit plugins/bim/tests/test_params.py plugins/bim/tests/test_bcfdoc.py plugins/bim/tests/test_snapshots.py tests/plugins/test_contract_equality.py tests/unit/test_bcf_check.py tests/architecture -x` |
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
| BCF-01, BCF-02 | Contrat v3 en trois copies identiques | unit | `uv run pytest tests/plugins/test_contract_equality.py -x` (07-01) | ✅ à compléter | ⬜ pending |
| BCF-01, BCF-02 | Writer v3 : un point de vue, une image au plus, un commentaire ; v1/v2 inchangés | bim | `uv run pytest plugins/bim/bcf/tests/test_bcf_v3.py plugins/bim/bcf/tests/test_bcf_cli.py plugins/bim/bcf/tests/test_bcf_content.py -x` (07-01) | ❌ W0 (`test_bcf_v3.py`) | ⬜ pending |
| BCF-02 | Document v3 sans contexte, validé contre le contrat | unit | `uv run pytest -m unit plugins/bim/tests/test_bcfdoc.py -x` (07-04) | ✅ à adapter | ⬜ pending |
| BCF-01 | Une image par sujet, pixels « only » inchangés, `render_topic` | bim | `uv run pytest plugins/bim/tests/test_render.py -x` (07-04) | ✅ à adapter | ⬜ pending |
| BCF-01, BCF-02 | BCF de bout en bout : un point de vue, `snapshot.png`, aucun contexte calculé | bim/proc | `uv run pytest plugins/bim/tests/test_clash_bcf.py plugins/bim/tests/test_clash_timings.py plugins/bim/tests/test_bench_replay.py -x` (07-04) | ✅ à réécrire | ⬜ pending |
| BCF-01, BCF-02 | Proxy Zoom : forme v3 complète et comptes d'images | unit | `uv run pytest tests/unit/test_bcf_check.py -x` (07-05) | ✅ à réécrire | ⬜ pending |
| BCF-03 | Défaut `group_radius == 0`, un sujet par conflit sans paramètre | unit/bim | `uv run pytest -m unit plugins/bim/tests/test_params.py -x && uv run pytest plugins/bim/tests/test_clash_limits.py -x` (07-02) | ✅ à compléter | ⬜ pending |
| GARD-01, GARD-02, GARD-03 | Logique pure : priorité, plafond, échéance, lots, disjoncteur, PNG trop gros, sujet à objet manquant | unit | `uv run pytest -m unit plugins/bim/tests/test_snapshots.py -x` (07-02) | ❌ W0 | ⬜ pending |
| GARD-01, GARD-02, GARD-03 | Job réel : plafond, budget, erreur d'image non fatale, `summary.snapshots`, `params_obsolete` | bim/proc | `uv run pytest plugins/bim/tests/test_clash_snapshots.py plugins/bim/tests/test_clash_timings.py -x` (07-06) | ❌ W0 (`test_clash_snapshots.py`) | ⬜ pending |
| PERF-02 | Libération de l'arbre et des IFC (weakref), étapes `release_*` dans l'ordre | bim | `uv run pytest plugins/bim/tests/test_release.py plugins/bim/tests/test_clash_timings.py plugins/bim/tests/test_bench_replay.py -x` (07-07) | ❌ W0 (`test_release.py`, `envside/release_probe.py`) | ⬜ pending |
| PERF-02, critère 6 | Campagne à paramètres imposés, images dans le rapport, comparateur, anonymat | fs | `uv run pytest tests/fs/test_bench_campagne.py tests/fs/test_bench_rapport.py tests/fs/test_bench_comparer.py tests/fs/test_mesures_anonymes.py -x` (07-03) | ❌ W0 (`test_bench_comparer.py`) | ⬜ pending |
| PERF-02, critère 6 | Mesure intermédiaire consignée, conflits identiques, décisions des phases 8 et 9 | fs/mesure | `grep -q "Décisions proposées pour les phases 8 et 9" docs/mesures/phase-7-vs-v0.1.0.md && uv run pytest tests/fs/test_mesures_anonymes.py -x` (07-08) | ❌ produit par 07-08 | ⬜ pending |
| Règles | Cœur sans BIM, aucun `shell=True`, frontière GPL | unit | `uv run pytest tests/architecture -x` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `plugins/bim/tests/test_snapshots.py` — GARD-01, GARD-02, GARD-03 (07-02)
- [ ] `plugins/bim/bcf/tests/test_bcf_v3.py` + fixture `doc_v3` — BCF-01, BCF-02 (07-01)
- [ ] `docs/contrats/bcf-write-v3.json` et ses deux copies (07-01)
- [ ] `tests/fs/test_bench_comparer.py` — comparateur de rapports (07-03)
- [ ] `plugins/bim/tests/test_clash_snapshots.py` — garde-fous de bout en bout (07-06)
- [ ] `plugins/bim/tests/test_release.py` + `plugins/bim/tests/envside/release_probe.py` — PERF-02 (07-07)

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
