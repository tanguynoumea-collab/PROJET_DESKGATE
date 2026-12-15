# SPDX-License-Identifier: MIT
"""Sonde de rendu : exécutée par `python -I` dans l'env bim ; imprime un JSON."""

import hashlib
import io
import json
import tempfile
import uuid
from pathlib import Path

import numpy as np
from deskgate_bim import oracle, raster, render, snapshots
from deskgate_bim.bcfdoc import camera_pose
from PIL import Image

FACES = np.array(
    [
        [0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4],
        [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7],
    ],
    dtype=np.int32,
)  # fmt: skip
GUID_T1 = str(uuid.uuid5(uuid.NAMESPACE_URL, "deskgate-test/T1"))
BASE = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=np.float64)


def box(x: float, y: float, z: float, sx: float, sy: float, sz: float):
    low = np.column_stack([BASE * [sx, sy] + [x, y], np.full(4, z)])
    high = np.column_stack([BASE * [sx, sy] + [x, y], np.full(4, z + sz)])
    return np.vstack([low, high]), FACES


def pixels(png: bytes):
    return list(Image.open(io.BytesIO(png)).convert("RGB").getdata())


def is_red(p):
    return p[0] > 150 and p[1] < 110 and p[2] < 110


def is_blue(p):
    return p[2] > 150 and p[0] < 110


RED, BLUE = (229, 57, 53, 255), (30, 136, 229, 255)
ZB = "zbuffer"
COLORS = {"a": "FFE53935", "b": "FF1E88E5"}
GA, GB = "0AAAAAAAAAAAAAAAAAAAAA", "0BBBBBBBBBBBBBBBBBBBBB"


def sample_oracle(camera, size, meshes):
    """Compare z-buffer et peintre à l'oracle sur au moins 2 000 pixels d'objet."""
    opaque = [(RED, meshes[0][1]), (BLUE, meshes[1][1])]
    frame_z, _ = render.render_frame(camera, opaque, size, engine=ZB, winners=True)
    frame_p, _ = render.render_frame(camera, opaque, size, engine="painter")
    side_z, side_p = raster.sides(frame_z.index), raster.sides(frame_p.index)
    w, h = size
    gy, gx = np.mgrid[0:h:2, 0:w:2]
    grid = np.column_stack([gx.ravel(), gy.ravel()])
    seen = grid[oracle.cast(camera, size, meshes, grid).side > 0]
    mine = np.argwhere(side_z > 0)[:, ::-1]
    lin = np.union1d(seen[:, 1] * w + seen[:, 0], mine[:, 1] * w + mine[:, 0])
    if len(lin) > 2000:
        lin = np.sort(np.random.default_rng(9).choice(lin, 2000, replace=False))
    py, px = lin // w, lin % w
    hits = oracle.cast(camera, size, meshes, np.column_stack([px, py]))
    thin_won = np.isin(frame_z.winner[py, px], frame_z.thin_ids)
    return {
        "zbuffer": oracle.compare(side_z[py, px], hits, exclude=thin_won),
        "painter": oracle.compare(side_p[py, px], hits, exclude=thin_won),
    }


class Stats:
    def __init__(self):
        self.keys = {}

    def add(self, counter, seconds):
        self.keys[counter] = self.keys.get(counter, 0.0) + seconds

    def count(self, counter, n=1):
        self.keys[counter] = self.keys.get(counter, 0) + n


