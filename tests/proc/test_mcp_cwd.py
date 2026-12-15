"""mcp.call : le serveur MCP stdio démarre dans le dossier de contrôle privé (SEC-016)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

from _support.jobs import get, run_until_terminal, submit
from _support.mcp_env import MCP_FAKE, mcp_config, mcp_engine
from _support.planted import planting_launcher

pytestmark = [pytest.mark.proc, pytest.mark.mcp]


def _norm(p: str | Path) -> str:
    return os.path.normcase(os.path.realpath(p))


@pytest.mark.timeout(60)
def test_serveur_par_module_ignore_le_paquet_plante(tmp_path: Path) -> None:
    marker = tmp_path / "temoin.txt"
    cfg = mcp_config(
        tmp_path,
        servers={
            "srvm": {
                "command": sys.executable.replace("\\", "/"),
                "args": ["-m", "mini_server"],
                "env": {"PYTHONPATH": str(MCP_FAKE).replace("\\", "/")},
                "allowed_tools": ["echo"],
            }
        },
    )
    engine, db = mcp_engine(tmp_path, cfg, launcher=planting_launcher(marker, name="mini_server"))
    try:
        job_id = submit(
            db,
            cfg,
            "mcp.call",
            {"server": "srvm", "tool": "echo", "arguments": {"text": "bonjour"}},
        )
        row = run_until_terminal(engine, db, job_id, timeout=45)
    finally:
        engine.stop()
    assert not marker.exists(), "paquet planté importé par le serveur MCP"
    assert row.status == "succeeded", row.error_message
    assert row.result_json
    assert "bonjour" in json.dumps(json.loads(row.result_json)["data"], ensure_ascii=False)


@pytest.mark.timeout(60)
def test_dossier_courant_du_serveur_prive_et_efface(tmp_path: Path) -> None:
    cfg = mcp_config(tmp_path)
    engine, db = mcp_engine(tmp_path, cfg)
    try:
        job_id = submit(db, cfg, "mcp.call", {"server": "mini", "tool": "cwd", "arguments": {}})
        row = run_until_terminal(engine, db, job_id, timeout=45)
    finally:
        engine.stop()
    row = get(db, job_id)
    assert row.status == "succeeded", row.error_message
    assert row.result_json
    text = json.loads(row.result_json)["data"]["content"][0]["text"]
    control = tmp_path / "home" / "control" / job_id
    assert _norm(text) == _norm(control)
    work = _norm(row.work_dir)
    assert not _norm(text).startswith(work + os.sep) and _norm(text) != work
    assert not control.exists()
