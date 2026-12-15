# SPDX-License-Identifier: MIT
"""Capacité ifc.clash : détection hard / clearance avec ifcclash (LGPL), sans export BCF."""

from __future__ import annotations

import gc
import json
import logging
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable, Mapping
from contextlib import suppress
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.ifcopenshell_wrapper as ifc_wrapper
import ifcopenshell.util.selector as sel
import numpy as np
from ifcclash import ifcclash
from lark.exceptions import LarkError

from . import bcfjob, geomcache, meshstore, render, renderpool, snapshots, triangulate
from .bcfdoc import build_doc, check_document
from .bcfjob import write_bcf
from .grouping import build_groups, prepare
from .naming import DEFAULT_TEMPLATE, incomplete_message, missing_message
from .params import ClashError, ClashParams, parse_params
from .spatial import project_refs, topic_titles
from .stages import Recorder

MEMORY_MESSAGE = "Mémoire insuffisante : réduisez la sélection ou augmentez memory_mb."
DATA_MAX_BYTES = 900_000
SNAPSHOT_KEYS = ("requested", "rendered", "no_geometry", "failed", "capped", "over_budget")
STAGES_FILE = "stages.jsonl"
DEFAULT_SAMPLER_HZ = 10.0
MAX_SAMPLER_HZ = 50.0
DETECTION_PROCESSES = ("child", "inline")
DETECTION_FAULTS = ("exit_before_result", "exit_after_result", "hang")
REASON_INTERRUPTED = "préparation : processus interrompu"
# Frontière retenue par la règle fixe de comparer.py (docs/mesures/phase-8-vs-v0.1.0.md).
DEFAULT_DETECTION_PROCESS = "child"
# Fixé par la règle de la phase 10 (docs/mesures/phase-10-vs-phase-9.md) : usages detect et render
# écartés (critère 3 : surcoût à froid supérieur à 5 % + 2 s sur la première paire), donc inactifs
# par défaut ; réglages conservés en option.
DEFAULT_GEOMETRY_CACHE = False
DEFAULT_GEOMETRY_CACHE_RENDER = False
MAX_GEOMETRY_CACHE_MB = 1_048_576


class _Progress:
    """Progression bornée : écart d'au moins 1 % ou 0,5 s, jamais décroissante."""

    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx
        self.last_pct = -1.0
        self.last_t = 0.0

    def __call__(self, pct: float, message: str = "", *, force: bool = False) -> None:
        pct = max(self.last_pct, min(100.0, float(pct)))
        now = time.monotonic()
        if not force and not (
            pct - self.last_pct >= 1.0 or (pct > self.last_pct and now - self.last_t >= 0.5)
        ):
            return
        self.last_pct, self.last_t = pct, now
        self.ctx.progress(round(pct, 1), message)


def geometry_fingerprint(settings: Any) -> dict[str, str]:
    """Valeurs de tous les réglages de géométrie, pour la clé de cache."""
    out: dict[str, str] = {}
    for name in sorted(settings.setting_names()):
        try:
            out[name] = str(settings.get(name))
        except Exception:
            out[name] = "<illisible>"
    return out


class JobCache:
    """Cache de géométrie d'un job : clés par fichier, lecteurs et écrivains partagés par clé.

    Le dossier vient des réglages de la capacité (configuration de confiance), jamais des
    paramètres n8n : aucune validation `allowed_roots`. Aucune erreur de cache ne remonte."""

    def __init__(self, root: Path, max_mb: int, detect: bool, render: bool, rec: Recorder) -> None:
        self.root = Path(root)
        self.max_mb = max_mb
        self.detect = detect
        self.render = render
        self.rec = rec
        self.detect_keys: dict[str, str] = {}
        self.render_keys: dict[str, str] = {}
        self._by_ifc: dict[int, str] = {}
        self._readers: dict[str, geomcache.CacheReader] = {}
        self._writers: dict[str, geomcache.CacheWriter] = {}
        self._render_readers: dict[str, geomcache.CacheReader] = {}
        self._render_writers: dict[str, geomcache.CacheWriter] = {}
        self.errors = 0

    def prepare(self, paths: list[str], detect_settings: Any, render_settings: Any) -> None:
        try:
            digests: dict[str, str] = {}
            for path in dict.fromkeys(paths):
                digests[path] = geomcache.file_digest(path)
            version = ifcopenshell.version
            if self.detect:
                fp = geometry_fingerprint(detect_settings)
                for path, digest in digests.items():
                    self.detect_keys[path] = geomcache.cache_key(
                        digest, ifcopenshell_version=version, usage="detect", settings=fp
                    )
            if self.render:
                fp = geometry_fingerprint(render_settings)
                for path, digest in digests.items():
                    self.render_keys[path] = geomcache.cache_key(
                        digest, ifcopenshell_version=version, usage="render", settings=fp
                    )
            keep = set(self.detect_keys.values()) | set(self.render_keys.values())
            result = geomcache.evict(self.root, self.max_mb * 1_048_576, keep, time.time())
            self.errors += result["errors"]
            if result["evicted"]:
                self.rec.count("geometry_cache_evicted", result["evicted"])
        except OSError:
            self.detect = self.render = False
            self.detect_keys.clear()
            self.render_keys.clear()
            self.errors += 1

    def bind(self, path: str, ifc_file: Any) -> None:
        self._by_ifc[id(ifc_file)] = path

    def _key(self, ifc_file: Any) -> str | None:
        if not self.detect:
            return None
        path = self._by_ifc.get(id(ifc_file))
        return self.detect_keys.get(path) if path is not None else None

    def detect_active(self, ifc_file: Any) -> bool:
        return self._key(ifc_file) is not None

    def detect_reader(self, ifc_file: Any) -> geomcache.CacheReader | None:
        key = self._key(ifc_file)
        if key is None:
            return None
        if key not in self._readers:
            self._readers[key] = geomcache.CacheReader(self.root, key)
        return self._readers[key]

    def detect_writer(self, ifc_file: Any) -> geomcache.CacheWriter | None:
        key = self._key(ifc_file)
        if key is None:
            return None
        if key not in self._writers:
            self._writers[key] = geomcache.CacheWriter(self.root, key)
        return self._writers[key]

    def render_maps(
        self, opened: dict[str, Any]
    ) -> dict[int, tuple[geomcache.CacheReader | None, geomcache.CacheWriter | None]]:
        """Lecteur et écrivain render par fichier ouvert (créés à la demande, clé render)."""
        out: dict[int, tuple[geomcache.CacheReader | None, geomcache.CacheWriter | None]] = {}
        if not self.render:
            return out
        for path, ifc_file in opened.items():
            key = self.render_keys.get(path)
            if key is None:
                continue
            try:
                if key not in self._render_readers:
                    self._render_readers[key] = geomcache.CacheReader(self.root, key)
                if key not in self._render_writers:
                    self._render_writers[key] = geomcache.CacheWriter(self.root, key)
            except Exception:
                self.errors += 1
                continue
            out[id(ifc_file)] = (self._render_readers[key], self._render_writers[key])
        return out

    def _close(
        self,
        writers: dict[str, geomcache.CacheWriter],
        readers: dict[str, geomcache.CacheReader],
    ) -> None:
        written = 0
        for writer in writers.values():
            try:
                writer.close()
            except Exception:
                self.errors += 1
            written += writer.bytes_written
            self.errors += writer.errors
        for reader in readers.values():
            try:
                reader.close()
            except Exception:
                self.errors += 1
            self.errors += reader.errors
        writers.clear()
        readers.clear()
        if written:
            self.rec.count("geometry_cache_bytes_written", written)
        self.rec.count("geometry_cache_errors", self.errors)
        self.errors = 0

    def close_detect(self) -> None:
        """Publie les segments écrits et ferme les lecteurs ; ne lève jamais."""
        self._close(self._writers, self._readers)

    def close_render(self) -> None:
        """Publie les segments render et ferme les lecteurs ; ne lève jamais."""
        self._close(self._render_writers, self._render_readers)


