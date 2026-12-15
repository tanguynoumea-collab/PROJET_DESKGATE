# SPDX-License-Identifier: MIT
"""Rendu par lots en processus spawn : octets selon N, échéance, pool cassé, disjoncteur, Job."""

from __future__ import annotations

import ctypes
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

import pytest

from _support.plugin_envs import run_json

pytestmark = [pytest.mark.bim, pytest.mark.proc, pytest.mark.timeout(600)]

PROBE = Path(__file__).resolve().parent / "envside" / "render_pool_probe.py"


@pytest.fixture(scope="module")
def probe(plugin_envs: dict[str, Any]) -> dict[str, Any]:
    out = run_json(plugin_envs["bim"], PROBE, timeout=600)
    assert isinstance(out, dict)
    return out


def test_octets_selon_workers(probe: dict[str, Any]) -> None:
    assert probe["n_fichiers"] == 14
    assert probe["octets_egaux"] is True
    assert probe["workers_serie"] == 1
    assert probe["workers_pool"] == 3
    assert probe["batches_pool"] >= 2


def test_sujets_dans_le_dossier_prive(probe: dict[str, Any]) -> None:
    assert probe["sujets_repli"] is True
    assert probe["sujets_prive"] is True
    assert probe["octets_avec_controle"] is True
    assert probe["sujets_pendant"]["appels"] > 0
    assert probe["sujets_pendant"]["dans_prive"] is True
    assert probe["sujets_pendant"]["dans_images_parent"] is False
    assert probe["sujets_apres"] == {"parent": False, "prive": False}


def test_deux_executions_pool(probe: dict[str, Any]) -> None:
    assert probe["deux_executions"] is True


def test_petit_job_en_serie(probe: dict[str, Any]) -> None:
    assert probe["petit_job"]["workers"] == 1
    assert probe["petit_job"]["octets_egaux"] is True


def test_echeance(probe: dict[str, Any]) -> None:
    e = probe["echeance"]
    assert e["rendered"] == e["batch_size"]
    assert e["over_budget"] == e["attendu"]
    t = e["tally"]
    assert t["rendered"] + t["over_budget"] == 14
    assert e["clock_calls"] == 2


def test_pool_casse(probe: dict[str, Any]) -> None:
    c = probe["pool_casse"]
    assert c["pool_broken"] == 2
    assert c["first_reason"] == c["reason_pool"]
    t = c["tally"]
    assert t["rendered"] + t["no_geometry"] + t["failed"] + t["over_budget"] == 14


def test_disjoncteur(probe: dict[str, Any]) -> None:
    d = probe["disjoncteur"]
    assert d["breaker"] is True
    assert d["memoire"] == d["premiers"]
    assert d["disjoncteur"] == d["restants"]
    assert len(d["disjoncteur"]) == 11
    assert d["png_restants"] == 0


def test_magasin_sans_manifeste(probe: dict[str, Any]) -> None:
    s = probe["sans_manifeste"]
    assert s["workers"] == 1
    assert s["batches"] == 0
    assert s["pool_broken"] == 0
    assert s["no_geometry"] == 14
    assert s["dict_workers"] == 1
    assert s["dict_octets_egaux"] is True


def test_resolve_et_lots(probe: dict[str, Any]) -> None:
    assert probe["resolve"] == [8, 3, 1, 1]


def test_resolve_share(probe: dict[str, Any]) -> None:
    assert probe["resolve_share"] == [12, 12, 11, 5, 1, 1]


def test_cpu_share_env(probe: dict[str, Any]) -> None:
    assert probe["cpu_share"] == [6, None, None, None, None]
    assert probe["lots"] == [16, 4, [["a", "b"], ["c", "d"], ["e"]]]


@pytest.mark.skipif(sys.platform != "win32", reason="Job Object Windows")
def test_enfants_dans_le_job(plugin_envs: dict[str, Any], tmp_path: Path) -> None:
    from deskgate.core.env import build_env
    from deskgate.jobobject import (
        JOBOBJECT_BASIC_ACCOUNTING_INFORMATION,
        JobObjectBasicAccountingInformation,
        create_job,
        k32,
        spawn_in_job,
    )

    sortie = tmp_path / "sortie.json"
    job = create_job()
    try:
        proc = spawn_in_job(
            job,
            [str(plugin_envs["bim"]), "-I", str(PROBE), "--job", str(sortie)],
            cwd=str(tmp_path),
            log_path=str(tmp_path / "probe.log"),
            env=build_env(os.environ),
        )
        code = proc.wait(timeout=300)
        log = tmp_path / "probe.log"
        assert code == 0, log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
        res = json.loads(sortie.read_text(encoding="utf-8"))
        assert res["workers"] == 3 and res["rendered"] == 14

        info = JOBOBJECT_BASIC_ACCOUNTING_INFORMATION()
        deadline = time.monotonic() + 10
        while True:
            assert k32.QueryInformationJobObject(
                job.handle,
                JobObjectBasicAccountingInformation,
                ctypes.byref(info),
                ctypes.sizeof(info),
                None,
            )
            if info.ActiveProcesses == 0 or time.monotonic() > deadline:
                break
            time.sleep(0.1)
        assert info.TotalProcesses >= 1 + res["workers"]
        assert info.ActiveProcesses == 0
    finally:
        job.close()
