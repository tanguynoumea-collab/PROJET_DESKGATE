# SPDX-License-Identifier: MIT
"""Sonde du rastériseur : exécutée par `python -I` dans l'env bim ; imprime un JSON."""

import json
import math

import numpy as np
from deskgate_bim import oracle, raster
from deskgate_bim.bcfdoc import camera_pose

FACES = np.array(
    [
        [0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4],
        [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7],
    ],
    dtype=np.int32,
)  # fmt: skip
BASE = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=np.float64)
SIZE = (800, 450)
SIZES = [(800, 450), (1600, 900), (3200, 1800)]
A, B = raster.SIDE_A, raster.SIDE_B


def box(x, y, z, sx, sy, sz):
    low = np.column_stack([BASE * [sx, sy] + [x, y], np.full(4, z)])
    high = np.column_stack([BASE * [sx, sy] + [x, y], np.full(4, z + sz)])
    return np.vstack([low, high]), FACES


def merge(parts):
    verts, faces, offset = [], [], 0
    for v, f in parts:
        verts.append(v)
        faces.append(f + offset)
        offset += len(v)
    return np.vstack(verts), np.vstack(faces).astype(np.int32)


def render(camera, meshes, size, *, cull=True, thin=True, block=None, buffers=None, winners=False):
    cam = raster.camera_from(camera, size)
    prep = raster.prepare(meshes, cam, cull=cull)
    kw = {} if block is None else {"block": block}
    frame = raster.zbuffer(prep, cam, buffers, thin=thin, winners=winners, **kw)
    return prep, frame


def scenes():
    out = {}
    cam = camera_pose([0.75, 0.7, 0.65], 1.5)
    base = [(A, box(0, 0, 0, 1, 1, 1)), (B, box(0.5, 0.4, 0.3, 1, 1, 1))]
    out["boites"] = (cam, base)
    c = raster.camera_from(cam, SIZE)
    target = np.array([0.75, 0.7, 0.65])
    far = target + 50.0 * c.r - 0.5
    out["hors_champ"] = (cam, [base[0], (B, box(*far, 1, 1, 1))])
    behind = c.pos - 10.0 * c.d - 0.5
    out["derriere"] = (cam, [base[0], (B, box(*behind, 1, 1, 1))])
    floor_cam = {
        "position": [0, 0, 1],
        "direction": [1, 1, -0.5],
        "up": [0, 0, 1],
        "field_of_view": 60.0,
    }
    out["plan_proche"] = (
        floor_cam,
        [(A, box(-500, -500, -1.2, 1000, 1000, 0.2)), (B, box(2.5, 2.5, -1.0, 1, 1, 1))],
    )
    out["dalle"] = (
        camera_pose([0.0, 0.0, 0.15], 3.0),
        [(A, box(-3, -3, 0, 6, 6, 0.3)), (B, box(-0.2, -0.2, -1, 0.4, 0.4, 2))],
    )
    out["coplanaires"] = (
        camera_pose([0.75, 0.75, 1.0], 1.5, direction=[0.15, 0.1, -1.0]),
        [(A, box(0, 0, 0, 1, 1, 1)), (B, box(0.5, 0.5, 0.4, 1, 1, 0.6))],
    )
    return out


def object_pixels(frame):
    return raster.sides(frame.index) > 0


def oracle_scene(camera, meshes):
    """Compare le z-buffer à l'oracle sur >= 2 000 pixels ; agrandit l'image si besoin."""
    for size in SIZES:
        _, frame = render(camera, meshes, size, winners=True)
        side = raster.sides(frame.index)
        width, height = size
        gy, gx = np.mgrid[0:height:2, 0:width:2]
        grid = np.column_stack([gx.ravel(), gy.ravel()])
        grid_hits = oracle.cast(camera, size, meshes, grid)
        seen = grid[grid_hits.side > 0]
        mine = np.argwhere(side > 0)[:, ::-1]
        lin = np.union1d(seen[:, 1] * width + seen[:, 0], mine[:, 1] * width + mine[:, 0])
        if len(lin) >= 2000:
            break
    if len(lin) > 2000:
        lin = np.sort(np.random.default_rng(9).choice(lin, 2000, replace=False))
    py, px = lin // width, lin % width
    hits = oracle.cast(camera, size, meshes, np.column_stack([px, py]))
    thin_won = np.isin(frame.winner[py, px], frame.thin_ids)
    return oracle.compare(side[py, px], hits, exclude=thin_won)


def coplanar_check(camera, meshes):
    _, frame = render(camera, meshes, SIZE)
    side = raster.sides(frame.index)
    ys, xs = np.nonzero(side > 0)
    hits = oracle.cast(camera, SIZE, meshes, np.column_stack([xs, ys]))
    same = np.isfinite(hits.t_a) & np.isfinite(hits.t_b) & (np.abs(hits.t_a - hits.t_b) < 1e-6)
    return {"pixels": int(same.sum()), "cote_a": int((side[ys, xs][same] == 1).sum())}


