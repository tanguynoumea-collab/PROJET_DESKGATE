# SPDX-License-Identifier: MIT
"""Rendu des images par lots dans des processus `spawn`, ou en série pour les petits jobs.

N'importe ni ifcopenshell ni ifcclash : les processus de rendu ne lisent que le magasin de
maillages (memmap). Les processus restent dans le Job Object du plugin (aucun breakaway).
Même fonction de rendu en série et en pool : les octets ne dépendent pas du nombre de processus.
"""

from __future__ import annotations

import gc
import json
import math
import multiprocessing
import os
import time
from collections import deque
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import Future, ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import meshstore, render, snapshots

# Fixé par la règle du banc de la phase 9 (docs/mesures/phase-9-banc-rendu.md).
DEFAULT_RENDER_WORKERS = 12
MAX_RENDER_WORKERS = 64
SERIAL_FACTOR = 2  # sous SERIAL_FACTOR x N sujets : rendu en série dans le processus
BATCH_MIN = 4
BATCH_MAX = 16
IN_FLIGHT_FACTOR = 2
MAX_TASKS_PER_CHILD = 64
MAX_POOLS = 2  # un pool, plus un seul nouveau après un bris
REASON_POOL = "processus de rendu"
RENDER_FAULTS = ("exit_in_worker", "memory_in_worker")
SUBJECTS_FILE = "render-subjects.json"


CPU_SHARE_VAR = "DESKGATE_CPU_SHARE"


def subjects_path(
    out_dir: str | os.PathLike[str], control_dir: str | os.PathLike[str] | None = None
) -> Path:
    """Fichier des sujets lu par les processus de rendu : dossier privé, sinon parent des images."""
    base = Path(control_dir) if control_dir is not None else Path(out_dir).parent
    return base / SUBJECTS_FILE


def cpu_share(environ: Mapping[str, str] | None = None) -> int | None:
    """Part de cœurs du job transmise par le runner ; None si absente ou invalide."""
    raw = (os.environ if environ is None else environ).get(CPU_SHARE_VAR)
    try:
        value = int(raw) if raw is not None else 0
    except ValueError:
        return None
    return value if value >= 1 else None


def resolve_workers(requested: int, cpu_count: int | None, share: int | None = None) -> int:
    """Nombre de processus effectif : cœurs du job (part si présente) moins un pour le parent."""
    cores = cpu_count or 1
    if share is not None:
        cores = min(cores, share)
    return max(1, min(requested, max(1, cores - 1)))


def batch_size(n_subjects: int, workers: int) -> int:
    return max(BATCH_MIN, min(BATCH_MAX, math.ceil(n_subjects / (4 * workers))))


def make_batches(order: Sequence[str], size: int) -> list[list[str]]:
    return [list(order[i : i + size]) for i in range(0, len(order), size)]


@dataclass
class RenderResult:
    outcome: snapshots.Outcome
    workers: int
    batches: int
    pool_broken: int


# --- processus de rendu -------------------------------------------------------------------------

_STATE: dict[str, Any] = {}


class _Counters:
    def __init__(self) -> None:
        self.values: dict[str, float] = {}

    def add(self, counter: str, seconds: float) -> None:
        self.values[counter] = self.values.get(counter, 0.0) + seconds

    def count(self, counter: str, n: int = 1) -> None:
        self.values[counter] = self.values.get(counter, 0) + n


def _init(store_dir: str, subjects_path: str, out_dir: str) -> None:
    doc = json.loads(Path(subjects_path).read_text(encoding="utf-8"))
    _STATE["meshes"] = meshstore.MeshStore(store_dir)
    _STATE["doc"] = doc
    _STATE["out_dir"] = Path(out_dir)


