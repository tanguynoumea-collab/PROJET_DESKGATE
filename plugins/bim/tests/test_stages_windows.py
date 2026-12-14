# SPDX-License-Identifier: MIT
"""stages.py sur un processus réel dans un Job Object Windows."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest

pytestmark = [
    pytest.mark.proc,
    pytest.mark.skipif(sys.platform != "win32", reason="Job Object Windows"),
    pytest.mark.timeout(60),
]

CHILD = Path(__file__).resolve().parent / "envside" / "stages_child.py"


def _run(tmp_path: Path, mode: str) -> tuple[int, int]:
    from deskgate.core.env import build_env
    from deskgate.jobobject import create_job, spawn_in_job

    job = create_job()
    try:
        proc = spawn_in_job(
            job,
            [sys.executable, "-X", "utf8", str(CHILD), str(tmp_path), mode],
            cwd=str(tmp_path),
            log_path=str(tmp_path / "child.log"),
            env=build_env(os.environ),
        )
        code = proc.wait(timeout=45)
        return code, job.peak_memory()
    finally:
        job.close()


def test_pic_d_etape_reel(tmp_path: Path) -> None:
    code, parent_peak = _run(tmp_path, "normal")
    log = tmp_path / "child.log"
    assert code == 0, log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    summary: dict[str, Any] = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))
    by = {x["name"]: x for x in summary["stages"]}
    assert by["alloc"]["job_peak_mb"] - by["base"]["job_peak_mb"] >= 190
    assert by["alloc"]["peak_exact"] is True
    assert by["free"]["commit_end_mb"] <= by["alloc"]["commit_end_mb"] - 150
    assert by["small"]["peak_exact"] is False
    assert parent_peak / (1024 * 1024) >= by["alloc"]["job_peak_mb"] - 16
    assert summary["job_scope"] == "immediate"


def test_etape_fatale_reste_ouverte(tmp_path: Path) -> None:
    code, _ = _run(tmp_path, "crash")
    assert code == 3
    lines = [
        json.loads(x)
        for x in (tmp_path / "stages.jsonl").read_text(encoding="utf-8").splitlines()
        if x.strip()
    ]
    assert lines[-1]["ev"] == "begin"
    assert lines[-1]["stage"] == "fatal"
    assert not [x for x in lines if x["ev"] == "end" and x["stage"] == "fatal"]
