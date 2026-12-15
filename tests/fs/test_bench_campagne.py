"""Campagne de mesure : inventaire déterministe, interdits dérivés, budget épuisé (06-06)."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from types import ModuleType
from typing import Any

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
    # écart voulu (11-07) : t4 (sans ifc_b) est une paire un_fichier ; t6 reste non rejouable
    _task(travail, "t6", _base(heavy, depot / "absente.ifc"), 1500)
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
    # écart voulu (11-07) : sans ifc_b = paire un_fichier, rejouable (3 paires, 1 non rejouable)
    assert json.loads(r.stdout) == {"paires": 3, "non_rejouables": 1}
    jeu = json.loads((monde["out"] / "jeu.json").read_text(encoding="utf-8"))
    par_kind = {p["kind"]: p for p in jeu["paires"]}
    assert sorted(par_kind) == ["auto", "deux_fichiers", "un_fichier"]
    assert sorted(p["label"] for p in jeu["paires"]) == ["paire-01", "paire-02", "paire-03"]
    p1, p2, p3 = par_kind["deux_fichiers"], par_kind["auto"], par_kind["un_fichier"]
    assert len(p3["fichiers"]) == 1
    assert "ifc_b" not in p3["params"]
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
    assert sorted(etat["non_mesuree"]) == ["paire-01/pass-1", "paire-02/pass-1", "paire-03/pass-1"]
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


# ----------------------------------------------------------------------- mode --source (11-05)


def _tache(
    dossier: Path, nom: str, ifc_a: str, ifc_b: str | None, mtime: float = 1000, **extra: object
) -> Path:
    params: dict[str, object] = {
        "ifc_a": ifc_a,
        "selector_a": "IfcWall",
        "selector_b": "IfcPipeSegment",
        "mode": "intersection",
        "tolerance": 0.01,
        **extra,
    }
    if ifc_b is not None:
        params["ifc_b"] = ifc_b
    doc = {
        "protocol": 1,
        "job_id": nom,
        "capability": "ifc.clash",
        "params": params,
        "settings": {"bcf_executable": "D:/ailleurs/bcf.exe", "snapshot_size": 640, "threads": 3},
    }
    f = dossier / f"{nom}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(doc), encoding="utf-8")
    os.utime(f, (mtime, mtime))
    return f


def _src(
    tmp: Path,
    *depots: Path,
    extra: Sequence[str] = (),
    bcf: bool = True,
    out: str = "out",
) -> subprocess.CompletedProcess[str]:
    cmd = [sys.executable, str(CAMPAGNE), "inventaire", "--source", str(tmp / "source")]
    for d in depots:
        cmd += ["--depot", str(d)]
    cmd += ["--out", str(tmp / out), "--min-mo", "0", *extra]
    if bcf:
        cmd += ["--bcf-exe", "bcf-local.exe"]
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def _depot(tmp: Path, nom: str = "depot", **fichiers: int) -> Path:
    d = tmp / nom
    d.mkdir(exist_ok=True)
    for name, size in fichiers.items():
        _ifc(d / name.replace("_ifc", ".ifc"), size)
    return d


def _jeu(tmp: Path, out: str = "out") -> dict[str, Any]:
    return json.loads((tmp / out / "jeu.json").read_text(encoding="utf-8"))


def test_source_rattache_par_nom(tmp_path: Path) -> None:
    depot = _depot(tmp_path, x_ifc=3000, y_ifc=2000)
    s = tmp_path / "source"
    _tache(s, "a", "D:\\autre\\projet\\x.ifc", "D:\\autre\\projet\\y.ifc", selector_x=1)
    _tache(s, "b", "/mnt/autre/y.ifc", "/mnt/autre/x.ifc")
    _tache(s / "sous" / "dossier", "c", "D:\\autre\\x.ifc", None, mode_x=2)
    r = _src(tmp_path, depot)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    # écart voulu (11-07) : c (sans ifc_b) est une paire un_fichier rattachée
    assert out["paires"] == 3
    assert out["non_rejouables"] == 0
    jeu = _jeu(tmp_path)
    for p in jeu["paires"]:
        assert Path(p["params"]["ifc_a"]).is_file()
        assert str(depot) in p["params"]["ifc_a"]
        assert p["settings"]["bcf_executable"] == "bcf-local.exe"
        assert p["settings"]["snapshot_size"] == 640
        if p["kind"] == "un_fichier":
            continue
        assert Path(p["params"]["ifc_b"]).is_file()
        assert len(p["chemins_origine"]) == 2


def test_source_trois_paires(tmp_path: Path) -> None:
    depot = _depot(tmp_path, x_ifc=3000, y_ifc=2000)
    s = tmp_path / "source"
    _tache(s, "a", "D:\\autre\\projet\\x.ifc", "D:\\autre\\projet\\y.ifc")
    _tache(s, "b", "/mnt/autre/y.ifc", "/mnt/autre/x.ifc")
    _tache(s, "c", "D:\\autre\\x.ifc", "D:\\autre\\x.ifc")
    r = _src(tmp_path, depot)
    assert json.loads(r.stdout) == {"paires": 3, "non_rejouables": 0, "ambigues": 0}
    kinds = sorted(p["kind"] for p in _jeu(tmp_path)["paires"])
    assert kinds == ["auto", "deux_fichiers", "deux_fichiers"]


def test_source_toutes_paires_sans_filtre_lourd(tmp_path: Path) -> None:
    depot = _depot(tmp_path, lourd_ifc=9000, x_ifc=3000, y_ifc=2000)
    s = tmp_path / "source"
    _tache(s, "a", "D:\\z\\lourd.ifc", "D:\\z\\x.ifc")
    _tache(s, "b", "D:\\z\\x.ifc", "D:\\z\\y.ifc")
    sans = _src(tmp_path, depot, out="sans")
    assert json.loads(sans.stdout)["paires"] == 1
    avec = _src(tmp_path, depot, extra=["--toutes-paires"], out="avec")
    assert json.loads(avec.stdout)["paires"] == 2


def test_source_maquette_absente_comptee(tmp_path: Path) -> None:
    depot = _depot(tmp_path, x_ifc=3000)
    s = tmp_path / "source"
    _tache(s, "a", "D:\\z\\x.ifc", "D:\\z\\absente.ifc")
    r = _src(tmp_path, depot)
    assert json.loads(r.stdout) == {"paires": 0, "non_rejouables": 1, "ambigues": 0}


def test_source_nom_ambigu_compte(tmp_path: Path) -> None:
    depot = _depot(tmp_path, x_ifc=3000)
    (depot / "d1").mkdir()
    (depot / "d2").mkdir()
    _ifc(depot / "d1" / "z.ifc", 1000)
    _ifc(depot / "d2" / "z.ifc", 1500)
    s = tmp_path / "source"
    _tache(s, "a", "D:\\z\\x.ifc", "D:\\z\\z.ifc")
    r = _src(tmp_path, depot)
    assert json.loads(r.stdout) == {"paires": 0, "non_rejouables": 1, "ambigues": 1}
    # deux copies de même taille : rattachée, chemin le plus petit
    _ifc(depot / "d2" / "z.ifc", 1000)
    r2 = _src(tmp_path, depot, out="out2")
    assert json.loads(r2.stdout) == {"paires": 1, "non_rejouables": 0, "ambigues": 0}
    assert Path(_jeu(tmp_path, "out2")["paires"][0]["params"]["ifc_b"]).parent.name == "d1"


def test_source_depot_prioritaire(tmp_path: Path) -> None:
    d1 = _depot(tmp_path, "d1", x_ifc=3000)
    d2 = _depot(tmp_path, "d2", x_ifc=4000, y_ifc=2000)
    s = tmp_path / "source"
    _tache(s, "a", "D:\\z\\x.ifc", "D:\\z\\y.ifc")
    _src(tmp_path, d1, d2)
    p = _jeu(tmp_path)["paires"][0]["params"]
    assert Path(p["ifc_a"]).parent.name == "d1"
    assert Path(p["ifc_b"]).parent.name == "d2"


def test_source_dedoublonne(tmp_path: Path) -> None:
    depot = _depot(tmp_path, x_ifc=3000, y_ifc=2000)
    s = tmp_path / "source"
    _tache(s, "vieux", "D:\\a\\x.ifc", "D:\\a\\y.ifc", mtime=1000, group_radius=1)
    _tache(s, "recent", "/b/x.ifc", "/b/y.ifc", mtime=2000, group_radius=7)
    r = _src(tmp_path, depot)
    assert json.loads(r.stdout)["paires"] == 1
    assert _jeu(tmp_path)["paires"][0]["params"]["group_radius"] == 7


def test_source_fichiers_json_quelconques(tmp_path: Path) -> None:
    depot = _depot(tmp_path, x_ifc=3000, y_ifc=2000)
    s = tmp_path / "source"
    _tache(s / "a" / "b", "ok", "D:\\a\\x.ifc", "D:\\a\\y.ifc")
    (s / "casse.json").write_text("{pas du json", encoding="utf-8")
    (s / "liste.json").write_text("[1, 2]", encoding="utf-8")
    (s / "autre.json").write_text(
        json.dumps({"capability": "autre.chose", "params": {"ifc_a": "x.ifc"}}), encoding="utf-8"
    )
    r = _src(tmp_path, depot)
    assert r.returncode == 0
    assert json.loads(r.stdout)["paires"] == 1


def test_source_exige_bcf_exe(tmp_path: Path) -> None:
    depot = _depot(tmp_path, x_ifc=3000)
    (tmp_path / "source").mkdir()
    assert _src(tmp_path, depot, bcf=False).returncode == 2


def test_source_et_travail_exclusifs(monde: dict[str, Path], tmp_path: Path) -> None:
    base = [sys.executable, str(CAMPAGNE), "inventaire", "--depot", str(monde["depot"])]
    base += ["--out", str(monde["out"]), "--bcf-exe", "x"]
    deux = subprocess.run(
        [*base, "--travail", str(monde["travail"]), "--source", str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    aucun = subprocess.run(base, capture_output=True, text=True, check=False)
    assert deux.returncode == 2
    assert aucun.returncode == 2


def test_source_sortie_sans_nom(tmp_path: Path) -> None:
    depot = _depot(tmp_path)
    _ifc(depot / "Zorglub-Secret.ifc", 3000)
    _ifc(depot / "Quenelle-Annexe.ifc", 2000)
    s = tmp_path / "source"
    _tache(
        s,
        "a",
        "D:\\Client-Mystere\\Zorglub-Secret.ifc",
        "D:\\Client-Mystere\\Quenelle-Annexe.ifc",
        selector_a="IfcWall, Name='Cloison-Gamma'",
    )
    _tache(s, "b", "D:\\Client-Mystere\\Absente-Lune.ifc", "D:\\Client-Mystere\\Zorglub-Secret.ifc")
    r = _src(tmp_path, depot)
    out = (r.stdout + r.stderr).lower()
    assert json.loads(r.stdout) == {"paires": 1, "non_rejouables": 1, "ambigues": 0}
    for mot in ("zorglub", "quenelle", "client", "mystere", "absente", "cloison", "\\", ".ifc"):
        assert mot not in out
    assert str(tmp_path).lower() not in out


def test_source_interdits_incluent_chemins_d_origine(tmp_path: Path) -> None:
    depot = _depot(tmp_path, x_ifc=3000, y_ifc=2000)
    s = tmp_path / "source"
    _tache(s, "a", "D:\\Client-Mystere\\Projet-Lune\\Fichier-Etranger.ifc", "/mnt/y.ifc")
    _ifc(depot / "Fichier-Etranger.ifc", 2500)
    _src(tmp_path, depot, extra=["--toutes-paires"])
    lines = (tmp_path / "out" / "interdits.txt").read_text(encoding="utf-8").splitlines()
    for terme in ("fichier-etranger", "client-mystere", "projet-lune", "mystere"):
        assert terme in lines


# ------------------------------------------------------------------ paires un_fichier (11-07)


def _un(travail: Path, nom: str, ifc_a: Path, mtime: float = 1000, **extra: object) -> None:
    p = _base(ifc_a, ifc_a, **extra)
    del p["ifc_b"]
    del p["selector_b"]
    _task(travail, nom, p, mtime)


def _inv_travail(tmp: Path, depot: Path, travail: Path) -> subprocess.CompletedProcess[str]:
    cmd = [sys.executable, str(CAMPAGNE), "inventaire", "--travail", str(travail)]
    cmd += ["--depot", str(depot), "--out", str(tmp / "out"), "--min-mo", "0"]
    cmd += ["--toutes-paires"]
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def test_travail_un_fichier_rejouable(tmp_path: Path) -> None:
    depot = _depot(tmp_path, x_ifc=3000)
    t = tmp_path / "travail"
    _un(t, "t1", depot / "x.ifc")
    r = _inv_travail(tmp_path, depot, t)
    assert json.loads(r.stdout) == {"paires": 1, "non_rejouables": 0}
    p = _jeu(tmp_path)["paires"][0]
    assert p["kind"] == "un_fichier"
    assert len(p["fichiers"]) == 1
    assert "ifc_b" not in p["params"]


def test_travail_un_fichier_maquette_absente(tmp_path: Path) -> None:
    depot = _depot(tmp_path, x_ifc=3000)
    t = tmp_path / "travail"
    _un(t, "t1", depot / "absente.ifc")
    r = _inv_travail(tmp_path, depot, t)
    assert json.loads(r.stdout) == {"paires": 0, "non_rejouables": 1}


def test_un_fichier_dedoublonne(tmp_path: Path) -> None:
    depot = _depot(tmp_path, x_ifc=3000)
    t = tmp_path / "travail"
    _un(t, "vieux", depot / "x.ifc", mtime=1000, group_radius=1)
    _un(t, "recent", depot / "x.ifc", mtime=2000, group_radius=7)
    r = _inv_travail(tmp_path, depot, t)
    assert json.loads(r.stdout)["paires"] == 1
    assert _jeu(tmp_path)["paires"][0]["params"]["group_radius"] == 7


def test_un_fichier_et_auto_distincts(tmp_path: Path) -> None:
    depot = _depot(tmp_path, x_ifc=3000)
    t = tmp_path / "travail"
    _un(t, "interne", depot / "x.ifc")
    _task(t, "croise", _base(depot / "x.ifc", depot / "x.ifc"), 1000)
    r = _inv_travail(tmp_path, depot, t)
    assert json.loads(r.stdout) == {"paires": 2, "non_rejouables": 0}
    assert sorted(p["kind"] for p in _jeu(tmp_path)["paires"]) == ["auto", "un_fichier"]


def test_source_un_fichier_rattache(tmp_path: Path) -> None:
    depot = _depot(tmp_path, x_ifc=3000)
    s = tmp_path / "source"
    _tache(s, "a", "D:\\Client-Mystere\\Projet-Lune\\x.ifc", None)
    r = _src(tmp_path, depot)
    assert json.loads(r.stdout) == {"paires": 1, "non_rejouables": 0, "ambigues": 0}
    p = _jeu(tmp_path)["paires"][0]
    assert p["kind"] == "un_fichier"
    assert len(p["chemins_origine"]) == 1
    assert "ifc_b" not in p["params"]
    assert Path(p["params"]["ifc_a"]).is_file()
    lines = (tmp_path / "out" / "interdits.txt").read_text(encoding="utf-8").splitlines()
    assert "client-mystere" in lines
    assert "projet-lune" in lines


def test_source_un_fichier_absent_compte(tmp_path: Path) -> None:
    depot = _depot(tmp_path, x_ifc=3000)
    s = tmp_path / "source"
    _tache(s, "a", "D:\\z\\absente.ifc", None)
    r = _src(tmp_path, depot, extra=["--toutes-paires"])
    assert json.loads(r.stdout) == {"paires": 0, "non_rejouables": 1, "ambigues": 0}


def test_deux_fichiers_inchange(tmp_path: Path) -> None:
    depot = _depot(tmp_path, x_ifc=3000, y_ifc=2000)
    t = tmp_path / "travail"
    _task(t, "t1", _base(depot / "x.ifc", depot / "y.ifc"), 1000)
    r = _inv_travail(tmp_path, depot, t)
    assert json.loads(r.stdout) == {"paires": 1, "non_rejouables": 0}
    p = _jeu(tmp_path)["paires"][0]
    assert p["kind"] == "deux_fichiers"
    assert len(p["fichiers"]) == 2


def test_cle_include_openings(tmp_path: Path) -> None:
    depot = _depot(tmp_path, x_ifc=3000, y_ifc=2000)
    t = tmp_path / "travail"
    a, b = depot / "x.ifc", depot / "y.ifc"
    _task(t, "t1", _base(a, b, include_openings=True), 1000)
    _task(t, "t2", _base(a, b, include_openings=False), 1000)
    r = _inv_travail(tmp_path, depot, t)
    assert json.loads(r.stdout)["paires"] == 2
    t2 = tmp_path / "travail2"
    _task(t2, "t1", _base(a, b, include_openings=True), 1000)
    _task(t2, "t2", _base(a, b, include_openings=True), 2000)
    cmd = [sys.executable, str(CAMPAGNE), "inventaire", "--travail", str(t2)]
    cmd += ["--depot", str(depot), "--out", str(tmp_path / "out2"), "--min-mo", "0"]
    r2 = subprocess.run(cmd, capture_output=True, text=True, check=False)
    assert json.loads(r2.stdout)["paires"] == 1
