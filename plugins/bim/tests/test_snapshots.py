# SPDX-License-Identifier: MIT
"""Garde-fous des images BCF (snapshots.py) : logique pure, horloge et rendu injectés."""

from __future__ import annotations

import ast
import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

pytestmark = pytest.mark.unit

SRC = Path(__file__).resolve().parents[1] / "src" / "deskgate_bim" / "snapshots.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("dg_snapshots", SRC)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["dg_snapshots"] = mod
    spec.loader.exec_module(mod)
    return mod


m = _load()


def grp(gid: str, distances: list[float]) -> dict[str, Any]:
    return {"id": gid, "clashes": [{"distance": d} for d in distances]}


class Clock:
    """Horloge factice : chaque lecture avance de `step`."""

    def __init__(self, step: float = 1.0) -> None:
        self.t = 0.0
        self.step = step

    def __call__(self) -> float:
        v = self.t
        self.t += self.step
        return v


def no_collect_counter() -> tuple[list[int], Any]:
    calls: list[int] = []
    return calls, lambda: calls.append(1)


# --- Tâche 1 : priorité, plafond, taille -------------------------------------------------------


def test_severite_hard() -> None:
    assert m.severity(grp("a", [0.01, 0.3]), "hard", 0.002) == 0.3


def test_severite_clearance() -> None:
    assert m.severity(grp("a", [0.0, 0.04]), "clearance", 0.05) == 0.05


def test_severite_groupe_vide() -> None:
    assert m.severity({"id": "a", "clashes": []}, "hard", 0.0) == 0.0


def test_priorite_penetration_puis_guid() -> None:
    groups = [grp("b", [0.2]), grp("a", [0.2]), grp("c", [0.5])]
    assert m.priority(groups, "hard", 0.002) == ["c", "a", "b"]


def test_priorite_clearance_violation_decroissante() -> None:
    groups = [grp("a", [0.04]), grp("b", [0.01])]
    assert m.priority(groups, "clearance", 0.05) == ["b", "a"]


def test_priorite_stable() -> None:
    groups = [grp("b", [0.2]), grp("a", [0.2]), grp("c", [0.5])]
    assert m.priority(groups, "hard", 0.0) == m.priority(groups[::-1], "hard", 0.0)


def test_plafond_n_premiers() -> None:
    assert m.select(["c", "a", "b"], 2) == (["c", "a"], ["b"])
    order = ["c", "a", "b"]
    assert m.select(order, None) == (order, [])


def test_png_trop_gros() -> None:
    with pytest.raises(m.SnapshotTooLarge):
        m.check_png(b"x" * (m.MAX_SNAPSHOT_BYTES + 1))
    data = b"x" * m.MAX_SNAPSHOT_BYTES
    assert m.check_png(data) == data


