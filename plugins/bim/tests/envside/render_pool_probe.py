# SPDX-License-Identifier: MIT
"""Sonde du rendu par lots : exécutée par `python -I` dans l'env bim ; imprime un JSON.

Mode `--job <sortie.json>` : un seul rendu en pool, résultat écrit dans le fichier.
Tout est sous `main()` : les processus `spawn` réimportent ce module.
"""

import hashlib
import json
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Any

import numpy as np
from deskgate_bim import meshstore, renderpool, snapshots
from deskgate_bim.bcfdoc import camera_pose

FACES = np.array(
    [
        [0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4],
        [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7],
    ],
    dtype=np.int32,
)  # fmt: skip
BASE = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=np.float64)
COLORS = {"a": "FFE53935", "b": "FF1E88E5"}
SIZE = (320, 180)
N = 14
SUBJECTS = renderpool.SUBJECTS_FILE


def box(x: float, y: float, z: float, sx: float, sy: float, sz: float) -> tuple[Any, Any]:
    low = np.column_stack([BASE * [sx, sy] + [x, y], np.full(4, z)])
    high = np.column_stack([BASE * [sx, sy] + [x, y], np.full(4, z + sz)])
    return np.vstack([low, high]), FACES


def subject(i: int) -> str:
    """GUID de sujet au format UUID, déterministe (le rendu refuse tout autre nom de PNG)."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"deskgate-test/T{i:02d}"))


def guid(kind: str, i: int) -> str:
    return f"{kind}{i:02d}".ljust(22, kind)


def build(root: Path) -> tuple[list[str], dict[str, dict[str, Any]], Path]:
    """Magasin synthétique de N sujets : une boîte A et une boîte B interpénétrées chacun."""
    store_dir = root / "store"
    writer = meshstore.MeshStoreWriter(store_dir, ifcopenshell_version=None)
    topics: dict[str, dict[str, Any]] = {}
    for i in range(N):
        x = i * 10.0
        writer.add(guid("A", i), *box(x, 0, 0, 1 + 0.1 * i, 1, 1))
        writer.add(guid("B", i), *box(x + 0.5, 0.3, 0.2, 1, 0.5, 0.6 + 0.02 * i))
        name = subject(i)
        topics[name] = {
            "guid": name,
            "guids_a": [guid("A", i)],
            "guids_b": [guid("B", i)],
            "camera": camera_pose([x + 0.75, 0.5, 0.5], 1.5),
        }
    writer.close()
    return [subject(i) for i in range(N)], topics, store_dir


def files(snaps: Path) -> dict[str, str]:
    if not snaps.is_dir():
        return {}
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(snaps.glob("*.png"))}


class Clock:
    """Horloge factice : 0,0 au premier appel, puis 1e18."""

    def __init__(self) -> None:
        self.calls = 0

    def __call__(self) -> float:
        self.calls += 1
        return 0.0 if self.calls == 1 else 1e18


def run_case(
    root: Path,
    name: str,
    order: list[str],
    topics: dict[str, dict[str, Any]],
    store_dir: Path,
    *,
    workers: int,
    meshes: Any,
    **kw: Any,
) -> tuple[renderpool.RenderResult, Path]:
    snaps = root / name / "snaps"
    kw.setdefault("deadline", None)
    result = renderpool.render_subjects(
        order,
        topics,
        meshes,
        store_dir,
        snaps,
        colors=COLORS,
        size=SIZE,
        engine="zbuffer",
        png_mode="palette",
        workers=workers,
        cpu_count=8,
        **kw,
    )
    return result, snaps


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        order, topics, store_dir = build(root)
        store = meshstore.MeshStore(store_dir)
        if len(sys.argv) >= 3 and sys.argv[1] == "--job":
            res, _snaps = run_case(root, "job", order, topics, store_dir, workers=3, meshes=store)
            Path(sys.argv[2]).write_text(
                json.dumps(
                    {
                        "workers": res.workers,
                        "batches": res.batches,
                        "rendered": len(res.outcome.rendered),
                    }
                ),
                encoding="utf-8",
            )
            store.close()
            return

        serie, s_dir = run_case(root, "serie", order, topics, store_dir, workers=1, meshes=store)
        pool, p_dir = run_case(root, "pool", order, topics, store_dir, workers=3, meshes=store)
        pool2, p2_dir = run_case(root, "pool2", order, topics, store_dir, workers=3, meshes=store)
        f_serie, f_pool, f_pool2 = files(s_dir), files(p_dir), files(p2_dir)

        petit, pt_dir = run_case(
            root, "petit", order[:5], topics, store_dir, workers=3, meshes=store
        )
        f_petit = files(pt_dir)

        clock = Clock()
        ech, _e_dir = run_case(
            root, "echeance", order, topics, store_dir, workers=3, meshes=store,
            deadline=1e9, clock=clock,
        )  # fmt: skip
        size_b = renderpool.batch_size(N, 3)

        casse, _c_dir = run_case(
            root, "casse", order, topics, store_dir, workers=3, meshes=store,
            fault="exit_in_worker",
        )  # fmt: skip

        disj, d_dir = run_case(
            root, "disj", order, topics, store_dir, workers=3, meshes=store,
            fault="memory_in_worker",
        )  # fmt: skip

        # Sujets du pool dans le dossier privé : repli, octets, présence pendant le rendu.
        ctrl = root / "controle"
        ctrl.mkdir()
        vus: list[tuple[bool, bool]] = []

        def noter(_i: int, _n: int) -> None:
            vus.append(
                (
                    (root / "prive" / SUBJECTS).exists(),
                    (ctrl / SUBJECTS).exists(),
                )
            )

        prive, pr_dir = run_case(
            root, "prive", order, topics, store_dir, workers=3, meshes=store,
            control_dir=ctrl, progress=noter,
        )  # fmt: skip
        f_prive = files(pr_dir)
        pr_parent = pr_dir.parent

        vide = root / "vide"
        vide.mkdir()
        sans, _ = run_case(root, "sans", order, topics, vide, workers=3, meshes={})
        sans2, s2_dir = run_case(
            root, "sans2", order, topics, store_dir, workers=3, meshes=dict(store)
        )
        store.close()

        def tally(o: snapshots.Outcome) -> dict[str, Any]:
            return {
                "rendered": len(o.rendered),
                "no_geometry": len(o.no_geometry),
                "failed": len(o.failed),
                "over_budget": len(o.over_budget),
            }

        print(
            json.dumps(
                {
                    "octets_egaux": bool(f_serie) and f_serie == f_pool,
                    "n_fichiers": len(f_serie),
                    "workers_serie": serie.workers,
                    "workers_pool": pool.workers,
                    "batches_pool": pool.batches,
                    "sujets_repli": renderpool.subjects_path(p_dir, None)
                    == p_dir.parent / SUBJECTS,
                    "sujets_prive": renderpool.subjects_path(p_dir, ctrl) == ctrl / SUBJECTS,
                    "octets_avec_controle": prive.workers == 3
                    and bool(f_prive)
                    and f_prive == f_pool,
                    "sujets_pendant": {
                        "appels": len(vus),
                        "dans_images_parent": any(a for a, _ in vus),
                        "dans_prive": any(b for _, b in vus),
                    },
                    "sujets_apres": {
                        "parent": (pr_parent / SUBJECTS).exists(),
                        "prive": (ctrl / SUBJECTS).exists(),
                    },
                    "deux_executions": bool(f_pool) and f_pool == f_pool2 and pool2.workers == 3,
                    "petit_job": {
                        "workers": petit.workers,
                        "octets_egaux": len(f_petit) == 5
                        and all(f_petit[k] == f_pool[k] for k in f_petit),
                    },
                    "echeance": {
                        "rendered": len(ech.outcome.rendered),
                        "batch_size": size_b,
                        "over_budget": ech.outcome.over_budget,
                        "attendu": order[size_b:],
                        "tally": tally(ech.outcome),
                        "clock_calls": clock.calls,
                    },
                    "pool_casse": {
                        "pool_broken": casse.pool_broken,
                        "first_reason": casse.outcome.failed.get(order[0]),
                        "reason_pool": renderpool.REASON_POOL,
                        "tally": tally(casse.outcome),
                    },
                    "disjoncteur": {
                        "breaker": disj.outcome.breaker,
                        "memoire": [
                            g
                            for g, r in disj.outcome.failed.items()
                            if r == snapshots.REASON_MEMORY
                        ],
                        "disjoncteur": [
                            g
                            for g, r in disj.outcome.failed.items()
                            if r == snapshots.REASON_BREAKER
                        ],
                        "premiers": order[:3],
                        "restants": order[3:],
                        "png_restants": len(files(d_dir)),
                        "tally": tally(disj.outcome),
                    },
                    "sans_manifeste": {
                        "workers": sans.workers,
                        "batches": sans.batches,
                        "pool_broken": sans.pool_broken,
                        "no_geometry": len(sans.outcome.no_geometry),
                        "dict_workers": sans2.workers,
                        "dict_octets_egaux": files(s2_dir) == f_serie,
                    },
                    "resolve": [
                        renderpool.resolve_workers(8, 24),
                        renderpool.resolve_workers(8, 4),
                        renderpool.resolve_workers(8, 1),
                        renderpool.resolve_workers(1, 24),
                    ],
                    "resolve_share": [
                        renderpool.resolve_workers(12, 24, share=None),
                        renderpool.resolve_workers(12, 24, share=24),
                        renderpool.resolve_workers(12, 24, share=12),
                        renderpool.resolve_workers(12, 24, share=6),
                        renderpool.resolve_workers(1, 24, share=6),
                        renderpool.resolve_workers(8, 4, share=1),
                    ],
                    "cpu_share": [
                        renderpool.cpu_share({"DESKGATE_CPU_SHARE": "6"}),
                        renderpool.cpu_share({}),
                        renderpool.cpu_share({"DESKGATE_CPU_SHARE": "x"}),
                        renderpool.cpu_share({"DESKGATE_CPU_SHARE": "0"}),
                        renderpool.cpu_share({"DESKGATE_CPU_SHARE": "-3"}),
                    ],
                    "lots": [
                        renderpool.batch_size(1114, 8),
                        renderpool.batch_size(20, 8),
                        renderpool.make_batches(["a", "b", "c", "d", "e"], 2),
                    ],
                }
            )
        )


if __name__ == "__main__":
    main()
