# SPDX-License-Identifier: MIT
"""Rastérisation z-buffer numpy, déterministe : préparation, segments, indices de palette."""

from __future__ import annotations

import math
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

if sys.byteorder != "little":  # le mot bas de la clé est lu par view(uint32)[0::2]
    raise RuntimeError("raster.py suppose une machine petit-boutiste")

NEAR = 0.05
LIGHT = np.array([-0.4, 0.3, 0.85]) / np.linalg.norm([-0.4, 0.3, 0.85])
SHADE_MIN = 0.55
SHADE_SPAN = 0.45
LEVELS = 64
BACKGROUND = 0
A_BASE = 1
B_BASE = 65
OUTLINE = 129
PALETTE_SIZE = 130
BACKGROUND_RGB = (255, 255, 255)
OUTLINE_RGB = (64, 64, 64)
BLOCK = 65_536
SIDE_A = 1
SIDE_B = 2
EMPTY = np.uint64(0xFFFF_FFFF_FFFF_FFFF)
NO_WINNER = 0xFFFF_FFFF
_ROW_CHUNK = 262_144  # lignes (triangle, y) calculées d'un bloc
_CULL_SLACK = 1e-9  # marge métrique de l'élimination d'objet : jamais d'objet visible écarté

_SIDE_LUT = np.zeros(256, dtype=np.uint8)  # côté par valeur d'indice uint8 : 0 fond et contour
_SIDE_LUT[A_BASE:B_BASE] = SIDE_A
_SIDE_LUT[B_BASE:OUTLINE] = SIDE_B

Mesh = tuple[np.ndarray, np.ndarray]
SideMesh = tuple[int, Mesh]


@dataclass(frozen=True, eq=False)
class Camera:
    """Repère de la caméra (position, base droite/haut/avant), focale et taille d'image."""

    pos: np.ndarray
    r: np.ndarray
    u: np.ndarray
    d: np.ndarray
    f: float
    width: int
    height: int

    @property
    def aspect(self) -> float:
        return self.width / self.height


def camera_from(camera: Mapping[str, Any], size: tuple[int, int]) -> Camera:
    """Caméra du contrat (position, direction, up, field_of_view) ; même base que le peintre."""
    w, h = int(size[0]), int(size[1])
    if not (16 <= w <= 4096 and 16 <= h <= 4096):
        raise ValueError("taille d'image invalide")
    pos = np.array(camera["position"], dtype=np.float64)
    d = np.array(camera["direction"], dtype=np.float64)
    d /= np.linalg.norm(d)
    r = np.cross(d, np.array(camera["up"], dtype=np.float64))
    r /= np.linalg.norm(r)
    u = np.cross(r, d)
    f = 1.0 / math.tan(math.radians(float(camera.get("field_of_view", 60.0))) / 2)
    return Camera(pos=pos, r=r, u=u, d=d, f=f, width=w, height=h)


def shade_levels(verts: np.ndarray, faces: np.ndarray) -> np.ndarray:
    """Niveau d'ombrage 0..63 par triangle, calculé une fois depuis les sommets monde (float64)."""
    verts = np.asarray(verts, dtype=np.float64)
    n = np.cross(verts[faces[:, 1]] - verts[faces[:, 0]], verts[faces[:, 2]] - verts[faces[:, 0]])
    ln = np.linalg.norm(n, axis=1)
    ln[ln == 0] = 1.0
    shade = SHADE_MIN + SHADE_SPAN * np.abs((n / ln[:, None]) @ LIGHT)
    levels = np.rint((shade - SHADE_MIN) / SHADE_SPAN * (LEVELS - 1))
    return np.clip(levels, 0, LEVELS - 1).astype(np.uint8)


