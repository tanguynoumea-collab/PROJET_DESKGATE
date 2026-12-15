"""Table [execution] : défaut, refus au chargement, bornes."""

from __future__ import annotations

from pathlib import Path

import pytest
from tests._support.jobs import make_config

from deskgate.core.config import ConfigError, RunnerConfig, parse_config

pytestmark = pytest.mark.unit

HEAD = f"""token_sha256 = "{"a" * 64}"
[paths]
allowed_roots = ['C:/BIM']
"""


def _parse(extra: str) -> RunnerConfig:
    return parse_config(HEAD + extra, "t.toml")


def _cap(name: str, memory_mb: int | None = None) -> str:
    mem = f"memory_mb = {memory_mb}\n" if memory_mb is not None else ""
    return (
        f'[capabilities."{name}"]\nkind = "python"\npython = \'C:/BIM/py.exe\'\n'
        f"entry = 'm:f'\ntimeout_max = 60\n{mem}"
    )


def test_defaut_un_seul_job() -> None:
    cfg = _parse("")
    assert cfg.execution.max_parallel_jobs == 1
    assert cfg.execution.memory_budget_mb is None


def test_parallele_sans_budget_refuse() -> None:
    with pytest.raises(ConfigError) as exc:
        _parse("[execution]\nmax_parallel_jobs = 2\n")
    assert (
        "- execution.memory_budget_mb : obligatoire quand execution.max_parallel_jobs > 1"
        in str(exc.value)
    )


def test_parallele_capacites_sans_memory_mb_refusees() -> None:
    extra = (
        "[execution]\nmax_parallel_jobs = 2\nmemory_budget_mb = 16384\n"
        + _cap("demo.sleep")
        + _cap("demo.echo")
    )
    with pytest.raises(ConfigError) as exc:
        _parse(extra)
    msg = str(exc.value)
    assert (
        "- capabilities sans memory_mb (obligatoire quand execution.max_parallel_jobs > 1) : "
        "demo.echo, demo.sleep"
    ) in msg
    assert msg.count("capabilities sans memory_mb") == 1


@pytest.mark.parametrize("n", [1, 2])
def test_memory_mb_au_dessus_du_budget_refuse(n: int) -> None:
    extra = f"[execution]\nmax_parallel_jobs = {n}\nmemory_budget_mb = 8192\n" + _cap(
        "demo.sleep", 9000
    )
    with pytest.raises(ConfigError) as exc:
        _parse(extra)
    msg = str(exc.value)
    assert "capabilities.demo.sleep.memory_mb : supérieur à execution.memory_budget_mb" in msg
    assert "9000" not in msg
    assert "8192" not in msg


def test_parallele_valide() -> None:
    extra = (
        "[execution]\nmax_parallel_jobs = 2\nmemory_budget_mb = 16384\n"
        + _cap("demo.sleep", 8192)
        + _cap("demo.echo", 8192)
    )
    cfg = _parse(extra)
    assert cfg.execution.max_parallel_jobs == 2
    assert cfg.execution.memory_budget_mb == 16384


def test_bornes() -> None:
    with pytest.raises(ConfigError, match="valeur trop petite"):
        _parse("[execution]\nmax_parallel_jobs = 0\n")
    with pytest.raises(ConfigError, match="valeur trop grande"):
        _parse("[execution]\nmax_parallel_jobs = 17\n")
    with pytest.raises(ConfigError, match=r"execution\.inconnue : clé inconnue"):
        _parse("[execution]\ninconnue = 1\n")


def test_make_config_execution(tmp_path: Path) -> None:
    caps = {"demo.sleep": {"memory_mb": 1024}}
    cfg = make_config(tmp_path, caps, execution={"max_parallel_jobs": 2, "memory_budget_mb": 16384})
    assert cfg.execution.max_parallel_jobs == 2
