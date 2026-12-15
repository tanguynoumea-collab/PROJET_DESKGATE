"""Paquet planté dans le dossier de travail (SEC-015, SEC-016) : le témoin prouve l'import."""

from __future__ import annotations

from pathlib import Path

from deskgate.engine import JobLike, Launcher, LaunchSpec, ProcLike, default_launcher

PLANTED = "multiprocessing"


def plant(work_dir: Path, marker: Path, name: str = PLANTED) -> None:
    pkg = work_dir / name
    pkg.mkdir()
    (pkg / "__init__.py").write_text(
        f"open({str(marker)!r}, 'w').close()\nraise ImportError('paquet planté importé')\n",
        encoding="utf-8",
    )


def planting_launcher(marker: Path, name: str = PLANTED) -> Launcher:
    def launch(spec: LaunchSpec) -> tuple[JobLike, ProcLike]:
        plant(Path(spec.log_path).parent, marker, name)  # le dossier de travail existe déjà
        return default_launcher(spec)

    return launch
