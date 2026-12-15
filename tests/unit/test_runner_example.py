"""Les exemples de la phase 4 du gabarit runner.example.toml sont du TOML valide."""

from __future__ import annotations

from importlib import resources

import pytest

from deskgate.core.config import parse_config

pytestmark = pytest.mark.unit

START = "# >>> exemples phase 4"
END = "# <<< exemples phase 4"


START_EXE = "# >>> exemple exécution"
END_EXE = "# <<< exemple exécution"


def _text() -> str:
    return (resources.files("deskgate") / "runner.example.toml").read_text(encoding="utf-8")


def _bloc(start: str, end: str) -> list[str]:
    _, _, rest = _text().partition(start)
    block, _, _ = rest.partition(end)
    assert block, "bloc d'exemples absent"
    return block.splitlines()


def _head() -> str:
    return _text().partition(START)[0]


def _activate(lines: list[str]) -> str:
    out: list[str] = []
    for line in lines:
        if line.startswith("# #"):  # commentaire explicatif : reste un commentaire
            out.append(line[2:])
        elif line == "#":
            out.append("")
        elif line.startswith("# "):
            out.append(line[2:])
    return "\n".join(out)


def test_exemples_phase_4_valides() -> None:
    cfg = parse_config(_head() + "\n" + _activate(_bloc(START, END)), "runner.example.toml")
    clash = cfg.capabilities["ifc.clash"]
    assert clash.kind == "python"
    assert clash.path_params == ["ifc_a", "ifc_b"]
    assert clash.required_files == ["bcf_executable"]
    assert str(clash.settings["bcf_executable"]).endswith("deskgate-bcf.exe")
    assert cfg.capabilities["mcp.call"].kind == "mcp"
    assert "demo" in cfg.mcp_servers


def test_exemple_execution_valide() -> None:
    source = (
        _head() + "\n" + _activate(_bloc(START, END)) + "\n" + _activate(_bloc(START_EXE, END_EXE))
    )
    cfg = parse_config(source, "runner.example.toml")
    assert cfg.execution.max_parallel_jobs == 2
    assert all(cap.memory_mb is not None for cap in cfg.capabilities.values())


def test_regle_path_arguments_documentee() -> None:
    text = (resources.files("deskgate") / "runner.example.toml").read_text(encoding="utf-8")
    assert "n'autorisez pas d'outil de fichiers sans les déclarer" in text