def thin_network():
    cam_dict = {
        "position": [0, 0, 0],
        "direction": [1, 0, 0],
        "up": [0, 0, 1],
        "field_of_view": 60.0,
    }
    width, height = SIZE
    cam = raster.camera_from(cam_dict, SIZE)
    columns = [100, 200, 300, 400, 500]
    depth, half = 80.0, 5.0
    parts, expected = [], []
    for k in columns:
        xc = ((k + 0.25) * 2 / width - 1.0) * cam.aspect * depth / cam.f
        centre = cam.pos + xc * cam.r + depth * cam.d
        parts.append(box(centre[0] - 0.005, centre[1] - 0.005, -half, 0.01, 0.01, 2 * half))
        top = (1.0 - cam.f * half / depth) * height / 2
        bottom = (1.0 + cam.f * half / depth) * height / 2
        expected.append(int(math.floor(bottom) - math.floor(top) + 1))
    meshes = [(A, merge(parts))]
    _, frame = render(cam_dict, meshes, SIZE)
    _, bare = render(cam_dict, meshes, SIZE, thin=False)
    side = raster.sides(frame.index) > 0
    touched = [int(side[:, k - 1 : k + 2].any(axis=1).sum()) for k in columns]
    return {
        "attendu": expected,
        "touche": touched,
        "sans_regle_pixels": int((raster.sides(bare.index) > 0).sum()),
    }


def outline_cases():
    strip1 = np.tile(np.array([0, 0, 5, 5, 5, 70, 70, 70, 0, 0], dtype=np.uint8), (4, 1))
    strip2 = np.tile(
        np.array([0, 0, 0, 5, 5, 5, 5, 70, 70, 70, 70, 0, 0, 0], dtype=np.uint8), (4, 1)
    )
    vertical = np.ascontiguousarray(strip2.T)
    raster.apply_outline(strip1, 1)
    raster.apply_outline(strip2, 2)
    raster.apply_outline(vertical, 2)
    return {
        "largeur_1": strip1[0].tolist(),
        "largeur_2": strip2[0].tolist(),
        "vertical_2": vertical.T[0].tolist(),
    }


def main() -> None:
    sc = scenes()
    invariance, culled, pixels = {}, {}, {}
    for name in ("hors_champ", "plan_proche", "derriere", "boites"):
        camera, meshes = sc[name]
        prep, frame = render(camera, meshes, SIZE, cull=True)
        prep0, frame0 = render(camera, meshes, SIZE, cull=False)
        invariance[name] = bool(np.array_equal(frame.index, frame0.index))
        pixels[name] = int(object_pixels(frame).sum())
        culled[name] = {
            "objets": prep.objects_culled,
            "triangles": prep.triangles_culled,
            "objets_sans": prep0.objects_culled,
        }

    results = {name: oracle_scene(*sc[name]) for name in ("boites", "dalle", "coplanaires")}

    camera, meshes = sc["dalle"]
    rng = np.random.default_rng(1)
    noisy = [
        (side, (verts + rng.normal(0.0, 1e-7, verts.shape), faces))
        for side, (verts, faces) in meshes
    ]
    _, clean = render(camera, meshes, SIZE)
    _, dirty = render(camera, noisy, SIZE)
    noise = {
        "pixels_objet": int(object_pixels(clean).sum()),
        "changes": int((clean.index != dirty.index).sum()),
    }

    blocks = True
    for name in ("boites", "dalle", "plan_proche"):
        camera, meshes = sc[name]
        _, big = render(camera, meshes, SIZE, block=65_536)
        _, small = render(camera, meshes, SIZE, block=1_000)
        blocks = blocks and bool(np.array_equal(big.index, small.index))

    camera, meshes = sc["boites"]
    shared = raster.Buffers()
    buffers_ok = True
    for size in (SIZE, (3840, 2160), SIZE):
        _, reused = render(camera, meshes, size, buffers=shared)
        _, fresh = render(camera, meshes, size, buffers=raster.Buffers())
        buffers_ok = buffers_ok and reused.index.tobytes() == fresh.index.tobytes()

    print(
        json.dumps(
            {
                "invariance": invariance,
                "pixels": pixels,
                "culled": culled,
                "reseau_fin": thin_network(),
                "oracle": results,
                "coplanaires": coplanar_check(*sc["coplanaires"]),
                "bruit": noise,
                "blocs": blocks,
                "tampons": buffers_ok,
                "palette": raster.palette((229, 57, 53), (30, 136, 229)),
                "contour": {
                    **outline_cases(),
                    "largeurs": [raster.outline_width(n) for n in (3840, 1920, 800)],
                },
            }
        )
    )


if __name__ == "__main__":
    main()
