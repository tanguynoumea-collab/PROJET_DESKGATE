"""Dossier de contrôle des tâches : hors du partage, effacé en fin de tâche, jamais traversé."""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pytest

from _support.jobs import (
    FakeLauncher,
    get,
    make_config,
    submit,
    work_dir_of,
    worker_input_path,
)
from deskgate import store
from deskgate.core.paths import is_under
from deskgate.core.worker_protocol import WorkerInput
from deskgate.engine import Engine, LaunchSpec, _is_reparse_point, purge_control_root

pytestmark = pytest.mark.fs

WALL = datetime(2026, 12, 15, 12, 0, 0, tzinfo=UTC)


def _ok(spec: LaunchSpec) -> None:
    result = {"protocol": 1, "ok": True, "summary": {}, "data": {}, "artifacts": []}
    (work_dir_of(spec) / "result.json").write_text(json.dumps(result), encoding="utf-8")


class Env:
    def __init__(
        self,
        tmp_path: Path,
        launcher: FakeLauncher | None = None,
        *,
        keep: bool = False,
    ) -> None:
        self.db = tmp_path / "d.db"
        store.open_db(self.db).close()
        self.control_root = tmp_path / "home" / "control"
        self.cfg = make_config(tmp_path)
        self.launcher = launcher or FakeLauncher(_ok)
        self.engine = Engine(
            db_path=self.db,
            config=self.cfg,
            worker_script=Path("C:/fake/run.py"),
            launcher=self.launcher,
            wall=lambda: WALL,
            poll=5.0,
            base_env={"PATH": "x"},
            control_root=self.control_root,
            keep_control_dirs=keep,
        )

    def submit(self, **kw: object) -> str:
        return submit(self.db, self.cfg, "demo.sleep", **kw)  # type: ignore[arg-type]


def test_input_hors_du_partage(tmp_path: Path) -> None:
    env = Env(tmp_path)
    job = env.submit(timeout_s=90)
    env.engine.tick()
    spec = env.launcher.specs[0]
    path = worker_input_path(spec)
    assert path == env.control_root / job / "input.json"
    assert not any(is_under(str(path), str(r)) for r in env.cfg.paths.allowed_roots)
    assert Path(spec.cwd) == (env.control_root / job).resolve()
    assert not any(is_under(spec.cwd, str(r)) for r in env.cfg.paths.allowed_roots)
    assert not (Path(get(env.db, job).work_dir) / "input.json").exists()
    parsed = WorkerInput.model_validate_json(path.read_text(encoding="utf-8"))
    assert parsed.control_dir == str((env.control_root / job).resolve()).replace("\\", "/")
    assert parsed.deadline_unix == WALL.timestamp() + 90


def test_dossier_de_controle_efface_en_fin_de_tache(tmp_path: Path) -> None:
    env = Env(tmp_path)
    job = env.submit()
    env.engine.tick()
    assert (env.control_root / job).is_dir()
    env.launcher.procs[0].exit_code = 0
    env.engine.tick()
    assert get(env.db, job).status == "succeeded"
    assert not (env.control_root / job).exists()


def test_dossier_de_controle_garde_pour_les_tests(tmp_path: Path) -> None:
    env = Env(tmp_path, keep=True)
    job = env.submit()
    env.engine.tick()
    env.launcher.procs[0].exit_code = 0
    env.engine.tick()
    assert get(env.db, job).status == "succeeded"
    assert (env.control_root / job / "input.json").is_file()


def test_dossier_de_controle_efface_apres_echec_de_lancement(tmp_path: Path) -> None:
    def boom(spec: LaunchSpec) -> None:
        raise OSError("lancement refusé")

    env = Env(tmp_path, FakeLauncher(boom))
    job = env.submit()
    env.engine.tick()
    row = get(env.db, job)
    assert row.status == "failed"
    assert row.error_code == "spawn_failed"
    assert not (env.control_root / job).exists()


def test_jonction_preexistante_refusee(
    tmp_path: Path, junction: Callable[[Path, Path], Path]
) -> None:
    env = Env(tmp_path)
    job = env.submit()
    env.control_root.mkdir(parents=True)
    outside = tmp_path / "exterieur"
    outside.mkdir()
    junction(env.control_root / job, outside)
    env.engine.tick()
    row = get(env.db, job)
    assert row.status == "failed"
    assert row.error_code == "spawn_failed"
    assert list(outside.iterdir()) == []
    assert env.launcher.specs == []


def test_purge_au_demarrage(tmp_path: Path, junction: Callable[[Path, Path], Path]) -> None:
    root = tmp_path / "control"
    (root / "aaaaaaaaaaaa").mkdir(parents=True)
    (root / "aaaaaaaaaaaa" / "input.json").write_text("{}", encoding="utf-8")
    outside = tmp_path / "exterieur"
    outside.mkdir()
    (outside / "garde.txt").write_text("x", encoding="utf-8")
    junction(root / "bbbbbbbbbbbb", outside)
    assert purge_control_root(root) == 2
    assert list(root.iterdir()) == []
    assert (outside / "garde.txt").read_text(encoding="utf-8") == "x"
    assert purge_control_root(tmp_path / "absent") == 0


def test_racine_jonction_purge_refusee(
    tmp_path: Path, junction: Callable[[Path, Path], Path]
) -> None:
    outside = tmp_path / "exterieur"
    (outside / "aaaaaaaaaaaa").mkdir(parents=True)
    (outside / "aaaaaaaaaaaa" / "temoin.txt").write_text("x", encoding="utf-8")
    (outside / "garde.txt").write_text("x", encoding="utf-8")
    root = tmp_path / "control"
    junction(root, outside)
    assert purge_control_root(root) == 0
    assert (outside / "aaaaaaaaaaaa" / "temoin.txt").read_text(encoding="utf-8") == "x"
    assert (outside / "garde.txt").read_text(encoding="utf-8") == "x"


def test_racine_jonction_lancement_refuse(
    tmp_path: Path, junction: Callable[[Path, Path], Path]
) -> None:
    env = Env(tmp_path)
    job = env.submit()
    env.control_root.parent.mkdir(parents=True)
    outside = tmp_path / "exterieur"
    outside.mkdir()
    junction(env.control_root, outside)
    env.engine.tick()
    row = get(env.db, job)
    assert row.status == "failed"
    assert row.error_code == "spawn_failed"
    assert env.launcher.specs == []
    assert list(outside.iterdir()) == []


def test_purge_ignore_les_entrees_hors_identifiant(tmp_path: Path) -> None:
    root = tmp_path / "control"
    (root / "aaaaaaaaaaaa").mkdir(parents=True)
    (root / "notes.txt").write_text("x", encoding="utf-8")
    (root / "Divers").mkdir()
    (root / "ABCDEF012345").mkdir()
    assert purge_control_root(root) == 1
    assert sorted(p.name for p in root.iterdir()) == ["ABCDEF012345", "Divers", "notes.txt"]


def test_point_d_analyse_detecte(
    tmp_path: Path, junction: Callable[[Path, Path], Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    outside = tmp_path / "exterieur"
    outside.mkdir()
    link = junction(tmp_path / "lien", outside)
    normal = tmp_path / "normal"
    normal.mkdir()
    assert _is_reparse_point(link)
    assert not _is_reparse_point(normal)
    assert not _is_reparse_point(tmp_path / "absent")
    monkeypatch.delattr(os.path, "isjunction", raising=False)
    assert _is_reparse_point(link)
    assert not _is_reparse_point(normal)
