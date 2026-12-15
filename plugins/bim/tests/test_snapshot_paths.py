# SPDX-License-Identifier: MIT
"""Chemins d'images sûrs (snapshots.py) : GUID, inclusion, jonctions."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType

import pytest

pytestmark = pytest.mark.fs

SRC = Path(__file__).resolve().parents[1] / "src" / "deskgate_bim" / "snapshots.py"
GUID = "5b6e8d1e-6a0c-5f3c-8a46-0e1d9a3c7b21"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("dg_snapshots_paths", SRC)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["dg_snapshots_paths"] = mod
    spec.loader.exec_module(mod)
    return mod


m = _load()


@pytest.fixture
def junction() -> Iterator[Callable[[Path, Path], Path]]:
    """Jonctions NTFS (`mklink /J`), retirées par `os.rmdir` avant tout nettoyage."""
    created: list[Path] = []

    def make(link: Path, target: Path) -> Path:
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True
        )
        created.append(link)
        return link

    yield make
    for link in created:
        if link.exists() or link.is_symlink():
            os.rmdir(link)


def test_png_path_accepte_un_uuid(tmp_path: Path) -> None:
    assert m.png_path(tmp_path, GUID) == tmp_path / f"{GUID}.png"


@pytest.mark.parametrize("guid", ["../x", "..\\x", "C:/x", "\\\\srv\\p\\x", GUID.upper(), "", 7])
def test_png_path_refuse_hors_format(tmp_path: Path, guid: object) -> None:
    with pytest.raises(m.UnsafeSnapshotPath):
        m.png_path(tmp_path, guid)


def test_png_jonction_refusee(tmp_path: Path, junction: Callable[[Path, Path], Path]) -> None:
    out = tmp_path / "out"
    out.mkdir()
    dehors = tmp_path / "dehors"
    dehors.mkdir()
    junction(out / f"{GUID}.png", dehors)
    with pytest.raises(m.UnsafeSnapshotPath):
        m.png_path(out, GUID)


def test_dossier_images_jonction_refuse(
    tmp_path: Path, junction: Callable[[Path, Path], Path]
) -> None:
    work = tmp_path / "work"
    work.mkdir()
    assert m.safe_out_dir(work) == work / "snapshots"
    assert (work / "snapshots").is_dir()
    work2 = tmp_path / "work2"
    work2.mkdir()
    dehors = tmp_path / "dehors"
    dehors.mkdir()
    junction(work2 / "snapshots", dehors)
    with pytest.raises(m.UnsafeSnapshotPath):
        m.safe_out_dir(work2)