def _render_batch(guids: list[str], deadline_wall: float | None) -> dict[str, Any]:
    doc = _STATE["doc"]
    fault = doc.get("fault")
    counters = _Counters()
    rendered: dict[str, str] = {}
    no_geometry: list[str] = []
    failed: dict[str, str] = {}
    over_budget: list[str] = []
    for g in guids:
        if deadline_wall is not None and time.time() >= deadline_wall:
            over_budget.append(g)
            continue
        try:
            if fault == "exit_in_worker" and g == doc.get("fault_guid"):
                os._exit(3)
            if fault == "memory_in_worker":
                raise MemoryError
            rel = render.render_topic(
                doc["topics"][g],
                _STATE["meshes"],
                _STATE["out_dir"],
                colors=doc["colors"],
                size=(int(doc["size"][0]), int(doc["size"][1])),
                stats=counters,
                engine=doc["engine"],
                png_mode=doc["png_mode"],
            )
            if rel is None:
                no_geometry.append(g)
            else:
                rendered[g] = rel
        except MemoryError:
            gc.collect()
            failed[g] = snapshots.REASON_MEMORY
        except snapshots.SnapshotTooLarge:
            failed[g] = snapshots.REASON_TOO_LARGE
        except Exception as exc:
            failed[g] = type(exc).__name__
    return {
        "rendered": rendered,
        "no_geometry": no_geometry,
        "failed": failed,
        "over_budget": over_budget,
        "counters": counters.values,
    }


# --- parent -------------------------------------------------------------------------------------


def _serial(
    order: Sequence[str],
    topics: Mapping[str, Any],
    meshes: Mapping[str, Any],
    out_dir: Path,
    *,
    colors: Mapping[str, str],
    size: tuple[int, int],
    engine: str,
    png_mode: str,
    deadline: float | None,
    stats: Any,
    progress: Callable[[int, int], None] | None,
    clock: Callable[[], float],
) -> RenderResult:
    outcome = snapshots.render_all(
        order,
        lambda g: render.render_topic(
            topics[g],
            meshes,
            out_dir,
            colors=dict(colors),
            size=size,
            stats=stats,
            engine=engine,
            png_mode=png_mode,
        ),
        deadline=deadline,
        clock=clock,
        progress=progress,
    )
    return RenderResult(outcome, 1, 0, 0)


def render_subjects(
    order: Sequence[str],
    topics: Mapping[str, Any],
    meshes: Mapping[str, Any],
    store_dir: str | os.PathLike[str],
    out_dir: str | os.PathLike[str],
    *,
    colors: Mapping[str, str],
    size: tuple[int, int],
    engine: str,
    png_mode: str,
    workers: int,
    deadline: float | None,
    stats: Any = None,
    progress: Callable[[int, int], None] | None = None,
    fault: str | None = None,
    clock: Callable[[], float] = time.monotonic,
    cpu_count: int | None = None,
    control_dir: str | os.PathLike[str] | None = None,
) -> RenderResult:
    """Rend les sujets dans l'ordre de priorité ; mêmes garde-fous que `snapshots.render_all`."""
    out_path = Path(out_dir)
    store_path = Path(store_dir)
    n0 = resolve_workers(
        workers, cpu_count if cpu_count is not None else os.cpu_count(), share=cpu_share()
    )
    if (
        n0 == 1
        or len(order) < SERIAL_FACTOR * n0
        or not isinstance(meshes, meshstore.MeshStore)
        or not (store_path / meshstore.MANIFEST).is_file()
    ):
        return _serial(
            order,
            topics,
            meshes,
            out_path,
            colors=colors,
            size=size,
            engine=engine,
            png_mode=png_mode,
            deadline=deadline,
            stats=stats,
            progress=progress,
            clock=clock,
        )
    return _pooled(
        list(order),
        topics,
        store_path,
        out_path,
        colors=colors,
        size=size,
        engine=engine,
        png_mode=png_mode,
        n0=n0,
        deadline=deadline,
        stats=stats,
        progress=progress,
        fault=fault,
        clock=clock,
        control_dir=control_dir,
    )


def _merge_counters(stats: Any, counters: Mapping[str, float]) -> None:
    if stats is None:
        return
    for key, value in counters.items():
        if key.endswith("_s"):
            stats.add(key, float(value))
        else:
            stats.count(key, int(value))


