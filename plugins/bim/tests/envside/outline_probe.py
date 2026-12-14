# SPDX-License-Identifier: MIT
"""Sonde du contour : exécutée par `python -I` dans l'env bim ; imprime un JSON."""

import json
import time

import numpy as np
from deskgate_bim import raster


# Règle d'origine (avant le quick 261214-wex), gardée comme référence.
def reference_sides(index: np.ndarray) -> np.ndarray:
    out = np.zeros(index.shape, dtype=np.uint8)
    out[(index >= raster.A_BASE) & (index < raster.B_BASE)] = raster.SIDE_A
    out[(index >= raster.B_BASE) & (index < raster.OUTLINE)] = raster.SIDE_B
    return out


def reference_outline(index: np.ndarray, width: int) -> None:
    side = reference_sides(index)
    mark = np.zeros(index.shape, dtype=bool)
    h, w = side.shape
    for step in range(1, width + 1):
        for axis, size in ((0, h), (1, w)):
            if step >= size:
                continue
            cur_lo = [slice(None), slice(None)]
            nb_lo = [slice(None), slice(None)]
            cur_lo[axis], nb_lo[axis] = slice(step, None), slice(None, size - step)
            cur_hi = [slice(None), slice(None)]
            nb_hi = [slice(None), slice(None)]
            cur_hi[axis], nb_hi[axis] = slice(None, size - step), slice(step, None)
            for cur, nb in ((tuple(cur_lo), tuple(nb_lo)), (tuple(cur_hi), tuple(nb_hi))):
                p, q = side[cur], side[nb]
                edge = (p != 0) & (q != p) & ((q == 0) | (q < p))
                mark[cur] |= edge
    index[mark] = raster.OUTLINE


def blocks_image(rng, h, w):
    img = np.zeros((h, w), dtype=np.uint8)
    for _ in range(int(rng.integers(1, 9))):
        r0, c0 = int(rng.integers(-10, h)), int(rng.integers(-10, w))
        r1, c1 = r0 + int(rng.integers(1, h + 10)), c0 + int(rng.integers(1, w + 10))
        r0, c0 = max(r0, 0), max(c0, 0)
        if r1 <= r0 or c1 <= c0:
            continue
        lo, hi = (1, 65) if rng.random() < 0.5 else (65, 129)
        shape = (min(r1, h) - r0, min(c1, w) - c0)
        if rng.random() < 0.5:
            img[r0:r1, c0:c1] = int(rng.integers(lo, hi))
        else:
            img[r0:r1, c0:c1] = rng.integers(lo, hi, size=shape, dtype=np.uint8)
    return img


def cases():
    """Liste de (nom, fabrique d'entrée, width). La fabrique renvoie une entrée neuve."""
    out = []
    rng = np.random.default_rng(2612)

    def fixed(name, arr, width):
        out.append((name, lambda a=arr: a.copy(), width))

    for w in (1, 2, 3):
        fixed(f"vide_{w}", np.zeros((50, 40), dtype=np.uint8), w)
    fixed("un_pixel_a", np.full((1, 1), 5, dtype=np.uint8), 1)
    fixed("un_pixel_b", np.full((1, 1), 70, dtype=np.uint8), 1)
    seg = np.zeros(37, dtype=np.uint8)
    seg[5:12] = 5
    seg[12:20] = 70
    seg[25:30] = 70
    seg[30:34] = 5
    for w in (1, 2, 3):
        fixed(f"ligne_{w}", seg.reshape(1, 37), w)
        fixed(f"colonne_{w}", seg.reshape(37, 1), w)
    two = np.zeros((2, 5), dtype=np.uint8)
    two[0, 1:3] = 5
    two[1, 2:4] = 70
    fixed("plus_large_que_haut", two, 3)
    fixed("plein_a", np.full((3, 3), 9, dtype=np.uint8), 1)
    fixed("plein_b", np.full((20, 30), 100, dtype=np.uint8), 2)
    checker = np.indices((16, 16)).sum(axis=0) % 2
    fixed("damier", np.where(checker == 0, 5, 70).astype(np.uint8), 1)
    fixed("damier_2", np.where(checker == 0, 5, 70).astype(np.uint8), 2)
    edges = np.zeros((30, 40), dtype=np.uint8)
    edges[:4, :6] = 5
    edges[-4:, -6:] = 70
    edges[:5, -7:] = 70
    edges[-5:, :7] = 5
    for w in (1, 2, 3):
        fixed(f"bords_{w}", edges, w)
    # Les trois bandes de la sonde du rastériseur, recréées ici (entrées, pas sorties).
    strip1 = np.tile(np.array([0, 0, 5, 5, 5, 70, 70, 70, 0, 0], dtype=np.uint8), (4, 1))
    strip2 = np.tile(
        np.array([0, 0, 0, 5, 5, 5, 5, 70, 70, 70, 70, 0, 0, 0], dtype=np.uint8), (4, 1)
    )
    fixed("bande_1", strip1, 1)
    fixed("bande_2", strip2, 2)
    fixed("bande_verticale", np.ascontiguousarray(strip2.T), 2)

    for i in range(250):
        h, w = int(rng.integers(1, 97)), int(rng.integers(1, 97))
        width = int(rng.choice([1, 2, 3, 4])) if i % 10 == 0 else int(rng.choice([1, 2, 3]))
        fixed(f"blocs_{i}", blocks_image(rng, h, w), width)
    for i in range(40):
        h, w = int(rng.integers(1, 64)), int(rng.integers(1, 64))
        pool = np.concatenate([[0], np.arange(1, 129)]).astype(np.uint8)
        fixed(f"bruit_{i}", rng.choice(pool, size=(h, w)), int(rng.choice([1, 2, 3])))
    for i in range(12):
        h, w = int(rng.integers(1, 64)), int(rng.integers(1, 64))
        fixed(
            f"bruit_256_{i}",
            rng.integers(0, 256, size=(h, w), dtype=np.uint8),
            int(rng.choice([1, 2])),
        )
    return out