class DeskgateClasher(ifcclash.Clasher):
    """Pré-résout les sélecteurs, ignore l'absence de géométrie, impose check_all=True."""

    def __init__(
        self,
        num_threads: int,
        progress: _Progress,
        include_openings: bool = False,
        rec: Recorder | None = None,
        cache: JobCache | None = None,
    ) -> None:
        settings = ifcclash.ClashSettings()
        settings.logger = logging.getLogger("deskgate_bim.clash")
        super().__init__(settings)
        self.num_threads = num_threads
        self.progress = progress
        self.rec = rec or Recorder(sampler_hz=0)
        self.cache = cache
        self.include_openings = include_openings
        self.openings_excluded: dict[str, int] = {}
        self.opened: dict[str, Any] = {}
        self._added: set[tuple[int, int]] = set()
        self.selected: dict[str, set[str]] = {}
        self.found: dict[str, int] = {}
        self.with_geom: dict[str, int] = {}
        self._span: tuple[float, float] = (0.0, 45.0)

    def load_ifc(self, path: str) -> Any:
        return self.opened[path]

    def add_collision_objects(self, name: str, ifc_file: Any, source: Any) -> None:
        selector = source["selector"]
        with self.rec.stage(f"select_{name}"):
            try:
                found = set(sel.filter_elements(ifc_file, selector))
            except (LarkError, re.error) as exc:
                raise ClashError(
                    "invalid_selector", f"Sélecteur {name.upper()} invalide : {selector!r}"
                ) from exc
            if not self.include_openings:
                kept = {e for e in found if not e.is_a("IfcOpeningElement")}
                self.openings_excluded[name] = (
                    self.openings_excluded.get(name, 0) + len(found) - len(kept)
                )
                found = kept
            with_geom = {e for e in found if getattr(e, "Representation", None) is not None}
            self.found[name] = self.found.get(name, 0) + len(found)
            self.with_geom[name] = self.with_geom.get(name, 0) + len(with_geom)
            self.selected.setdefault(name, set()).update(e.GlobalId for e in with_geom)
            if not with_geom:
                return
            fresh = {e for e in with_geom if (id(ifc_file), e.id()) not in self._added}
        with self.rec.stage(f"triangulate_{name}"):
            if fresh:
                cached = self.cache is not None and self.cache.detect_active(ifc_file)
                todo = self._from_cache(name, ifc_file, fresh) if cached else fresh
                if todo:
                    self._iterate(name, ifc_file, todo, cached)
                self._added.update((id(ifc_file), e.id()) for e in fresh)
            self.groups[name]["elements"].update({e.GlobalId: e for e in with_geom})

    def _from_cache(self, name: str, ifc_file: Any, fresh: set[Any]) -> set[Any]:
        """Ajoute à l'arbre les éléments connus du cache ; rend ceux qui restent à trianguler."""
        reader = self.cache.detect_reader(ifc_file) if self.cache else None
        if reader is None:
            return fresh
        misses: set[Any] = set()
        hits = errors = 0
        for e in sorted(fresh, key=lambda x: x.id()):
            try:
                entry = reader.get(e.id())
                if entry is None or entry.guid != e.GlobalId:
                    misses.add(e)
                    continue
                if entry.verts is not None:
                    self.tree.add_element(self._tree_element(entry, e))  # pyright: ignore[reportOptionalMemberAccess]
                hits += 1
            except MemoryError:
                raise
            except Exception:
                errors += 1
                misses.add(e)
        self.rec.count(f"geometry_cache_hits_{name}", hits)
        self.rec.count(f"geometry_cache_misses_{name}", len(misses))
        if errors:
            self.rec.count("geometry_cache_errors", errors)
        return misses

    def _iterate(self, name: str, ifc_file: Any, todo: set[Any], cached: bool) -> None:
        writer = self.cache.detect_writer(ifc_file) if cached and self.cache else None
        seen: set[int] = set()
        it = ifcopenshell.geom.iterator(
            self.geom_settings, ifc_file, self.num_threads, include=todo
        )
        if it.initialize():
            lo, hi = self._span
            while True:
                shape = it.get()
                self.tree.add_element(shape)  # pyright: ignore[reportOptionalMemberAccess]
                if writer is not None:
                    seen.add(int(shape.id))
                    self._write_shape(writer, shape)
                self.progress(lo + (hi - lo) * it.progress() / 100.0, f"géométrie {name}")
                if not it.next():
                    break
        if writer is not None:
            for e in sorted(todo, key=lambda x: x.id()):
                if e.id() not in seen:
                    try:
                        writer.add_empty(e.id(), e.GlobalId)
                    except Exception:
                        writer.failed = True

    @staticmethod
    def _write_shape(writer: geomcache.CacheWriter, shape: Any) -> None:
        try:
            matrix = np.array(shape.transformation.matrix, dtype=np.float64).reshape(4, 4).T
            local = np.frombuffer(shape.geometry.verts_buffer, dtype="<f8").reshape(-1, 3)
            world = local @ matrix[:3, :3].T + matrix[:3, 3]
            faces = np.frombuffer(shape.geometry.faces_buffer, dtype="<i4").reshape(-1, 3)
            writer.add(
                int(shape.id),
                str(shape.guid),
                int(shape.parent_id),
                str(shape.name),
                str(shape.type),
                str(shape.context),
                world,
                faces,
            )
        except Exception:
            writer.failed = True
            writer.errors += 1

    def _tree_element(self, entry: geomcache.Entry, product: Any) -> Any:
        """Élément d'arbre reconstruit depuis des tableaux (sommets déjà en coordonnées monde)."""
        if entry.verts is None or entry.faces is None:
            raise ValueError("entrée sans géométrie")
        nf = len(entry.faces)
        triangulation = ifc_wrapper.triangulation(
            self.geom_settings,
            product.is_a(),
            str(entry.step_id),
            np.asarray(entry.verts, dtype=np.float64).reshape(-1).tolist(),
            np.asarray(entry.faces, dtype=np.int32).reshape(-1).tolist(),
            [],
            [],
            [],
            [-1] * nf,
            [],
            [0] * nf,
            [],
        )
        element = ifc_wrapper.element(
            self.geom_settings,
            entry.step_id,
            entry.parent_id,
            entry.name,
            entry.type,
            entry.guid,
            entry.context,
            ifc_wrapper.matrix4(),
            product,
        )
        return ifc_wrapper.triangulation_element(element, triangulation)

    def process_clash_set(self, clash_set: Any) -> None:
        with self.rec.stage("tree_init"):
            self.tree = ifcopenshell.geom.tree(backend="opencascade.trianglebvh")
        self.create_group("a")
        self._span = (0.0, 45.0)
        for src in clash_set["a"]:
            src["ifc"] = self.load_ifc(src["file"])
            self.add_collision_objects("a", src["ifc"], src)
        self.progress(45, "géométrie A terminée", force=True)
        other = "a"
        if clash_set.get("b"):
            self.create_group("b")
            other = "b"
            self._span = (45.0, 90.0)
            for src in clash_set["b"]:
                src["ifc"] = self.load_ifc(src["file"])
                self.add_collision_objects("b", src["ifc"], src)
        self.progress(90, "détection", force=True)
        if not self.groups["a"]["elements"] or not self.groups[other]["elements"]:
            clash_set["clashes"] = {}
            self._publish_cache()
            return
        a = list(self.groups["a"]["elements"].values())
        b = list(self.groups[other]["elements"].values())
        with self.rec.stage("detect"):
            if clash_set["mode"] == "intersection":
                results = self.tree.clash_intersection_many(  # pyright: ignore[reportOptionalMemberAccess]
                    a, b, tolerance=clash_set["tolerance"], check_all=True
                )
            else:
                results = self.tree.clash_clearance_many(  # pyright: ignore[reportOptionalMemberAccess]
                    a, b, clearance=clash_set["clearance"], check_all=True
                )
            clash_set["clashes"] = {
                f"{r.a.get_argument(0)}-{r.b.get_argument(0)}": {
                    "a_global_id": r.a.get_argument(0),
                    "b_global_id": r.b.get_argument(0),
                    "a_ifc_class": r.a.is_a(),
                    "b_ifc_class": r.b.is_a(),
                    "a_name": r.a.get_argument(2),
                    "b_name": r.b.get_argument(2),
                    "type": ifcopenshell.geom.tree.get_clash_type(r.clash_type),
                    "p1": list(r.p1),
                    "p2": list(r.p2),
                    "distance": r.distance,
                }
                for r in results
            }
        del results, a, b
        self._publish_cache()

    def _publish_cache(self) -> None:
        if self.cache is not None and self.cache.detect:
            with self.rec.stage("geometry_cache_write"):
                self.cache.close_detect()