def main() -> None:
    A, B = box(0, 0, 0, 1, 1, 1), box(0.5, 0, 0, 1, 1, 1)
    FLOOR = box(-500, -500, -1.2, 1000, 1000, 0.2)
    cam = camera_pose([0.5, 0.5, 0.5], 1.5)
    opaque = [(RED, A), (BLUE, B)]

    p1 = render.render_view(cam, opaque, engine=ZB)
    p1b = render.render_view(cam, opaque, engine=ZB)
    px1 = pixels(p1)
    floor_cam = {
        "position": [0, 0, 1],
        "direction": [1, 1, -0.5],
        "up": [0, 0, 1],
        "field_of_view": 60.0,
    }
    pf = pixels(render.render_view(floor_cam, [(RED, FLOOR)], engine=ZB))
    try:
        render.render_view(cam, opaque, (0, 0), engine=ZB)
        bad = False
    except ValueError:
        bad = True

    p_rgb = render.render_view(cam, opaque, engine=ZB, png_mode="rgb")
    p_pal = render.render_view(cam, opaque, engine=ZB, png_mode="palette")
    p_pnt = render.render_view(cam, opaque, engine="painter", png_mode="palette")
    pnt_px = pixels(p_pnt)
    gris = sum(1 for p in px1 if p == (64, 64, 64))

    ia = box(0, 0, 0, 1, 1, 1)
    ib = box(0.5, 0.3, 0.2, 1, 0.4, 0.4)
    ocam = camera_pose([0.75, 0.5, 0.5], 1.5)
    oracle_out = sample_oracle(ocam, (1280, 720), [(raster.SIDE_A, ia), (raster.SIDE_B, ib)])

    stats = Stats()
    render.render_view(cam, opaque, engine=ZB, stats=stats)

    errors = {}
    for key, kw in (
        ("engine", {"engine": "opengl"}),
        ("png_mode", {"engine": ZB, "png_mode": "jpeg"}),
    ):
        try:
            render.render_view(cam, opaque, **kw)
            errors[key] = False
        except ValueError:
            errors[key] = True

    TOPIC = {"guid": GUID_T1, "guids_a": [GA], "guids_b": [GB], "camera": cam}
    with tempfile.TemporaryDirectory() as tmp:
        snaps = Path(tmp) / "snaps"
        rel = render.render_topic(TOPIC, {GA: A, GB: B}, snaps, colors=COLORS, engine=ZB)
        same = rel is not None and (snaps / f"{GUID_T1}.png").read_bytes() == p1
        none = render.render_topic(TOPIC, {}, Path(tmp) / "vide", colors=COLORS, engine=ZB)
        none_ok = none is None and not (Path(tmp) / "vide").exists()
        big = Path(tmp) / "gros"
        snapshots.MAX_SNAPSHOT_BYTES = 10
        try:
            render.render_topic(TOPIC, {GA: A, GB: B}, big, colors=COLORS, engine=ZB)
            raised = False
        except snapshots.SnapshotTooLarge:
            raised = True
        big_file = big.exists() and any(big.iterdir())
    print(
        json.dumps(
            {
                "sig": p1[:8].hex(),
                "size": list(Image.open(io.BytesIO(p1)).size),
                "red": sum(map(is_red, px1)),
                "blue": sum(map(is_blue, px1)),
                "floor_ratio": sum(1 for p in pf if p != (255, 255, 255)) / len(pf),
                "sha_1": hashlib.sha256(p1).hexdigest(),
                "sha_1_bis": hashlib.sha256(p1b).hexdigest(),
                "bad_size_error": bad,
                "topic_rel": rel,
                "topic_guid": GUID_T1,
                "topic_same_bytes": same,
                "topic_none": none_ok,
                "topic_too_large_raised": raised,
                "topic_too_large_file": big_file,
                "mode_defaut": Image.open(io.BytesIO(p1)).mode,
                "mode_rgb": Image.open(io.BytesIO(p_rgb)).mode,
                "pixels_egaux_rgb_palette": pixels(p_rgb) == px1 and pixels(p_pal) == px1,
                "peintre": {
                    "mode": Image.open(io.BytesIO(p_pnt)).mode,
                    "size": list(Image.open(io.BytesIO(p_pnt)).size),
                    "red": sum(map(is_red, pnt_px)),
                    "blue": sum(map(is_blue, pnt_px)),
                },
                "oracle": oracle_out,
                "contour_gris": gris,
                "compteurs": sorted(stats.keys),
                "images": stats.keys.get("images"),
                "erreurs": errors,
            }
        )
    )


if __name__ == "__main__":
    main()
