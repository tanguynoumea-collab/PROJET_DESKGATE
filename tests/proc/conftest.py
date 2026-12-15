"""Fixture partagée : engine réel (vrai launcher, Job Object, vrai worker SDK)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

import deskgate_sdk.run as sdk_run
from _support.jobs import make_config
from deskgate import store
from deskgate.core.config import RunnerConfig
from deskgate.engine import Engine


@pytest.fixture
def real_engine(tmp_path: Path) -> Iterator[tuple[Engine, Path, RunnerConfig]]:
    cfg = make_config(tmp_path)
    db = tmp_path / "home" / "deskgate.db"
    store.open_db(db).close()
    engine = Engine(
        db_path=db,
        config=cfg,
        worker_script=Path(sdk_run.__file__).resolve(),
        poll=0.05,
        grace=1.0,
    )
    try:
        yield engine, db, cfg
    finally:
        engine.stop()


@pytest.fixture
def real_engine_parallele(tmp_path: Path) -> Iterator[tuple[Engine, Path, RunnerConfig]]:
    """Engine réel à deux tâches simultanées (budget mémoire, `memory_mb` déclaré par capacité)."""
    caps: dict[str, dict[str, object]] = {
        f"demo.{n}": {"entry": f"deskgate_fakes:{n}", "memory_mb": 512}
        for n in ("sleep", "spawn_orphan")
    }
    caps["demo.hog"] = {"entry": "deskgate_fakes:hog", "memory_mb": 200}
    cfg = make_config(tmp_path, caps, execution={"max_parallel_jobs": 2, "memory_budget_mb": 2048})
    db = tmp_path / "home" / "deskgate.db"
    store.open_db(db).close()
    engine = Engine(
        db_path=db,
        config=cfg,
        worker_script=Path(sdk_run.__file__).resolve(),
        poll=0.05,
        grace=1.0,
    )
    try:
        yield engine, db, cfg
    finally:
        engine.stop()
