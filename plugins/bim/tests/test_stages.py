# SPDX-License-Identifier: MIT
"""Enregistreur d'étapes (stages.py) : chargé par chemin, horloge et lecteurs injectés."""

from __future__ import annotations

import ast
import contextlib
import importlib.util
import json
import sys
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

SRC = Path(__file__).resolve().parents[1] / "src" / "deskgate_bim" / "stages.py"
MIB = 1024 * 1024


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("dg_stages", SRC)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["dg_stages"] = mod
    spec.loader.exec_module(mod)
    return mod


s = _load()


def clock_of(values: list[float]) -> Callable[[], float]:
    it: Iterator[float] = iter(values)
    last = [values[-1]]

    def _clock() -> float:
        with contextlib.suppress(StopIteration):
            last[0] = next(it)
        return last[0]

    return _clock


def seq(values: list[Any]) -> Callable[[], Any]:
    """Lecteur factice : renvoie les valeurs dans l'ordre, puis répète la dernière."""
    it = iter(values)
    last = [values[-1]]

    def _read() -> Any:
        with contextlib.suppress(StopIteration):
            last[0] = next(it)
        return last[0]

    return _read


def make(**kw: Any) -> Any:
    base: dict[str, Any] = {
        "sampler_hz": 0,
        "wall": lambda: 1000.0,
        "commit": lambda: 50 * MIB,
        "peak": lambda: 60 * MIB,
        "cpu": lambda: 0.0,
        "job_cpu": lambda: 0.0,
        "peak_commit": lambda: 60 * MIB,
    }
    base.update(kw)
    return s.Recorder(**base)


@pytest.mark.unit
def test_ordre_et_agregation() -> None:
    rec = make()
    with rec.stage("open"):
        pass
    with rec.stage("clash"):
        pass
    with rec.stage("open"):
        pass
    stages = rec.summary()["stages"]
    assert [x["name"] for x in stages] == ["open", "clash"]
    assert stages[0]["calls"] == 2
    assert stages[1]["calls"] == 1


@pytest.mark.unit
def test_duree_horloge_factice() -> None:
    # horloge lue au constructeur (t0), au début puis à la fin de l'étape
    rec = make(clock=clock_of([0.0, 1.5, 4.0]))
    with rec.stage("x"):
        pass
    st = rec.summary()["stages"][0]
    assert st["seconds"] == 2.5


@pytest.mark.unit
def test_duree_exacte_horloge_a_pas_fixe() -> None:
    ticks = {"t": 0.0}

    def clock() -> float:
        return ticks["t"]

    rec = make(clock=clock)
    with rec.stage("x"):
        ticks["t"] = 2.5
    assert rec.summary()["stages"][0]["seconds"] == 2.5


@pytest.mark.fs
@pytest.mark.parametrize("exc", [ValueError, MemoryError])
def test_exception_ferme_l_etape_et_remonte(tmp_path: Path, exc: type[BaseException]) -> None:
    path = tmp_path / "stages.jsonl"
    rec = make(jsonl_path=path)
    with pytest.raises(exc), rec.stage("boom"):
        raise exc("x")
    rec.close()
    lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    end = next(x for x in lines if x["ev"] == "end")
    assert end["error"] is True
    assert end["error_type"] == exc.__name__
    assert rec.summary()["stages"][0]["error"] is True


@pytest.mark.unit
def test_pic_exact_si_montee() -> None:
    rec = make(peak=seq([100 * MIB, 300 * MIB]), commit=lambda: 120 * MIB)
    with rec.stage("alloc"):
        pass
    st = rec.summary()["stages"][0]
    assert st["peak_mb"] == 300
    assert st["peak_exact"] is True


@pytest.mark.unit
def test_pic_minorant_sinon() -> None:
    rec = make(peak=seq([300 * MIB, 300 * MIB]), commit=seq([50 * MIB, 50 * MIB, 40 * MIB]))
    with rec.stage("small"):
        pass
    st = rec.summary()["stages"][0]
    assert st["peak_mb"] == 50
    assert st["peak_exact"] is False


@pytest.mark.unit
def test_lecteur_en_erreur_non_fatal() -> None:
    def boom() -> int:
        raise OSError("lecture impossible")

    rec = make(commit=boom, peak=lambda: None, peak_commit=boom)
    with rec.stage("a"):
        pass
    with rec.stage("b"):
        pass
    summ = rec.summary()
    st = summ["stages"][0]
    assert st["commit_start_mb"] is None
    assert st["commit_end_mb"] is None
    assert st["job_peak_mb"] is None
    assert st["peak_mb"] is None
    notes = [n for n in summ["notes"] if "mesure mémoire indisponible" in n]
    assert len(notes) == 1
    json.dumps(summ, allow_nan=False)


@pytest.mark.unit
def test_json_strict_sans_infini() -> None:
    rec = make(clock=lambda: float("inf"))
    with rec.stage("x"):
        pass
    summ = rec.summary()
    assert summ["stages"][0]["seconds"] is None
    json.dumps(summ, allow_nan=False)


@pytest.mark.unit
def test_echantillonneur_aveugle() -> None:
    ticks = {"t": 0.0}
    rec = make(clock=lambda: ticks["t"])
    with rec.stage("long"):
        rec.record_sample(0.0, 50 * MIB)
        rec.record_sample(1.5, 60 * MIB)
        ticks["t"] = 2.0
    st = rec.summary()["stages"][0]
    assert st["samples"] == 2
    assert st["sample_gap_max_s"] == 1.5
    assert st["sampler_blind"] is True
    assert any("échantillonneur aveugle" in n for n in rec.summary()["notes"])


