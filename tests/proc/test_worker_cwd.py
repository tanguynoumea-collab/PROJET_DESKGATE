"""SEC-015 : le dossier courant du worker est son dossier de contrôle privé, jamais le partage."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

import deskgate_sdk.run as sdk_run
from _support.jobs import get, make_config, run_until_terminal, submit
from _support.planted import planting_launcher
from deskgate import store
from deskgate.engine import Engine

pytestmark = [
    pytest.mark.proc,
    pytest.mark.skipif(sys.platform != "win32", reason="Job Object Windows"),
    pytest.mark.timeout(120),
]


def _norm(p: str | Path) -> str:
    return os.path.normcase(os.path.realpath(p))


def test_paquet_plante_non_importe_par_l_enfant(tmp_path: Path) -> None:
    cfg = make_config(tmp_path, {"demo.spawn_child": {"entry": "deskgate_fakes:spawn_child"}})
    db = tmp_path / "home" / "deskgate.db"
    store.open_db(db).close()
    marker = tmp_path / "temoin.txt"
    engine = Engine(
        db_path=db,
        config=cfg,
        worker_script=Path(sdk_run.__file__).resolve(),
        launcher=planting_launcher(marker),
        poll=0.05,
        grace=1.0,
    )
    try:
        job_id = submit(db, cfg, "demo.spawn_child")
        row = run_until_terminal(engine, db, job_id, timeout=90)
        assert marker.exists() is False, "paquet planté importé par un enfant"
        assert row.status == "succeeded", row.error_message
        summary = json.loads(row.result_json or "{}")["summary"]
        control = tmp_path / "home" / "control" / job_id
        assert _norm(summary["worker_cwd"]) == _norm(control)
        assert _norm(summary["child_cwd"]) == _norm(control)
        assert not _norm(summary["child_cwd"]).startswith(_norm(row.work_dir))
        assert not control.exists()
    finally:
        engine.stop()


def test_dossier_de_controle_efface_apres_delai(
    real_engine: tuple[Engine, Path, object],
) -> None:
    engine, db, cfg = real_engine
    job_id = submit(db, cfg, "demo.spawn_orphan", {"sleep": 60}, timeout_s=2)  # type: ignore[arg-type]
    row = run_until_terminal(engine, db, job_id)
    assert row.status == "timeout"
    assert get(db, job_id).status == "timeout"
    assert not (db.parent / "control" / job_id).exists()