def release_detection(clasher: DeskgateClasher, clash_set: dict[str, Any]) -> None:
    """Libère l'arbre de détection, les groupes d'entités et les références IFC du clash_set."""
    clasher.tree = None
    for group in clasher.groups.values():
        group["elements"].clear()
    clasher.groups.clear()
    for side in ("a", "b"):
        for src in clash_set.get(side) or []:
            src.pop("ifc", None)
    gc.collect()


def release_ifc(opened: dict[str, Any]) -> None:
    """Libère les fichiers IFC ouverts (titres et maillages sont prêts)."""
    opened.clear()
    gc.collect()


def _open(path: str) -> Any:
    if not os.path.isfile(path):
        raise ClashError("ifc_not_found", f"Fichier IFC introuvable : {Path(path).name}")
    try:
        return ifcopenshell.open(path)
    except MemoryError:
        raise
    except (ifcopenshell.Error, OSError, RuntimeError, ValueError) as exc:
        raise ClashError(
            "ifc_unreadable", f"Fichier IFC illisible : {Path(path).name} ({exc})"
        ) from exc


def _warning(
    name: str, selector: str, found: int, geom: int, openings: int = 0
) -> tuple[str, dict[str, Any]]:
    code = f"selection_{name}_empty"
    msg = (
        f"Sélection {name.upper()} vide pour {selector!r} : {found} élément(s) trouvé(s), "
        f"{geom} avec géométrie."
    )
    if openings:
        msg += f" ({openings} réservation(s) exclue(s) ; include_openings: true pour les garder)"
    return code, {"code": code, "message": msg}


def resolve_threads(p: ClashParams, settings: dict[str, Any]) -> int:
    threads = p.threads or int(settings.get("threads", 0)) or min(4, os.cpu_count() or 1)
    share = renderpool.cpu_share()
    return min(threads, share) if share is not None else threads


def _head(guids: Any) -> str:
    return ", ".join(sorted(guids)[: snapshots.LIST_HEAD])


def read_settings(settings: Mapping[str, Any]) -> dict[str, Any]:
    """Réglages de capacité : `keep_meshes`, `detection_process`, et rendu (`render_engine`,
    `render_workers`, `png_mode`, `render_test_fault`) ; aucun ne porte de chemin ni de commande."""
    keep_meshes = settings.get("keep_meshes", False)
    if not isinstance(keep_meshes, bool):
        raise ClashError(
            "invalid_settings", "Réglage keep_meshes invalide : true ou false attendu."
        )
    mode = settings.get("detection_process", DEFAULT_DETECTION_PROCESS)
    if mode not in DETECTION_PROCESSES:
        raise ClashError(
            "invalid_settings",
            "Réglage detection_process invalide : « child » ou « inline » attendu.",
        )
    fault = settings.get("detection_test_fault")
    if fault is not None and (fault not in DETECTION_FAULTS or mode != "child"):
        raise ClashError(
            "invalid_settings",
            "Réglage detection_test_fault invalide (réservé aux tests, mode child seulement).",
        )
    engine = settings.get("render_engine", render.DEFAULT_RENDER_ENGINE)
    if engine not in render.ENGINES:
        raise ClashError(
            "invalid_settings",
            "Réglage render_engine invalide : « zbuffer » ou « painter » attendu.",
        )
    workers = settings.get("render_workers", renderpool.DEFAULT_RENDER_WORKERS)
    if (
        isinstance(workers, bool)
        or not isinstance(workers, int)
        or not 1 <= workers <= renderpool.MAX_RENDER_WORKERS
    ):
        raise ClashError(
            "invalid_settings", "Réglage render_workers invalide : entier de 1 à 64 attendu."
        )
    png_mode = settings.get("png_mode", render.DEFAULT_PNG_MODE)
    if png_mode not in render.PNG_MODES:
        raise ClashError(
            "invalid_settings", "Réglage png_mode invalide : « palette » ou « rgb » attendu."
        )
    render_fault = settings.get("render_test_fault")
    if render_fault is not None and (render_fault not in renderpool.RENDER_FAULTS or workers < 2):
        raise ClashError(
            "invalid_settings",
            "Réglage render_test_fault invalide (réservé aux tests, render_workers ≥ 2).",
        )
    cache = settings.get("geometry_cache", DEFAULT_GEOMETRY_CACHE)
    cache_render = settings.get("geometry_cache_render", DEFAULT_GEOMETRY_CACHE_RENDER)
    for key, value in (("geometry_cache", cache), ("geometry_cache_render", cache_render)):
        if not isinstance(value, bool):
            raise ClashError("invalid_settings", f"Réglage {key} invalide : true ou false attendu.")
    cache_dir = settings.get("geometry_cache_dir")
    if cache_dir is not None and (
        not isinstance(cache_dir, str) or not cache_dir or not os.path.isabs(cache_dir)
    ):
        raise ClashError(
            "invalid_settings", "Réglage geometry_cache_dir invalide : chemin absolu attendu."
        )
    cache_mb = settings.get("geometry_cache_max_mb", geomcache.DEFAULT_MAX_MB)
    if (
        isinstance(cache_mb, bool)
        or not isinstance(cache_mb, int)
        or not 1 <= cache_mb <= MAX_GEOMETRY_CACHE_MB
    ):
        raise ClashError(
            "invalid_settings",
            "Réglage geometry_cache_max_mb invalide : entier de 1 à 1048576 attendu.",
        )
    return {
        "geometry_cache": cache,
        "geometry_cache_render": cache_render,
        "geometry_cache_dir": cache_dir,
        "geometry_cache_max_mb": cache_mb,
        "keep_meshes": keep_meshes,
        "detection_process": mode,
        "detection_test_fault": fault,
        "render_engine": engine,
        "render_workers": workers,
        "png_mode": png_mode,
        "render_test_fault": render_fault,
    }


