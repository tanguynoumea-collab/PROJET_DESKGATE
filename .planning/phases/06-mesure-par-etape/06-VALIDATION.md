---
phase: 6
slug: mesure-par-etape
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-14
---

# Phase 6 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution. Source : `06-RESEARCH.md` § Validation Architecture.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.1 (`--strict-markers`, `--import-mode=importlib`), marqueurs `unit`, `bim`, `proc` |
| **Config file** | `pyproject.toml` (`[tool.pytest.ini_options]`) |
| **Quick run command** | `uv run pytest -m unit plugins/bim/tests/test_stages.py tests/architecture -x` |
| **Full suite command** | `uv run pytest -m "not e2e"` |
| **Estimated runtime** | ~30 s (rapide) ; quelques minutes (suite complète, environnements uv des plugins) |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest -m unit plugins/bim/tests/test_stages.py tests/architecture -x`
- **After every plan wave:** Run `uv run pytest plugins/bim/tests -m "bim or unit"`
- **Before `/gsd:verify-work`:** Gate complet du profil vert (ruff, pyright, `pytest -m "not e2e"`, `uv build --all-packages`)
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Requirement | Behavior | Test Type | Automated Command | File Exists | Status |
|-------------|----------|-----------|-------------------|-------------|--------|
| MES-01 | Enregistreur : durée par étape, ordre, agrégation, fermeture sur exception | unit | `uv run pytest plugins/bim/tests/test_stages.py -x` | ❌ W0 | ⬜ pending |
| MES-01 | Job réel : `summary.timings.stages` liste les étapes dans l'ordre, `seconds >= 0` | bim/proc | `uv run pytest plugins/bim/tests/test_clash_timings.py -k etapes -x` | ❌ W0 | ⬜ pending |
| MES-01 | Étapes non exécutées absentes | bim/proc | `uv run pytest plugins/bim/tests/test_clash_timings.py -k absentes -x` | ❌ W0 | ⬜ pending |
| MES-02 | Pic d'étape : enfant qui alloue 200 Mo, `peak_exact` cohérent, `commit_end_mb` en baisse | unit Windows | `uv run pytest plugins/bim/tests/test_stages_windows.py -x` | ❌ W0 | ⬜ pending |
| MES-02 | Échantillonneur : arrêt propre, `sample_gap_max_s` | unit | `uv run pytest plugins/bim/tests/test_stages.py -k echantillonneur -x` | ❌ W0 | ⬜ pending |
| MES-02 | Job en échec : `stages.jsonl` garde l'étape fatale ouverte | bim/proc | `uv run pytest plugins/bim/tests/test_clash_timings.py -k echec -x` | ❌ W0 | ⬜ pending |
| COMP-01 (préparé) | Clés v0.1.0 de `summary` conservées, `data` et `clashes.json` inchangés, `timings` < 16 Ko, sans NaN | bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -k compat -x` | ❌ W0 | ⬜ pending |
| Critère 3 | Rejeu du post-traitement sans détection, `bcf-input.json` identique | bim | `uv run pytest plugins/bim/tests/test_bench_replay.py -x` | ❌ W0 | ⬜ pending |
| Critère 3 | Coût d'écriture BCF par sujet, sans importer `deskgate_bcf` | bim | `uv run pytest plugins/bim/tests/test_bench_bcf.py -x` | ❌ W0 | ⬜ pending |
| Critère 4 | Pilote : Job à plafond relevé, délai, rapport anonymisé | proc | `uv run pytest tests/proc/test_bench_driver.py -x` | ❌ W0 | ⬜ pending |
| Règles | Cœur sans BIM, aucun `shell=True`, frontière GPL | unit | `uv run pytest tests/architecture -x` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `plugins/bim/tests/test_stages.py` — enregistreur, agrégation, exception, JSON strict, échantillonneur
- [ ] `plugins/bim/tests/test_stages_windows.py` — pic réel, commit après libération, job immédiat
- [ ] `plugins/bim/tests/test_clash_timings.py` — étapes, absentes, échec, compatibilité, taille
- [ ] `plugins/bim/tests/test_bench_replay.py`, `plugins/bim/tests/test_bench_bcf.py`, `tests/proc/test_bench_driver.py`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Mesure de référence sur la maquette lourde réelle (paires rejouables sur ce PC) | MES-01, MES-02 (critère 4) | Fichier réel hors dépôt, ~1 h de calcul, PC libre en mémoire | Lancer le pilote du banc sur la paire lourde avec plafond 24 Go et délai 3 h ; relire le rapport anonymisé |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
