# SPDX-License-Identifier: MIT
"""Contrôle de scripts/recette/bcf_check.py (BCF v3) sur de petits BCF construits en stdlib."""

from __future__ import annotations

import importlib.util
import json
import struct
import zipfile
import zlib
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.unit

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "recette" / "bcf_check.py"
T1 = "11111111-1111-1111-1111-111111111111"
T2 = "22222222-2222-2222-2222-222222222222"
VG = "33333333-3333-3333-3333-333333333333"
A = "A" * 22
B = "B" * 22
C = "C" * 22
TITLE = "BaN/P01/CVC-ARC/Gaine x Mur"
RED = "FFE53935"
BLUE = "FF1E88E5"


def _module() -> Any:
    spec = importlib.util.spec_from_file_location("bcf_check", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _png(w: int, h: int) -> bytes:
    def chunk(kind: bytes, body: bytes) -> bytes:
        crc = zlib.crc32(kind + body)
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", crc)

    raw = b"".join(b"\x00" + b"\x00\x00\x00" * w for _ in range(h))
    return (
        bytes.fromhex("89504e470d0a1a0a")
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


def _markup(title: str, header: bool, comments: int, views: int, index: str, png: bool) -> str:
    head = (
        '<Header><File IfcProject="0123456789012345678901" Filename="a.ifc"/></Header>'
        if header
        else ""
    )
    com = "".join(
        f'<Comment Guid="c{i}"><Viewpoint Guid="{VG}"/></Comment>' for i in range(comments)
    )
    snap = "<Snapshot>snapshot.png</Snapshot>" if png else ""
    vps = "".join(
        f"<Viewpoints Guid='{VG if i == 0 else VG[:-1] + 'x'}'>"
        "<Viewpoint>viewpoint.bcfv</Viewpoint>"
        f"{snap}<Index>{index if i == 0 else i}</Index></Viewpoints>"
        for i in range(views)
    )
    return f"<Markup>{head}<Topic Guid='{T1}'><Title>{title}</Title></Topic>{vps}{com}</Markup>"


def _view(
    exc: tuple[str, ...], col: tuple[tuple[str, tuple[str, ...]], ...], selection: bool
) -> str:
    e = "".join(f'<Component IfcGuid="{g}"/>' for g in exc)
    c = "".join(
        f'<Color Color="{k}">' + "".join(f'<Component IfcGuid="{g}"/>' for g in v) + "</Color>"
        for k, v in col
    )
    sel = f'<Selection><Component IfcGuid="{A}"/></Selection>' if selection else ""
    return (
        '<VisualizationInfo><Components><Visibility DefaultVisibility="false">'
        f"<Exceptions>{e}</Exceptions></Visibility>{sel}<Coloring>{c}</Coloring></Components>"
        "<PerspectiveCamera/></VisualizationInfo>"
    )


def _build(
    tmp: Path,
    *,
    title: str = TITLE,
    header: bool = True,
    comments: int = 1,
    views: int = 1,
    index: str = "0",
    exc: tuple[str, ...] = (A, B),
    col: tuple[tuple[str, tuple[str, ...]], ...] = ((RED, (A,)), (BLUE, (B,))),
    selection: bool = False,
    png: bool = True,
    png_size: tuple[int, int] = (800, 450),
    extra: bool = False,
    exempt_png: bool = False,
    truncated: bool = False,
    cls: str = "IfcWall",
    second: bool = True,
    snaps: dict[str, int] | None = None,
    warnings: tuple[str, ...] = (),
) -> tuple[Path, Path]:
    """Sujet T1 avec image (défauts injectables) ; T2 listé sans image si `second`."""
    bcf = tmp / "c.bcf"
    with zipfile.ZipFile(bcf, "w") as z:
        z.writestr(f"{T1}/markup.bcf", _markup(title, header, comments, views, index, png))
        z.writestr(f"{T1}/viewpoint.bcfv", _view(exc, col, selection))
        if png:
            z.writestr(f"{T1}/snapshot.png", _png(*png_size))
        if extra:
            z.writestr(f"{T1}/autre.txt", "x")
        if second:
            z.writestr(f"{T2}/markup.bcf", _markup(TITLE, True, 1, 1, "0", False))
            z.writestr(f"{T2}/viewpoint.bcfv", _view((A, B), ((RED, (A,)), (BLUE, (B,))), False))
            if exempt_png:
                z.writestr(f"{T2}/snapshot.png", _png(800, 450))
    pair = {"a_global_id": A, "b_global_id": B, "a_ifc_class": cls, "b_ifc_class": "IfcDuctSegment"}
    groups = [{"id": T1, "clashes": [pair]}] + ([{"id": T2, "clashes": [pair]}] if second else [])
    n = len(groups)
    (tmp / "clashes.json").write_text(
        json.dumps(
            {
                "counts": {"clashes": n, "returned": n, "groups": n},
                "truncated": truncated,
                "groups": groups,
            }
        ),
        encoding="utf-8",
    )
    default = {"requested": n, "rendered": 1, "no_geometry": n - 1, "failed": 0, "capped": 0}
    default["over_budget"] = 0
    (tmp / "result.json").write_text(
        json.dumps({"summary": {"warnings": list(warnings), "snapshots": snaps or default}}),
        encoding="utf-8",
    )
    if second:
        (tmp / "snapshots-skipped.json").write_text(
            json.dumps({"schema": 1, "no_geometry": [T2], "capped": [], "failed": []}),
            encoding="utf-8",
        )
    return bcf, tmp / "clashes.json"


TITLE_TEMPLATE = "{building}/{storey}/{trade_a}-{trade_b}/{type_a} x {type_b}"
ALLOWED = {"building": {"BaN", "BaS"}, "trade_a": {"CVC"}, "trade_b": {"ARC"}}


def _run(
    bcf: Path,
    clashes: Path,
    template: str | None = TITLE_TEMPLATE,
    allowed: dict[str, set[str]] | None = None,
) -> dict[str, Any]:
    return _module().check(bcf, clashes, template, ALLOWED if allowed is None else allowed)


def test_conforme(tmp_path: Path) -> None:
    res = _run(*_build(tmp_path))
    assert res["verdict"] is True, res["failures"]
    assert res["snapshots"] == {"png": 1, "exempt": 1}
    assert res["titles_matching"] == res["titles_allowed"] == res["topics"] == 2
    assert res["values_by_field"]["storey"] == {"P01": 2}


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"views": 2}, "points de vue"),
        ({"index": "1"}, "Index"),
        ({"col": ((RED, (A,)), (BLUE, (B,)), ("40B0B0B0", (C,)))}, "coloration"),
        ({"selection": True}, "sélection"),
        ({"exc": (A,)}, "exceptions"),
        ({"col": ((RED, (A, B)), (BLUE, (B,)))}, "couleur A"),
        ({"col": ((RED, (A,)), (BLUE, ()))}, "couleur B"),
        ({"png": False}, "PNG manquant"),
        ({"exempt_png": True}, "image présente"),
        ({"png_size": (640, 480)}, "taille"),
        ({"extra": True}, "membre inattendu"),
        ({"comments": 2}, "commentaires"),
        ({"header": False}, "Header/File"),
        ({"second": False, "title": "BaN/P01/CVC-ARC/Gaine x Mur (+2)"}, "titre non conforme"),
        ({"title": "Gaine x Mur"}, "hors gabarit"),
        ({"truncated": True}, "tronqué"),
        ({"cls": "IfcOpeningElement"}, "IfcOpeningElement"),
        (
            {"snaps": {"requested": 2, "rendered": 2, "no_geometry": 0, "failed": 0}},
            "comptes d'images",
        ),
    ],
)
def test_defauts(tmp_path: Path, kwargs: dict[str, Any], message: str) -> None:
    res = _run(*_build(tmp_path, **kwargs))
    assert res["verdict"] is False
    assert any(message in f for f in res["failures"]), res["failures"]


