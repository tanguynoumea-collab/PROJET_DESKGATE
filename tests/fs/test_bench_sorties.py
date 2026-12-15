"""Comparaison anonyme des sorties de deux campagnes (08-02)."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from PIL import Image

pytestmark = pytest.mark.fs

ROOT = Path(__file__).resolve().parents[2]
SORTIES = ROOT / "scripts" / "bench" / "sorties.py"
LABELS = ("paire-01", "paire-02")


def _png(path: Path, pixel: tuple[int, int, int, int] = (10, 20, 30, 255)) -> None:
    img = Image.new("RGBA", (4, 4), (0, 0, 0, 255))
    img.putpixel((1, 1), pixel)
    img.save(path)


def _campagne(root: Path, ok: bool = True) -> Path:
    root.mkdir(parents=True)
    (root / "jeu.json").write_text(
        json.dumps({"paires": [{"label": lab} for lab in LABELS]}), encoding="utf-8"
    )
    for lab in LABELS:
        work = root / "runs" / lab / "pass-1" / "work"
        (work / "snapshots").mkdir(parents=True)
        (work / "result.json").write_text(json.dumps({"ok": ok}), encoding="utf-8")
        (work / "clashes.json").write_text('{"a": 1}', encoding="utf-8")
        (work / "bcf-input.json").write_text('{"b": 2}', encoding="utf-8")
        _png(work / "snapshots" / "aaaa-0001.png")
        _png(work / "snapshots" / "bbbb-0002.png")
    return root


def _run(
    tmp_path: Path, temoin: Path, essai: Path, *extra: str
) -> tuple[subprocess.CompletedProcess[str], Path]:
    dest = tmp_path / "out"
    cmd = [
        sys.executable,
        str(SORTIES),
        "--comparer",
        f"temoin={temoin}",
        f"essai={essai}",
        "--dest",
        str(dest),
        *extra,
    ]
    return subprocess.run(cmd, capture_output=True, text=True, check=False), dest


def _json(dest: Path) -> dict:
    return json.loads(Path(f"{dest}.json").read_text(encoding="utf-8"))["comparaisons"][0]


def test_identiques(tmp_path: Path) -> None:
    t, e = _campagne(tmp_path / "t"), _campagne(tmp_path / "e")
    r, dest = _run(tmp_path, t, e)
    assert r.returncode == 0, r.stderr
    c = _json(dest)
    assert c["identique"] is True
    assert c["paires_comparees"] == 2
    assert all(p["png"]["differents"] == 0 for p in c["pairs"])


def test_un_pixel_different(tmp_path: Path) -> None:
    t, e = _campagne(tmp_path / "t"), _campagne(tmp_path / "e")
    _png(
        e / "runs" / "paire-01" / "pass-1" / "work" / "snapshots" / "aaaa-0001.png",
        (11, 20, 30, 255),
    )
    r, dest = _run(tmp_path, t, e)
    assert r.returncode == 0, r.stderr
    c = _json(dest)
    p = c["pairs"][0]
    assert p["png"]["differents"] == 1
    assert p["png"]["pixels_max"] == 1
    assert p["clashes_identique"] and p["bcf_input_identique"]
    assert c["identique"] is False


def test_conflits_differents(tmp_path: Path) -> None:
    t, e = _campagne(tmp_path / "t"), _campagne(tmp_path / "e")
    (e / "runs" / "paire-02" / "pass-1" / "work" / "clashes.json").write_text(
        "{}", encoding="utf-8"
    )
    r, dest = _run(tmp_path, t, e)
    assert r.returncode == 0, r.stderr
    c = _json(dest)
    assert c["pairs"][1]["clashes_identique"] is False
    assert c["identique"] is False


def test_png_absent(tmp_path: Path) -> None:
    t, e = _campagne(tmp_path / "t"), _campagne(tmp_path / "e")
    (e / "runs" / "paire-01" / "pass-1" / "work" / "snapshots" / "bbbb-0002.png").unlink()
    r, dest = _run(tmp_path, t, e)
    assert r.returncode == 0, r.stderr
    c = _json(dest)
    assert c["pairs"][0]["png"]["absents_essai"] == 1
    assert c["identique"] is False


def test_paire_non_mesuree(tmp_path: Path) -> None:
    t, e = _campagne(tmp_path / "t"), _campagne(tmp_path / "e")
    (e / "runs" / "paire-02" / "pass-1" / "work" / "result.json").write_text(
        json.dumps({"ok": False}), encoding="utf-8"
    )
    r, dest = _run(tmp_path, t, e)
    assert r.returncode == 0, r.stderr
    c = _json(dest)
    assert c["pairs"][1]["comparee"] is False
    assert c["paires_comparees"] == 1
    assert c["identique"] is True


def test_sans_chemin_dans_la_sortie(tmp_path: Path) -> None:
    t, e = _campagne(tmp_path / "t"), _campagne(tmp_path / "e")
    r, dest = _run(tmp_path, t, e)
    assert r.returncode == 0, r.stderr
    for ext in ("md", "json"):
        txt = Path(f"{dest}.{ext}").read_text(encoding="utf-8")
        assert str(tmp_path) not in txt
        assert not re.search(r"[A-Za-z]:[\\/]", txt)
        assert ".png" not in txt


def test_libelle_invalide_refuse(tmp_path: Path) -> None:
    t, e = _campagne(tmp_path / "t"), _campagne(tmp_path / "e")
    dest = tmp_path / "out"
    r = subprocess.run(
        [sys.executable, str(SORTIES), "--comparer", f"C:x={t}", f"essai={e}", "--dest", str(dest)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.returncode == 2
    assert not Path(f"{dest}.md").exists()
    assert not Path(f"{dest}.json").exists()


def test_terme_interdit_refuse(tmp_path: Path) -> None:
    t, e = _campagne(tmp_path / "t"), _campagne(tmp_path / "e")
    interdits = tmp_path / "interdits.txt"
    interdits.write_text("zorglub\n", encoding="utf-8")
    r, dest = _run(tmp_path, t, e, "--interdits", str(interdits), "--titre", "zorglub")
    assert r.returncode == 3
    assert not Path(f"{dest}.md").exists()
    assert not Path(f"{dest}.json").exists()


def _bcf(
    path: Path, entrees: dict[str, bytes], date_time: tuple[int, int, int, int, int, int]
) -> None:
    with zipfile.ZipFile(path, "w") as z:
        for nom, octets in entrees.items():
            z.writestr(zipfile.ZipInfo(nom, date_time), octets)


def _work(root: Path, lab: str = "paire-01") -> Path:
    return root / "runs" / lab / "pass-1" / "work"


def test_contenu_bcf_identique_malgre_horodatage(tmp_path: Path) -> None:
    t, e = _campagne(tmp_path / "t"), _campagne(tmp_path / "e")
    entrees = {"g1/markup.bcf": b"<a/>", "g1/viewpoint.bcfv": b"<b/>"}
    _bcf(_work(t) / "conflits.bcf", entrees, (2026, 1, 1, 0, 0, 0))
    _bcf(_work(e) / "conflits.bcf", entrees, (2026, 6, 6, 12, 30, 0))
    assert (_work(t) / "conflits.bcf").read_bytes() != (_work(e) / "conflits.bcf").read_bytes()
    r, dest = _run(tmp_path, t, e)
    assert r.returncode == 0, r.stderr
    c = _json(dest)
    assert c["pairs"][0]["bcf_contenu_identique"] is True
    assert c["pairs"][0]["bcf_entrees"] == 2
    assert c["identique"] is True
    assert "Sorties identiques : oui" in Path(f"{dest}.md").read_text(encoding="utf-8")


def test_contenu_bcf_entree_differente(tmp_path: Path) -> None:
    t, e = _campagne(tmp_path / "t"), _campagne(tmp_path / "e")
    dt = (2026, 1, 1, 0, 0, 0)
    _bcf(_work(t) / "conflits.bcf", {"g1/markup.bcf": b"<a/>"}, dt)
    _bcf(_work(e) / "conflits.bcf", {"g1/markup.bcf": b"<b/>"}, dt)
    r, dest = _run(tmp_path, t, e)
    assert r.returncode == 0, r.stderr
    c = _json(dest)
    assert c["pairs"][0]["bcf_contenu_identique"] is False
    assert c["pairs"][0]["bcf_entrees_differentes"] == 1
    assert c["identique"] is False


def test_contenu_bcf_absent_d_un_cote(tmp_path: Path) -> None:
    t, e = _campagne(tmp_path / "t"), _campagne(tmp_path / "e")
    _bcf(_work(t) / "conflits.bcf", {"g1/markup.bcf": b"<a/>"}, (2026, 1, 1, 0, 0, 0))
    r, dest = _run(tmp_path, t, e)
    assert r.returncode == 0, r.stderr
    c = _json(dest)
    assert c["pairs"][0]["bcf_contenu_identique"] is False
    assert c["pairs"][1]["bcf_contenu_identique"] is None
    assert c["identique"] is False


# --- Contrat du pipeline (--contrat) : données synthétiques, GUID factices ---------------------


def _guids(lab: str) -> tuple[str, str, str]:
    return f"zz-grp-{lab}", f"zz-obj-a-{lab}", f"zz-obj-b-{lab}"


def _clashes_doc(lab: str) -> dict:
    gid, a, b = _guids(lab)
    return {
        "unit": "m",
        "mode": "intersection",
        "threshold": 0.0,
        "counts": {"clashes": 1, "returned": 1, "groups": 1},
        "truncated": False,
        "pairs_omitted": False,
        "groups_omitted": False,
        "groups": [
            {
                "id": gid,
                "count": 1,
                "clashes": [{"a_global_id": a, "b_global_id": b, "distance": 0.1}],
            }
        ],
    }


def _bcfv(*comps: str) -> bytes:
    xs = "".join(f'<Component IfcGuid="{c}"/>' for c in comps)
    return (
        "<VisualizationInfo><Components><Visibility DefaultVisibility='false'><Exceptions>"
        f"{xs}</Exceptions></Visibility></Components></VisualizationInfo>"
    ).encode()


def _bcf_doc(path: Path, lab: str) -> None:
    gid, a, b = _guids(lab)
    _bcf(
        path,
        {
            f"{gid}/markup.bcf": f'<Markup><Topic Guid="{gid}"/></Markup>'.encode(),
            f"{gid}/viewpoint.bcfv": _bcfv(a, b),
        },
        (2026, 1, 1, 0, 0, 0),
    )


def _ecrire(work: Path, nom: str, doc: object) -> None:
    (work / nom).write_text(json.dumps(doc), encoding="utf-8")


def _contrat_campagne(root: Path) -> Path:
    root.mkdir(parents=True)
    _ecrire(root, "jeu.json", {"paires": [{"label": lab} for lab in LABELS]})
    for lab in LABELS:
        work = _work(root, lab)
        work.mkdir(parents=True)
        _ecrire(
            work,
            "result.json",
            {
                "ok": True,
                "artifacts": [
                    {"kind": "clashes", "path": "/data/travail/j1/clashes.json"},
                    {"kind": "bcf", "path": "/data/travail/j1/conflits.bcf"},
                    {"kind": "snapshot", "path": "/data/travail/j1/s.png"},
                ],
            },
        )
        _ecrire(work, "clashes.json", _clashes_doc(lab))
        _bcf_doc(work / "conflits.bcf", lab)
    return root


def _contrat(tmp_path: Path, campagne: Path, *extra: str) -> tuple[Path, int, dict]:
    dest = tmp_path / "out"
    r = subprocess.run(
        [sys.executable, str(SORTIES), "--contrat", f"h0={campagne}", "--dest", str(dest), *extra],
        capture_output=True,
        text=True,
        check=False,
    )
    if r.returncode != 0:
        return dest, r.returncode, {}
    return dest, 0, json.loads(Path(f"{dest}.json").read_text(encoding="utf-8"))["contrats"][0]


def _phrase(tmp_path: Path, campagne: Path) -> str:
    return _contrat(tmp_path, campagne)[2]["phrase"]


def test_contrat_respecte(tmp_path: Path) -> None:
    c = _contrat_campagne(tmp_path / "c")
    assert _phrase(tmp_path, c) == "Contrat du pipeline (h0) : respecté (2 paire(s) contrôlée(s))."


def test_contrat_paire_un_fichier(tmp_path: Path) -> None:
    c = _contrat_campagne(tmp_path / "c")
    _ecrire(
        c,
        "jeu.json",
        {
            "paires": [
                {"label": lab, "kind": "un_fichier", "fichiers": [{"path": "x"}]} for lab in LABELS
            ]
        },
    )
    assert _phrase(tmp_path, c) == "Contrat du pipeline (h0) : respecté (2 paire(s) contrôlée(s))."


def test_contrat_drapeau_tronque(tmp_path: Path) -> None:
    c = _contrat_campagne(tmp_path / "c")
    doc = _clashes_doc("paire-01") | {"pairs_omitted": True}
    _ecrire(_work(c), "clashes.json", doc)
    assert "non respecté (paire-01 : règle 1)" in _phrase(tmp_path, c)


def test_contrat_guid_vide(tmp_path: Path) -> None:
    c = _contrat_campagne(tmp_path / "c")
    doc = _clashes_doc("paire-01")
    doc["groups"][0]["clashes"][0]["b_global_id"] = ""
    _ecrire(_work(c), "clashes.json", doc)
    assert "non respecté (paire-01 : règle 1)" in _phrase(tmp_path, c)


def test_contrat_compte_incoherent(tmp_path: Path) -> None:
    c = _contrat_campagne(tmp_path / "c")
    doc = _clashes_doc("paire-02")
    doc["counts"]["clashes"] = 5
    _ecrire(_work(c, "paire-02"), "clashes.json", doc)
    assert "non respecté (paire-02 : règle 1)" in _phrase(tmp_path, c)


def test_contrat_deux_artefacts_clashes(tmp_path: Path) -> None:
    c = _contrat_campagne(tmp_path / "c")
    res = json.loads((_work(c) / "result.json").read_text(encoding="utf-8"))
    res["artifacts"].append({"kind": "clashes", "path": "/data/travail/j1/clashes.json"})
    _ecrire(_work(c), "result.json", res)
    assert "non respecté (paire-01 : règle 2)" in _phrase(tmp_path, c)


def test_contrat_sujet_manquant(tmp_path: Path) -> None:
    c = _contrat_campagne(tmp_path / "c")
    _bcf(_work(c) / "conflits.bcf", {"autre/markup.bcf": b"<Markup/>"}, (2026, 1, 1, 0, 0, 0))
    assert "non respecté (paire-01 : règle 3)" in _phrase(tmp_path, c)


def test_contrat_composant_etranger(tmp_path: Path) -> None:
    c = _contrat_campagne(tmp_path / "c")
    gid, a, b = _guids("paire-01")
    _bcf(
        _work(c) / "conflits.bcf",
        {
            f"{gid}/markup.bcf": f'<Markup><Topic Guid="{gid}"/></Markup>'.encode(),
            f"{gid}/viewpoint.bcfv": _bcfv(a, b, "zz-etranger"),
        },
        (2026, 1, 1, 0, 0, 0),
    )
    assert "non respecté (paire-01 : règle 3)" in _phrase(tmp_path, c)


def test_contrat_objet_absent_du_point_de_vue(tmp_path: Path) -> None:
    c = _contrat_campagne(tmp_path / "c")
    gid, a, _ = _guids("paire-01")
    _bcf(
        _work(c) / "conflits.bcf",
        {
            f"{gid}/markup.bcf": f'<Markup><Topic Guid="{gid}"/></Markup>'.encode(),
            f"{gid}/viewpoint.bcfv": _bcfv(a),
        },
        (2026, 1, 1, 0, 0, 0),
    )
    assert "non respecté (paire-01 : règle 3)" in _phrase(tmp_path, c)


def test_contrat_paire_non_mesuree(tmp_path: Path) -> None:
    c = _contrat_campagne(tmp_path / "c")
    _ecrire(_work(c, "paire-02"), "result.json", {"ok": False})
    phrase = _phrase(tmp_path, c)
    assert (
        phrase
        == "Contrat du pipeline (h0) : respecté (1 paire(s) contrôlée(s), 1 non contrôlée(s))."
    )
    _ecrire(_work(c), "result.json", {"ok": False})
    assert _phrase(tmp_path, c) == "Contrat du pipeline (h0) : indéterminé (aucune paire mesurée)."


def test_contrat_seul_sans_comparer(tmp_path: Path) -> None:
    c = _contrat_campagne(tmp_path / "c")
    _, code, contrat = _contrat(tmp_path, c)
    assert code == 0
    assert contrat["verdict"] == "respecté"


def test_contrat_sans_chemin_ni_guid(tmp_path: Path) -> None:
    c = _contrat_campagne(tmp_path / "c")
    dest, code, _ = _contrat(tmp_path, c)
    assert code == 0
    for ext in ("md", "json"):
        txt = Path(f"{dest}.{ext}").read_text(encoding="utf-8")
        assert str(tmp_path) not in txt
        assert "zz-" not in txt
        assert not re.search(r"[A-Za-z]:[\\/]", txt)