def equivalence():
    total, same, first_bad, marked = 0, 0, None, 0
    for name, make, width in cases():
        ref = make()
        before = ref.copy()
        reference_outline(ref, width)
        new = make()
        ret = raster.apply_outline(new, width)
        ok = ret is None and np.array_equal(ref, new) and ref.tobytes() == new.tobytes()
        marked += int(((ref == raster.OUTLINE) & (before != raster.OUTLINE)).sum())
        total += 1
        same += int(ok)
        if not ok and first_bad is None:
            first_bad = name

    # Vues non contiguës : transposée (ordre Fortran) et tranche d'un tableau plus grand.
    rng = np.random.default_rng(31)
    big0 = blocks_image(rng, 60, 70)
    for name, view, width in (
        ("transposee", lambda b: b.T, 2),
        ("tranche", lambda b: b[3:-3, 5:-5], 2),
    ):
        ref_view = np.ascontiguousarray(view(big0.copy()))
        reference_outline(ref_view, width)
        new_big = big0.copy()
        v = view(new_big)
        raster.apply_outline(v, width)
        ok = np.array_equal(ref_view, np.ascontiguousarray(v))
        if name == "tranche":
            mask = np.ones(big0.shape, dtype=bool)
            mask[3:-3, 5:-5] = False
            ok = ok and np.array_equal(new_big[mask], big0[mask])
        total += 1
        same += int(ok)
        marked += 1
        if not ok and first_bad is None:
            first_bad = name
    return {
        "cas": total,
        "identiques": same == total,
        "premier_ecart": first_bad,
        "pixels_marques": marked,
    }


def sides_check():
    v = np.arange(256, dtype=np.uint8).reshape(16, 16)
    got = raster.sides(v)
    return {"identiques": bool(np.array_equal(got, reference_sides(v))), "dtype": str(got.dtype)}


def synthetic():
    rng = np.random.default_rng(7)
    img = np.zeros((2160, 3840), dtype=np.uint8)
    for _ in range(60):
        r0, c0 = int(rng.integers(300, 1700)), int(rng.integers(500, 3000))
        r1, c1 = r0 + int(rng.integers(40, 400)), c0 + int(rng.integers(40, 700))
        lo, hi = (1, 65) if rng.random() < 0.5 else (65, 129)
        img[r0:r1, c0:c1] = rng.integers(lo, hi, size=(r1 - r0, c1 - c0), dtype=np.uint8)
    return img


def chrono():
    base = synthetic()
    width = raster.outline_width(3840)
    old_t, new_t = [], []
    for _ in range(5):
        a = base.copy()
        t = time.perf_counter()
        reference_outline(a, width)
        old_t.append(time.perf_counter() - t)
        b = base.copy()
        t = time.perf_counter()
        raster.apply_outline(b, width)
        new_t.append(time.perf_counter() - t)
    return {
        "identiques": bool(a.tobytes() == b.tobytes()),
        "ancien_ms": round(1000 * sum(old_t) / 5, 1),
        "nouveau_ms": round(1000 * sum(new_t) / 5, 1),
    }


def main() -> None:
    print(json.dumps({"equivalence": equivalence(), "cotes": sides_check(), "chrono": chrono()}))


if __name__ == "__main__":
    main()