def test_sujet_absent_de_clashes(tmp_path: Path) -> None:
    bcf, clashes = _build(tmp_path)
    data = json.loads(clashes.read_text(encoding="utf-8"))
    data["groups"].append({"id": "autre", "clashes": []})
    clashes.write_text(json.dumps(data), encoding="utf-8")
    res = _run(bcf, clashes)
    assert res["verdict"] is False
    assert any("sujets" in f for f in res["failures"])


def test_avertissement_snapshots_unavailable(tmp_path: Path) -> None:
    res = _run(*_build(tmp_path, warnings=("snapshots_unavailable",)))
    assert res["verdict"] is False


def test_avertissements_non_bloquants(tmp_path: Path) -> None:
    codes = ("snapshots_budget_exceeded", "snapshots_capped")
    res = _run(*_build(tmp_path, warnings=codes))
    assert res["verdict"] is True, res["failures"]
    assert res["warnings"] == list(codes)


def test_skip_titles(tmp_path: Path) -> None:
    res = _run(*_build(tmp_path, title="n'importe quoi"), None)
    assert res["verdict"] is True, res["failures"]
    assert res.get("titles_matching") is None


def test_valeur_non_admise(tmp_path: Path) -> None:
    res = _run(*_build(tmp_path, title="Nord/N_11_P01/CVC-ARC/Gaine x Mur"))
    assert res["verdict"] is False
    assert res["titles_matching"] == 2 and res["titles_allowed"] == 1
    assert any("building" in f for f in res["failures"])


def test_gabarit_simple_sans_tables(tmp_path: Path) -> None:
    res = _run(*_build(tmp_path, title="Gaine x Mur"), "{type_a} x {type_b}", {})
    assert res["verdict"] is False  # le second sujet garde le titre complet
    assert res["titles_matching"] == 1


def test_gabarit_champ_inconnu(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        _run(*_build(tmp_path), "{inconnu}/{type_a}", {})


def test_champ_repete_identique(tmp_path: Path) -> None:
    ok = _module().template_regex("{type_a}/{type_a}")
    assert ok.match("Gaine/Gaine")
    assert not ok.match("Gaine/Mur")