def palette(rgb_a: tuple[int, int, int], rgb_b: tuple[int, int, int]) -> list[int]:
    """Palette plate R, G, B : fond, A x 64 niveaux, B x 64 niveaux, contour."""
    flat: list[int] = list(BACKGROUND_RGB)
    for rgb in (rgb_a, rgb_b):
        for k in range(LEVELS):
            # c * (0,55 + 0,45 * k / 63), troncature, en entiers : k = 63 rend exactement c.
            flat.extend(int(c) * (3465 + 45 * k) // 6300 for c in rgb)
    flat.extend(OUTLINE_RGB)
    return flat


@dataclass
class Prepared:
    """Triangles écran retenus (un morceau par triangle entier ou découpé au plan proche)."""

    xy: np.ndarray  # (T, 3, 2) float64
    invz: np.ndarray  # (T, 3) float64
    tri_id: np.ndarray  # (T,) uint32, indice global du triangle source
    lut: np.ndarray  # (n_total + 1,) uint8, indice de palette ; dernier = fond
    n_total: int
    triangles: int
    triangles_culled: int
    objects_culled: int


def _clip_near(tri: np.ndarray) -> np.ndarray | None:
    """Sutherland-Hodgman contre z >= NEAR pour un triangle (3, 3) ; None si hors champ."""
    out: list[np.ndarray] = []
    for i in range(3):
        a, b = tri[i], tri[(i + 1) % 3]
        a_in, b_in = a[2] >= NEAR, b[2] >= NEAR
        if a_in:
            out.append(a)
        if a_in != b_in:
            t = (NEAR - a[2]) / (b[2] - a[2])
            out.append(a + t * (b - a))
    return np.array(out) if len(out) >= 3 else None


def _object_outside(corners: np.ndarray, cam: Camera) -> bool:
    """Vrai si les coins (repère caméra) sont tous du côté extérieur d'un même plan de la vue."""
    x, y, z = corners[:, 0], corners[:, 1], corners[:, 2]
    f, a = cam.f, cam.aspect
    return bool(
        np.all(z < NEAR - _CULL_SLACK)
        or np.all(f * x + a * z < -_CULL_SLACK)
        or np.all(f * x - a * z > _CULL_SLACK)
        or np.all(f * y + z < -_CULL_SLACK)
        or np.all(f * y - z > _CULL_SLACK)
    )


def _project(cam_pts: np.ndarray, cam: Camera) -> tuple[np.ndarray, np.ndarray]:
    """Points repère caméra (..., 3) vers (écran (..., 2), 1/z (...))."""
    z = cam_pts[..., 2]
    sx = (cam.f * cam_pts[..., 0] / z / cam.aspect + 1.0) * cam.width / 2
    sy = (1.0 - cam.f * cam_pts[..., 1] / z) * cam.height / 2
    return np.stack([sx, sy], axis=-1), 1.0 / z


def prepare(meshes: Sequence[SideMesh], cam: Camera, *, cull: bool = True) -> Prepared:
    """Projette les maillages ; élimination conservatrice si `cull`, jamais de perte visible."""
    offset = 0
    objects_culled = 0
    luts: list[np.ndarray] = []
    pieces: list[np.ndarray] = []
    piece_ids: list[np.ndarray] = []
    for side, (verts, faces) in meshes:
        count = len(faces)
        if count == 0:
            continue
        base = A_BASE if side == SIDE_A else B_BASE
        luts.append((base + shade_levels(verts, faces)).astype(np.uint8))
        first = offset  # indice global attribué avant toute élimination
        offset += count
        verts = np.asarray(verts, dtype=np.float64)
        rel = verts - cam.pos
        cam_pts = np.stack([rel @ cam.r, rel @ cam.u, rel @ cam.d], axis=1)
        if cull:
            lo, hi = verts.min(axis=0), verts.max(axis=0)
            box = np.array(
                [[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
            )
            rel_box = box - cam.pos
            corners = np.stack([rel_box @ cam.r, rel_box @ cam.u, rel_box @ cam.d], axis=1)
            if _object_outside(corners, cam):
                objects_culled += 1
                continue
        tris = cam_pts[faces]
        ids = np.arange(first, first + count, dtype=np.uint32)
        front = (tris[:, :, 2] >= NEAR).sum(axis=1)
        whole = front == 3
        if whole.any():
            pieces.append(tris[whole])
            piece_ids.append(ids[whole])
        cut_pieces: list[np.ndarray] = []
        cut_ids: list[int] = []
        for k in np.nonzero((front == 1) | (front == 2))[0]:
            poly = _clip_near(tris[k])
            if poly is None:
                continue
            for j in range(1, len(poly) - 1):  # éventail
                cut_pieces.append(np.stack([poly[0], poly[j], poly[j + 1]]))
                cut_ids.append(int(ids[k]))
        if cut_pieces:
            pieces.append(np.stack(cut_pieces))
            piece_ids.append(np.array(cut_ids, dtype=np.uint32))
    n_total = offset
    lut = np.concatenate([*luts, np.array([BACKGROUND], dtype=np.uint8)])
    if pieces:
        cam_tris = np.concatenate(pieces)
        tri_id = np.concatenate(piece_ids)
        xy, invz = _project(cam_tris, cam)
        if cull:
            x, y = xy[..., 0], xy[..., 1]
            outside = (
                (x.max(axis=1) < 0)
                | (x.min(axis=1) > cam.width)
                | (y.max(axis=1) < 0)
                | (y.min(axis=1) > cam.height)
            )
            xy, invz, tri_id = xy[~outside], invz[~outside], tri_id[~outside]
    else:
        xy = np.empty((0, 3, 2))
        invz = np.empty((0, 3))
        tri_id = np.empty(0, dtype=np.uint32)
    kept = len(np.unique(tri_id))
    return Prepared(
        xy=xy,
        invz=invz,
        tri_id=tri_id,
        lut=lut,
        n_total=n_total,
        triangles=n_total,
        triangles_culled=n_total - kept,
        objects_culled=objects_culled,
    )


class Buffers:
    """Tampons réutilisables par processus : clés uint64 et image uint8, jamais réduits."""

    def __init__(self) -> None:
        self._keys = np.empty(0, dtype=np.uint64)
        self._image = np.empty(0, dtype=np.uint8)

    def keys(self, n: int) -> np.ndarray:
        if self._keys.size < n:
            self._keys = np.empty(n, dtype=np.uint64)
        return self._keys[:n]

    def frame(self, w: int, h: int) -> np.ndarray:
        if self._image.size < w * h:
            self._image = np.empty(w * h, dtype=np.uint8)
        return self._image[: w * h].reshape(h, w)


@dataclass
class Frame:
    """Image d'indices de palette (avant contour) et, au besoin, triangle gagnant par pixel."""

    index: np.ndarray  # uint8 (H, W), copie
    winner: np.ndarray | None = None  # uint32 (H, W) ; NO_WINNER = vide
    thin: int = 0
    thin_ids: np.ndarray = field(default_factory=lambda: np.empty(0, dtype=np.uint32))


def _depth_key(inv_z: np.ndarray, ids: np.ndarray) -> np.ndarray:
    """Clé (profondeur float32 << 32 | indice) ; z > 0 donc les bits float32 sont monotones."""
    depth = (1.0 / inv_z).astype(np.float32).view(np.uint32).astype(np.uint64)
    return (depth << np.uint64(32)) | ids


def _fill_chunk(
    start: int,
    end: int,
    state: dict[str, Any],
    keys: np.ndarray,
    frag_count: np.ndarray,
    block: int,
) -> None:
    """Remplit les fragments des triangles [start, end) : lignes, colonnes, profondeur, minimum."""
    x, y = state["x"], state["y"]
    rows_per_tri = state["nrows"][start:end]
    total = int(rows_per_tri.sum())
    if total == 0:
        return
    bx0, bx1, by0, bw = state["bx0"], state["bx1"], state["by0"], state["bw"]
    tri = np.repeat(np.arange(start, end), rows_per_tri)
    first_row = np.cumsum(rows_per_tri) - rows_per_tri
    yrow = state["ymin"][tri] + (np.arange(total) - first_row[tri - start])
    yc = yrow + 0.5
    xl = np.full(total, np.inf)
    xr = np.full(total, -np.inf)
    for e in range(3):
        ia, ib = e, (e + 1) % 3
        xa, ya = x[tri, ia], y[tri, ia]
        xb, yb = x[tri, ib], y[tri, ib]
        span = (np.minimum(ya, yb) <= yc) & (yc <= np.maximum(ya, yb)) & (ya != yb)
        dy = np.where(span, yb - ya, 1.0)
        xi = xa + (yc - ya) * (xb - xa) / dy
        xl = np.where(span, np.minimum(xl, xi), xl)
        xr = np.where(span, np.maximum(xr, xi), xr)
    valid = xl <= xr
    c0 = np.clip(np.ceil(np.where(valid, xl, 0.0) - 0.5), bx0, bx1).astype(np.intp)
    c1 = np.clip(np.floor(np.where(valid, xr, -1.0) - 0.5), bx0 - 1, bx1 - 1).astype(np.intp)
    cnt = np.where(valid, np.maximum(c1 - c0 + 1, 0), 0)
    frag_count[start:end] += np.bincount(tri - start, weights=cnt, minlength=end - start)
    cum = np.cumsum(cnt)
    r0 = 0
    while r0 < total:
        done = int(cum[r0 - 1]) if r0 else 0
        r1 = max(int(np.searchsorted(cum, done + block, side="right")), r0 + 1)
        cs = cnt[r0:r1]
        n_frag = int(cs.sum())
        if n_frag:
            rr = np.repeat(np.arange(r0, r1), cs)
            f0 = np.cumsum(cs) - cs
            xs = c0[rr] + (np.arange(n_frag) - f0[rr - r0])
            ts = tri[rr]
            ys = yrow[rr]
            w = (
                state["w0"][ts]
                + state["pa"][ts] * (xs + 0.5 - state["x0"][ts])
                + state["pb"][ts] * (ys + 0.5 - state["y0"][ts])
            )
            w = np.clip(w, state["wmin"][ts], state["wmax"][ts])
            lin = (ys - by0) * bw + (xs - bx0)
            np.minimum.at(keys, lin, _depth_key(w, state["ids"][ts]))
        r0 = r1


def _clip_segment(
    xa: np.ndarray, ya: np.ndarray, dx: np.ndarray, dy: np.ndarray, w: int, h: int
) -> tuple[np.ndarray, np.ndarray]:
    """Intervalle de paramètre [t0, t1] des segments dans [-1, w+1] x [-1, h+1] (Liang-Barsky)."""
    t0 = np.zeros(len(xa))
    t1 = np.ones(len(xa))
    with np.errstate(divide="ignore", invalid="ignore"):
        for p, q in ((-dx, xa + 1.0), (dx, w + 1.0 - xa), (-dy, ya + 1.0), (dy, h + 1.0 - ya)):
            ratio = q / p
            t0 = np.where(p < 0, np.maximum(t0, ratio), t0)
            t1 = np.where(p > 0, np.minimum(t1, ratio), t1)
            t1 = np.where((p == 0) & (q < 0), -1.0, t1)  # parallèle et hors du cadre
    return t0, t1


def _draw_thin(
    state: dict[str, Any], thin_idx: np.ndarray, keys: np.ndarray, block: int, w: int, h: int
) -> np.ndarray:
    """Trace l'arête la plus longue des triangles sans fragment ; renvoie leurs indices visibles."""
    xy, invz = state["xy"][thin_idx], state["invz"][thin_idx]
    lengths = np.stack(
        [np.hypot(*(xy[:, (e + 1) % 3] - xy[:, e]).T) for e in range(3)], axis=1
    )  # (n, 3), arêtes (0,1), (1,2), (2,0)
    ia = np.argmax(lengths, axis=1)  # égalité : première arête
    ib = (ia + 1) % 3
    rows = np.arange(len(thin_idx))
    pa, pb = xy[rows, ia], xy[rows, ib]
    wa, wb = invz[rows, ia], invz[rows, ib]
    dx, dy = pb[:, 0] - pa[:, 0], pb[:, 1] - pa[:, 1]
    steps = np.ceil(np.maximum(np.abs(dx), np.abs(dy)))  # échantillons : steps + 1
    t0, t1 = _clip_segment(pa[:, 0], pa[:, 1], dx, dy, w, h)
    safe = np.where(steps > 0, steps, 1.0)
    k0 = np.where(steps > 0, np.ceil(t0 * safe), 0.0)
    k1 = np.where(steps > 0, np.floor(t1 * safe), 0.0)
    ok = (t0 <= t1) & ((steps > 0) | (t0 <= 0.0))
    count = np.where(ok, np.maximum(k1 - k0 + 1, 0), 0).astype(np.intp)
    visible = np.zeros(len(thin_idx), dtype=bool)
    cum = np.cumsum(count)
    start = 0
    n = len(thin_idx)
    while start < n:
        done = int(cum[start - 1]) if start else 0
        stop = max(int(np.searchsorted(cum, done + block, side="right")), start + 1)
        cs = count[start:stop]
        n_samp = int(cs.sum())
        if n_samp:
            rr = np.repeat(np.arange(start, stop), cs)
            first = np.cumsum(cs) - cs
            k = k0[rr] + (np.arange(n_samp) - first[rr - start])
            t = k / safe[rr]
            px = np.floor(pa[rr, 0] + t * dx[rr]).astype(np.intp)
            py = np.floor(pa[rr, 1] + t * dy[rr]).astype(np.intp)
            inside = (
                (px >= 0)
                & (px < w)
                & (py >= 0)
                & (py < h)
                & (px >= state["bx0"])
                & (px < state["bx1"])
                & (py >= state["by0"])
                & (py < state["by1"])
            )
            if inside.any():
                rr, px, py, t = rr[inside], px[inside], py[inside], t[inside]
                inv = wa[rr] + t * (wb[rr] - wa[rr])
                lin = (py - state["by0"]) * state["bw"] + (px - state["bx0"])
                ids = state["ids"][thin_idx[rr]]
                np.minimum.at(keys, lin, _depth_key(inv, ids))
                visible[rr] = True
        start = stop
    return thin_idx[visible]


def zbuffer(
    prep: Prepared,
    cam: Camera,
    buffers: Buffers | None = None,
    *,
    thin: bool = True,
    block: int = BLOCK,
    winners: bool = False,
) -> Frame:
    """Image d'indices de palette : le plus proche gagne, égalité à l'indice le plus bas (A)."""
    w, h = cam.width, cam.height
    buffers = buffers if buffers is not None else Buffers()
    image = buffers.frame(w, h)
    image.fill(BACKGROUND)
    win = np.full((h, w), NO_WINNER, dtype=np.uint32) if winners else None
    count = len(prep.xy)
    if count == 0:
        return Frame(index=image.copy(), winner=win)
    x, y = prep.xy[..., 0], prep.xy[..., 1]
    # Région de travail : boîte écran des triangles retenus, bornée à l'image, marge d'un pixel.
    bx0 = max(0, math.floor(float(np.clip(x.min(), -1.0, w + 1.0))) - 1)
    bx1 = min(w, math.floor(float(np.clip(x.max(), -1.0, w + 1.0))) + 2)
    by0 = max(0, math.floor(float(np.clip(y.min(), -1.0, h + 1.0))) - 1)
    by1 = min(h, math.floor(float(np.clip(y.max(), -1.0, h + 1.0))) + 2)
    if bx1 <= bx0 or by1 <= by0:
        return Frame(index=image.copy(), winner=win)
    bw, bh = bx1 - bx0, by1 - by0
    keys = buffers.keys(bw * bh)
    keys.fill(EMPTY)

    x0, y0, w0 = x[:, 0], y[:, 0], prep.invz[:, 0]
    dx1, dy1, dw1 = x[:, 1] - x0, y[:, 1] - y0, prep.invz[:, 1] - w0
    dx2, dy2, dw2 = x[:, 2] - x0, y[:, 2] - y0, prep.invz[:, 2] - w0
    det = dx1 * dy2 - dx2 * dy1
    nondegenerate = det != 0
    inv_det = np.where(nondegenerate, 1.0 / np.where(nondegenerate, det, 1.0), 0.0)
    ymin = np.clip(np.ceil(y.min(axis=1) - 0.5), by0, by1).astype(np.intp)
    ymax = np.clip(np.floor(y.max(axis=1) - 0.5), by0 - 1, by1 - 1).astype(np.intp)
    state: dict[str, Any] = {
        "x": x,
        "y": y,
        "xy": prep.xy,
        "invz": prep.invz,
        "x0": x0,
        "y0": y0,
        "w0": w0,
        "pa": (dw1 * dy2 - dw2 * dy1) * inv_det,
        "pb": (dx1 * dw2 - dx2 * dw1) * inv_det,
        "wmin": prep.invz.min(axis=1),
        "wmax": prep.invz.max(axis=1),
        "ymin": ymin,
        "nrows": np.where(nondegenerate, np.maximum(ymax - ymin + 1, 0), 0),
        "ids": prep.tri_id.astype(np.uint64),
        "bx0": bx0,
        "bx1": bx1,
        "by0": by0,
        "by1": by1,
        "bw": bw,
    }
    frag_count = np.zeros(count)
    crow = np.cumsum(state["nrows"])
    start = 0
    while start < count:
        done = int(crow[start - 1]) if start else 0
        end = max(int(np.searchsorted(crow, done + _ROW_CHUNK, side="right")), start + 1)
        _fill_chunk(start, end, state, keys, frag_count, block)
        start = end
    thin_n = 0
    thin_ids = np.empty(0, dtype=np.uint32)
    if thin:
        empty = np.nonzero(frag_count == 0)[0]
        if len(empty):
            drawn = _draw_thin(state, empty, keys, block, w, h)
            thin_n = len(drawn)
            thin_ids = np.unique(prep.tri_id[drawn])

    low = keys.view(np.uint32)[0::2].reshape(bh, bw)  # mot bas : indice du triangle gagnant
    lut, n_total = prep.lut, np.uint32(prep.n_total)
    band = max(1, (1 << 20) // bw)
    for r in range(0, bh, band):
        part = low[r : r + band]
        image[by0 + r : by0 + r + part.shape[0], bx0:bx1] = lut[np.minimum(part, n_total)]
        if win is not None:
            win[by0 + r : by0 + r + part.shape[0], bx0:bx1] = part
    return Frame(index=image.copy(), winner=win, thin=thin_n, thin_ids=thin_ids)


def sides(index: np.ndarray) -> np.ndarray:
    """Côté par pixel : 0 fond (et contour), 1 pour A (1..64), 2 pour B (65..128).

    Par table de 256 octets ; `index` en uint8.
    """
    return _SIDE_LUT[index]


def outline_width(width: int) -> int:
    """Largeur du contour en pixels : un pixel par 1 920 de large, au moins un."""
    return max(1, round(width / 1920))


def apply_outline(index: np.ndarray, width: int) -> None:
    """Contour en place : objet/fond côté objet, A/B côté B seulement, sur `width` pixels.

    Marqué ssi le minimum des côtés voisins en croix (±1..width par axe) est strictement
    inférieur au sien : équivalent exact de l'ancienne règle (p != 0, q != p, q == 0 ou
    q < p) ; calcul recadré sur la boîte des pixels non nuls élargie de `width`.
    """
    side = _SIDE_LUT[index]
    rows = np.flatnonzero(side.any(axis=1))
    if rows.size == 0:
        return  # aucun objet : rien à tracer
    cols = np.flatnonzero(side.any(axis=0))
    h, w = side.shape
    r0, r1 = max(0, int(rows[0]) - width), min(h, int(rows[-1]) + 1 + width)
    c0, c1 = max(0, int(cols[0]) - width), min(w, int(cols[-1]) + 1 + width)
    s = side[r0:r1, c0:c1]
    lo = s.copy()  # minimum courant, toujours comparé à `s` d'origine (jamais à `lo`)
    hh, ww = s.shape
    for step in range(1, width + 1):
        if step < hh:
            np.minimum(lo[step:], s[:-step], out=lo[step:])
            np.minimum(lo[:-step], s[step:], out=lo[:-step])
        if step < ww:
            np.minimum(lo[:, step:], s[:, :-step], out=lo[:, step:])
            np.minimum(lo[:, :-step], s[:, step:], out=lo[:, :-step])
    sub = index[r0:r1, c0:c1]  # vue de `index` : l'affectation écrit en place
    sub[lo < s] = OUTLINE
