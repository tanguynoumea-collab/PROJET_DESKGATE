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