def test_snapshots_stdlib_seule() -> None:
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    mods: set[str] = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods.update(a.name for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module:
            mods.add(n.module)
    assert mods <= {
        "__future__",
        "gc",
        "os",
        "re",
        "pathlib",
        "time",
        "collections",
        "collections.abc",
        "dataclasses",
        "typing",
    }


# --- Tâche 2 : préparation par lots ------------------------------------------------------------


def test_lots_ordre_de_priorite_et_dedoublonnes() -> None:
    elements = {"t1": ["e1", "e2"], "t2": ["e2", "e3"], "t3": ["e4"]}
    assert m.batches(["t1", "t2", "t3"], elements, 2) == [
        (["t1"], ["e1", "e2"]),
        (["t2", "t3"], ["e3", "e4"]),
    ]


def test_preparation_budget() -> None:
    elements = {"t1": ["e1"], "t2": ["e2"], "t3": ["e3"]}
    calls: list[set[str]] = []

    def hb(guids: set[str]) -> dict[str, Any]:
        calls.append(guids)
        return {g: "mesh" for g in guids}

    h = m.harvest_ordered(
        ["t1", "t2", "t3"], elements, hb, deadline=1.5, clock=Clock(1.0), batch_size=1
    )
    assert len(calls) == 2  # horloge 0 et 1 < 1.5 ; 2 >= 1.5
    assert h.over_budget == ["t3"]


def test_preparation_budget_premier_lot_seul() -> None:
    elements = {"t1": ["e1"], "t2": ["e2"], "t3": ["e3"]}
    calls: list[set[str]] = []

    def hb(guids: set[str]) -> dict[str, Any]:
        calls.append(guids)
        return {g: "mesh" for g in guids}

    h = m.harvest_ordered(
        ["t1", "t2", "t3"], elements, hb, deadline=0.5, clock=Clock(1.0), batch_size=1
    )
    assert len(calls) == 1
    assert h.over_budget == ["t2", "t3"]


def test_preparation_memoire() -> None:
    elements = {"t1": ["e1"], "t2": ["e2"]}
    collected, collect = no_collect_counter()

    def hb(guids: set[str]) -> dict[str, Any]:
        if "e1" in guids:
            raise MemoryError
        return {g: "mesh" for g in guids}

    h = m.harvest_ordered(["t1", "t2"], elements, hb, deadline=None, batch_size=1, collect=collect)
    assert h.failed == {"t1": m.REASON_MEMORY}
    assert collected and "e2" in h.meshes


def test_preparation_erreur() -> None:
    elements = {f"t{i}": [f"e{i}"] for i in range(5)}
    seq = iter([MemoryError, MemoryError, RuntimeError, MemoryError, MemoryError])

    def hb(guids: set[str]) -> dict[str, Any]:
        raise next(seq)

    h = m.harvest_ordered(
        list(elements), elements, hb, deadline=None, batch_size=1, collect=lambda: None
    )
    assert h.failed["t2"] == "préparation : RuntimeError"
    assert h.breaker is False  # le compteur est remis à zéro par l'erreur


def test_preparation_disjoncteur() -> None:
    elements = {f"t{i}": [f"e{i}"] for i in range(5)}
    calls: list[int] = []

    def hb(guids: set[str]) -> dict[str, Any]:
        calls.append(1)
        raise MemoryError

    h = m.harvest_ordered(
        list(elements), elements, hb, deadline=None, batch_size=1, collect=lambda: None
    )
    assert h.breaker is True and len(calls) == 3
    assert h.failed["t0"] == m.REASON_MEMORY
    assert h.failed["t3"] == m.REASON_BREAKER and h.failed["t4"] == m.REASON_BREAKER


def test_element_partage_lot_en_echec() -> None:
    elements = {"t1": ["e1", "e2"], "t2": ["e2", "e3"]}

    def hb(guids: set[str]) -> dict[str, Any]:
        if "e1" in guids:
            raise MemoryError
        return {g: "mesh" for g in guids}

    h = m.harvest_ordered(
        ["t1", "t2"], elements, hb, deadline=None, batch_size=2, collect=lambda: None
    )
    assert {"e1", "e2"} <= set(h.failed_elements)
    assert h.failed == {"t1": m.REASON_MEMORY, "t2": m.REASON_MEMORY}


def test_geometrie_incomplete() -> None:
    elements = {"t1": ["e1", "e2"], "t2": ["e3"]}
    h = m.harvest_ordered(
        ["t1", "t2"], elements, lambda g: {"e1": "mesh"}, deadline=None, batch_size=10
    )
    assert h.failed == {"t1": m.REASON_INCOMPLETE}
    assert "t2" not in h.failed  # aucun maillage : cas sans géométrie


# --- Tâche 2 : rendu sous échéance -------------------------------------------------------------


def test_budget_horloge_injectee() -> None:
    order = ["a", "b", "c", "d"]
    out = m.render_all(order, lambda g: f"{g}.png", deadline=1.5, clock=Clock(1.0))
    assert list(out.rendered) == ["a", "b"]
    assert out.over_budget == ["c", "d"]
    out = m.render_all(order, lambda g: f"{g}.png", deadline=None)
    assert list(out.rendered) == order and out.over_budget == []


def test_sans_depassement_deterministe() -> None:
    order = ["a", "b", "c"]
    one = m.render_all(order, lambda g: f"{g}.png", deadline=None)
    two = m.render_all(order, lambda g: f"{g}.png", deadline=None)
    assert one == two


def test_memoire_non_fatale() -> None:
    collected, collect = no_collect_counter()

    def render(g: str) -> str | None:
        if g == "b":
            raise MemoryError
        return f"{g}.png"

    out = m.render_all(["a", "b", "c"], render, deadline=None, collect=collect)
    assert out.failed == {"b": m.REASON_MEMORY}
    assert list(out.rendered) == ["a", "c"] and collected


def test_disjoncteur_trois_memoire() -> None:
    calls: list[str] = []

    def render(g: str) -> str | None:
        calls.append(g)
        raise MemoryError

    out = m.render_all(list("abcde"), render, deadline=None, collect=lambda: None)
    assert out.breaker is True and calls == ["a", "b", "c"]
    assert out.failed["d"] == m.REASON_BREAKER and out.failed["e"] == m.REASON_BREAKER


def test_erreur_quelconque_non_fatale() -> None:
    seq = iter([MemoryError, ValueError, MemoryError, MemoryError])

    def render(g: str) -> str | None:
        raise next(seq)

    out = m.render_all(list("abcd"), render, deadline=None, collect=lambda: None)
    assert out.failed["b"] == "ValueError"
    assert out.breaker is False


def test_image_trop_grosse() -> None:
    def render(g: str) -> str | None:
        raise m.SnapshotTooLarge

    out = m.render_all(["a"], render, deadline=None)
    assert out.failed == {"a": m.REASON_TOO_LARGE}


def test_sans_geometrie() -> None:
    out = m.render_all(["a", "b"], lambda g: None if g == "a" else "b.png", deadline=None)
    assert out.no_geometry == ["a"] and list(out.rendered) == ["b"]


def test_progression() -> None:
    seen: list[tuple[int, int]] = []
    m.render_all(
        ["a", "b", "c"], lambda g: "x.png", deadline=None, progress=lambda i, n: seen.append((i, n))
    )
    assert seen == [(1, 3), (2, 3), (3, 3)]


def _scenario() -> tuple[list[str], Any, Any]:
    harvest = m.Harvest(failed={"h1": "mémoire"}, over_budget=["o1"])
    outcome = m.Outcome(
        rendered={"r1": "r1.png", "r2": "r2.png"},
        no_geometry=["n1"],
        failed={"f1": "ValueError"},
        over_budget=["o2", "o3"],
    )
    return ["c1", "c2"], harvest, outcome


def test_comptes_invariant() -> None:
    capped, harvest, outcome = _scenario()
    c = m.counts(10, capped, harvest, outcome)
    assert c == {
        "requested": 10,
        "rendered": 2,
        "no_geometry": 1,
        "failed": 2,
        "capped": 2,
        "over_budget": 3,
    }
    assert c["requested"] == sum(v for k, v in c.items() if k != "requested")


def test_rapport_sujets_ignores() -> None:
    capped, harvest, outcome = _scenario()
    rep = m.skipped_report(capped, harvest, outcome)
    assert rep == {
        "schema": 1,
        "capped": ["c1", "c2"],
        "over_budget": ["o1", "o2", "o3"],
        "no_geometry": ["n1"],
        "failed": [{"guid": "h1", "reason": "mémoire"}, {"guid": "f1", "reason": "ValueError"}],
    }
    assert m.dominant_reason({"a": "mémoire", "b": "ValueError", "c": "mémoire"}) == "mémoire"
    assert m.dominant_reason({"a": "z", "b": "y"}) == "y"
    assert m.dominant_reason({}) is None


# --- Plan 08-03 : lots croissants et échéance au milieu d'un lot -------------------------------


def _own(n: int) -> tuple[list[str], dict[str, list[str]]]:
    order = [f"t{i}" for i in range(n)]
    return order, {t: [f"e{i}"] for i, t in enumerate(order)}


def test_lots_croissants() -> None:
    order, elements = _own(10)
    lots = m.batches(order, elements, size=1, growth=2)
    assert [len(g) for _, g in lots] == [1, 2, 4, 3]
    assert [s for subjects, _ in lots for s in subjects] == order


def test_lots_croissants_dedoublonnes() -> None:
    order = ["t0", "t1", "t2", "t3"]
    elements = {"t0": ["e0", "e1"], "t1": ["e1", "e2"], "t2": ["e2", "e0"], "t3": ["e3"]}
    lots = m.batches(order, elements, size=1, growth=2)
    flat = [g for _, guids in lots for g in guids]
    assert sorted(flat) == ["e0", "e1", "e2", "e3"]
    assert len(flat) == len(set(flat))


def test_lots_growth_1_inchange() -> None:
    order, elements = _own(7)
    assert m.batches(order, elements, size=2, growth=1) == m.batches(order, elements, size=2)


def test_preparation_lots_croissants() -> None:
    order, elements = _own(10)
    sizes: list[int] = []

    def hb(guids: set[str]) -> dict[str, Any]:
        sizes.append(len(guids))
        return {g: "mesh" for g in guids}

    h = m.harvest_ordered(order, elements, hb, deadline=None, batch_size=1, growth=2)
    assert sizes == [1, 2, 4, 3]
    assert len(h.meshes) == 10


def test_preparation_echeance_au_milieu_du_lot() -> None:
    order, elements = _own(7)
    calls: list[int] = []

    def hb(guids: set[str]) -> dict[str, Any]:
        calls.append(1)
        if len(calls) == 2:
            raise m.OverBudget("échéance")
        return {g: "mesh" for g in guids}

    h = m.harvest_ordered(order, elements, hb, deadline=None, batch_size=1, growth=2)
    assert list(h.meshes) == ["e0"]
    assert h.over_budget == order[1:]
    assert h.failed == {}
    assert h.breaker is False


def test_bcf_reserve() -> None:
    assert m.bcf_reserve_s(0) == 60.0
    assert m.bcf_reserve_s(1000) == 60.0
    assert m.bcf_reserve_s(5000) == 100.0


@pytest.mark.parametrize(
    ("budget", "used", "left", "expected"),
    [
        (None, 0, None, (None, False)),
        (1200, 100, None, (1100.0, False)),
        (None, 0, 500, (440.0, True)),
        (1200, 0, 500, (440.0, True)),
        (1200, 0, 5000, (1200.0, False)),
        (1200, 0, 30, (0.0, True)),
        (100, 150, None, (0.0, False)),
        (1200, 0, 1260, (1200.0, False)),
    ],
)
def test_budget_restant(
    budget: float | None, used: float, left: float | None, expected: tuple[float | None, bool]
) -> None:
    assert m.remaining_budget(budget, used, left, 60) == expected
