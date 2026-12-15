# SPDX-License-Identifier: MIT
"""Mesure par étape d'ifc.clash : summary.timings, stages.jsonl, sorties inchangées."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from _support.clash_env import ClashEnv

pytestmark = [pytest.mark.bim, pytest.mark.proc]

BASE: dict[str, Any] = {
    "selector_a": "IfcWall",
    "selector_b": "IfcDuctSegment",
    "mode": "hard",
    "tolerance": 0.002,
    "bcf": True,
    "created_at": "2026-10-21T10:00:00Z",
}
ORDRE = [
    "open",
    "tree_init",
    "select_a",
    "triangulate_a",
    "select_b",
    "triangulate_b",
    "detect",
    "release_detection",
    "prepare",
    "write_clashes",
    "titles",
    "bcf_doc",
    "triangulate_conflicts",
    "release_ifc",
    "images",
    "bcf_write",
    "finalize",
]
POST = ["titles", "bcf_doc", "triangulate_conflicts", "release_ifc", "images", "bcf_write"]
V010_SUMMARY_KEYS = {
    "clashes",
    "groups",
    "truncated",
    "pairs_omitted",
    "groups_omitted",
    "openings_excluded",
    "warnings",
    "warning_details",
    "mode",
    "unit",
    "ifcopenshell",
    "bcf",
    "bcf_topics",
    "tolerance",
}
V010_DATA_KEYS = {
    "unit",
    "mode",
    "threshold",
    "counts",
    "truncated",
    "pairs_omitted",
    "groups_omitted",
    "groups",
}

V010_GROUP_KEYS = {"id", "centre", "count", "clashes"}
V010_CLASH_KEYS = {
    "a_global_id",
    "b_global_id",
    "a_ifc_class",
    "b_ifc_class",
    "a_name",
    "b_name",
    "type",
    "p1",
    "p2",
    "distance",
}
V010_COUNTS_KEYS = {
    "selection_a",
    "selection_b",
    "clashes",
    "returned",
    "groups",
    "openings_excluded",
}
# Liste « Avertissements possibles » du README de v0.1.0.
V010_WARNING_CODES = (
    "clashes_truncated",
    "data_pairs_omitted",
    "data_groups_omitted",
    "mapping_missing",
    "naming_incomplete",
    "naming_unavailable",
    "snapshots_unavailable",
    "selection_a_empty",
    "selection_b_empty",
    "context_unavailable",
    "bcf_skipped_no_clash",
)
README = Path(__file__).resolve().parents[1] / "README.md"


def verifier_cles_imbriquees(data: dict[str, Any]) -> None:
    assert set(data["counts"]) == V010_COUNTS_KEYS
    assert data["groups"]
    for g in data["groups"]:
        assert set(g) == V010_GROUP_KEYS
        assert g["clashes"]
        for c in g["clashes"]:
            assert set(c) == V010_CLASH_KEYS


@pytest.fixture
def settings(plugin_envs: dict[str, Any]) -> dict[str, Any]:
    return {
        "bcf_executable": str(plugin_envs["bcf_exe"]),
        "detection_process": "inline",
        "render_engine": "zbuffer",
        "geometry_cache": False,
        "geometry_cache_render": False,
    }


def names(timings: dict[str, Any]) -> list[str]:
    return [s["name"] for s in timings["stages"]]


def jsonl(env: ClashEnv) -> list[dict[str, Any]]:
    text = (env.work_dir / "stages.jsonl").read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def test_etapes_dans_l_ordre(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    clash_env.place("mur_gaine.ifc")
    row, res = clash_env.run({**BASE, "ifc_a": "/data/depot/mur_gaine.ifc"}, settings=settings)
    assert row.status == "succeeded", row.error_message
    t = res["summary"]["timings"]
    assert names(t) == ORDRE
    assert t["schema"] == 1 and t["job_scope"] == "immediate"
    assert all(s["seconds"] >= 0 for s in t["stages"])
    assert sum(s["seconds"] for s in t["stages"]) <= t["total_s"] + 0.05
    assert all(s["peak_mb"] is None or isinstance(s["peak_mb"], int) for s in t["stages"])
    assert any(s["peak_exact"] is True for s in t["stages"])
    lines = jsonl(clash_env)
    begins = [x["stage"] for x in lines if x["ev"] == "begin"]
    ends = [x["stage"] for x in lines if x["ev"] == "end"]
    assert begins == ends and len(begins) >= len(ORDRE)
    assert lines[-1]["ev"] == "close"
    assert all(x["ev"] != "close" for x in lines[:-1])


@pytest.mark.parametrize(
    ("scene", "extra", "absent", "present"),
    [
        ("mur_gaine.ifc", {"bcf": False}, [x for x in POST if x != "release_ifc"], ["release_ifc"]),
        (
            "mur_gaine.ifc",
            {"snapshots": False},
            ["triangulate_conflicts", "images"],
            ["bcf_write", "release_ifc"],
        ),
        (
            "poutre_tuyau.ifc",
            {"selector_a": "IfcBeam", "selector_b": "IfcPipeSegment"},
            [x for x in POST if x != "release_ifc"],
            [
                "open",
                "tree_init",
                "detect",
                "release_detection",
                "prepare",
                "write_clashes",
                "release_ifc",
                "finalize",
            ],
        ),
    ],
)
def test_etapes_absentes(
    clash_env: ClashEnv,
    settings: dict[str, Any],
    scene: str,
    extra: dict[str, Any],
    absent: list[str],
    present: list[str],
) -> None:
    clash_env.place(scene)
    row, res = clash_env.run({**BASE, **extra, "ifc_a": f"/data/depot/{scene}"}, settings=settings)
    assert row.status == "succeeded", row.error_message
    noms = names(res["summary"]["timings"])
    assert not set(absent) & set(noms)
    assert set(present) <= set(noms)
    assert noms.count("release_ifc") == 1


def test_echec_garde_stages_jsonl(clash_env: ClashEnv) -> None:
    clash_env.place("mur_gaine.ifc")
    bad = {"bcf_executable": "C:/inexistant/deskgate-bcf.exe", "detection_process": "inline"}
    row, _ = clash_env.run({**BASE, "ifc_a": "/data/depot/mur_gaine.ifc"}, settings=bad)
    assert row.status == "failed"
    assert (row.error_message or "").startswith("bcf_unavailable")
    fin = [x for x in jsonl(clash_env) if x["ev"] == "end" and x["stage"] == "bcf_write"]
    assert fin and fin[0]["error"] is True and fin[0]["error_type"] == "ClashError"
    log = (clash_env.work_dir / "job.log").read_text(encoding="utf-8", errors="replace")
    assert "timings: {" in log


def test_compat_v010(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    clash_env.place("mur_gaine.ifc")
    row, res = clash_env.run({**BASE, "ifc_a": "/data/depot/mur_gaine.ifc"}, settings=settings)
    assert row.status == "succeeded", row.error_message
    summary, data = res["summary"], res["data"]
    assert set(summary) >= V010_SUMMARY_KEYS
    assert set(summary) - V010_SUMMARY_KEYS == {"timings", "snapshots"}
    assert set(summary["snapshots"]) == {
        "requested",
        "rendered",
        "no_geometry",
        "failed",
        "capped",
        "over_budget",
    }
    assert set(data) == V010_DATA_KEYS
    clashes = json.loads((clash_env.work_dir / "clashes.json").read_text(encoding="utf-8"))
    assert "timings" not in clashes and "timings" not in data
    assert clashes == data
    verifier_cles_imbriquees(data)
    verifier_cles_imbriquees(clashes)
    timings = summary["timings"]
    assert len(json.dumps(timings)) < 16384
    json.dumps(timings, allow_nan=False)


def test_compat_cache_actif(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    clash_env.place("mur_gaine.ifc")
    actif = {
        **settings,
        "geometry_cache": True,
        "geometry_cache_render": True,
        "geometry_cache_dir": str(clash_env.tmp_path / "cache"),
    }
    row, res = clash_env.run({**BASE, "ifc_a": "/data/depot/mur_gaine.ifc"}, settings=actif)
    assert row.status == "succeeded", row.error_message
    summary, data = res["summary"], res["data"]
    assert set(summary) >= V010_SUMMARY_KEYS
    assert set(summary) - V010_SUMMARY_KEYS == {"timings", "snapshots"}
    assert set(data) == V010_DATA_KEYS
    t = summary["timings"]
    attendu = ["geometry_cache_key", *ORDRE]
    attendu.insert(attendu.index("detect") + 1, "geometry_cache_write")
    assert names(t) == attendu
    c = t["counters"]
    for cle in (
        "geometry_cache_hits_a",
        "geometry_cache_misses_a",
        "geometry_cache_hits_b",
        "geometry_cache_misses_b",
        "geometry_cache_bytes_written",
        "geometry_cache_errors",
        "render_cache_hits",
        "render_cache_misses",
    ):
        assert cle in c, cle


def test_compteurs(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    clash_env.place("mur_gaine.ifc")
    row, res = clash_env.run({**BASE, "ifc_a": "/data/depot/mur_gaine.ifc"}, settings=settings)
    assert row.status == "succeeded", row.error_message
    t = res["summary"]["timings"]
    c = t["counters"]
    assert c["images"] == 1 and c["bcf_topics"] == 1 and c["meshes"] >= 2
    for k in (
        "images_project_s",
        "images_draw_s",
        "images_png_s",
        "bcf_serialize_s",
        "bcf_subprocess_s",
    ):
        assert c[k] >= 0
    assert t["derived"]["image_ms"] > 0
    assert t["derived"]["bcf_ms_per_topic"] > 0
    spatial = c["titles_spatial_s"]
    titles = next(x for x in t["stages"] if x["name"] == "titles")
    assert isinstance(spatial, float) and 0 <= spatial <= titles["seconds"] + 0.01
    assert c["conflict_elements"] == c["meshes"]
    assert c["mesh_duplicates"] == 0
    assert c["triangulate_iterators"] >= 1
    assert c["mesh_vertices"] > 0 and c["mesh_triangles"] > 0 and c["mesh_store_bytes"] > 0
    stage = next(x for x in t["stages"] if x["name"] == "triangulate_conflicts")
    assert stage["calls"] == 1
    assert not (clash_env.work_dir / "meshes").exists()


def test_keep_meshes(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    clash_env.place("mur_gaine.ifc")
    row, res = clash_env.run(
        {**BASE, "ifc_a": "/data/depot/mur_gaine.ifc"},
        settings={**settings, "keep_meshes": True},
    )
    assert row.status == "succeeded", row.error_message
    manifest = json.loads((clash_env.work_dir / "meshes" / "manifest.json").read_text("utf-8"))
    assert manifest["complete"] is True
    assert manifest["elements"] == res["summary"]["timings"]["counters"]["conflict_elements"]


def test_keep_meshes_invalide(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    clash_env.place("mur_gaine.ifc")
    row, _ = clash_env.run(
        {**BASE, "ifc_a": "/data/depot/mur_gaine.ifc"},
        settings={**settings, "keep_meshes": "oui"},
    )
    assert row.status == "failed"
    assert (row.error_message or "").startswith("invalid_settings : ")


def test_deterministe_hors_timings(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    clash_env.place("cinq_gaines.ifc")
    p = {**BASE, "ifc_a": "/data/depot/cinq_gaines.ifc", "group_radius": 3.0}
    row, r1 = clash_env.run(p, settings=settings)
    assert row.status == "succeeded", row.error_message
    c1 = (clash_env.work_dir / "clashes.json").read_bytes()
    png1 = {f.name: f.read_bytes() for f in (clash_env.work_dir / "snapshots").glob("*.png")}
    assert png1
    b1 = (clash_env.work_dir / "bcf-input.json").read_bytes()
    row, r2 = clash_env.run(p, settings=settings)
    assert row.status == "succeeded", row.error_message
    assert r1["data"] == r2["data"]
    assert c1 == (clash_env.work_dir / "clashes.json").read_bytes()
    assert b1 == (clash_env.work_dir / "bcf-input.json").read_bytes()
    png2 = {f.name: f.read_bytes() for f in (clash_env.work_dir / "snapshots").glob("*.png")}
    assert png1 == png2
    assert "timings" in r1["summary"] and "timings" in r2["summary"]


def test_compteurs_rendu(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    clash_env.place("mur_gaine.ifc")
    row, res = clash_env.run({**BASE, "ifc_a": "/data/depot/mur_gaine.ifc"}, settings=settings)
    assert row.status == "succeeded", row.error_message
    c = res["summary"]["timings"]["counters"]
    assert c["images_triangles"] > 0
    for k in (
        "images_triangles_culled",
        "images_triangles_thin",
        "images_objects_culled",
        "images_batches",
        "images_pool_broken",
    ):
        assert c[k] >= 0
    assert c["images_workers"] == 1
    for k in ("images", "bcf_topics", "meshes", "images_project_s", "conflict_elements"):
        assert k in c


def test_compteur_spatial_enfant(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    clash_env.place("mur_gaine.ifc")
    row, res = clash_env.run(
        {**BASE, "ifc_a": "/data/depot/mur_gaine.ifc"},
        settings={**settings, "detection_process": "child"},
    )
    assert row.status == "succeeded", row.error_message
    valeur = res["summary"]["timings"]["counters"]["titles_spatial_s"]
    assert isinstance(valeur, float) and valeur >= 0


def test_compteur_spatial_sans_bcf(clash_env: ClashEnv, settings: dict[str, Any]) -> None:
    clash_env.place("mur_gaine.ifc")
    row, res = clash_env.run(
        {**BASE, "bcf": False, "ifc_a": "/data/depot/mur_gaine.ifc"}, settings=settings
    )
    assert row.status == "succeeded", row.error_message
    t = res["summary"]["timings"]
    assert "titles" not in names(t)
    assert "titles_spatial_s" not in t["counters"]


@pytest.mark.unit
def test_codes_avertissement_v010_documentes() -> None:
    texte = README.read_text(encoding="utf-8")
    for code in V010_WARNING_CODES:
        assert f"`{code}`" in texte, code