@pytest.mark.unit
def test_echantillonneur_reel_s_arrete() -> None:
    rec = make(sampler_hz=50, clock=time.perf_counter)
    with rec.stage("dort"):
        time.sleep(0.3)
    st = rec.summary()["stages"][0]
    assert st["samples"] >= 3
    rec.close()
    vivants = [t for t in threading.enumerate() if t.name == "deskgate-stages-sampler"]
    assert vivants == []


@pytest.mark.unit
def test_etape_imbriquee_ignoree() -> None:
    rec = make()
    with rec.stage("externe"), rec.stage("interne"):
        pass
    summ = rec.summary()
    assert [x["name"] for x in summ["stages"]] == ["externe"]
    assert any("étape imbriquée ignorée : interne" in n for n in summ["notes"])


@pytest.mark.fs
def test_jsonl_begin_end_close(tmp_path: Path) -> None:
    path = tmp_path / "stages.jsonl"
    rec = make(jsonl_path=path)
    with rec.stage("a"):
        pass
    avant = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    assert [x["ev"] for x in avant] == ["begin", "end"]
    rec.close()
    apres = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    assert apres[-1]["ev"] == "close"
    rec.close()
    assert len(path.read_text(encoding="utf-8").splitlines()) == len(apres)


@pytest.mark.unit
def test_taille_du_resume() -> None:
    rec = make()
    for i in range(15):
        with rec.stage(f"etape_{i}"):
            pass
    for i in range(10):
        rec.count(f"compteur_{i}", i + 1)
    assert len(json.dumps(rec.summary())) < 16384


@pytest.mark.unit
def test_derives() -> None:
    ticks = {"t": 0.0}
    rec = make(clock=lambda: ticks["t"])
    rec.count("images", 4)
    with rec.stage("images"):
        ticks["t"] = 2.0
    rec.count("bcf_topics", 10)
    with rec.stage("bcf_write"):
        ticks["t"] = 3.0
    derived = rec.summary()["derived"]
    assert derived["image_ms"] == 500.0
    assert derived["bcf_ms_per_topic"] == 100.0


@pytest.mark.unit
def test_stages_stdlib_seule() -> None:
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    autorises = set(sys.stdlib_module_names) | {"__future__"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                assert a.name.split(".")[0] in autorises, a.name
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            assert (node.module or "").split(".")[0] in autorises, node.module


@pytest.mark.unit
def test_lecteurs_reels_non_fatals() -> None:
    for fn in (s.process_commit, s.process_peak_commit, s.job_peak):
        v = fn()
        assert v is None or isinstance(v, int)
    v = s.job_cpu_seconds()
    assert v is None or isinstance(v, float)
    t0 = time.perf_counter()
    for _ in range(200):
        s.process_commit()
        s.job_peak()
    assert time.perf_counter() - t0 < 0.5


def _child_summary() -> dict[str, Any]:
    ticks = {"t": 0.0}

    def clock() -> float:
        return ticks["t"]

    rec = make(clock=clock)
    for name, dt in (("open", 1.0), ("detect", 2.0), ("prepare", 0.5)):
        with rec.stage(name):
            ticks["t"] += dt
    rec.count("meshes", 4)
    rec.add("detection_s", 1.5)
    rec.note("remarque")
    return rec.summary()


@pytest.mark.unit
def test_absorb_ordre_et_valeurs() -> None:
    child = _child_summary()
    parent = make()
    parent.absorb(child)
    with parent.stage("images"):
        pass
    stages = parent.summary()["stages"]
    assert [x["name"] for x in stages] == ["open", "detect", "prepare", "images"]
    for mine, theirs in zip(stages[:3], child["stages"], strict=True):
        for key in ("seconds", "commit_end_mb", "peak_mb", "calls"):
            assert mine[key] == theirs[key]


@pytest.mark.unit
def test_absorb_agrege_nom_repete() -> None:
    child = _child_summary()
    parent = make()
    parent.absorb(child)
    parent.absorb(child)
    st = parent.summary()["stages"][0]
    assert st["calls"] == 2
    assert st["seconds"] == 2.0


@pytest.mark.unit
def test_absorb_compteurs_et_notes() -> None:
    child = _child_summary()
    parent = make()
    parent.count("meshes", 1)
    parent.note("remarque")
    parent.absorb(child)
    summary = parent.summary()
    assert summary["counters"]["meshes"] == 5
    assert isinstance(summary["counters"]["meshes"], int)
    assert summary["counters"]["detection_s"] == 1.5
    assert summary["notes"].count("remarque") == 1


@pytest.mark.unit
def test_absorb_resume_invalide() -> None:
    parent = make()
    parent.absorb({})
    parent.absorb({"stages": "x"})
    parent.absorb({"stages": [1, {"name": 3}, {}], "counters": [], "notes": 4})
    summary = parent.summary()
    assert summary["stages"] == []
    assert summary["counters"] == {}


@pytest.mark.fs
def test_line_extra(tmp_path: Path) -> None:
    path = tmp_path / "stages.jsonl"
    rec = make(jsonl_path=path, line_extra={"proc": "detection"})
    with rec.stage("open"):
        pass
    rec.close()
    lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    assert [x["ev"] for x in lines] == ["begin", "end", "close"]
    assert all(x.get("proc") == "detection" for x in lines[:2])
    assert "proc" not in lines[2]


@pytest.mark.fs
def test_close_sans_ligne_close(tmp_path: Path) -> None:
    path = tmp_path / "stages.jsonl"
    rec = make(jsonl_path=path)
    with rec.stage("open"):
        pass
    rec.close(write_close=False)
    lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    assert [x["ev"] for x in lines] == ["begin", "end"]
