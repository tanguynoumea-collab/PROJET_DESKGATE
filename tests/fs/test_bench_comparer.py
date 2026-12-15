"""Comparateur de rapports de mesure : étapes, conflits, mémoire, décisions, anonymat (07-03)."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.fs

ROOT = Path(__file__).resolve().parents[2]
COMPARER = ROOT / "scripts" / "bench" / "comparer.py"
REFERENCE = ROOT / "docs" / "mesures" / "reference-v0.1.0.json"


def _stage(name: str, seconds: float, commit: int) -> dict[str, Any]:
    return {"name": name, "seconds": seconds, "commit_end_mb": commit, "peak_mb": commit}


def _pair(label: str, clashes: int, stages: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    return {
        "label": label,
        "status": "mesurée",
        "clashes": clashes,
        "total_s": 100.0,
        "peak_job_mb": 5000,
        "bcf_topics": 3,
        "stages": stages,
        **extra,
    }


def _report(
    pairs: list[dict[str, Any]], *, part: float = 30.0, images: dict[str, Any] | None = None
) -> dict[str, Any]:
    return {
        "environment": {
            "git": {"commit": "0123456789abcdef"},
            "limits": {"memory_mb": 8192, "timeout_s": 3600},
        },
        "indicators": {
            "part_ouverture_triangulation_pct": {"global": part},
            "images": images
            or {
                "ms_par_image": 500.0,
                "part_dessin_pct": 20.0,
                "part_png_pct": 10.0,
                "part_projection_pct": 40.0,
            },
            "seuil_pct": 40,
        },
        "pairs": pairs,
    }


def _avant(clashes: int = 12) -> dict[str, Any]:
    stages = [
        _stage("detect", 10.0, 4000),
        _stage("context", 5.0, 4000),
        _stage("triangulate_conflicts", 5.0, 3200),
        _stage("images", 20.0, 3200),
    ]
    return _report([_pair("paire-01", clashes, stages), _pair("paire-02", 5, stages)])


def _apres(
    clashes: int = 12, detect: int = 4000, release: int = 3000, ifc: int = 2500, **extra: Any
) -> dict[str, Any]:
    stages = [
        _stage("detect", 9.0, detect),
        _stage("release_detection", 1.0, release),
        _stage("triangulate_conflicts", 4.0, 3200),
        _stage("release_ifc", 0.5, ifc),
        _stage("images", 15.0, 2400),
    ]
    return _report(
        [_pair("paire-01", clashes, stages, **extra), _pair("paire-02", 5, stages, **extra)]
    )


def _write(path: Path, obj: Any) -> Path:
    path.write_text(json.dumps(obj), encoding="utf-8")
    return path


def _run(
    tmp_path: Path, avant: Any, apres: Any, *extra: str
) -> tuple[subprocess.CompletedProcess[str], Path]:
    dest = tmp_path / "cmp"
    cmd = [
        sys.executable,
        str(COMPARER),
        "--avant",
        str(_write(tmp_path / "avant.json", avant)),
        "--apres",
        f"serie={_write(tmp_path / 'apres.json', apres)}",
        "--dest",
        str(dest),
        *extra,
    ]
    return subprocess.run(cmd, capture_output=True, text=True, check=False), dest


def _md(dest: Path) -> str:
    return Path(f"{dest}.md").read_text(encoding="utf-8")


def test_etapes_supprimees_et_ajoutees(tmp_path: Path) -> None:
    r, dest = _run(tmp_path, _avant(), _apres())
    assert r.returncode == 0, r.stderr
    md = _md(dest)
    assert "context (supprimée)" in md
    assert "release_detection (ajoutée)" in md
    assert "release_ifc (ajoutée)" in md


def test_conflits_identiques(tmp_path: Path) -> None:
    r, dest = _run(tmp_path, _avant(), _apres())
    assert r.returncode == 0, r.stderr
    assert "Conflits identiques à la référence : oui (2/2)" in _md(dest)
    r, dest = _run(tmp_path, _avant(), _apres(clashes=11))
    md = _md(dest)
    assert "Conflits identiques à la référence : non (1/2)" in md
    assert "écart : paire-01 (serie)" in md


def test_recul_memoire(tmp_path: Path) -> None:
    r, dest = _run(tmp_path, _avant(), _apres())
    assert r.returncode == 0, r.stderr
    data = json.loads(Path(f"{dest}.json").read_text(encoding="utf-8"))
    recul = data["pairs"][0]["recul_mb"]["serie"]
    assert recul == {"apres_detection": 1000, "apres_liberation_ifc": 700}
    assert "| paire-01 | serie | 1000 | 700 |" in _md(dest)


def test_decisions_memoire_rendue_et_exe02(tmp_path: Path) -> None:
    apres = _apres()
    apres["indicators"]["part_ouverture_triangulation_pct"]["global"] = 45.0
    r, dest = _run(tmp_path, _avant(), apres)
    assert r.returncode == 0, r.stderr
    md = _md(dest)
    assert "mémoire rendue" in md
    assert "frontière de processus non requise" in md
    assert "EXE-02 candidat" in md
    assert "cible prioritaire = projection" in md


def test_decisions_memoire_non_rendue(tmp_path: Path) -> None:
    r, dest = _run(tmp_path, _avant(), _apres(release=4000))
    assert r.returncode == 0, r.stderr
    md = _md(dest)
    assert "non rendue" in md
    assert "détection en sous-processus" in md
    assert "EXE-02 à écarter" in md


def test_fusible_compte(tmp_path: Path) -> None:
    apres = _apres()
    apres["pairs"][0]["warnings"] = ["snapshots_budget_exceeded"]
    apres["pairs"][0]["snapshots"] = {"requested": 10, "rendered": 6, "over_budget": 4}
    r, dest = _run(tmp_path, _avant(), apres)
    assert r.returncode == 0, r.stderr
    md = _md(dest)
    assert "fusible déclenché : 1 paire(s)" in md
    assert "Images (serie) : demandées 10, rendues 6" in md


def test_terme_interdit_refuse(tmp_path: Path) -> None:
    interdits = tmp_path / "interdits.txt"
    interdits.write_text("zorglub\n", encoding="utf-8")
    r, dest = _run(
        tmp_path, _avant(), _apres(), "--interdits", str(interdits), "--titre", "zorglub"
    )
    assert r.returncode == 3
    assert "zorglub" not in r.stderr
    assert not Path(f"{dest}.md").exists()
    assert not Path(f"{dest}.json").exists()
    r, dest = _run(tmp_path, _avant(), _apres(), "--titre", "Comparatif C:\\x")
    assert r.returncode == 3
    assert not Path(f"{dest}.md").exists()


def test_entree_invalide(tmp_path: Path) -> None:
    r, dest = _run(tmp_path, {"sans": "pairs"}, _apres())
    assert r.returncode == 2
    assert not Path(f"{dest}.md").exists()
    r, _ = _run(tmp_path, _avant(), {"sans": "pairs"})
    assert r.returncode == 2


@pytest.mark.skipif(not REFERENCE.is_file(), reason="reference-v0.1.0.json absent")
def test_sur_la_reference(tmp_path: Path) -> None:
    dest = tmp_path / "cmp"
    r = subprocess.run(
        [
            sys.executable,
            str(COMPARER),
            "--avant",
            str(REFERENCE),
            "--apres",
            f"ref={REFERENCE}",
            "--dest",
            str(dest),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.returncode == 0, r.stderr
    assert "oui (4/4)" in _md(dest)
    assert json.loads(Path(f"{dest}.json").read_text(encoding="utf-8"))["series"] == ["ref"]


# ------------------------------------------------------------------------ frontière (08-02)


def _serie_front(
    images: int, *, pic: int = 5000, surcout: float | None = 1.2, status: str = "mesurée"
) -> dict[str, Any]:
    counters: dict[str, Any] = {} if surcout is None else {"detection_overhead_s": surcout}
    stages = [_stage("images", 20.0, images)]
    pairs = [
        _pair(lab, 5, stages, peak_job_mb=pic, counters=counters, status=status)
        for lab in ("paire-01", "paire-02")
    ]
    return _report(pairs)


def _sorties(identique: bool = True, temoin: str = "base", essai: str = "enfant") -> dict[str, Any]:
    return {
        "schema": 1,
        "comparaisons": [
            {"temoin": temoin, "essai": essai, "identique": identique, "paires_comparees": 2}
        ],
    }


def _run_front(
    tmp_path: Path, temoin: Any, essai: Any, sorties: Any, *extra: str
) -> tuple[subprocess.CompletedProcess[str], Path]:
    dest = tmp_path / "cmp"
    cmd = [
        sys.executable,
        str(COMPARER),
        "--avant",
        str(_write(tmp_path / "avant.json", _avant())),
        "--apres",
        f"base={_write(tmp_path / 'base.json', temoin)}",
        "--apres",
        f"enfant={_write(tmp_path / 'enfant.json', essai)}",
        "--dest",
        str(dest),
        "--frontiere",
        "base:enfant",
        "--sorties",
        str(_write(tmp_path / "sorties.json", sorties)),
        *extra,
    ]
    return subprocess.run(cmd, capture_output=True, text=True, check=False), dest


def _decision(dest: Path) -> dict[str, Any]:
    data = json.loads(Path(f"{dest}.json").read_text(encoding="utf-8"))
    return data["decisions"]["frontiere"]


def test_frontiere_retenue(tmp_path: Path) -> None:
    r, dest = _run_front(tmp_path, _serie_front(4000), _serie_front(400, pic=5100), _sorties())
    assert r.returncode == 0, r.stderr
    md = _md(dest)
    assert "Frontière de processus : retenue (4 critères tenus)." in md
    assert "## Frontière de processus de détection (phase 8)" in md
    assert "Seuils : gain ≥ 256 Mio, surcoût ≤ 5 s" in md
    assert _decision(dest)["verdict"] == "retenue"


def test_frontiere_sorties_differentes(tmp_path: Path) -> None:
    r, dest = _run_front(tmp_path, _serie_front(4000), _serie_front(400), _sorties(False))
    assert r.returncode == 0, r.stderr
    d = _decision(dest)
    assert d["verdict"] == "écartée"
    assert d["motif"].startswith("critère 1 :")


def test_frontiere_gain_insuffisant(tmp_path: Path) -> None:
    essai = _serie_front(400)
    essai["pairs"][1]["stages"] = [_stage("images", 20.0, 3900)]
    r, dest = _run_front(tmp_path, _serie_front(4000), essai, _sorties())
    assert r.returncode == 0, r.stderr
    d = _decision(dest)
    assert d["verdict"] == "écartée"
    assert d["motif"].startswith("critère 2 :")
    assert "paire-02" in d["motif"]


def test_frontiere_surcout(tmp_path: Path) -> None:
    r, dest = _run_front(tmp_path, _serie_front(4000), _serie_front(400, surcout=7.5), _sorties())
    assert r.returncode == 0, r.stderr
    d = _decision(dest)
    assert d["verdict"] == "écartée"
    assert d["motif"].startswith("critère 3 :")


def test_frontiere_pic(tmp_path: Path) -> None:
    r, dest = _run_front(tmp_path, _serie_front(4000), _serie_front(400, pic=5300), _sorties())
    assert r.returncode == 0, r.stderr
    d = _decision(dest)
    assert d["verdict"] == "écartée"
    assert d["motif"].startswith("critère 4 :")


def test_frontiere_premier_critere_en_defaut(tmp_path: Path) -> None:
    r, dest = _run_front(tmp_path, _serie_front(4000), _serie_front(3900, pic=9000), _sorties())
    assert r.returncode == 0, r.stderr
    assert _decision(dest)["motif"].startswith("critère 2 :")


def test_frontiere_indeterminee(tmp_path: Path) -> None:
    r, dest = _run_front(
        tmp_path, _serie_front(4000, status="échec"), _serie_front(400), _sorties()
    )
    assert r.returncode == 0, r.stderr
    d = _decision(dest)
    assert d["verdict"] == "indéterminée"
    assert d["motif"] == "aucune paire mesurée dans les deux séries"
    r, dest = _run_front(tmp_path, _serie_front(4000), _serie_front(400, surcout=None), _sorties())
    assert r.returncode == 0, r.stderr
    d = _decision(dest)
    assert d["verdict"] == "indéterminée"
    assert d["motif"].startswith("critère 3 : valeur absente")


def test_frontiere_options(tmp_path: Path) -> None:
    base, essai = _serie_front(4000), _serie_front(400)
    r, dest = _run_front(tmp_path, base, essai, _sorties(), "--frontiere", "base:inconnue")
    assert r.returncode == 2
    assert not Path(f"{dest}.md").exists()
    cmd = [
        sys.executable,
        str(COMPARER),
        "--avant",
        str(tmp_path / "avant.json"),
        "--apres",
        f"base={tmp_path / 'base.json'}",
        "--apres",
        f"enfant={tmp_path / 'enfant.json'}",
        "--dest",
        str(tmp_path / "sans"),
        "--frontiere",
        "base:enfant",
    ]
    assert subprocess.run(cmd, capture_output=True, text=True, check=False).returncode == 2
    r, dest = _run(tmp_path, _avant(), _apres())
    assert r.returncode == 0, r.stderr
    assert "Frontière" not in _md(dest)


# ------------------------------------------------------------------ règle du moteur (09-02)


def _banc(erreurs: int | None = 0) -> dict[str, Any]:
    oracle: dict[str, Any] = {
        "painter": {"sujets": 10, "echantillons": 20000, "exclus": 12, "erreurs": 1099}
    }
    if erreurs is not None:
        oracle["zbuffer"] = {"sujets": 10, "echantillons": 20000, "exclus": 12, "erreurs": erreurs}
    return {
        "schema": 1,
        "oracle": oracle,
        "decisions": {"render_workers": {"defaut": 8, "verdict": "fixé"}},
    }


def _serie_moteur(
    images_s: float | None = 20.0,
    pic: int | None = 5000,
    counters: dict[str, Any] | None = None,
    labels: tuple[str, ...] = ("paire-01", "paire-02"),
    par_paire: dict[str, float | None] | None = None,
) -> dict[str, Any]:
    pairs = []
    for lab in labels:
        s = (par_paire or {}).get(lab, images_s)
        stages = [] if s is None else [_stage("images", s, 3000)]
        pairs.append(_pair(lab, 5, stages, peak_job_mb=pic, counters=counters or {}))
    return _report(pairs)


def _run_moteur(
    tmp_path: Path, temoin: Any, essai: Any, banc: Any, *extra: str
) -> tuple[subprocess.CompletedProcess[str], Path]:
    dest = tmp_path / "cmp"
    cmd = [
        sys.executable,
        str(COMPARER),
        "--avant",
        str(_write(tmp_path / "avant.json", temoin)),
        "--apres",
        f"serie-e={_write(tmp_path / 'essai.json', essai)}",
        "--dest",
        str(dest),
        "--moteur",
        "serie-e",
        "--banc",
        str(_write(tmp_path / "banc.json", banc)),
        *extra,
    ]
    return subprocess.run(cmd, capture_output=True, text=True, check=False), dest


def _moteur(dest: Path) -> dict[str, Any]:
    data = json.loads(Path(f"{dest}.json").read_text(encoding="utf-8"))
    return data["decisions"]["moteur"]


def test_moteur_zbuffer_retenu(tmp_path: Path) -> None:
    r, dest = _run_moteur(tmp_path, _serie_moteur(100.0), _serie_moteur(40.0, pic=6000), _banc())
    assert r.returncode == 0, r.stderr
    md = _md(dest)
    assert "Moteur de rendu : z-buffer retenu (3 critères tenus)." in md
    assert "## Moteur de rendu (phase 9)" in md
    assert "Oracle : z-buffer 0 erreur(s) sur 20000 échantillons (10 sujets, 12 exclus)" in md
    assert _moteur(dest)["verdict"] == "zbuffer"


def test_moteur_a_corriger(tmp_path: Path) -> None:
    r, dest = _run_moteur(tmp_path, _serie_moteur(100.0), _serie_moteur(40.0), _banc(3))
    assert r.returncode == 0, r.stderr
    d = _moteur(dest)
    assert d["verdict"] == "à corriger"
    assert d["motif"].startswith("critère 1 :")
    assert "Moteur de rendu : z-buffer à corriger (" in _md(dest)


def test_moteur_peintre_temps(tmp_path: Path) -> None:
    essai = _serie_moteur(40.0, par_paire={"paire-02": 60.0})
    r, dest = _run_moteur(tmp_path, _serie_moteur(100.0), essai, _banc())
    assert r.returncode == 0, r.stderr
    d = _moteur(dest)
    assert d["verdict"] == "painter"
    assert d["motif"].startswith("critère 2 :")
    assert "paire-02" in d["motif"]
    assert "Moteur de rendu : peintre retenu (" in _md(dest)


def test_moteur_peintre_pic(tmp_path: Path) -> None:
    r, dest = _run_moteur(
        tmp_path, _serie_moteur(100.0, pic=5000), _serie_moteur(40.0, pic=7000), _banc()
    )
    assert r.returncode == 0, r.stderr
    d = _moteur(dest)
    assert d["verdict"] == "painter"
    assert d["motif"].startswith("critère 3 :")
    r, dest = _run_moteur(
        tmp_path, _serie_moteur(100.0, pic=9000), _serie_moteur(40.0, pic=9000), _banc()
    )
    assert r.returncode == 0, r.stderr
    d = _moteur(dest)
    assert d["verdict"] == "painter"
    assert d["motif"].startswith("critère 3 :")


def test_moteur_premier_critere(tmp_path: Path) -> None:
    r, dest = _run_moteur(tmp_path, _serie_moteur(100.0), _serie_moteur(90.0, pic=9000), _banc(2))
    assert r.returncode == 0, r.stderr
    assert _moteur(dest)["motif"].startswith("critère 1 :")


def test_moteur_indetermine(tmp_path: Path) -> None:
    r, dest = _run_moteur(tmp_path, _serie_moteur(100.0), _serie_moteur(40.0), _banc(None))
    assert r.returncode == 0, r.stderr
    d = _moteur(dest)
    assert d["verdict"] == "indéterminé"
    assert d["motif"] == "critère 1 : valeur absente"
    essai = _serie_moteur(40.0, par_paire={"paire-02": None})
    r, dest = _run_moteur(tmp_path, _serie_moteur(100.0), essai, _banc())
    assert r.returncode == 0, r.stderr
    d = _moteur(dest)
    assert d["verdict"] == "indéterminé"
    assert d["motif"] == "critère 2 : valeur absente (paire-02)"
    essai = _serie_moteur(40.0, labels=("paire-09",))
    r, dest = _run_moteur(tmp_path, _serie_moteur(100.0), essai, _banc())
    assert r.returncode == 0, r.stderr
    d = _moteur(dest)
    assert d["verdict"] == "indéterminé"
    assert d["motif"] == "aucune paire mesurée dans les deux séries"
    assert "Moteur de rendu : indéterminé (" in _md(dest)


def test_moteur_elimination(tmp_path: Path) -> None:
    compteurs = {"images_triangles": 1000, "images_triangles_culled": 30}
    r, dest = _run_moteur(
        tmp_path, _serie_moteur(100.0), _serie_moteur(40.0, counters=compteurs), _banc()
    )
    assert r.returncode == 0, r.stderr
    assert "Triangles écartés avant dessin : 3.0 %" in _md(dest)
    r, dest = _run_moteur(tmp_path, _serie_moteur(100.0), _serie_moteur(40.0), _banc())
    assert r.returncode == 0, r.stderr
    assert "Triangles écartés avant dessin" not in _md(dest)


def test_moteur_options(tmp_path: Path) -> None:
    temoin, essai = _serie_moteur(100.0), _serie_moteur(40.0)
    r, dest = _run_moteur(tmp_path, temoin, essai, _banc(), "--moteur", "inconnue")
    assert r.returncode == 2
    assert not Path(f"{dest}.md").exists()
    base = [
        sys.executable,
        str(COMPARER),
        "--avant",
        str(tmp_path / "avant.json"),
        "--apres",
        f"serie-e={tmp_path / 'essai.json'}",
        "--dest",
        str(tmp_path / "sans"),
    ]
    sans_banc = [*base, "--moteur", "serie-e", "--banc", str(tmp_path / "absent.json")]
    assert subprocess.run(sans_banc, capture_output=True, text=True, check=False).returncode == 2
    sans_moteur = [*base, "--banc", str(tmp_path / "banc.json")]
    assert subprocess.run(sans_moteur, capture_output=True, text=True, check=False).returncode == 2


# ------------------------------------------------------------ règle du cache de géométrie (10-09)


def _module() -> Any:
    spec = importlib.util.spec_from_file_location("comparer_cache", COMPARER)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["comparer_cache"] = mod
    spec.loader.exec_module(mod)
    return mod


LABELS = ("paire-01", "paire-02", "paire-03", "paire-04")


def _serie_cache(
    det: float, rendu: float, *, pic: float = 5000, premiere_det: float | None = None
) -> dict[str, dict[str, Any]]:
    """Quatre paires : détection répartie sur trois étapes, rendu sur une."""
    out: dict[str, dict[str, Any]] = {}
    for i, lab in enumerate(LABELS):
        d = premiere_det if (i == 0 and premiere_det is not None) else det
        stages = [
            _stage("triangulate_a", d * 0.3, 1000),
            _stage("triangulate_b", d * 0.3, 1000),
            _stage("detect", d * 0.4, 1000),
            _stage("triangulate_conflicts", rendu, 1000),
            _stage("images", 20.0, 1000),
        ]
        out[lab] = _pair(lab, 5, stages, peak_job_mb=pic)
    return out


def _sorties_cache(**ecart: Any) -> dict[str, Any]:
    pairs = []
    for lab in LABELS:
        p: dict[str, Any] = {
            "label": lab,
            "comparee": True,
            "clashes_identique": True,
            "bcf_input_identique": True,
            "png": {"differents": 0, "absents_essai": 0, "absents_temoin": 0},
        }
        if lab == LABELS[1]:
            p.update(ecart)
        pairs.append(p)
    return {
        "schema": 1,
        "comparaisons": [{"temoin": "f", "essai": "g", "identique": True, "pairs": pairs}],
    }


def _cache(
    temoin: dict[str, dict[str, Any]],
    essai: dict[str, dict[str, Any]],
    sorties: dict[str, Any] | None,
    memoire: float | None = 8192,
) -> dict[str, Any]:
    res: dict[str, Any] = _module().cache_geometrie(
        temoin, essai, sorties, ("f", "g"), memoire, LABELS[0]
    )
    return res


def test_cache_retenu_deux_usages() -> None:
    temoin = _serie_cache(100.0, 20.0)
    essai = _serie_cache(50.0, 10.0, premiere_det=101.0)
    res = _cache(temoin, essai, _sorties_cache())
    assert res["detection"]["phrase"] == (
        "Cache de géométrie, usage détection : retenu (4 critères tenus)."
    )
    assert res["rendu"]["phrase"] == "Cache de géométrie, usage rendu : retenu (4 critères tenus)."
    assert res["detection"]["somme_temoin_s"] == pytest.approx(400.0)


def test_cache_png_differents() -> None:
    sorties = _sorties_cache(png={"differents": 1, "absents_essai": 0, "absents_temoin": 0})
    res = _cache(_serie_cache(100.0, 20.0), _serie_cache(50.0, 10.0), sorties)
    assert res["detection"]["verdict"] == "retenu"
    assert res["rendu"]["verdict"] == "écarté"
    assert res["rendu"]["motif"].startswith("critère 1")
    assert res["rendu"]["phrase"].startswith("Cache de géométrie, usage rendu : écarté (critère 1")


def test_cache_conflits_differents() -> None:
    sorties = _sorties_cache(clashes_identique=False)
    res = _cache(_serie_cache(100.0, 20.0), _serie_cache(50.0, 10.0), sorties)
    for usage in ("detection", "rendu"):
        assert res[usage]["verdict"] == "écarté"
        assert res[usage]["motif"].startswith("critère 1")


def test_cache_gain_insuffisant() -> None:
    res = _cache(_serie_cache(100.0, 20.0), _serie_cache(90.0, 10.0), _sorties_cache())
    assert res["detection"]["verdict"] == "écarté"
    assert res["detection"]["motif"].startswith("critère 2")
    assert res["rendu"]["verdict"] == "retenu"


def test_cache_surcout_a_froid() -> None:
    essai = _serie_cache(50.0, 10.0, premiere_det=100.0 * 1.2 + 10.0)
    res = _cache(_serie_cache(100.0, 20.0), essai, _sorties_cache())
    assert res["detection"]["verdict"] == "écarté"
    assert res["detection"]["motif"].startswith("critère 3")


def test_cache_pic_memoire() -> None:
    essai = _serie_cache(50.0, 10.0)
    essai[LABELS[2]]["peak_job_mb"] = 5000 + 512
    res = _cache(_serie_cache(100.0, 20.0), essai, _sorties_cache())
    for usage in ("detection", "rendu"):
        assert res[usage]["verdict"] == "écarté"
        assert res[usage]["motif"].startswith("critère 4")


def test_cache_indetermine() -> None:
    temoin, essai = _serie_cache(100.0, 20.0), _serie_cache(50.0, 10.0)
    res = _cache(temoin, essai, None)
    for usage in ("detection", "rendu"):
        assert res[usage]["verdict"] == "indéterminé"
        assert res[usage]["phrase"].startswith("Cache de géométrie, usage ")
        assert "indéterminé (critère 1" in res[usage]["phrase"]
    echec = _serie_cache(100.0, 20.0)
    for p in echec.values():
        p["status"] = "échec"
    res = _cache(echec, essai, _sorties_cache())
    assert res["detection"]["motif"] == "aucune paire mesurée dans les deux séries"
    assert res["rendu"]["verdict"] == "indéterminé"


def _run_cache(
    tmp_path: Path, *extra: str, sorties: bool = True
) -> tuple[subprocess.CompletedProcess[str], Path]:
    dest = tmp_path / "cmp"
    sorties_json = _sorties_cache()
    sorties_json["comparaisons"][0].update({"temoin": "serie-f", "essai": "serie-g"})
    cmd = [
        sys.executable,
        str(COMPARER),
        "--avant",
        str(_write(tmp_path / "avant.json", _avant())),
        "--apres",
        f"serie-f={_write(tmp_path / 'f.json', _report(list(_serie_cache(100.0, 20.0).values())))}",
        "--apres",
        f"serie-g={_write(tmp_path / 'g.json', _report(list(_serie_cache(50.0, 10.0).values())))}",
        "--dest",
        str(dest),
        *extra,
    ]
    if sorties:
        cmd += ["--sorties", str(_write(tmp_path / "s.json", sorties_json))]
    return subprocess.run(cmd, capture_output=True, text=True, check=False), dest


def test_cache_cli(tmp_path: Path) -> None:
    r, dest = _run_cache(tmp_path, "--cache", "serie-f:serie-g")
    assert r.returncode == 0, r.stderr
    md = _md(dest)
    assert "## Cache de géométrie (phase 10)" in md
    assert "Cache de géométrie, usage détection : retenu (4 critères tenus)." in md
    assert "Cache de géométrie, usage rendu : retenu (4 critères tenus)." in md
    data = json.loads(Path(f"{dest}.json").read_text(encoding="utf-8"))
    assert data["decisions"]["cache"]["detection"]["verdict"] == "retenu"
    assert data["decisions"]["cache"]["rendu"]["verdict"] == "retenu"


def test_cache_cli_sans_sorties(tmp_path: Path) -> None:
    r, _ = _run_cache(tmp_path, "--cache", "serie-f:serie-g", sorties=False)
    assert r.returncode == 2
    r, dest = _run_cache(tmp_path, "--cache", "serie-f:inconnue")
    assert r.returncode == 2
    assert not Path(f"{dest}.md").exists()


def test_sorties_avec_frontiere_ou_cache(tmp_path: Path) -> None:
    r, _ = _run_cache(tmp_path)
    assert r.returncode == 2
    assert "--sorties n'a de sens qu'avec --frontiere ou --cache" in r.stderr


# ------------------------------------------------------------------ échelle PERF-05 (11-01)


def _post(
    sujets: int,
    *,
    titles: float = 10.0,
    bcf_doc: float = 5.0,
    tri: float = 100.0,
    bcf_write: float = 8.0,
    spatial: float | None = 2.0,
) -> list[dict[str, Any]]:
    return [
        _stage("titles", titles, 4000),
        _stage("bcf_doc", bcf_doc, 4000),
        _stage("triangulate_conflicts", tri, 4000),
        _stage("images", 20.0, 4000),
        _stage("bcf_write", bcf_write, 4000),
        _stage("finalize", 1.0, 4000),
    ]


def _pair_echelle(label: str, sujets: int, spatial: float | None = 2.0, **kw: float) -> Any:
    counters: dict[str, Any] = {} if spatial is None else {"titles_spatial_s": spatial}
    return _pair(label, 10, _post(sujets, **kw), bcf_topics=sujets, counters=counters)


def _serie_echelle(banc: Any = None, **kw: Any) -> dict[str, Any]:
    pairs = [
        _pair_echelle("paire-01", 1114, titles=0.2227, bcf_write=0.2227),
        _pair_echelle("paire-02", 2742, titles=0.5, bcf_write=0.5),
        _pair_echelle("paire-03", 3690, titles=0.7, bcf_write=0.7),
    ]
    rep = _report(pairs)
    rep["banc"] = {"bcf_scaling": banc if banc is not None else {"fit": {"exponent_k": 0.77}}}
    rep.update(kw)
    return rep


def _run_serie(
    tmp_path: Path, apres: Any, *extra: str, label: str = "serie-x"
) -> tuple[subprocess.CompletedProcess[str], Path]:
    dest = tmp_path / "cmp"
    cmd = [
        sys.executable,
        str(COMPARER),
        "--avant",
        str(_write(tmp_path / "avant.json", _avant())),
        "--apres",
        f"{label}={_write(tmp_path / 'apres.json', apres)}",
        "--dest",
        str(dest),
        *extra,
    ]
    return subprocess.run(cmd, capture_output=True, text=True, check=False), dest


def _decisions(dest: Path) -> dict[str, Any]:
    return json.loads(Path(f"{dest}.json").read_text(encoding="utf-8"))["decisions"]


def test_echelle_tenue(tmp_path: Path) -> None:
    r, dest = _run_serie(tmp_path, _serie_echelle(), "--echelle", "serie-x")
    assert r.returncode == 0, r.stderr
    assert "Échelle PERF-05 (serie-x) : tenu (" in _md(dest)
    assert _decisions(dest)["echelle"]["verdict"] == "tenu"
    assert _decisions(dest)["echelle"]["banc_exposant"] == 0.77


def test_echelle_bcf_plus_longue(tmp_path: Path) -> None:
    rep = _serie_echelle()
    rep["pairs"][2] = _pair_echelle("paire-03", 3690, tri=1.0, bcf_write=500.0)
    r, dest = _run_serie(tmp_path, rep, "--echelle", "serie-x")
    assert r.returncode == 0, r.stderr
    e = _decisions(dest)["echelle"]
    assert e["verdict"] == "non tenu"
    assert "critère 1" in e["motif"]
    assert "bcf_write" in e["motif"]
    assert "paire-03" in e["motif"]


def test_echelle_titres_plus_longs(tmp_path: Path) -> None:
    rep = _serie_echelle()
    rep["pairs"][2] = _pair_echelle("paire-03", 3690, tri=1.0, titles=500.0)
    r, dest = _run_serie(tmp_path, rep, "--echelle", "serie-x")
    assert r.returncode == 0, r.stderr
    e = _decisions(dest)["echelle"]
    assert e["verdict"] == "non tenu"
    assert "critère 1" in e["motif"]
    assert "titles" in e["motif"]


def test_echelle_sans_paire_eligible(tmp_path: Path) -> None:
    rep = _report([_pair_echelle("paire-01", 1114)])
    r, dest = _run_serie(tmp_path, rep, "--echelle", "serie-x")
    assert r.returncode == 0, r.stderr
    assert _decisions(dest)["echelle"]["verdict"] == "indéterminé"


def test_echelle_compteur_spatial_absent(tmp_path: Path) -> None:
    rep = _serie_echelle()
    rep["pairs"][1] = _pair_echelle("paire-02", 2742, spatial=None, titles=0.5, bcf_write=0.5)
    r, dest = _run_serie(tmp_path, rep, "--echelle", "serie-x")
    assert r.returncode == 0, r.stderr
    e = _decisions(dest)["echelle"]
    assert e["verdict"] == "indéterminé"
    assert "titles_spatial_s" in e["motif"]


def test_echelle_ms_par_sujet(tmp_path: Path) -> None:
    rep = _serie_echelle()
    rep["pairs"][0] = _pair_echelle("paire-01", 1114, titles=0.2228, bcf_write=0.2228)
    rep["pairs"][2] = _pair_echelle("paire-03", 3690, titles=1.476, bcf_write=0.7)
    r, dest = _run_serie(tmp_path, rep, "--echelle", "serie-x")
    assert r.returncode == 0, r.stderr
    e = _decisions(dest)["echelle"]
    assert e["verdict"] == "non tenu"
    assert "critère 2" in e["motif"]
    assert "titles" in e["motif"]


def test_echelle_banc_superlineaire(tmp_path: Path) -> None:
    rep = _serie_echelle(banc={"fit": {"exponent_k": 1.3}})
    r, dest = _run_serie(tmp_path, rep, "--echelle", "serie-x")
    assert r.returncode == 0, r.stderr
    e = _decisions(dest)["echelle"]
    assert e["verdict"] == "non tenu"
    assert "critère 2" in e["motif"]
    assert "banc" in e["motif"]


def test_echelle_etiquette_inconnue(tmp_path: Path) -> None:
    r, dest = _run_serie(tmp_path, _serie_echelle(), "--echelle", "absente")
    assert r.returncode == 2
    assert not Path(f"{dest}.md").exists()
    assert not Path(f"{dest}.json").exists()


# ------------------------------------------------------------------ preuve PERF-06 (11-01)


def _serie_preuve(
    statuts: list[str] | None = None, *, limits: tuple[int, int] = (8192, 3600), **extra: Any
) -> dict[str, Any]:
    pairs = []
    for i, statut in enumerate(statuts or ["mesurée"] * 4, start=1):
        pairs.append(
            _pair(
                f"paire-{i:02d}",
                10,
                [],
                status=statut,
                peak_job_mb=6224 if i == 1 else 5000,
                total_s=390.0,
                error_type=None,
            )
        )
    rep = _report(pairs)
    rep["environment"]["limits"] = {"memory_mb": limits[0], "timeout_s": limits[1]}
    rep["non_rejouables"] = 0
    rep.update(extra)
    return rep


def _preuve(tmp_path: Path, rep: Any) -> dict[str, Any]:
    r, dest = _run_serie(tmp_path, rep, "--preuve", "serie-x")
    assert r.returncode == 0, r.stderr
    return _decisions(dest)["preuve"][0]


def test_preuve_tenue(tmp_path: Path) -> None:
    r, dest = _run_serie(tmp_path, _serie_preuve(), "--preuve", "serie-x")
    assert r.returncode == 0, r.stderr
    assert "Preuve PERF-06 (serie-x) : tenu (" in _md(dest)
    e = _decisions(dest)["preuve"][0]
    assert e["verdict"] == "tenu"
    assert e["pic_max_mb"] == 6224


def test_preuve_paire_un_fichier(tmp_path: Path) -> None:
    rep = _serie_preuve()
    for pair in rep["pairs"]:
        pair["kind"] = "un_fichier"
    e = _preuve(tmp_path, rep)
    assert e["verdict"] == "tenu"


def test_preuve_plafond_releve(tmp_path: Path) -> None:
    e = _preuve(tmp_path, _serie_preuve(limits=(24576, 10800)))
    assert e["verdict"] == "indéterminé"
    assert "8 192 Mio / 3 600 s" in e["motif"]


def test_preuve_echec_memoire(tmp_path: Path) -> None:
    e = _preuve(tmp_path, _serie_preuve(["mesurée", "échec (memory_limit)", "mesurée"]))
    assert e["verdict"] == "non tenu"
    assert "paire-02" in e["motif"]


def test_preuve_delai(tmp_path: Path) -> None:
    e = _preuve(tmp_path, _serie_preuve(["mesurée", "délai atteint à 1 h"]))
    assert e["verdict"] == "non tenu"


def test_preuve_pic_au_plafond(tmp_path: Path) -> None:
    rep = _serie_preuve()
    rep["pairs"][2]["peak_job_mb"] = 8192
    e = _preuve(tmp_path, rep)
    assert e["verdict"] == "non tenu"
    assert "paire-03" in e["motif"]


def test_preuve_duree_au_delai(tmp_path: Path) -> None:
    rep = _serie_preuve()
    rep["pairs"][0]["total_s"] = 3600
    assert _preuve(tmp_path, rep)["verdict"] == "non tenu"


def test_preuve_non_mesuree(tmp_path: Path) -> None:
    e = _preuve(tmp_path, _serie_preuve(["mesurée", "non mesurée (budget atteint)"]))
    assert e["verdict"] == "indéterminé"
    assert "1 paire(s) non mesurée(s)" in e["motif"]


def test_preuve_non_rejouables(tmp_path: Path) -> None:
    e = _preuve(tmp_path, _serie_preuve(non_rejouables=2))
    assert e["verdict"] == "indéterminé"
    assert "2 paire(s) non rejouable(s)" in e["motif"]


def test_preuve_echec_prime_sur_indetermine(tmp_path: Path) -> None:
    e = _preuve(tmp_path, _serie_preuve(["non mesurée", "échec (x)"]))
    assert e["verdict"] == "non tenu"


def test_preuve_plusieurs_series(tmp_path: Path) -> None:
    dest = tmp_path / "cmp"
    cmd = [
        sys.executable,
        str(COMPARER),
        "--avant",
        str(_write(tmp_path / "avant.json", _avant())),
        "--apres",
        f"a={_write(tmp_path / 'a.json', _serie_preuve())}",
        "--apres",
        f"b={_write(tmp_path / 'b.json', _serie_preuve(['échec (x)']))}",
        "--dest",
        str(dest),
        "--preuve",
        "a",
        "--preuve",
        "b",
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr
    md = _md(dest)
    assert "Preuve PERF-06 (a) : tenu (" in md
    assert "Preuve PERF-06 (b) : non tenu (" in md
    assert [e["serie"] for e in _decisions(dest)["preuve"]] == ["a", "b"]


# ------------------------------------------------------------------ bilan final MES-03 (11-01)

PARALLELISME = (
    "Parallélisme : non mesuré dans cette mesure ; preuve valable pour max_parallel_jobs = 1"
)


def _rapport_paires(
    pics: list[int], total: float, limits: tuple[int, int] = (8192, 3600)
) -> dict[str, Any]:
    pairs = [
        _pair(
            f"paire-{i:02d}",
            10,
            [_stage("detect", 10.0, 4000), _stage("images", 20.0, 4000)],
            peak_job_mb=pic,
            total_s=total,
            bcf_topics=100 * i,
        )
        for i, pic in enumerate(pics, start=1)
    ]
    rep = _report(pairs)
    rep["environment"]["limits"] = {"memory_mb": limits[0], "timeout_s": limits[1]}
    return rep


def _run_final(
    tmp_path: Path, avant: Any, apres: Any, *extra: str
) -> tuple[subprocess.CompletedProcess[str], Path]:
    dest = tmp_path / "cmp"
    cmd = [
        sys.executable,
        str(COMPARER),
        "--avant",
        str(_write(tmp_path / "avant.json", avant)),
        "--apres",
        f"serie-x={_write(tmp_path / 'apres.json', apres)}",
        "--dest",
        str(dest),
        *extra,
    ]
    return subprocess.run(cmd, capture_output=True, text=True, check=False), dest


def _sorties_json(tmp_path: Path) -> Path:
    return _write(
        tmp_path / "s.json",
        {
            "comparaisons": [
                {"temoin": "t", "essai": "e", "identique": True, "paires_comparees": 4}
            ],
            "contrats": [{"etiquette": "e", "verdict": "ok", "phrase": "Contrat tenu sur e."}],
        },
    )


def test_final_gains_par_paire(tmp_path: Path) -> None:
    r, dest = _run_final(
        tmp_path, _rapport_paires([8300], 1000.0), _rapport_paires([6000], 200.0), "--final"
    )
    assert r.returncode == 0, r.stderr
    md = _md(dest)
    assert "Bilan final (serie-x) : durée du jeu" in md
    assert "| paire-01 | 1000 | 200 | 80 | 8300 | 6000 | 100 | 100 |" in md
    assert _decisions(dest)["final"][0]["gain_pct"] == 80


def test_final_paires_au_dela_du_plafond(tmp_path: Path) -> None:
    r, dest = _run_final(
        tmp_path,
        _rapport_paires([8300, 8400, 8500], 100.0),
        _rapport_paires([6000, 6000, 6000], 90.0),
        "--final",
    )
    assert r.returncode == 0, r.stderr
    assert "3 avant, 0 après" in _md(dest)


def test_final_plafonds_differents(tmp_path: Path) -> None:
    r, dest = _run_final(
        tmp_path,
        _rapport_paires([8300], 100.0, (24576, 10800)),
        _rapport_paires([6000], 90.0),
        "--final",
    )
    assert r.returncode == 0, r.stderr
    md = _md(dest)
    assert "plafonds différents" in md
    assert _decisions(dest)["final"][0]["plafonds"]["differents"] is True


def test_final_etapes_supprimees_et_ajoutees(tmp_path: Path) -> None:
    r, dest = _run_final(tmp_path, _avant(), _apres(), "--final")
    assert r.returncode == 0, r.stderr
    etapes = {e["nom"]: e["statut"] for e in _decisions(dest)["final"][0]["etapes"]}
    assert etapes["context"] == "supprimée"
    assert etapes["release_detection"] == "ajoutée"
    assert "| context | 10 | - | supprimée |" in _md(dest)


def test_final_sorties_citees(tmp_path: Path) -> None:
    r, dest = _run_final(
        tmp_path, _avant(), _apres(), "--final", "--sorties", str(_sorties_json(tmp_path))
    )
    assert r.returncode == 0, r.stderr
    md = _md(dest)
    assert "Contrat tenu sur e." in md
    assert "Sorties identiques : oui (4 paire(s) comparée(s))" in md
    r, dest = _run_final(tmp_path, _avant(), _apres(), "--sorties", str(_sorties_json(tmp_path)))
    assert r.returncode == 2


def test_final_sorties_accepte(tmp_path: Path) -> None:
    r, _ = _run_final(
        tmp_path, _avant(), _apres(), "--final", "--sorties", str(_sorties_json(tmp_path))
    )
    assert r.returncode == 0, r.stderr
    r, _ = _run_final(tmp_path, _avant(), _apres(), "--sorties", str(_sorties_json(tmp_path)))
    assert r.returncode == 2
    assert "--sorties n'a de sens qu'avec --frontiere ou --cache" in r.stderr


def test_final_parallelisme_non_mesure(tmp_path: Path) -> None:
    r, dest = _run_final(tmp_path, _avant(), _apres(), "--final")
    assert r.returncode == 0, r.stderr
    assert f"{PARALLELISME}." in _md(dest)


def test_final_parallelisme_phase_10(tmp_path: Path) -> None:
    p = _write(tmp_path / "p.json", {"verdict": "fixé", "recommande": 1})
    r, dest = _run_final(tmp_path, _avant(), _apres(), "--final", "--parallele", str(p))
    assert r.returncode == 0, r.stderr
    assert f"{PARALLELISME}; nombre recommandé par la mesure de la phase 10 : 1." in _md(dest)
    p = _write(tmp_path / "p2.json", {"verdict": "indéterminé", "recommande": None})
    r, dest = _run_final(tmp_path, _avant(), _apres(), "--final", "--parallele", str(p))
    assert r.returncode == 0, r.stderr
    assert "; recommandation de la phase 10 : indéterminée." in _md(dest)
    r, _ = _run_final(
        tmp_path, _avant(), _apres(), "--final", "--parallele", str(tmp_path / "absent.json")
    )
    assert r.returncode == 2
    r, _ = _run_final(tmp_path, _avant(), _apres(), "--parallele", str(p))
    assert r.returncode == 2


def test_final_anonymat(tmp_path: Path) -> None:
    interdits = tmp_path / "interdits.txt"
    interdits.write_text("zorglub\n", encoding="utf-8")
    dest = tmp_path / "cmp"
    cmd = [
        sys.executable,
        str(COMPARER),
        "--avant",
        str(_write(tmp_path / "avant.json", _avant())),
        "--apres",
        f"zorglub={_write(tmp_path / 'apres.json', _apres())}",
        "--dest",
        str(dest),
        "--final",
        "--interdits",
        str(interdits),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, check=False)
    assert r.returncode == 3
    assert not Path(f"{dest}.md").exists()
    assert not Path(f"{dest}.json").exists()


@pytest.mark.skipif(not REFERENCE.is_file(), reason="reference-v0.1.0.json absent")
def test_final_sur_la_reference(tmp_path: Path) -> None:
    dest = tmp_path / "cmp"
    r = subprocess.run(
        [
            sys.executable,
            str(COMPARER),
            "--avant",
            str(REFERENCE),
            "--apres",
            f"serie-x={REFERENCE}",
            "--dest",
            str(dest),
            "--final",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.returncode == 0, r.stderr
    assert _decisions(dest)["final"][0]["gain_pct"] == 0
