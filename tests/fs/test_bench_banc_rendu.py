"""Rapport du banc de rendu : règle du défaut de render_workers, H5, identité, oracle, anonymat."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.fs

ROOT = Path(__file__).resolve().parents[2]
BANC_RENDU = ROOT / "scripts" / "bench" / "banc_rendu.py"
GUID = "2Zk9Qw3Lr0F8vYh5N1bXcA"


def _ecrire(path: Path, doc: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc), encoding="utf-8")


def _banc(
    tmp_path: Path,
    temps: dict[int, float],
    *,
    cpu: int = 24,
    empreintes: dict[tuple[int, str], str] | None = None,
    labels: tuple[str, ...] = ("paire-01", "paire-02"),
    statuts: dict[int, str] | None = None,
) -> Path:
    banc = tmp_path / "banc"
    for n, t in temps.items():
        d = banc / f"w{n}"
        _ecrire(d / "run.json", {"status": (statuts or {}).get(n, "ok"), "peak_job_mb": 3000 + n})
        paires = [
            {
                "label": label,
                "images": 50,
                "secondes": t / len(labels),
                "empreinte": (empreintes or {}).get((n, label), f"h-{label}"),
            }
            for label in labels
        ]
        _ecrire(
            d / "sortie" / "banc.json",
            {"schema": 1, "mode": "rendu", "cpu_count": cpu, "total_s": t, "paires": paires},
        )
    return banc


def _references(banc: Path, n_sujets: int = 2) -> None:
    sujets = [
        {
            "label": "paire-01",
            "n": i + 1,
            "guid": GUID,
            "divergence": 10,
            "echantillons": 2000,
            "exclus": 5 + i,
            "erreurs_zbuffer": 0,
            "erreurs_painter": 3 + i,
            "taille": "3840x2160",
        }
        for i in range(n_sujets)
    ]
    _ecrire(banc / "references" / "sortie" / "references.json", {"schema": 1, "sujets": sujets})
    _ecrire(banc / "references" / "run.json", {"status": "ok"})


def _lancer(
    banc: Path, dest: Path, *extra: str
) -> tuple[subprocess.CompletedProcess[str], dict[str, Any] | None]:
    r = subprocess.run(
        [sys.executable, str(BANC_RENDU), "--banc", str(banc), "--dest", str(dest), *extra],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    js = Path(f"{dest}.json")
    return r, json.loads(js.read_text(encoding="utf-8")) if js.is_file() else None


BALAYAGE = {1: 27.4, 2: 14.0, 4: 8.8, 8: 6.5, 12: 6.9}


def test_defaut_plus_petit_a_10_pct(tmp_path: Path) -> None:
    r, doc = _lancer(_banc(tmp_path, BALAYAGE), tmp_path / "out" / "rap")
    assert r.returncode == 0, r.stderr
    assert doc is not None
    d = doc["decisions"]["render_workers"]
    assert d["defaut"] == 8 and d["verdict"] == "fixé"
    assert d["phrase"] == (
        "Défaut de render_workers : 8 (plus petit nombre de processus à 10 % du meilleur temps)."
    )
    assert d["phrase"] in (tmp_path / "out" / "rap.md").read_text(encoding="utf-8")


def test_defaut_egalite_proche(tmp_path: Path) -> None:
    temps = {1: 27.4, 2: 14.0, 4: 8.8, 8: 6.5, 12: 6.0}
    _, doc = _lancer(_banc(tmp_path, temps), tmp_path / "rap")
    assert doc is not None
    assert doc["decisions"]["render_workers"]["defaut"] == 8


def test_ecart_h5(tmp_path: Path) -> None:
    _, doc = _lancer(_banc(tmp_path, BALAYAGE, cpu=24), tmp_path / "rap")
    md = (tmp_path / "rap.md").read_text(encoding="utf-8")
    assert doc is not None
    assert "Écart à H5 : tous les cœurs moins un donneraient 23 processus ; défaut mesuré 8." in md
    assert doc["decisions"]["render_workers"]["h5"] == {"cpu_count": 24, "valeur_h5": 23}
    autre = tmp_path / "autre"
    autre.mkdir()
    _lancer(_banc(autre, BALAYAGE, cpu=9), autre / "rap")
    assert "Conforme à H5" in (autre / "rap.md").read_text(encoding="utf-8")


def test_identite_octets(tmp_path: Path) -> None:
    _lancer(_banc(tmp_path, BALAYAGE), tmp_path / "rap")
    md = (tmp_path / "rap.md").read_text(encoding="utf-8")
    assert "Octets identiques pour N = 1, 2, 4, 8, 12 : oui" in md
    autre = tmp_path / "autre"
    autre.mkdir()
    banc = _banc(autre, BALAYAGE, empreintes={(4, "paire-02"): "autre"})
    _lancer(banc, autre / "rap")
    assert "non (paire-02)" in (autre / "rap.md").read_text(encoding="utf-8")


def test_indetermine(tmp_path: Path) -> None:
    banc = _banc(tmp_path, {1: 27.4, 2: 14.0, 4: 8.8}, statuts={2: "timeout", 4: "crash"})
    r, doc = _lancer(banc, tmp_path / "rap")
    assert r.returncode == 0, r.stderr
    assert doc is not None
    d = doc["decisions"]["render_workers"]
    assert d["verdict"] == "indéterminé" and d["defaut"] is None
    assert d["phrase"].startswith("Défaut de render_workers : indéterminé (")


def test_oracle_totaux(tmp_path: Path) -> None:
    banc = _banc(tmp_path, BALAYAGE)
    _references(banc)
    r, doc = _lancer(banc, tmp_path / "rap")
    assert r.returncode == 0, r.stderr
    assert doc is not None
    assert doc["oracle"]["zbuffer"] == {
        "sujets": 2,
        "echantillons": 4000,
        "exclus": 11,
        "erreurs": 0,
    }
    assert doc["oracle"]["painter"]["erreurs"] == 7
    texte = (tmp_path / "rap.md").read_text(encoding="utf-8") + json.dumps(doc)
    assert GUID not in texte


def test_terme_interdit(tmp_path: Path) -> None:
    banc = _banc(tmp_path, BALAYAGE, labels=("zorglub-01", "paire-02"))
    interdits = tmp_path / "interdits.txt"
    interdits.write_text("zorglub\n", encoding="utf-8")
    r, doc = _lancer(banc, tmp_path / "rap", "--interdits", str(interdits))
    assert r.returncode == 3
    assert doc is None
    assert not (tmp_path / "rap.md").exists()
