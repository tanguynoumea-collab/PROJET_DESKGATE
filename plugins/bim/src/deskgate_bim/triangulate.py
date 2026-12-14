# SPDX-License-Identifier: MIT
"""Triangulation des conflits vers le magasin deskgate-meshes (un itérateur par lot et fichier)."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable, Sequence
from typing import Any, Protocol

import ifcopenshell.geom
import numpy as np

from . import snapshots
from .meshstore import MeshStoreWriter

# Recopié dans le manifeste du magasin (mêmes réglages que la phase 7).
GEOMETRY_SETTINGS: dict[str, Any] = {"use-world-coords": True}


class _Stats(Protocol):
    def count(self, counter: str, n: int = 1) -> None: ...


def geometry_settings() -> Any:
    """Réglages de géométrie IfcOpenShell : coordonnées monde, comme en phase 7."""
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    return settings


def triangulate_batch(
    ifc_files: Sequence[Any],
    guids: Iterable[str],
    writer: MeshStoreWriter,
    threads: int,
    *,
    deadline: float | None = None,
    clock: Callable[[], float] = time.monotonic,
    stats: _Stats | None = None,
) -> dict[str, bool]:
    """Triangule les GUID demandés dans le magasin, premier fichier gagnant.

    Un seul itérateur par fichier ayant encore des éléments à faire. L'échéance est vérifiée
    après chaque élément : `snapshots.OverBudget` est levée, les éléments déjà écrits restent.
    """
    wanted = sorted(set(guids))
    written: dict[str, bool] = {}
    for f in ifc_files:
        els = []
        for g in wanted:
            if g in writer or g in written:
                continue
            try:
                e = f.by_guid(g)
            except RuntimeError:
                continue
            if getattr(e, "Representation", None) is not None:
                els.append(e)
        if not els:
            continue
        it = ifcopenshell.geom.iterator(geometry_settings(), f, max(1, int(threads)), include=els)
        if stats is not None:
            stats.count("triangulate_iterators")
        if not it.initialize():
            continue
        while True:
            shape: Any = it.get()
            geo = shape.geometry
            verts = np.frombuffer(geo.verts_buffer, "<f8").reshape(-1, 3)
            faces = np.frombuffer(geo.faces_buffer, "<i4").reshape(-1, 3)
            if writer.add(shape.guid, verts, faces):
                written[shape.guid] = True
                if stats is not None:
                    stats.count("meshes")
            if deadline is not None and clock() >= deadline:
                del it
                raise snapshots.OverBudget("échéance du budget d'images")
            if not it.next():
                break
    return written