def _pooled(
    order: list[str],
    topics: Mapping[str, Any],
    store_dir: Path,
    out_dir: Path,
    *,
    colors: Mapping[str, str],
    size: tuple[int, int],
    engine: str,
    png_mode: str,
    n0: int,
    deadline: float | None,
    stats: Any,
    progress: Callable[[int, int], None] | None,
    fault: str | None,
    clock: Callable[[], float],
    control_dir: str | os.PathLike[str] | None = None,
) -> RenderResult:
    lots = make_batches(order, batch_size(len(order), n0))
    subjects_file = subjects_path(out_dir, control_dir)
    doc = {
        "schema": 1,
        "colors": dict(colors),
        "size": list(size),
        "engine": engine,
        "png_mode": png_mode,
        "fault": fault,
        "fault_guid": order[0],
        "topics": {
            g: {k: topics[g][k] for k in ("guid", "guids_a", "guids_b", "camera")} for g in order
        },
    }
    out = snapshots.Outcome()
    position = {g: i for i, g in enumerate(order)}
    consumed = 0  # sujets consommés, dans l'ordre de priorité
    consecutive = 0  # MemoryError consécutives
    pool_broken = 0
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    subjects_file.parent.mkdir(parents=True, exist_ok=True)
    subjects_file.write_text(json.dumps(doc, allow_nan=False), encoding="utf-8")

    def consume(lot: list[str], res: Mapping[str, Any]) -> bool:
        """Intègre un lot dans l'ordre ; True si le disjoncteur se déclenche."""
        nonlocal consumed, consecutive
        _merge_counters(stats, res["counters"])
        for g in lot:
            tripped = False
            if g in res["rendered"]:
                out.rendered[g] = res["rendered"][g]
                consecutive = 0
            elif g in res["no_geometry"]:
                out.no_geometry.append(g)
                consecutive = 0
            elif g in res["failed"]:
                reason = res["failed"][g]
                out.failed[g] = reason
                if reason == snapshots.REASON_MEMORY:
                    consecutive += 1
                    tripped = consecutive >= snapshots.MAX_MEMORY_ERRORS
                else:
                    consecutive = 0
            else:
                out.over_budget.append(g)
            consumed += 1
            if progress is not None:
                progress(consumed, len(order))
            if tripped:
                out.breaker = True
                for r in order[position[g] + 1 :]:
                    out.failed[r] = snapshots.REASON_BREAKER
                return True
        return False

    todo = list(range(len(lots)))
    generations = 0
    tripped = False
    try:
        while todo and not tripped:
            generations += 1
            n = min(n0, len(todo))
            pool = ProcessPoolExecutor(
                max_workers=n,
                mp_context=multiprocessing.get_context("spawn"),
                initializer=_init,
                initargs=(str(store_dir), str(subjects_file), str(out_dir)),
                max_tasks_per_child=MAX_TASKS_PER_CHILD,
            )
            queue = deque(todo)
            inflight: deque[tuple[int, Future[Any]]] = deque()
            replay: list[int] = []
            deadline_hit = False
            broken = False

            def submit_next(
                pool: ProcessPoolExecutor = pool,
                queue: deque[int] = queue,
                inflight: deque[tuple[int, Future[Any]]] = inflight,
            ) -> bool:
                nonlocal deadline_hit, broken
                if broken or deadline_hit or not queue:
                    return False
                now = clock()
                if deadline is not None and now >= deadline:
                    deadline_hit = True
                    return False
                wall = None if deadline is None else time.time() + (deadline - now)
                idx = queue[0]
                try:
                    fut = pool.submit(_render_batch, lots[idx], wall)
                except BrokenProcessPool:
                    broken = True
                    return False
                queue.popleft()
                inflight.append((idx, fut))
                return True

            try:
                while len(inflight) < IN_FLIGHT_FACTOR * n and submit_next():
                    pass
                while inflight:
                    idx, fut = inflight.popleft()
                    try:
                        res = fut.result()
                    except BrokenProcessPool:
                        broken = True
                        replay = [idx] + [i for i, _ in inflight]
                        inflight.clear()
                        break
                    if consume(lots[idx], res):
                        tripped = True
                        break
                    while len(inflight) < IN_FLIGHT_FACTOR * n and submit_next():
                        pass
            finally:
                pool.shutdown(wait=True, cancel_futures=True)
            if tripped:
                break
            # lots non soumis : échéance, sinon rejeu après bris
            rest = list(queue)
            if deadline_hit:
                for i in rest:
                    out.over_budget.extend(lots[i])
                rest = []
            if broken:
                pool_broken += 1
                todo = replay + rest
                if pool_broken >= MAX_POOLS:
                    for i in todo:
                        for g in lots[i]:
                            out.failed[g] = REASON_POOL
                    todo = []
            else:
                todo = []
        if tripped:
            for g in order[consumed:]:
                with suppress(snapshots.UnsafeSnapshotPath):
                    snapshots.png_path(out_dir, g).unlink(missing_ok=True)
    finally:
        subjects_file.unlink(missing_ok=True)
    return RenderResult(out, n0, len(lots), pool_broken)
