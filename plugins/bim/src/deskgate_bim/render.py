# SPDX-License-Identifier: MIT
"""Rendu logiciel hors écran, une image par sujet (objets du conflit seuls), déterministe.

Une seule interface (maillages et caméra vers PNG), deux moteurs sur la même préparation et la même
palette : z-buffer (défaut) ou peintre (repli). Sortie PNG en palette par défaut, RVB en repli.
"""

from __future__ import annotations

import io
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Protocol

import numpy as np

from . import raster, snapshots

# Sommets float64 monde (n, 3) reçus du magasin (float32 relatif à une origine float64 sur disque,
# jamais float32 absolu : 0,25 m perdus), faces int32 (m, 3).
Mesh = tuple[np.ndarray, np.ndarray]
RGBA = tuple[int, int, int, int]

ENGINES = ("zbuffer", "painter")
# Fixé par la règle fixe du moteur (docs/mesures/phase-9-vs-phase-8.md).
DEFAULT_RENDER_ENGINE = "zbuffer"
PNG_MODES = ("palette", "rgb")
DEFAULT_PNG_MODE = "palette"
NEAR = raster.NEAR
LIGHT = raster.LIGHT
DEFAULT_SIZE = (800, 450)

_BUFFERS = raster.Buffers()  # tampons réutilisés par processus


class _Stats(Protocol):
    def add(self, counter: str, seconds: float) -> None: ...

    def count(self, counter: str, n: int = 1) -> None: ...


def argb_to_rgba(argb: str) -> RGBA:
    return (
        int(argb[2:4], 16),
        int(argb[4:6], 16),
        int(argb[6:8], 16),
        int(argb[0:2], 16),
    )


def _sides(
    opaque: list[tuple[RGBA, Mesh]],
) -> tuple[list[tuple[int, Mesh]], tuple[int, int, int], tuple[int, int, int]]:
    """Côté 1 = première couleur rencontrée, côté 2 = la seconde ; au plus deux couleurs."""
    order: list[tuple[int, int, int]] = []
    meshes: list[tuple[int, Mesh]] = []
    for rgba, mesh in opaque:
        rgb = (rgba[0], rgba[1], rgba[2])
        if rgb not in order:
            if len(order) == 2:
                raise ValueError("deux couleurs au plus")
            order.append(rgb)
        meshes.append((order.index(rgb) + 1, mesh))
    rgb_a = order[0] if order else (0, 0, 0)
    rgb_b = order[1] if len(order) > 1 else rgb_a
    return meshes, rgb_a, rgb_b


def _painter(prep: raster.Prepared, cam: raster.Camera) -> raster.Frame:
    """Repli : algorithme du peintre (plus loin d'abord) sur la préparation du z-buffer."""
    from PIL import Image, ImageDraw

    img = Image.new("L", (cam.width, cam.height), raster.BACKGROUND)
    if len(prep.tri_id):
        depth = (1.0 / prep.invz).mean(axis=1)
        order = np.lexsort((prep.tri_id, -depth))  # plus loin d'abord, départage par indice
        draw = ImageDraw.Draw(img)
        for i in order:
            poly = [(float(x), float(y)) for x, y in prep.xy[i]]
            draw.polygon(poly, fill=int(prep.lut[prep.tri_id[i]]))
    return raster.Frame(index=np.asarray(img).copy(), winner=None, thin=0)


def render_frame(
    camera: Mapping[str, Any],
    opaque: list[tuple[RGBA, Mesh]],
    size: tuple[int, int] = DEFAULT_SIZE,
    *,
    engine: str = DEFAULT_RENDER_ENGINE,
    stats: _Stats | None = None,
    winners: bool = False,
    cull: bool = True,
) -> tuple[raster.Frame, list[int]]:
    """Image d'indices (avant contour) et palette ; compteurs d'élimination dans `stats`."""
    if engine not in ENGINES:
        raise ValueError(f"moteur de rendu inconnu : {engine}")
    cam = raster.camera_from(camera, size)
    meshes, rgb_a, rgb_b = _sides(opaque)
    t0 = time.perf_counter()
    prep = raster.prepare(meshes, cam, cull=cull)
    if stats is not None:
        stats.add("images_project_s", time.perf_counter() - t0)
        stats.count("images_triangles", prep.triangles)
        stats.count("images_triangles_culled", prep.triangles_culled)
        stats.count("images_objects_culled", prep.objects_culled)
    t0 = time.perf_counter()
    if engine == "zbuffer":
        frame = raster.zbuffer(prep, cam, _BUFFERS, winners=winners)
    else:
        frame = _painter(prep, cam)
    if stats is not None:
        stats.add("images_draw_s", time.perf_counter() - t0)
        stats.count("images_triangles_thin", frame.thin)
    return frame, raster.palette(rgb_a, rgb_b)


def render_view(
    camera: Mapping[str, Any],
    opaque: list[tuple[RGBA, Mesh]],
    size: tuple[int, int] = DEFAULT_SIZE,
    *,
    stats: _Stats | None = None,
    engine: str = DEFAULT_RENDER_ENGINE,
    png_mode: str = DEFAULT_PNG_MODE,
) -> bytes:
    """PNG d'un point de vue : objets opaques du conflit sur fond blanc, contour gris foncé."""
    from PIL import Image

    if png_mode not in PNG_MODES:
        raise ValueError(f"mode PNG inconnu : {png_mode}")
    frame, pal = render_frame(camera, opaque, size, engine=engine, stats=stats)
    t0 = time.perf_counter()
    index = frame.index
    raster.apply_outline(index, raster.outline_width(index.shape[1]))
    if stats is not None:
        stats.add("images_draw_s", time.perf_counter() - t0)
    t0 = time.perf_counter()
    if png_mode == "palette":
        img = Image.fromarray(index)
        img.putpalette(pal)
    else:
        img = Image.fromarray(np.asarray(pal, dtype=np.uint8).reshape(-1, 3)[index])
    buf = io.BytesIO()
    img.save(buf, format="PNG", compress_level=6)
    data = buf.getvalue()
    if stats is not None:
        stats.add("images_png_s", time.perf_counter() - t0)
        stats.count("images")
    return data


def render_topic(
    topic: dict[str, Any],
    meshes: Mapping[str, Mesh],
    out_dir: Path,
    *,
    colors: dict[str, str],
    size: tuple[int, int] = DEFAULT_SIZE,
    stats: _Stats | None = None,
    engine: str = DEFAULT_RENDER_ENGINE,
    png_mode: str = DEFAULT_PNG_MODE,
) -> str | None:
    """Écrit le PNG du sujet ; chemin relatif, ou None si aucun maillage A ni B."""
    rgba_a, rgba_b = argb_to_rgba(colors["a"]), argb_to_rgba(colors["b"])
    opaque = [(rgba_a, meshes[g]) for g in topic["guids_a"] if g in meshes] + [
        (rgba_b, meshes[g]) for g in topic["guids_b"] if g in meshes
    ]
    if not opaque:
        return None
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    target = snapshots.png_path(out_dir, topic["guid"])  # refus avant tout rendu
    data = snapshots.check_png(
        render_view(topic["camera"], opaque, size, stats=stats, engine=engine, png_mode=png_mode)
    )
    target.write_bytes(data)
    return f"{out_dir.name}/{topic['guid']}.png"
