"""Règle fixe EXE-01, configuration de banc, gardes et rapport anonyme du banc parallèle (10-10)."""

from __future__ import annotations

import importlib.util
import json
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.fs

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "bench" / "parallele.py"


def _load() -> Any:
    spec = importlib.util.spec_from_file_location("parallele_bench", SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["parallele_bench"] = mod
    spec.loader.exec_module(mod)
    return mod


P = _load()
LABELS = ("paire-01", "paire-02")


def _sc(
    n: int,
    makespan: float,
    *,
    sha: dict[str, str] | None = None,
    hausse: int = 100,
    phys: int = 8000,
    statut: str = "mesuré",
    motif: str = "",
    tasks: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    shas = sha or {lab: f"h-{lab}" for lab in LABELS}
    taches = tasks or [
        {
            "label": lab,
            "status": "succeeded",
            "error_code": None,
            "duration_s": makespan,
            "peak_job_mb": 500,
            "clashes_sha256": shas[lab],
        }
        for lab in LABELS
    ]
    return {
        "n": n,
        "statut": statut,
        "motif": motif,
        "budget_mb": n * 8192,
        "makespan_s": makespan,
        "taches": taches,
        "commit_hausse_max_mb": hausse,
        "phys_dispo_min_mb": phys,
        "rappels_recus": len(taches),
    }


def _trois() -> dict[int, dict[str, Any]]:
    return {1: _sc(1, 600), 2: _sc(2, 330), 4: _sc(4, 320)}


def test_regle_plus_petit_n_a_10_pourcent() -> None:
    reg = P.regle(_trois())
    assert reg["recommande"] == 2
    assert reg["phrase"] == (
        "Nombre de tâches en parallèle recommandé : 2 (makespan 330 s contre 600 s pour N = 1)."
    )


def test_regle_n_invalide_memoire_physique() -> None:
    s = _trois()
    s[4] = _sc(4, 320, phys=800)
    reg = P.regle(s)
    assert reg["scenarios"][4]["valide"] is False
    assert reg["scenarios"][4]["motif"] == "mémoire physique disponible sous 1 024 Mio"


def test_regle_memory_limit() -> None:
    s = _trois()
    tasks = _sc(2, 330)["taches"]
    tasks[0].update(status="failed", error_code="memory_limit")
    s[2] = _sc(2, 330, tasks=tasks)
    reg = P.regle(s)
    assert reg["scenarios"][2]["valide"] is False
    assert "memory_limit" in reg["scenarios"][2]["motif"]
    assert reg["recommande"] == 4


def test_regle_conflits_differents() -> None:
    s = _trois()
    s[4] = _sc(4, 320, sha={"paire-01": "h-paire-01", "paire-02": "autre"})
    reg = P.regle(s)
    assert reg["scenarios"][4]["valide"] is False
    assert reg["recommande"] == 2


def test_regle_commit_au_dela_du_budget() -> None:
    s = _trois()
    s[2] = _sc(2, 330, hausse=2 * 8192 + 1)
    reg = P.regle(s)
    assert reg["scenarios"][2]["valide"] is False
    assert reg["recommande"] == 4


def test_regle_p1_invalide() -> None:
    s = _trois()
    s[1] = _sc(1, 600, hausse=10**6)
    reg = P.regle(s)
    assert reg["verdict"] == "indéterminé"
    assert reg["recommande"] is None
    assert reg["phrase"].startswith("Nombre de tâches en parallèle recommandé : indéterminé (")
    assert reg["phrase"].endswith(").")


def test_regle_non_mesure_et_interrompu() -> None:
    s = _trois()
    s[4] = _sc(4, 0, statut="non mesuré", motif="budget mémoire au-delà de la mémoire physique")
    s[2] = _sc(2, 330, statut="interrompu pour protection", motif="chien de garde")
    reg = P.regle(s)
    assert reg["scenarios"][4]["valide"] is False
    assert "budget mémoire" in reg["scenarios"][4]["motif"]
    assert reg["scenarios"][2]["valide"] is False
    assert reg["scenarios"][2]["motif"] == "chien de garde"
    s[1] = _sc(1, 0, statut="non mesuré", motif="budget de temps épuisé")
    assert P.regle(s)["verdict"] == "indéterminé"


def _toml(tmp_path: Path, n: int = 2) -> str:
    ifc_root = tmp_path / "depot"
    work = tmp_path / "travail"
    ifc_root.mkdir(exist_ok=True)
    work.mkdir(exist_ok=True)
    pairs = [
        {"label": lab, "settings": {"snapshot_size": 640 + i, "threads": 2}}
        for i, lab in enumerate(LABELS)
    ]
    return P.runner_toml(
        n=n,
        memory_mb=8192,
        port=18765,
        token_sha256="a" * 64,
        ifc_root=str(ifc_root),
        work_root=str(work),
        cache_dir=str(tmp_path / "cache"),
        python=sys.executable,
        timeout_s=3600,
        pairs=pairs,
        settings_overrides=[("threads", 4)],
        bcf_exe=None,
    )


def test_runner_toml_valide(tmp_path: Path) -> None:
    text = _toml(tmp_path)
    from deskgate.core.config import parse_config

    cfg = parse_config(text, "test")
    assert cfg.execution.max_parallel_jobs == 2
    assert cfg.execution.memory_budget_mb == 16384
    assert set(cfg.capabilities) == {"bench.paire-01", "bench.paire-02"}
    cap = cfg.capabilities["bench.paire-02"]
    assert cap.memory_mb == 8192
    assert cap.path_params == ["ifc_a", "ifc_b"]
    assert cap.entry == "deskgate_bim.clash:run"
    assert cap.settings["snapshot_size"] == 641
    assert cap.settings["threads"] == 4
    assert str(cap.settings["geometry_cache_dir"]).endswith("/cache")
    assert {m.container for m in cfg.paths.mapping} == {"/data", "/travail"}
    assert tomllib.loads(text)["host"] == "127.0.0.1"
    with pytest.raises(ValueError):
        _toml(tmp_path, n=64)


def test_chemin_conteneur(tmp_path: Path) -> None:
    root = tmp_path / "depot"
    assert P.container_path(str(root / "sous" / "a.ifc"), str(root)) == "/data/sous/a.ifc"
    with pytest.raises(ValueError):
        P.container_path(str(tmp_path / "ailleurs" / "a.ifc"), str(root))


def _ecrire(out: Path, scenarios: dict[int, dict[str, Any]]) -> None:
    for n, sc in scenarios.items():
        (out / f"P{n}").mkdir(parents=True, exist_ok=True)
        (out / f"P{n}" / "scenario.json").write_text(json.dumps(sc), encoding="utf-8")


def test_rapport_anonyme(tmp_path: Path) -> None:
    _ecrire(tmp_path / "out", _trois())
    dest = tmp_path / "rapport" / "r"
    args = ["rapport", "--out", str(tmp_path / "out"), "--dest", str(dest)]
    assert P.main(args) == 0
    md = dest.with_name("r.md").read_text(encoding="utf-8")
    js = dest.with_name("r.json").read_text(encoding="utf-8")
    for text in (md, js):
        assert ":\\" not in text
        assert ".ifc" not in text.lower()
    assert "Nombre de tâches en parallèle recommandé : 2" in md
    assert "h-paire" not in md + js
    interdits = tmp_path / "interdits.txt"
    interdits.write_text("zebulon\n", encoding="utf-8")
    refus = tmp_path / "refus" / "r"
    code = P.main([*args[:-1], str(refus), "--interdits", str(interdits), "--titre", "Zebulon"])
    assert code == 3
    assert not refus.with_name("r.md").exists()
    assert not refus.with_name("r.json").exists()


def test_rapport_sans_cache(tmp_path: Path) -> None:
    _ecrire(tmp_path / "out", _trois())
    _ecrire(tmp_path / "sans", {1: _sc(1, 610), 2: _sc(2, 540)})
    base = ["rapport", "--out", str(tmp_path / "out")]
    assert P.main([*base, "--dest", str(tmp_path / "a")]) == 0
    assert (
        P.main([*base, "--dest", str(tmp_path / "b"), "--sans-cache", str(tmp_path / "sans")]) == 0
    )
    a = json.loads((tmp_path / "a.json").read_text(encoding="utf-8"))
    b = json.loads((tmp_path / "b.json").read_text(encoding="utf-8"))
    assert a["phrase"] == b["phrase"]
    md = (tmp_path / "b.md").read_text(encoding="utf-8")
    assert "Ordonnancement seul (cache de géométrie désactivé, information hors règle)" in md
    assert "610.0" in md and "540.0" in md
    assert "La recommandation vaut pour la configuration livrée" in md
    assert "sans_cache" in b and "sans_cache" not in a


def test_prevol_refuse() -> None:
    assert P.prevol(32768, 20000, 1024) is not None
    assert P.prevol(8192, 20000, 1024) is None


def test_garde_tue_une_fois() -> None:
    appels: list[int] = []
    garde = P.Garde(1024, lambda: appels.append(1))
    for dispo in (3000, 2000):
        assert garde.observe(dispo) is False
    assert appels == []
    assert garde.observe(900) is True
    assert garde.observe(800) is True
    assert appels == [1]


def test_taskkill_args() -> None:
    assert P.taskkill_args(1234) == ["taskkill", "/PID", "1234", "/T", "/F"]


def test_budget_epuise() -> None:
    assert P.budget_epuise(0.0, 1800.0, 0.4) is True
    assert P.budget_epuise(0.0, 1800.0, 0.6) is False
    assert P.budget_epuise(0.0, 10**9, None) is False