@dataclass
class Prepared:
    """Résultat de la triangulation unique : sujets retenus, plafonnés, maillages écrits."""

    chosen: list[str]
    capped: list[str]
    got: snapshots.Harvest
    budget_used_s: float
    store_dir: Path


def _plan(p: ClashParams, groups: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    order = snapshots.priority(groups, p.mode, p.threshold)
    return snapshots.select(order, p.max_snapshots)


def _time_left(ctx: Any) -> float | None:
    """Secondes avant l'échéance de la tâche, `None` sans échéance transmise."""
    d = getattr(ctx, "deadline", None)
    if isinstance(d, bool) or not isinstance(d, int | float):
        return None
    return float(d) - time.time()


def triangulate_phase(
    p: ClashParams,
    ctx: Any,
    opened: dict[str, Any],
    threads: int,
    doc: dict[str, Any],
    groups: list[dict[str, Any]],
    rec: Recorder,
    cache: JobCache | None = None,
) -> Prepared:
    """Triangule une seule fois les objets en conflit, par lots croissants, vers le magasin."""
    chosen, capped = _plan(p, groups)
    elements = {t["guid"]: [*t["guids_a"], *t["guids_b"]] for t in doc["topics"]}
    t0 = time.monotonic()
    budget, _ = snapshots.remaining_budget(
        p.snapshot_budget_s, 0.0, _time_left(ctx), snapshots.bcf_reserve_s(len(doc["topics"]))
    )
    deadline = None if budget is None else t0 + budget
    store_dir = Path(ctx.work_dir) / meshstore.STORE_DIR
    writer = meshstore.MeshStoreWriter(
        store_dir,
        ifcopenshell_version=ifcopenshell.version,
        geometry_settings=triangulate.GEOMETRY_SETTINGS,
    )
    files = list(opened.values())
    render_cache = cache.render_maps(opened) if cache is not None and cache.render else None
    try:
        with rec.stage("triangulate_conflicts"):
            try:
                got = snapshots.harvest_ordered(
                    chosen,
                    elements,
                    lambda gs: triangulate.triangulate_batch(
                        files,
                        gs,
                        writer,
                        threads,
                        deadline=deadline,
                        stats=rec,
                        render_cache=render_cache,
                    ),
                    deadline=deadline,
                    growth=snapshots.HARVEST_GROWTH,
                )
            finally:
                if cache is not None and render_cache is not None:
                    cache.close_render()
            writer.close(complete=not got.over_budget and not got.breaker)
    except BaseException:
        writer.abort()
        raise
    rec.count("conflict_elements", len({e for g in chosen for e in elements[g]}))
    rec.count("mesh_duplicates", writer.duplicates)
    rec.count("mesh_vertices", writer.vertices)
    rec.count("mesh_triangles", writer.triangles)
    rec.count("mesh_store_bytes", meshstore.store_bytes(store_dir))
    return Prepared(chosen, capped, got, time.monotonic() - t0, store_dir)


def render_phase(
    p: ClashParams,
    ctx: Any,
    doc: dict[str, Any],
    prepared: Prepared,
    warn: Callable[[str, str], None],
    progress: Callable[..., None],
    rec: Recorder,
    *,
    deadline: float | None,
    keep_meshes: bool,
    deadline_from_task: bool = False,
) -> dict[str, int]:
    """Images depuis le magasin de maillages, avertissements et rapport des sujets sans image."""
    topics = doc["topics"]
    by_guid = {t["guid"]: t for t in topics}
    got, capped, chosen = prepared.got, prepared.capped, prepared.chosen
    elements = {g: [*by_guid[g]["guids_a"], *by_guid[g]["guids_b"]] for g in by_guid}
    store: meshstore.MeshStore | None = None
    try:
        over = set(got.over_budget)
        ready: list[str] = []
        for g in chosen:
            if g in got.failed or g in over:
                continue
            bad = next((e for e in elements[g] if e in got.failed_elements), None)
            if bad is not None:
                got.failed[g] = got.failed_elements[bad]
                continue
            have = [e in got.meshes for e in elements[g]]
            if any(have) and not all(have):
                got.failed[g] = snapshots.REASON_INCOMPLETE
                continue
            ready.append(g)
        meshes: Mapping[str, Any] = {}
        if (prepared.store_dir / meshstore.MANIFEST).is_file():
            try:
                store = meshstore.MeshStore(prepared.store_dir)
                meshes = store
            except meshstore.MeshStoreError as exc:
                for g in ready:
                    got.failed[g] = f"magasin : {type(exc).__name__}"
                ready = []
        size = tuple(ctx.settings.get("snapshot_size", (800, 450)))
        out_dir = snapshots.safe_out_dir(ctx.work_dir)
        conf = read_settings(ctx.settings)
        with rec.stage("images"):
            res = renderpool.render_subjects(
                ready,
                by_guid,
                meshes,
                prepared.store_dir,
                out_dir,
                colors=doc["colors"],
                size=size,
                engine=conf["render_engine"],
                png_mode=conf["png_mode"],
                workers=conf["render_workers"],
                deadline=deadline,
                stats=rec,
                progress=lambda i, n: progress(93 + 2.9 * i / max(n, 1), "rendu des images"),
                fault=conf["render_test_fault"],
                control_dir=control_dir_of(ctx),
            )
        out = res.outcome
        rec.count("images_workers", res.workers)
        rec.count("images_batches", res.batches)
        rec.count("images_pool_broken", res.pool_broken)
        for g, rel in out.rendered.items():
            by_guid[g]["snapshots"] = {"only": rel}
        got.meshes.clear()
        gc.collect()
        counts = snapshots.counts(len(topics), capped, got, out)
        failed = {**got.failed, **out.failed}
        if out.no_geometry or failed:
            reason = snapshots.dominant_reason(failed) or "aucune"
            warn(
                "snapshots_unavailable",
                f"{len(out.no_geometry) + len(failed)} sujet(s) sans image : "
                f"{len(out.no_geometry)} sans géométrie, {len(failed)} en erreur "
                f"(raison principale : {reason}). "
                f"Premiers : {_head([*out.no_geometry, *failed])}",
            )
        if capped:
            warn(
                "snapshots_capped",
                f"{len(capped)} sujet(s) sans image : plafond max_snapshots = "
                f"{p.max_snapshots} atteint (sujets imagés par pénétration décroissante "
                "puis GUID). Liste complète : snapshots-skipped.json.",
            )
        late = [*got.over_budget, *out.over_budget]
        if late and (deadline_from_task or p.snapshot_budget_s is None):
            warn(
                "snapshots_budget_exceeded",
                f"Échéance de la tâche : {len(late)} sujet(s) sans image pour garder "
                f"{snapshots.bcf_reserve_s(len(topics)):g} s à l'écriture du BCF. "
                f"Premiers : {_head(late)}. Liste complète : snapshots-skipped.json.",
            )
        elif late:
            warn(
                "snapshots_budget_exceeded",
                f"Budget d'images de {p.snapshot_budget_s:g} s atteint : {len(late)} sujet(s) "
                f"sans image. Premiers : {_head(late)}. Liste complète : snapshots-skipped.json.",
            )
        if capped or late or failed or out.no_geometry:
            skipped = snapshots.skipped_report(capped, got, out)
            path = Path(ctx.work_dir) / "snapshots-skipped.json"
            path.write_text(
                json.dumps(skipped, ensure_ascii=False, sort_keys=True, indent=1),
                encoding="utf-8",
            )
            ctx.artifact(str(path), "snapshots_skipped")
        return counts
    finally:
        _drop_store(ctx, prepared.store_dir, store, keep_meshes)


def _drop_store(
    ctx: Any, store_dir: Path, store: meshstore.MeshStore | None, keep_meshes: bool
) -> None:
    """Ferme le lecteur puis efface le magasin, sauf `keep_meshes` ; jamais fatal."""
    if store is not None:
        store.close()
    if not keep_meshes and not meshstore.remove_store(store_dir):
        ctx.log("Magasin de maillages non effacé.")


def _render_snapshots(
    p: ClashParams,
    ctx: Any,
    opened: dict[str, Any],
    threads: int,
    doc: dict[str, Any],
    groups: list[dict[str, Any]],
    warn: Callable[[str, str], None],
    progress: Callable[..., None],
    rec: Recorder,
    *,
    keep_meshes: bool = False,
    cache: JobCache | None = None,
) -> dict[str, int]:
    """Images des points de vue sous garde-fous : aucune erreur d'image ne remonte."""
    released = False
    store_dir = Path(ctx.work_dir) / meshstore.STORE_DIR
    try:
        prepared = triangulate_phase(p, ctx, opened, threads, doc, groups, rec, cache)
        released = True
        with rec.stage("release_ifc"):
            release_ifc(opened)
        budget, by_task = snapshots.remaining_budget(
            p.snapshot_budget_s,
            prepared.budget_used_s,
            _time_left(ctx),
            snapshots.bcf_reserve_s(len(doc["topics"])),
        )
        deadline = None if budget is None else time.monotonic() + budget
        return render_phase(
            p,
            ctx,
            doc,
            prepared,
            warn,
            progress,
            rec,
            deadline=deadline,
            keep_meshes=keep_meshes,
            deadline_from_task=by_task,
        )
    except Exception as exc:  # y compris MemoryError : une image ne fait jamais échouer le job
        gc.collect()
        if not released:
            with rec.stage("release_ifc"):
                release_ifc(opened)
        if not keep_meshes:
            meshstore.remove_store(store_dir)
        capped: list[str] = []
        with suppress(Exception):
            capped = _plan(p, groups)[1]
        return _snapshots_fallback(doc, len(capped), type(exc).__name__, warn)


def _warner(
    warnings: list[str], details: list[dict[str, Any]], ctx: Any
) -> Callable[[str, str], None]:
    def warn(code: str, message: str) -> None:
        warnings.append(code)
        details.append({"code": code, "message": message})
        ctx.log(message)

    return warn


def prepare_post(
    p: ClashParams,
    ctx: Any,
    opened: dict[str, Any],
    groups: list[dict[str, Any]],
    warn: Callable[[str, str], None],
    progress: Callable[..., None],
    rec: Recorder,
) -> dict[str, Any]:
    """Titres des sujets puis document BCF (tout ce qui a besoin des IFC avant les images)."""
    progress(92, "titres", force=True)
    with rec.stage("titles"):
        rec.add("titles_spatial_s", 0.0)
        titles: dict[str, str] = {}
        try:
            titles, missing, incomplete = topic_titles(
                opened,
                p.ifc_a,
                p.ifc_b,
                groups,
                p.title_template or DEFAULT_TEMPLATE,
                p.mappings.model_dump(),
                on_spatial=lambda s: rec.add("titles_spatial_s", s),
            )
            if missing:
                warn("mapping_missing", missing_message(missing))
            if incomplete:
                warn("naming_incomplete", incomplete_message(incomplete))
        except MemoryError:
            raise
        except Exception as exc:  # le nommage ne doit jamais arrêter le calcul (D-06)
            titles = {}
            warn("naming_unavailable", f"Nommage des sujets indisponible : {exc}")
        names = [Path(f).stem for f in dict.fromkeys(f for f in (p.ifc_a, p.ifc_b) if f)]
        t_refs = time.perf_counter()
        refs = project_refs(opened, [p.ifc_a, *([p.ifc_b] if p.ifc_b else [])])
        rec.add("titles_spatial_s", time.perf_counter() - t_refs)
    with rec.stage("bcf_doc"):
        doc = build_doc(
            groups,
            project=p.bcf_project or " ".join(["ifc.clash", *names]),
            author=p.bcf_author,
            created_at=p.created_at or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            mode=p.mode,
            threshold=p.threshold,
            titles=titles,
            header_files=refs or None,
        )
    return doc


def _write_bcf_stage(
    ctx: Any, doc: dict[str, Any], progress: Callable[..., None], rec: Recorder
) -> int:
    progress(96, "écriture du BCF", force=True)
    with rec.stage("bcf_write"):
        dst = write_bcf(ctx.settings, doc, ctx.work_dir, stats=rec)
        ctx.artifact(dst, "bcf")
    rec.count("bcf_topics", len(doc["topics"]))
    return len(doc["topics"])


def postprocess(
    p: ClashParams,
    ctx: Any,
    opened: dict[str, Any],
    threads: int,
    groups: list[dict[str, Any]],
    warnings: list[str],
    details: list[dict[str, Any]],
    progress: Callable[..., None],
    rec: Recorder,
    *,
    report: dict[str, Any] | None = None,
    cache: JobCache | None = None,
) -> int:
    """Post-traitement après clashes.json : titres, document, maillages, image, BCF.

    Partagé avec le banc de rejeu.
    """
    keep_meshes = read_settings(ctx.settings)["keep_meshes"]
    warn = _warner(warnings, details, ctx)
    doc = prepare_post(p, ctx, opened, groups, warn, progress, rec)
    snap = dict.fromkeys(SNAPSHOT_KEYS, 0)
    if not p.snapshots:
        with rec.stage("release_ifc"):
            release_ifc(opened)
    else:
        progress(93, "rendu des images", force=True)
        snap = _render_snapshots(
            p,
            ctx,
            opened,
            threads,
            doc,
            groups,
            warn,
            progress,
            rec,
            keep_meshes=keep_meshes,
            cache=cache,
        )
    if report is not None:
        report["snapshots"] = snap
    return _write_bcf_stage(ctx, doc, progress, rec)


@dataclass
class Detected:
    """Sortie de la détection : fichiers ouverts, groupes de conflits et données de clashes.json."""

    opened: dict[str, Any]
    threads: int
    groups: list[dict[str, Any]]
    data: dict[str, Any]
    total: int
    truncated: bool
    cache: JobCache | None = None


def detect_phase(
    p: ClashParams,
    ctx: Any,
    rec: Recorder,
    progress: _Progress,
    warnings: list[str],
    details: list[dict[str, Any]],
) -> Detected:
    """Ouverture, détection, préparation des groupes et écriture de clashes.json."""
    progress(0, "ouverture des fichiers", force=True)
    threads = resolve_threads(p, ctx.settings)
    clasher = DeskgateClasher(threads, progress, include_openings=p.include_openings, rec=rec)
    conf = read_settings(ctx.settings)
    cache: JobCache | None = None
    if conf["geometry_cache"] or conf["geometry_cache_render"]:
        root = conf["geometry_cache_dir"] or geomcache.default_dir(ctx.work_dir)
        cache = JobCache(
            Path(root),
            conf["geometry_cache_max_mb"],
            conf["geometry_cache"],
            conf["geometry_cache_render"],
            rec,
        )
        clasher.cache = cache
        with rec.stage("geometry_cache_key"):
            paths = [p.ifc_a] + ([p.ifc_b] if p.ifc_b else [])
            cache.prepare(paths, clasher.geom_settings, triangulate.geometry_settings())
    for path in (p.ifc_a, p.ifc_b):
        if path and path not in clasher.opened:
            with rec.stage("open"):
                clasher.opened[path] = _open(path)
            if cache is not None:
                cache.bind(path, clasher.opened[path])
    two_sides = p.ifc_b is not None or p.selector_b is not None
    clash_set: dict[str, Any] = {
        "name": "deskgate",
        "mode": "intersection" if p.mode == "hard" else "clearance",
        "tolerance" if p.mode == "hard" else "clearance": p.threshold,
        "a": [{"file": p.ifc_a, "selector": p.selector_a}],
        "b": (
            [{"file": p.ifc_b or p.ifc_a, "selector": p.selector_b or p.selector_a}]
            if two_sides
            else []
        ),
    }
    clasher.process_clash_set(clash_set)
    with rec.stage("release_detection"):
        release_detection(clasher, clash_set)

    if p.obsolete:
        msg = f"Paramètre(s) ignoré(s) : {', '.join(p.obsolete)} (contexte gris retiré en v0.2)."
        warnings.append("params_obsolete")
        details.append({"code": "params_obsolete", "message": msg})
        ctx.log(msg)
    checks = [("a", p.selector_a)] + ([("b", p.selector_b or p.selector_a)] if two_sides else [])
    for name, selector in checks:
        if clasher.with_geom.get(name, 0) == 0:
            code, detail = _warning(
                name,
                selector,
                clasher.found.get(name, 0),
                clasher.with_geom.get(name, 0),
                clasher.openings_excluded.get(name, 0),
            )
            warnings.append(code)
            details.append(detail)
            ctx.log(detail["message"])

    progress(90, "post-traitement", force=True)
    with rec.stage("prepare"):
        sel_a = clasher.selected.get("a", set())
        sel_b = clasher.selected.get("b", set()) if two_sides else sel_a
        pairs = prepare(clash_set.get("clashes", {}).values(), sel_a, sel_b)
        total = len(pairs)
        truncated = p.max_clashes is not None and total > p.max_clashes
        if truncated:
            pairs = pairs[: p.max_clashes]
            code = "clashes_truncated"
            msg = (
                f"{len(pairs)} conflits gardés sur {total} "
                f"(plafond max_clashes = {p.max_clashes}) ; "
                "relancez sans max_clashes pour tout garder."
            )
            warnings.append(code)
            details.append({"code": code, "message": msg})
            ctx.log(msg)
        groups = build_groups(pairs, p.group_radius, p.mode, p.threshold)
        data: dict[str, Any] = {
            "unit": "m",
            "mode": p.mode,
            "threshold": p.threshold,
            "counts": {
                "selection_a": len(sel_a),
                "selection_b": len(sel_b),
                "clashes": total,
                "returned": len(pairs),
                "groups": len(groups),
                "openings_excluded": sum(clasher.openings_excluded.values()),
            },
            "truncated": truncated,
            "pairs_omitted": False,
            "groups_omitted": False,
            "groups": groups,
        }
    with rec.stage("write_clashes"):
        out = Path(ctx.work_dir) / "clashes.json"
        out.write_text(
            json.dumps(data, ensure_ascii=False, sort_keys=True, indent=1), encoding="utf-8"
        )
        ctx.artifact(str(out), "clashes")
    return Detected(clasher.opened, clasher.num_threads, groups, data, total, truncated, cache)


def finish(
    p: ClashParams,
    ctx: Any,
    data: dict[str, Any],
    total: int,
    truncated: bool,
    groups: list[dict[str, Any]],
    warnings: list[str],
    details: list[dict[str, Any]],
    bcf_topics: int,
    snap: dict[str, Any],
    progress: Callable[..., None],
    rec: Recorder,
) -> dict[str, Any]:
    """Allègement de `data` sous le plafond de taille, puis `summary`."""
    with rec.stage("finalize"):
        limit = int(ctx.settings.get("data_max_bytes", DATA_MAX_BYTES))

        def size() -> int:
            return len(json.dumps(data, ensure_ascii=False))

        note = _warner(warnings, details, ctx)

        if size() > limit:
            for g in data["groups"]:
                g["clashes"] = []
            data["pairs_omitted"] = True
            note(
                "data_pairs_omitted",
                "Résultat allégé (taille) : paires omises ; clashes.json est complet.",
            )
        if size() > limit:
            all_groups = data["groups"]
            data["groups"] = []
            used = size()
            kept = 0
            if used <= limit:
                for g in all_groups:
                    used += len(json.dumps(g, ensure_ascii=False)) + 1
                    if used > limit:
                        break
                    kept += 1
            data["groups"] = all_groups[:kept]
            data["groups_omitted"] = True
            note(
                "data_groups_omitted",
                f"Résultat allégé (taille) : {len(all_groups) - kept} groupe(s) omis ; "
                "clashes.json est complet.",
            )
        progress(100, "terminé", force=True)
        summary: dict[str, Any] = {
            "clashes": total,
            "groups": len(groups),
            "truncated": truncated,
            "pairs_omitted": data["pairs_omitted"],
            "groups_omitted": data["groups_omitted"],
            "openings_excluded": data["counts"]["openings_excluded"],
            "warnings": warnings,
            "warning_details": details,
            "mode": p.mode,
            "unit": "m",
            "ifcopenshell": ifcopenshell.version,
            "bcf": bcf_topics > 0,
            "bcf_topics": bcf_topics,
        }
    summary["snapshots"] = snap.get("snapshots") or dict.fromkeys(SNAPSHOT_KEYS, 0)
    summary["tolerance" if p.mode == "hard" else "clearance"] = p.threshold
    return {"summary": summary, "data": data}


def _skip_bcf_no_clash(warnings: list[str], details: list[dict[str, Any]], ctx: Any) -> None:
    warnings.append("bcf_skipped_no_clash")
    msg = "Aucun conflit : BCF non produit."
    details.append({"code": "bcf_skipped_no_clash", "message": msg})
    ctx.log(msg)


def _run_inline(p: ClashParams, ctx: Any, rec: Recorder) -> dict[str, Any]:
    """Tout dans le processus du worker (IFC ouverts jusqu'à la libération avant le rendu)."""
    progress = _Progress(ctx)
    warnings: list[str] = []
    details: list[dict[str, Any]] = []
    det = detect_phase(p, ctx, rec, progress, warnings, details)
    bcf_topics = 0
    snap: dict[str, Any] = {}
    if not (p.bcf and det.groups):
        with rec.stage("release_ifc"):
            release_ifc(det.opened)
    if p.bcf:
        if not det.groups:
            _skip_bcf_no_clash(warnings, details, ctx)
        else:
            bcf_topics = postprocess(
                p,
                ctx,
                det.opened,
                det.threads,
                det.groups,
                warnings,
                details,
                progress,
                rec,
                report=snap,
                cache=det.cache,
            )
    return finish(
        p,
        ctx,
        det.data,
        det.total,
        det.truncated,
        det.groups,
        warnings,
        details,
        bcf_topics,
        snap,
        progress,
        rec,
    )


PKG_ROOT = str(Path(__file__).resolve().parents[1])
# Fichiers de dialogue worker <-> enfant, dans `ctx.control_dir` (hors partage).
DETECT_FILES = {
    "input": "detect-input.json",
    "pid": "detect-pid.json",
    "result": "detect-result.json",
    "doc": "detect-doc.json",
    "harvest": "detect-harvest.json",
    "timings": "detect-timings.json",
}


def control_dir_of(ctx: Any) -> Path:
    """Dossier privé de la tâche ; repli sur le dossier de travail (runner v0.1.0, banc)."""
    private = getattr(ctx, "control_dir", None)
    if isinstance(private, str) and private:
        return Path(private)
    return Path(ctx.work_dir)


def child_env(base: Mapping[str, str]) -> dict[str, str]:
    """Environnement de l'enfant : code du worker d'abord, un seul thread OpenBLAS (Piège 8)."""
    env = dict(base)
    old = env.get("PYTHONPATH")
    env["PYTHONPATH"] = os.pathsep.join([PKG_ROOT, *([old] if old else [])])
    env.setdefault("OPENBLAS_NUM_THREADS", "1")
    return env


def write_json(path: str | os.PathLike[str], obj: Any, *, atomic: bool = False) -> None:
    text = json.dumps(obj, ensure_ascii=False, allow_nan=False)
    target = Path(path)
    if not atomic:
        target.write_text(text, encoding="utf-8")
        return
    tmp = target.with_name(target.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, target)


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def _snapshots_fallback(
    doc: dict[str, Any], capped_n: int, type_name: str, warn: Callable[[str, str], None]
) -> dict[str, int]:
    """Repli quand la préparation des images échoue : un avertissement, jamais une erreur."""
    topics = doc["topics"]
    requested = len(topics)
    done = sum(1 for t in topics if "snapshots" in t)
    warn(
        "snapshots_unavailable",
        f"Images des points de vue indisponibles : {type_name}",
    )
    warn(
        "snapshots_aborted",
        f"Repli global des images après {type_name} : {requested - done} sujet(s) sans image, "
        "BCF livré.",
    )
    return {
        "requested": requested,
        "rendered": done,
        "no_geometry": 0,
        "failed": requested - done - capped_n,
        "capped": capped_n,
        "over_budget": 0,
    }


def _absorb_child_timings(rec: Recorder, private: Path, elapsed: float) -> None:
    """Reprend la mesure de l'enfant dans la liste unique, sans étape englobante côté parent."""
    timings = _read_json(private / DETECT_FILES["timings"])
    spent = 0.0
    if timings is not None:
        rec.absorb(timings)
        for key, counter in (
            ("start_commit_mb", "detection_start_commit_mb"),
            ("peak_process_commit_mb", "detection_peak_commit_mb"),
        ):
            v = timings.get(key)
            if isinstance(v, int) and not isinstance(v, bool):
                rec.count(counter, v)
        for st in timings.get("stages") or []:
            sec = st.get("seconds") if isinstance(st, dict) else None
            if isinstance(sec, int | float) and not isinstance(sec, bool):
                spent += float(sec)
    rec.add("detection_process_s", elapsed)
    rec.add("detection_overhead_s", max(0.0, elapsed - spent))


def _child_snapshots(
    p: ClashParams,
    ctx: Any,
    work: Path,
    doc: dict[str, Any],
    warn: Callable[[str, str], None],
    progress: Callable[..., None],
    rec: Recorder,
    keep_meshes: bool,
    rc: int | None,
) -> dict[str, int]:
    """Rend les images depuis le magasin écrit par l'enfant ; aucune erreur d'image ne remonte."""
    store_dir = work / meshstore.STORE_DIR
    h = _read_json(control_dir_of(ctx) / DETECT_FILES["harvest"])
    if h is None:
        # Enfant mort après le point de reprise : BCF livré, sujets sans image (GARD-01).
        ctx.log(
            f"Sous-processus de détection interrompu après le point de reprise "
            f"(code de sortie {rc}) : BCF livré sans images."
        )
        guids = [str(t["guid"]) for t in doc["topics"]]
        warn(
            "snapshots_aborted",
            f"Repli global des images après interruption du sous-processus : {len(guids)} "
            "sujet(s) sans image, BCF livré.",
        )
        got = snapshots.Harvest(
            meshes={},
            failed=dict.fromkeys(guids, REASON_INTERRUPTED),
            over_budget=[],
            failed_elements={},
            breaker=False,
        )
        try:
            return render_phase(
                p,
                ctx,
                doc,
                Prepared(guids, [], got, 0.0, store_dir),
                warn,
                progress,
                rec,
                deadline=None,
                keep_meshes=keep_meshes,
            )
        except Exception as exc:  # une image ne fait jamais échouer le job
            if not keep_meshes:
                meshstore.remove_store(store_dir)
            return _snapshots_fallback(doc, 0, type(exc).__name__, warn)
    capped = [str(g) for g in h.get("capped") or []]
    if h.get("error"):
        if not keep_meshes:
            meshstore.remove_store(store_dir)
        return _snapshots_fallback(doc, len(capped), str(h["error"]), warn)
    try:
        got = snapshots.Harvest(
            meshes=dict.fromkeys(h["meshes"], True),
            failed=dict(h["failed"]),
            over_budget=list(h["over_budget"]),
            failed_elements=dict(h["failed_elements"]),
            breaker=bool(h["breaker"]),
        )
        prepared = Prepared(list(h["chosen"]), capped, got, float(h["budget_used_s"]), store_dir)
        budget, by_task = snapshots.remaining_budget(
            p.snapshot_budget_s,
            prepared.budget_used_s,
            _time_left(ctx),
            snapshots.bcf_reserve_s(len(doc["topics"])),
        )
        deadline = None if budget is None else time.monotonic() + budget
        return render_phase(
            p,
            ctx,
            doc,
            prepared,
            warn,
            progress,
            rec,
            deadline=deadline,
            keep_meshes=keep_meshes,
            deadline_from_task=by_task,
        )
    except Exception as exc:  # y compris MemoryError : une image ne fait jamais échouer le job
        gc.collect()
        if not keep_meshes:
            meshstore.remove_store(store_dir)
        return _snapshots_fallback(doc, len(capped), type(exc).__name__, warn)


def _run_child(
    p: ClashParams,
    params: dict[str, Any],
    ctx: Any,
    rec: Recorder,
    conf: Mapping[str, Any],
) -> dict[str, Any]:
    """Ouverture, détection, titres, document et triangulation dans un sous-processus."""
    work = Path(ctx.work_dir)
    private = control_dir_of(ctx)
    progress = _Progress(ctx)
    inp = private / DETECT_FILES["input"]
    write_json(
        inp,
        {
            "schema": 1,
            "params": params,
            "settings": dict(ctx.settings),
            "work_dir": str(work),
            "control_dir": str(private),
            "sampler_hz": _sampler_hz(ctx.settings),
            "last_pct": progress.last_pct,
            "fault": conf.get("detection_test_fault"),
            "task_deadline_unix": getattr(ctx, "deadline", None),
        },
    )
    argv = [sys.executable, "-X", "utf8", "-P", "-m", "deskgate_bim.detection", "--input", str(inp)]
    t0 = time.perf_counter()
    proc = subprocess.Popen(  # noqa: S603 - liste fixe, sans shell ; jamais de breakaway : reste dans le Job
        argv,
        cwd=ctx.work_dir,
        env=child_env(os.environ),
        stdin=subprocess.DEVNULL,
        creationflags=bcfjob.NO_WINDOW,
    )
    try:
        rc = proc.wait()
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    _absorb_child_timings(rec, private, time.perf_counter() - t0)
    result = _read_json(private / DETECT_FILES["result"])
    if result is None:
        raise ClashError(
            "detection_failed",
            f"Détection en sous-processus interrompue (code de sortie {rc}).",
        )
    if not result.get("ok"):
        err = result.get("error") or {}
        code = str(err.get("type") or "detection_failed")
        raise ClashError(
            code, MEMORY_MESSAGE if code == "memory" else str(err.get("message") or code)
        )
    warnings = [str(w) for w in result.get("warnings") or []]
    details = list(result.get("warning_details") or [])
    for art in result.get("artifacts") or []:
        ctx.artifact(art["path"], art["kind"])
    progress.last_pct = max(progress.last_pct, float(result.get("progress_pct", -1.0)))
    data = json.loads((work / "clashes.json").read_text(encoding="utf-8"))
    groups = data["groups"]
    warn = _warner(warnings, details, ctx)
    bcf_topics = 0
    snap: dict[str, Any] = {}
    if p.bcf:
        if not groups:
            _skip_bcf_no_clash(warnings, details, ctx)
        else:
            doc = json.loads((private / DETECT_FILES["doc"]).read_text(encoding="utf-8"))
            # Le mode inline ne relit aucun document du disque : validation propre au mode child.
            try:
                check_document(doc)
            except ValueError as exc:
                raise ClashError(
                    "detection_failed", f"Document de sujets invalide : {exc}"
                ) from None
            counts = dict.fromkeys(SNAPSHOT_KEYS, 0)
            if p.snapshots:
                counts = _child_snapshots(
                    p, ctx, work, doc, warn, progress, rec, bool(conf["keep_meshes"]), rc
                )
            snap["snapshots"] = counts
            bcf_topics = _write_bcf_stage(ctx, doc, progress, rec)
    return finish(
        p,
        ctx,
        data,
        int(result["total"]),
        bool(result["truncated"]),
        groups,
        warnings,
        details,
        bcf_topics,
        snap,
        progress,
        rec,
    )


def _sampler_hz(settings: dict[str, Any]) -> float:
    try:
        hz = float(settings.get("timings_sampler_hz", DEFAULT_SAMPLER_HZ))
    except (TypeError, ValueError):
        return DEFAULT_SAMPLER_HZ
    if hz != hz:  # NaN
        return DEFAULT_SAMPLER_HZ
    return min(max(hz, 0.0), MAX_SAMPLER_HZ)


def _log_timings(ctx: Any, rec: Recorder) -> None:
    with suppress(Exception):  # la mesure ne doit jamais arrêter le job
        text = json.dumps(rec.summary(), ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        ctx.log("timings: " + text)


def run(params: dict[str, Any], ctx: Any) -> dict[str, Any]:
    p = parse_params(params)
    rec = Recorder(
        jsonl_path=Path(ctx.work_dir) / STAGES_FILE, sampler_hz=_sampler_hz(ctx.settings)
    )
    try:
        conf = read_settings(ctx.settings)
        if conf["detection_process"] == "child":
            out = _run_child(p, params, ctx, rec, conf)
        else:
            out = _run_inline(p, ctx, rec)
    except MemoryError:
        raise ClashError("memory", MEMORY_MESSAGE) from None
    finally:
        rec.close()
        _log_timings(ctx, rec)
    out["summary"]["timings"] = rec.summary()
    return out
