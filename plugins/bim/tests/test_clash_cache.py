# SPDX-License-Identifier: MIT
"""Cache de géométrie, usages detect et render : identité au bit près, compteurs, pannes."""

from __future__ import annotations

import shutil
import zipfile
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


# --- Usage render : maillages des objets en conflit -------------------------------------------

IMAGES: dict[str, Any] = {
    "ifc_a": "/data/depot/cinq_gaines.ifc",
    "selector_a": "IfcWall",
    "selector_b": "IfcDuctSegment",
    "mode": "hard",
    "tolerance": 0.002,
    "bcf": True,
    "created_at": "2026-10-21T10:00:00Z",
}


def reglages_render(
    plugin_envs: dict[str, Any], render: bool, cache_dir: Path | str, process: str = "inline"
) -> dict[str, Any]:
    return {
        **reglages(plugin_envs, False, cache_dir, process),
        "geometry_cache_render": render,
        "render_workers": 1,
    }


def sorties_images(env: ClashEnv) -> tuple[dict[str, bytes], bytes]:
    with zipfile.ZipFile(env.work_dir / "conflits.bcf") as z:
        pngs = {n: z.read(n) for n in sorted(z.namelist()) if n.endswith("snapshot.png")}
    return pngs, (env.work_dir / "bcf-input.json").read_bytes()


def lancer_images(
    env: ClashEnv, params: dict[str, Any], settings: dict[str, Any]
) -> tuple[dict[str, bytes], bytes, dict[str, Any]]:
    _, counters, _ = lancer(env, params, settings)
    pngs, bcf_input = sorties_images(env)
    return pngs, bcf_input, counters


def test_cache_render_png_identiques(clash_env: ClashEnv, plugin_envs: dict[str, Any]) -> None:
    clash_env.place("cinq_gaines.ifc")
    cache = clash_env.tmp_path / "cache"
    off = lancer_images(clash_env, IMAGES, reglages_render(plugin_envs, False, cache))
    froid = lancer_images(clash_env, IMAGES, reglages_render(plugin_envs, True, cache))
    chaud = lancer_images(clash_env, IMAGES, reglages_render(plugin_envs, True, cache))
    assert off[0] and off[0].keys() == froid[0].keys() == chaud[0].keys()
    assert off[0] == froid[0] == chaud[0]
    assert off[1] == froid[1] == chaud[1]


def test_cache_render_compteurs(clash_env: ClashEnv, plugin_envs: dict[str, Any]) -> None:
    clash_env.place("cinq_gaines.ifc")
    cache = clash_env.tmp_path / "cache"
    cfg = reglages_render(plugin_envs, True, cache)
    _, _, froid = lancer_images(clash_env, IMAGES, cfg)
    assert froid["render_cache_misses"] > 0
    assert froid["render_cache_hits"] == 0
    _, _, chaud = lancer_images(clash_env, IMAGES, cfg)
    assert chaud["render_cache_hits"] > 0
    assert chaud["render_cache_misses"] == 0


def test_cache_render_desactive_inchange(clash_env: ClashEnv, plugin_envs: dict[str, Any]) -> None:
    clash_env.place("cinq_gaines.ifc")
    cache = clash_env.tmp_path / "cache"
    _, _, c = lancer_images(clash_env, IMAGES, reglages_render(plugin_envs, False, cache))
    assert not [k for k in c if k.startswith(("render_cache", "geometry_cache"))]
    assert not cache.exists()


def test_cache_render_mode_child(clash_env: ClashEnv, plugin_envs: dict[str, Any]) -> None:
    clash_env.place("cinq_gaines.ifc")
    cache = clash_env.tmp_path / "cache"
    ref = lancer_images(clash_env, IMAGES, reglages_render(plugin_envs, False, cache, "inline"))
    lancer_images(clash_env, IMAGES, reglages_render(plugin_envs, True, cache, "child"))
    chaud = lancer_images(clash_env, IMAGES, reglages_render(plugin_envs, True, cache, "child"))
    assert ref[0] and ref[0] == chaud[0]
    assert ref[1] == chaud[1]
    assert chaud[2]["render_cache_hits"] > 0


def test_cache_render_premier_fichier_gagnant(
    clash_env: ClashEnv, plugin_envs: dict[str, Any]
) -> None:
    clash_env.place("cinq_gaines.ifc")
    shutil.copy(clash_env.depot / "cinq_gaines.ifc", clash_env.depot / "cinq_gaines_bis.ifc")
    params = {**IMAGES, "ifc_b": "/data/depot/cinq_gaines_bis.ifc"}
    cache = clash_env.tmp_path / "cache"
    off = lancer_images(clash_env, params, reglages_render(plugin_envs, False, cache))
    lancer_images(clash_env, params, reglages_render(plugin_envs, True, cache))
    chaud = lancer_images(clash_env, params, reglages_render(plugin_envs, True, cache))
    assert off[0] and off[0] == chaud[0]
    assert off[1] == chaud[1]
