---
phase: 11
slug: chaine-a-l-echelle-et-preuve-sur-jeu-de-reference
status: approved
nyquist_compliant: true
wave_0_complete: false
created: 2026-12-15
---

# Phase 11 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Source : `11-RESEARCH.md` § Architecture de validation.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1 (`--strict-markers`, `--import-mode=importlib`), marqueurs `unit`, `fs`, `proc`, `e2e`, `bim` |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`) |
| **Quick run command** | `uv run pytest tests/fs/test_bench_comparer.py tests/fs/test_bench_sorties.py tests/fs/test_bench_campagne.py tests/fs/test_mesures_anonymes.py -x -q` |
| **Full suite command** | `uv run pytest -m "not e2e"` puis `uv run pytest -m e2e` |
| **Estimated runtime** | ~60 s (rapide) ; quelques minutes (suite complète) |

---

## Sampling Rate

- **After every task commit:** quick run command (ou commande `bim` pour les plans du paquet BCF et de COMP-01)
- **After every plan wave:** `uv run pytest -m "not e2e"`, `uv run ruff check`, `uv run ruff format --check`, `uv run pyright`
- **Before `/gsd:verify-work`:** gate complet vert, puis mesure de fin de phase ; la preuve des 18 paires après le geste humain
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

| Requirement | Behavior | Test Type | Automated Command | File Exists | Status |
|-------------|----------|-----------|-------------------|-------------|--------|
| PERF-05 | Règle `--echelle` fixée avant la mesure | fs | `uv run pytest tests/fs/test_bench_comparer.py -k echelle -x -q` | ❌ W0 | ⬜ pending |
| PERF-05 | Gestionnaire XML partagé : contenu BCF identique à l'empreinte figée | bim | `uv run pytest plugins/bim/bcf/tests/test_bcf_v3.py -k empreinte -x -q` | ❌ W0 | ⬜ pending |
| PERF-05 | Compteur `titles_spatial_s` | bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -k compteurs -x -q` | ✅ à étendre | ⬜ pending |
| PERF-06 | Règle `--preuve` (plafonds, statuts, non mesurées) | fs | `uv run pytest tests/fs/test_bench_comparer.py -k preuve -x -q` | ❌ W0 | ⬜ pending |
| PERF-06 | Inventaire de toutes les paires, sans nom en sortie | fs | `uv run pytest tests/fs/test_bench_campagne.py -k source -x -q` | ❌ W0 | ⬜ pending |
| MES-03 | Bilan final avant/après, anonyme | fs | `uv run pytest tests/fs/test_bench_comparer.py -k final -x -q` | ❌ W0 | ⬜ pending |
| COMP-01 | Clés v0.1.0 présentes, seuls ajouts `timings` et `snapshots` | bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -k compat -x -q` | ✅ à étendre | ⬜ pending |
| COMP-01 | Contrat consommateur du pipeline | bim | `uv run pytest plugins/bim/tests/test_contrat_consommateur.py -x -q` | ❌ W0 | ⬜ pending |
| COMP-01 | `sorties.py --contrat` et contenu BCF comparé | fs | `uv run pytest tests/fs/test_bench_sorties.py -k "contrat or bcf" -x -q` | ❌ W0 | ⬜ pending |
| Obligatoires | Chemins, arbre tué, `interrupted`, signature masquée, jeton refusé | fs/proc/e2e | gate | ✅ | ⬜ pending |
| Architecture | Cœur sans BIM ; bancs sans `bcf` | unit | `uv run pytest tests/architecture tests/plugins -q` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/fs/test_bench_comparer.py` : JSON synthétiques pour `--echelle`, `--preuve`, bilan final
- [ ] `tests/fs/test_bench_sorties.py` : campagnes factices avec `conflits.bcf` et sorties contraires au contrat
- [ ] `tests/fs/test_bench_campagne.py` : `input.json` factices, dépôt factice
- [ ] `plugins/bim/bcf/tests/test_bcf_v3.py` : empreinte figée avant le correctif
- [ ] `plugins/bim/tests/test_contrat_consommateur.py`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Relecture des rapports de la phase 11 | MES-03 | Jugement humain ; différable (`blocks: publication`) | Lire `docs/mesures/phase-11-*.md` |
| Fichiers des 18 paires du run terrain | PERF-06 | Geste humain (fichiers détenus par le testeur) | Voir le plan de preuve des 18 paires |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
