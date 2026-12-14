# SPDX-License-Identifier: MIT
"""Oracle par lancer de rayons (Möller-Trumbore, float64), indépendant du rastériseur.

Sert aux tests et au banc : pour des pixels donnés, dit quel côté (A, B ou fond) est vu en premier
et à quelle profondeur. Ce module n'importe volontairement pas `raster`.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

SIDE_BACKGROUND = 0
SIDE_A = 1
SIDE_B = 2
_DET_EPS = 1e-12
_MAX_CELLS = 1 << 21  # rayons x triangles traités d'un bloc : borne la mémoire transitoire


@dataclass
class Hits:
    """Par pixel : côté vu (0 fond, 1 A, 2 B) et profondeur du premier impact de chaque côté."""

    side: np.ndarray  # uint8
    t_a: np.ndarray  # float64, inf si aucun impact
    t_b: np.ndarray  # float64, inf si aucun impact


def _basis(
    camera: Mapping[str, Any],
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, float]:
    pos = np.array(camera["position"], dtype=np.float64)
    d = np.array(camera["direction"], dtype=np.float64)
    d /= np.linalg.norm(d)
    r = np.cross(d, np.array(camera["up"], dtype=np.float64))
    r /= np.linalg.norm(r)
    u = np.cross(r, d)
    f = 1.0 / math.tan(math.radians(float(camera.get("field_of_view", 60.0))) / 2)
    return pos, r, u, d, f


def _nearest(origin: np.ndarray, dirs: np.ndarray, tris: np.ndarray, near: float) -> np.ndarray:
    """Plus petite profondeur >= near par rayon contre des triangles (m, 3, 3) ; inf sinon."""
    n = len(dirs)
    best = np.full(n, np.inf)
    if len(tris) == 0:
        return best
    v0 = tris[:, 0, :]
    e1 = tris[:, 1, :] - v0
    e2 = tris[:, 2, :] - v0
    tvec = origin - v0
    qvec = np.cross(tvec, e1)  # (m, 3), indépendant du rayon
    t_part = np.einsum("mj,mj->m", e2, qvec)
    step = max(1, _MAX_CELLS // max(n, 1))
    for lo in range(0, len(tris), step):
        sl = slice(lo, lo + step)
        pvec = np.cross(dirs[:, None, :], e2[None, sl, :])  # (n, k, 3)
        det = np.einsum("mj,nmj->nm", e1[sl], pvec)
        ok = np.abs(det) > _DET_EPS
        inv = 1.0 / np.where(ok, det, 1.0)
        u = np.einsum("mj,nmj->nm", tvec[sl], pvec) * inv
        v = np.einsum("nj,mj->nm", dirs, qvec[sl]) * inv
        t = t_part[None, sl] * inv
        hit = ok & (u >= 0.0) & (v >= 0.0) & (u + v <= 1.0) & (t >= near)
        best = np.minimum(best, np.where(hit, t, np.inf).min(axis=1))
    return best


def cast(
    camera: Mapping[str, Any],
    size: tuple[int, int],
    meshes: Sequence[tuple[int, tuple[np.ndarray, np.ndarray]]],
    pixels: np.ndarray,
    *,
    near: float = 0.05,
    chunk: int = 2048,
) -> Hits:
    """Lance un rayon par pixel `(px, py)` entier ; deux faces, aucun tri de faces arrière."""
    width, height = int(size[0]), int(size[1])
    aspect = width / height
    pos, r, u, d, f = _basis(camera)
    px = np.asarray(pixels, dtype=np.float64).reshape(-1, 2)
    sx = (px[:, 0] + 0.5) / width * 2.0 - 1.0
    sy = 1.0 - (px[:, 1] + 0.5) / height * 2.0
    dirs_all = (sx * aspect / f)[:, None] * r + (sy / f)[:, None] * u + d
    tris_by_side: dict[int, list[np.ndarray]] = {SIDE_A: [], SIDE_B: []}
    for side, (verts, faces) in meshes:
        if len(faces):
            tris_by_side[side].append(np.asarray(verts, dtype=np.float64)[faces])
    tris_a = np.concatenate(tris_by_side[SIDE_A]) if tris_by_side[SIDE_A] else np.empty((0, 3, 3))
    tris_b = np.concatenate(tris_by_side[SIDE_B]) if tris_by_side[SIDE_B] else np.empty((0, 3, 3))
    t_a = np.empty(len(px))
    t_b = np.empty(len(px))
    for lo in range(0, len(px), chunk):
        dirs = dirs_all[lo : lo + chunk]
        t_a[lo : lo + chunk] = _nearest(pos, dirs, tris_a, near)
        t_b[lo : lo + chunk] = _nearest(pos, dirs, tris_b, near)
    side = np.zeros(len(px), dtype=np.uint8)
    seen_a = np.isfinite(t_a) & (t_a <= t_b)
    seen_b = np.isfinite(t_b) & (t_b < t_a)
    side[seen_a] = SIDE_A
    side[seen_b] = SIDE_B
    return Hits(side=side, t_a=t_a, t_b=t_b)


def compare(
    engine_side: np.ndarray,
    hits: Hits,
    *,
    coplanar_eps: float = 1e-6,
    exclude: np.ndarray | None = None,
) -> dict[str, int]:
    """Erreurs de côté du moteur contre l'oracle, hors égalités coplanaires et pixels exclus."""
    engine = np.asarray(engine_side).reshape(-1)
    both = np.isfinite(hits.t_a) & np.isfinite(hits.t_b)
    excluded = both & (np.abs(hits.t_a - hits.t_b) < coplanar_eps)
    if exclude is not None:
        excluded = excluded | np.asarray(exclude, dtype=bool).reshape(-1)
    errors = (engine != hits.side) & ~excluded
    return {
        "echantillons": len(engine),
        "exclus": int(excluded.sum()),
        "erreurs": int(errors.sum()),
    }
