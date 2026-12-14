---
phase: 6
slug: mesure-par-etape
status: draft
nyquist_compliant: true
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
| MES-01 | Job réel : `summary.timings.stages` liste les étapes dans l'ordre (`open, tree_init, select_a, …, finalize`), `seconds >= 0` | bim/proc | `uv run pytest plugins/bim/tests/test_clash_timings.py -k etapes -x` | ❌ W0 | ⬜ pending |
| MES-01 | Étapes non exécutées absentes | bim/proc | `uv run pytest plugins/bim/tests/test_clash_timings.py -k absentes -x` | ❌ W0 | ⬜ pending |
| MES-02 | Pic d'étape : enfant qui alloue 200 Mo, `peak_exact` cohérent, `commit_end_mb` en baisse | unit Windows | `uv run pytest plugins/bim/tests/test_stages_windows.py -x` | ❌ W0 | ⬜ pending |
| MES-02 | Échantillonneur : arrêt propre, `sample_gap_max_s` | unit | `uv run pytest plugins/bim/tests/test_stages.py -k echantillonneur -x` | ❌ W0 | ⬜ pending |
| MES-02 | Job en échec : `stages.jsonl` garde l'étape fatale ouverte | bim/proc | `uv run pytest plugins/bim/tests/test_clash_timings.py -k echec -x` | ❌ W0 | ⬜ pending |
| COMP-01 (préparé) | Clés v0.1.0 de `summary` conservées, `data` et `clashes.json` inchangés, `timings` < 16 Ko, sans NaN | bim | `uv run pytest plugins/bim/tests/test_clash_timings.py -k compat -x` | ❌ W0 | ⬜ pending |
| Critère 3 | Rejeu du post-traitement sans détection, `bcf-input.json` identique | bim | `uv run pytest plugins/bim/tests/test_bench_replay.py -x` | ❌ W0 | ⬜ pending |
| Critère 3 | Coût d'écriture BCF par sujet, sans importer `deskgate_bcf` | bim | `uv run pytest plugins/bim/tests/test_bench_bcf.py -x` | ❌ W0 | ⬜ pending |
| Critère 4 | Pilote : Job à plafond relevé, délai, rapport anonymisé | proc | `uv run pytest tests/proc/test_bench_driver.py -x` | ❌ W0 | ⬜ pending |
| Critère 4 (06-05) | Équivalence du code mesuré avec v0.1.0 : clashes.json, bcf-input.json, PNG et BCF identiques sur 4 scènes | script bim | `uv run python scripts/bench/equivalence_v010.py --out <scratch> --python <env bim> --bcf-exe <deskgate-bcf.exe>` (code 0) | ❌ W0 | ⬜ pending |
| Critère 4 (06-06) | Inventaire des paires rejouables, dédoublonnage, interdits dérivés, budget épuisé sans run | fs | `uv run pytest tests/fs/test_bench_campagne.py -x` | ❌ W0 | ⬜ pending |
| Critère 4 (06-06) | Rapport par étape, étape fatale, pic pilote, rapport partiel, refus d'un terme interdit (mot entier), aucun faux positif, mode `--check` | fs | `uv run pytest tests/fs/test_bench_rapport.py -x` | ❌ W0 | ⬜ pending |
| Dépôt public (06-06) | Aucun chemin ni nom de fichier IFC dans `docs/mesures/` | fs | `uv run pytest tests/fs/test_mesures_anonymes.py -x` | ❌ W0 | ⬜ pending |
| Règles | Cœur sans BIM, aucun `shell=True`, frontière GPL | unit | `uv run pytest tests/architecture -x` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `plugins/bim/tests/test_stages.py` — enregistreur, agrégation, exception, JSON strict, échantillonneur
- [ ] `plugins/bim/tests/test_stages_windows.py` — pic réel, commit après libération, job immédiat
- [ ] `plugins/bim/tests/test_clash_timings.py` — étapes, absentes, échec, compatibilité, taille
- [ ] `plugins/bim/tests/test_bench_replay.py`, `plugins/bim/tests/test_bench_bcf.py`, `tests/proc/test_bench_driver.py`
- [ ] `scripts/bench/equivalence_v010.py` (exécuté une fois en 06-05, puis au pré-vol de 06-07)
- [ ] `tests/fs/test_bench_campagne.py`, `tests/fs/test_bench_rapport.py`, `tests/fs/test_mesures_anonymes.py`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Mesure de référence sur la maquette lourde réelle (paires rejouables sur ce PC) | MES-01, MES-02 (critère 4) | Fichier réel hors dépôt ; pire cas = nombre de paires × 3 h (27 h pour 9 paires) plus 13 h de banc, estimation réaliste 2 à 8 h, campagne bornée à 8 h par budget (`mesurer --budget-h 6`, `banc --budget-h 2`), rapport partiel accepté | Automatisé en 06-07 (pilote, plafond 24 Go, délai 3 h par paire) ; seule la relecture du rapport anonymisé est humaine (différable 06-D1, retient la publication) |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
