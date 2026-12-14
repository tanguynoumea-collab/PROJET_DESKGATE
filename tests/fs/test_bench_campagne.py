"""Campagne de mesure : inventaire déterministe, interdits dérivés, budget épuisé (06-06)."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

pytestmark = pytest.mark.fs

CAMPAGNE = Path(__file__).resolve().parents[2] / "scripts" / "bench" / "campagne.py"
HEAVY_NAME = "Maquette-Zorglub_Lourde.ifc"
OTHER_NAME = "Annexe-Quenelle.ifc"
HEADER = (
    "ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('ViewDefinition'),'2;1');\n"
    "FILE_NAME('x','2026-01-01',('Jean Dupont'),('Societe Exemple'),'pre','orig','auth');\n"
    "FILE_SCHEMA(('IFC2X3'));\nENDSEC;\nDATA;\n"
)


def _ifc(path: Path, size: int) -> None:
    body = HEADER + "#1=IFCPROJECT();\n" * 2
    path.write_text(body + "x" * max(0, size - len(body)), encoding="latin-1")


def _task(
    travail: Path,
    name: str,
    params: dict[str, object],
    mtime: float,
    *,
    capability: str = "ifc.clash",
) -> None:
    d = travail / name
    d.mkdir(parents=True)
    doc = {
        "protocol": 1,
        "job_id": name,
        "capability": capability,
        "params": params,
        "settings": {"bcf_executable": "C:/exemple/deskgate-bcf.exe", "threads": 2},
    }
    f = d / "input.json"
    f.write_text(json.dumps(doc), encoding="utf-8")
    os.utime(f, (mtime, mtime))


def _base(heavy: Path, other: Path, **extra: object) -> dict[str, object]:
    return {
        "ifc_a": str(heavy),
        "ifc_b": str(other),
        "selector_a": "IfcWall, Name='Cloison-Gamma'",
        "selector_b": "IfcPipeSegment",
        "mode": "intersection",
        "tolerance": 0.01,
        "bcf_project": "Projet Orchidee",
        "bcf_author": "deskgate",
        "title_template": "Conflit {a_class} Tuyauterie",
        "mappings": {"Fluide-Delta": "Reseau-Epsilon"},
        **extra,
    }


@pytest.fixture
def monde(tmp_path: Path) -> dict[str, Path]:
    depot = tmp_path / "depot"
    depot.mkdir()
    heavy, other = depot / HEAVY_NAME, depot / OTHER_NAME
    _ifc(heavy, 5000)
    _ifc(other, 2000)
    travail = tmp_path / "travail"
    _task(travail, "t1", _base(heavy, other, group_radius=1), 1000)
    _task(travail, "t2", _base(heavy, other, group_radius=7), 2000)
    auto = _base(heavy, heavy)
    _task(travail, "t3", auto, 1500)
    manque = _base(heavy, other)
    del manque["ifc_b"]
    _task(travail, "t4", manque, 1500)
    _task(travail, "t5", _base(heavy, other), 1500, capability="autre.chose")
    return {"travail": travail, "depot": depot, "out": tmp_path / "out"}


def _inventaire(m: dict[str, Path], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    cmd = [
        sys.executable,
        str(CAMPAGNE),
        "inventaire",
        "--travail",
        str(m["travail"]),
        "--depot",
        str(m["depot"]),
        "--out",
        str(m["out"]),
        "--min-mo",
        "0",
    ]
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def test_inventaire_dedoublonne_et_etiquette(monde: dict[str, Path]) -> None:
    r = _inventaire(monde)
    assert json.loads(r.stdout) == {"paires": 2, "non_rejouables": 1}
    jeu = json.loads((monde["out"] / "jeu.json").read_text(encoding="utf-8"))
    p1, p2 = jeu["paires"]
    assert (p1["label"], p1["kind"]) == ("paire-01", "deux_fichiers")
    assert (p2["label"], p2["kind"]) == ("paire-02", "auto")
    assert p1["params"]["group_radius"] == 7  # le plus récent
    assert p1["settings"]["bcf_executable"] == "C:/exemple/deskgate-bcf.exe"
    assert all(f["schema"] == "IFC2X3" for p in jeu["paires"] for f in p["fichiers"])
    assert len(p1["fichiers"]) == 2
    assert len(p2["fichiers"]) == 1


def test_interdits_derives_de_l_en_tete_et_des_params(monde: dict[str, Path]) -> None:
    _inventaire(monde)
    text = (monde["out"] / "interdits.txt").read_text(encoding="utf-8")
    lines = text.splitlines()
    for term in ("dupont", "societe", "exemple", "zorglub", "lourde", "quenelle", "orchidee"):
        assert term in lines
    for term in ("cloison-gamma", "fluide-delta", "reseau-epsilon", "tuyauterie"):
        assert term in lines or term.split("-")[-1] in lines
    for term in ("ifc2x3", "cvc", "arc", "paire", "étape", "deskgate"):
        assert term not in lines
    assert all(len(line) >= 4 and line == line.lower() and line.strip() for line in lines)
    assert text.endswith("\n")
    assert "" not in lines


def test_inventaire_deterministe(monde: dict[str, Path]) -> None:
    _inventaire(monde)
    first = (monde["out"] / "jeu.json").read_bytes()
    first_terms = (monde["out"] / "interdits.txt").read_bytes()
    _inventaire(monde)
    assert (monde["out"] / "jeu.json").read_bytes() == first
    assert (monde["out"] / "interdits.txt").read_bytes() == first_terms


def test_budget_epuise_ne_lance_rien(monde: dict[str, Path]) -> None:
    _inventaire(monde)
    cmd = [sys.executable, str(CAMPAGNE), "mesurer", "--out", str(monde["out"])]
    r = subprocess.run(
        [*cmd, "--python", "x", "--budget-h", "0"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert r.returncode == 0
    fin = json.loads((monde["out"] / "mesurer-termine.json").read_text(encoding="utf-8"))
    assert fin == {"runs": 0, "partiel": True}
    etat = json.loads((monde["out"] / "campagne-etat.json").read_text(encoding="utf-8"))
    assert sorted(etat["non_mesuree"]) == ["paire-01/pass-1", "paire-02/pass-1"]
    assert not (monde["out"] / "runs").exists()


def test_sortie_standard_sans_nom(monde: dict[str, Path]) -> None:
    r = _inventaire(monde)
    out = (r.stdout + r.stderr).lower()
    for name in (HEAVY_NAME, OTHER_NAME, "zorglub", "quenelle", "dupont"):
        assert name.lower() not in out


def _campagne() -> ModuleType:
    spec = importlib.util.spec_from_file_location("bench_campagne", CAMPAGNE)
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_param_cle_valeur_json() -> None:
    mod = _campagne()
    assert mod.parse_param("group_radius=0") == ("group_radius", 0)
    assert mod.parse_param("snapshots=false") == ("snapshots", False)
    assert mod.parse_param("snapshot_budget_s=null") == ("snapshot_budget_s", None)
    assert mod.parse_param("x=abc") == ("x", "abc")


@pytest.mark.parametrize("item", ["sans_egal", "=1"])
def test_param_mal_forme(item: str) -> None:
    with pytest.raises(ValueError, match="CLE=VALEUR"):
        _campagne().parse_param(item)


def test_apply_overrides() -> None:
    mod = _campagne()
    base = {"group_radius": 2, "mode": "hard"}
    assert mod.apply_overrides(base, [("group_radius", 0)]) == {"group_radius": 0, "mode": "hard"}
    assert base == {"group_radius": 2, "mode": "hard"}


def test_run_settings() -> None:
    mod = _campagne()
    assert mod.run_settings({"bcf_executable": "a"}, "b")["bcf_executable"] == "b"
    assert mod.run_settings({"bcf_executable": "a"}, None) == {"bcf_executable": "a"}


def test_mesurer_param_cli(monde: dict[str, Path]) -> None:
    _inventaire(monde)
    cmd = [sys.executable, str(CAMPAGNE), "mesurer", "--out", str(monde["out"]), "--python", "x"]
    mauvais = subprocess.run(
        [*cmd, "--budget-h", "0", "--param", "sans_egal"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert mauvais.returncode == 2
    bon = subprocess.run(
        [*cmd, "--budget-h", "0", "--param", "group_radius=0"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert bon.returncode == 0
    etat = json.loads((monde["out"] / "campagne-etat.json").read_text(encoding="utf-8"))
    assert etat["params_imposes"] == {"group_radius": 0}


def test_setting_cle_valeur() -> None:
    mod = _campagne()
    assert mod.parse_param("keep_meshes=true", option="--setting") == ("keep_meshes", True)
    assert mod.parse_param("detection_process=child", option="--setting") == (
        "detection_process",
        "child",
    )
    with pytest.raises(ValueError, match="--setting attend CLE=VALEUR"):
        mod.parse_param("sans_egal", option="--setting")


def test_run_settings_overrides() -> None:
    mod = _campagne()
    base = {"threads": 4, "bcf_executable": "a"}
    out = mod.run_settings(base, "b", [("detection_process", "child"), ("bcf_executable", "z")])
    assert out == {"threads": 4, "bcf_executable": "b", "detection_process": "child"}
    assert base == {"threads": 4, "bcf_executable": "a"}
    assert mod.run_settings({"threads": 4}, None, [("detection_process", "child")]) == {
        "threads": 4,
        "detection_process": "child",
    }


def test_mesurer_setting_cli(monde: dict[str, Path]) -> None:
    _inventaire(monde)
    cmd = [sys.executable, str(CAMPAGNE), "mesurer", "--out", str(monde["out"]), "--python", "x"]
    mauvais = subprocess.run(
        [*cmd, "--budget-h", "0", "--setting", "sans_egal"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert mauvais.returncode == 2
    bon = subprocess.run(
        [
            *cmd,
            "--budget-h",
            "0",
            "--setting",
            "detection_process=child",
            "--setting",
            "keep_meshes=true",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert bon.returncode == 0
    etat = json.loads((monde["out"] / "campagne-etat.json").read_text(encoding="utf-8"))
    assert etat["reglages_imposes"] == {"detection_process": "child", "keep_meshes": True}
