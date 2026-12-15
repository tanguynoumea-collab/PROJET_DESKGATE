# SPDX-License-Identifier: MIT
"""Triangulation des conflits vers le magasin deskgate-meshes (un itérateur par lot et fichier)."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable, Mapping, Sequence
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


def _from_render_cache(
    reader: Any,
    els: list[Any],
    writer: MeshStoreWriter,
    written: dict[str, bool],
    stats: _Stats | None,
    deadline: float | None,
    clock: Callable[[], float],
) -> list[Any]:
    """Relit du cache les maillages connus ; rend les éléments à passer par l'itérateur."""
    misses: list[Any] = []
    hits = errors = 0
    for e in els:
        try:
            entry = reader.get(e.id())
            if entry is None or entry.guid != e.GlobalId:
                misses.append(e)
                continue
            if entry.verts is not None and entry.faces is not None:
                verts = np.asarray(entry.verts, dtype="<f8").reshape(-1, 3)
                faces = np.asarray(entry.faces, dtype="<i4").reshape(-1, 3)
                if writer.add(e.GlobalId, verts, faces):
                    written[e.GlobalId] = True
                    if stats is not None:
                        stats.count("meshes")
            hits += 1
        except MemoryError:
            raise
        except snapshots.OverBudget:
            raise
        except Exception:
            errors += 1
            misses.append(e)
            continue
        if deadline is not None and clock() >= deadline:
            raise snapshots.OverBudget("échéance du budget d'images")
    if stats is not None:
        stats.count("render_cache_hits", hits)
        if errors:
            stats.count("geometry_cache_errors", errors)
    return misses


def _cache_shape(cache_writer: Any, shape: Any, verts: Any, faces: Any) -> None:
    """Écrit la forme (sommets déjà en coordonnées monde) dans le cache ; jamais fatal."""
    try:
        cache_writer.add(
            int(shape.id),
            str(shape.guid),
            int(shape.parent_id),
            str(shape.name),
            str(shape.type),
            str(shape.context),
            verts,
            faces,
        )
    except Exception:
        cache_writer.failed = True
        cache_writer.errors += 1


def triangulate_batch(
    ifc_files: Sequence[Any],
    guids: Iterable[str],
    writer: MeshStoreWriter,
    threads: int,
    *,
    deadline: float | None = None,
    clock: Callable[[], float] = time.monotonic,
    stats: _Stats | None = None,
    render_cache: Mapping[int, tuple[Any, Any]] | None = None,
) -> dict[str, bool]:
    """Triangule les GUID demandés dans le magasin, premier fichier gagnant.

    Un seul itérateur par fichier ayant encore des éléments à faire. L'échéance est vérifiée
    après chaque élément : `snapshots.OverBudget` est levée, les éléments déjà écrits restent.
    Avec `render_cache` (`id(fichier)` -> (lecteur, écrivain)), les maillages déjà vus sont relus
    du cache (mêmes octets que l'itérateur) et les autres y sont écrits.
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
        reader, cache_writer = (render_cache or {}).get(id(f), (None, None))
        if reader is not None:
            els = _from_render_cache(reader, els, writer, written, stats, deadline, clock)
        if stats is not None and render_cache is not None:
            stats.count("render_cache_misses", len(els))
        if not els:
            continue
        it = ifcopenshell.geom.iterator(geometry_settings(), f, max(1, int(threads)), include=els)
        if stats is not None:
            stats.count("triangulate_iterators")
        seen: set[int] = set()
        if it.initialize():
            while True:
                shape: Any = it.get()
                geo = shape.geometry
                verts = np.frombuffer(geo.verts_buffer, "<f8").reshape(-1, 3)
                faces = np.frombuffer(geo.faces_buffer, "<i4").reshape(-1, 3)
                if writer.add(shape.guid, verts, faces):
                    written[shape.guid] = True
                    if stats is not None:
                        stats.count("meshes")
                if cache_writer is not None:
                    seen.add(int(shape.id))
                    _cache_shape(cache_writer, shape, verts, faces)
                if deadline is not None and clock() >= deadline:
                    del it
                    raise snapshots.OverBudget("échéance du budget d'images")
                if not it.next():
                    break
        if cache_writer is not None:
            for e in els:
                if e.id() not in seen:
                    try:
                        cache_writer.add_empty(e.id(), e.GlobalId)
                    except Exception:
                        cache_writer.failed = True
    return written
