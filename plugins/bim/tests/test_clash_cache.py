# SPDX-License-Identifier: MIT
"""Cache de géométrie, usage detect : identité au bit près, compteurs, pannes de cache."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from _support.clash_env import ClashEnv

pytestmark = [pytest.mark.bim, pytest.mark.proc]

MILLE: dict[str, Any] = {
    "ifc_a": "/data/depot/mille_conflits.ifc",
    "selector_a": "IfcSlab",
    "selector_b": "IfcDuctSegment",
    "mode": "hard",
    "tolerance": 0.002,
    "bcf": False,
    "snapshots": False,
}
MEME_FICHIER: dict[str, Any] = {
    "ifc_a": "/data/depot/cinq_gaines.ifc",
    "selector_a": "IfcWall, IfcDuctSegment",
    "selector_b": "IfcDuctSegment",
    "mode": "hard",
    "tolerance": 0.002,
    "bcf": False,
    "snapshots": False,
}


def reglages(
    plugin_envs: dict[str, Any], cache: bool, cache_dir: Path | str, process: str = "inline"
) -> dict[str, Any]:
    return {
        "bcf_executable": str(plugin_envs["bcf_exe"]),
        "detection_process": process,
        "render_engine": "zbuffer",
        "geometry_cache": cache,
        "geometry_cache_render": False,
        "geometry_cache_dir": str(cache_dir),
    }


def lancer(
    env: ClashEnv, params: dict[str, Any], settings: dict[str, Any]
) -> tuple[bytes, dict[str, Any], list[str]]:
    row, res = env.run(params, settings=settings)
    assert row.status == "succeeded", row.error_message
    timings = res["summary"]["timings"]
    stages = [s["name"] for s in timings["stages"]]
    return (env.work_dir / "clashes.json").read_bytes(), timings["counters"], stages


def test_cache_detect_identique(clash_env: ClashEnv, plugin_envs: dict[str, Any]) -> None:
    clash_env.place("mille_conflits.ifc")
    cache = clash_env.tmp_path / "cache"
    off, _, _ = lancer(clash_env, MILLE, reglages(plugin_envs, False, cache))
    froid, _, _ = lancer(clash_env, MILLE, reglages(plugin_envs, True, cache))
    chaud, _, _ = lancer(clash_env, MILLE, reglages(plugin_envs, True, cache))
    assert off == froid == chaud
    assert b'"clashes": 1024' in off


def test_cache_detect_compteurs(clash_env: ClashEnv, plugin_envs: dict[str, Any]) -> None:
    clash_env.place("mille_conflits.ifc")
    cache = clash_env.tmp_path / "cache"
    cfg = reglages(plugin_envs, True, cache)
    _, froid, stages = lancer(clash_env, MILLE, cfg)
    assert froid.get("geometry_cache_misses_a", 0) > 0
    assert froid.get("geometry_cache_hits_a", 0) == 0
    assert stages.index("geometry_cache_key") < stages.index("open")
    assert stages.index("geometry_cache_write") > stages.index("detect")
    _, chaud, _ = lancer(clash_env, MILLE, cfg)
    assert chaud["geometry_cache_hits_a"] > 0 and chaud["geometry_cache_misses_a"] == 0
    assert chaud["geometry_cache_hits_b"] > 0 and chaud["geometry_cache_misses_b"] == 0


def test_cache_meme_fichier_recouvrement(clash_env: ClashEnv, plugin_envs: dict[str, Any]) -> None:
    clash_env.place("cinq_gaines.ifc")
    cache = clash_env.tmp_path / "cache"
    # B est inclus dans A : les deux sélections se recouvrent dans le même fichier.
    params = MEME_FICHIER
    off, _, _ = lancer(clash_env, params, reglages(plugin_envs, False, cache))
    froid, _, _ = lancer(clash_env, params, reglages(plugin_envs, True, cache))
    chaud, c, _ = lancer(clash_env, params, reglages(plugin_envs, True, cache))
    assert off == froid == chaud
    assert b'"clashes": 0' not in off
    assert c["geometry_cache_misses_a"] == 0


def test_cache_mode_child(clash_env: ClashEnv, plugin_envs: dict[str, Any]) -> None:
    clash_env.place("mille_conflits.ifc")
    cache = clash_env.tmp_path / "cache"
    ref, _, _ = lancer(clash_env, MILLE, reglages(plugin_envs, False, cache, "inline"))
    froid, _, _ = lancer(clash_env, MILLE, reglages(plugin_envs, True, cache, "child"))
    chaud, c, _ = lancer(clash_env, MILLE, reglages(plugin_envs, True, cache, "child"))
    assert ref == froid == chaud
    assert c["geometry_cache_hits_a"] > 0


def test_cache_corrompu(clash_env: ClashEnv, plugin_envs: dict[str, Any]) -> None:
    clash_env.place("mille_conflits.ifc")
    cache = clash_env.tmp_path / "cache"
    cfg = reglages(plugin_envs, True, cache)
    ref, _, _ = lancer(clash_env, MILLE, cfg)
    for verts in cache.rglob("verts.npy"):
        verts.write_bytes(verts.read_bytes()[:200])
    apres, c, _ = lancer(clash_env, MILLE, cfg)
    assert apres == ref
    assert c.get("geometry_cache_errors", 0) >= 1 or c.get("geometry_cache_misses_a", 0) > 0


def test_cache_dossier_inutilisable(clash_env: ClashEnv, plugin_envs: dict[str, Any]) -> None:
    clash_env.place("mille_conflits.ifc")
    ref, _, _ = lancer(clash_env, MILLE, reglages(plugin_envs, False, clash_env.tmp_path))
    fichier = clash_env.tmp_path / "pas_un_dossier"
    fichier.write_text("x", encoding="utf-8")
    out, c, _ = lancer(clash_env, MILLE, reglages(plugin_envs, True, fichier))
    assert out == ref
    assert c.get("geometry_cache_errors", 0) >= 1


def test_cache_desactive_inchange(clash_env: ClashEnv, plugin_envs: dict[str, Any]) -> None:
    clash_env.place("mille_conflits.ifc")
    cache = clash_env.tmp_path / "cache"
    _, c, stages = lancer(clash_env, MILLE, reglages(plugin_envs, False, cache))
    assert not [s for s in stages if s.startswith("geometry_cache")]
    assert not [k for k in c if k.startswith("geometry_cache")]
    assert not cache.exists()
