# SPDX-License-Identifier: MIT
"""Contrat consommateur d'ifc.clash.

Règles de lecture du pipeline de coordination et de n8n, réécrites ici ;
rien n'est importé d'un autre dépôt.
Chaque règle renvoie la liste des motifs de refus (vide quand elle est tenue).
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

import pytest

from _support.clash_env import ClashEnv
from deskgate.core.payload import build_callback

pytestmark = [pytest.mark.bim, pytest.mark.proc]

CINQ: dict[str, Any] = {
    "ifc_a": "/data/depot/cinq_gaines.ifc",
    "selector_a": "IfcWall",
    "selector_b": "IfcDuctSegment",
    "mode": "hard",
    "tolerance": 0.002,
    "bcf": True,
    "created_at": "2026-10-21T10:00:00Z",
}
CLES_RAPPEL = {
    "job_id",
    "capability",
    "status",
    "duration_s",
    "summary",
    "data",
    "artifacts",
    "error",
}
CLES_RESUME_V010 = {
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


def _tag(e: ET.Element) -> str:
    return e.tag.rsplit("}", 1)[-1]


def xml_local(octets: bytes) -> ET.Element:
    return ET.fromstring(octets)  # noqa: S314 - BCF produit par le test lui-même


def _non_vide(v: Any) -> bool:
    return isinstance(v, str) and v != ""


def regle_1(clashes: dict[str, Any]) -> list[str]:
    """clashes.json : unité, drapeaux faux, groupes et conflits bien formés, compte exact."""
    motifs: list[str] = []
    if clashes.get("unit") != "m":
        motifs.append("unit")
    for drapeau in ("truncated", "pairs_omitted", "groups_omitted"):
        if clashes.get(drapeau) is not False:
            motifs.append(drapeau)
    groups = clashes.get("groups")
    if not isinstance(groups, list):
        return [*motifs, "groups"]
    lues = 0
    for g in groups:
        if not _non_vide(g.get("id")):
            motifs.append("group.id")
        paires = g.get("clashes")
        if not isinstance(paires, list) or not paires:
            motifs.append("group.clashes")
            continue
        for c in paires:
            lues += 1
            if not (_non_vide(c.get("a_global_id")) and _non_vide(c.get("b_global_id"))):
                motifs.append("clash.global_id")
    if clashes.get("counts", {}).get("clashes") != lues:
        motifs.append("counts.clashes")
    return motifs


def regle_2(artifacts: list[dict[str, Any]], job_id: str) -> list[str]:
    """Exactement un artefact clashes, au plus un bcf, aux chemins conteneur attendus."""
    motifs: list[str] = []
    clashes = [a for a in artifacts if a.get("kind") == "clashes"]
    bcf = [a for a in artifacts if a.get("kind") == "bcf"]
    if len(clashes) != 1:
        motifs.append("clashes")
    elif clashes[0].get("path") != f"/data/travail/{job_id}/clashes.json":
        motifs.append("clashes.path")
    if len(bcf) > 1:
        motifs.append("bcf")
    elif bcf and bcf[0].get("path") != f"/data/travail/{job_id}/conflits.bcf":
        motifs.append("bcf.path")
    return motifs


def _composants(root: ET.Element) -> set[str]:
    """GUID des composants cités en exceptions et en coloration d'un point de vue."""
    trouves: set[str] = set()
    for e in root.iter():
        if _tag(e) in {"Exceptions", "Color"}:
            trouves |= {c.get("IfcGuid", "") for c in e if _tag(c) == "Component"}
    return trouves


def regle_3(bcf: Path, clashes: dict[str, Any]) -> list[str]:
    """BCF : un sujet par groupe, dossier nommé comme son Guid, composants des paires."""
    motifs: list[str] = []
    groupes = {g["id"]: g for g in clashes["groups"]}
    sujets: dict[str, set[str]] = {}
    with zipfile.ZipFile(bcf) as z:
        for nom in z.namelist():
            dossier, _, fichier = nom.partition("/")
            if fichier == "markup.bcf":
                racine = xml_local(z.read(nom))
                topic = next((e for e in racine.iter() if _tag(e) == "Topic"), None)
                guid = topic.get("Guid") if topic is not None else None
                if guid != dossier:
                    motifs.append(f"guid != dossier : {dossier}")
                sujets.setdefault(dossier, set())
            elif fichier.endswith(".bcfv"):
                sujets.setdefault(dossier, set()).update(_composants(xml_local(z.read(nom))))
    for guid in sujets:
        if guid not in groupes:
            motifs.append(f"sujet sans groupe : {guid}")
    for guid, g in groupes.items():
        if guid not in sujets:
            motifs.append(f"groupe sans sujet : {guid}")
            continue
        elements = {c[k] for c in g["clashes"] for k in ("a_global_id", "b_global_id")}
        if not sujets[guid] <= elements:
            motifs.append(f"composant étranger : {guid}")
        if not elements <= sujets[guid]:
            motifs.append(f"élément absent : {guid}")
    return motifs


def verifier(env: ClashEnv, res: dict[str, Any]) -> dict[str, Any]:
    clashes = json.loads((env.work_dir / "clashes.json").read_text(encoding="utf-8"))
    assert regle_1(clashes) == []
    assert regle_2(res["artifacts"], env.last_job_id) == []
    assert regle_3(env.work_dir / "conflits.bcf", clashes) == []
    return clashes


@pytest.fixture
def reglages(plugin_envs: dict[str, Any]) -> dict[str, Any]:
    return {"bcf_executable": str(plugin_envs["bcf_exe"]), "detection_process": "inline"}


def test_contrat_pipeline_job_reel(clash_env: ClashEnv, reglages: dict[str, Any]) -> None:
    clash_env.place("cinq_gaines.ifc")
    row, res = clash_env.run({**CINQ, "group_radius": 0}, settings=reglages)
    assert row.status == "succeeded", row.error_message
    clashes = verifier(clash_env, res)
    assert len(clashes["groups"]) == 5
    assert res["summary"]["bcf_topics"] == 5


def test_contrat_pipeline_regroupe(clash_env: ClashEnv, reglages: dict[str, Any]) -> None:
    clash_env.place("cinq_gaines.ifc")
    row, res = clash_env.run({**CINQ, "group_radius": 10}, settings=reglages)
    assert row.status == "succeeded", row.error_message
    clashes = verifier(clash_env, res)
    assert [g["count"] for g in clashes["groups"]] == [5]
    assert len(clashes["groups"][0]["clashes"]) == 5


def test_contrat_pipeline_data_allege(clash_env: ClashEnv, reglages: dict[str, Any]) -> None:
    clash_env.place("cinq_gaines.ifc")
    row, res = clash_env.run({**CINQ}, settings={**reglages, "data_max_bytes": 1})
    assert row.status == "succeeded", row.error_message
    data = res["data"]
    assert data["pairs_omitted"] is True or data["groups_omitted"] is True
    clashes = verifier(clash_env, res)
    assert clashes["truncated"] is False
    assert clashes["pairs_omitted"] is False and clashes["groups_omitted"] is False
    assert clashes["counts"]["clashes"] == 5
    assert sum(len(g["clashes"]) for g in clashes["groups"]) == 5


def test_contrat_pipeline_mode_enfant(clash_env: ClashEnv, plugin_envs: dict[str, Any]) -> None:
    clash_env.place("cinq_gaines.ifc")
    row, res = clash_env.run(
        {**CINQ, "group_radius": 0}, settings={"bcf_executable": str(plugin_envs["bcf_exe"])}
    )
    assert row.status == "succeeded", row.error_message
    verifier(clash_env, res)


def test_rappel_lisible_n8n(clash_env: ClashEnv, reglages: dict[str, Any]) -> None:
    clash_env.place("cinq_gaines.ifc")
    row, _ = clash_env.run({**CINQ, "group_radius": 0}, settings=reglages)
    assert row.status == "succeeded", row.error_message
    corps = build_callback(
        job_id=row.id,
        capability=row.capability,
        status=row.status,
        started_at=row.started_at,
        finished_at=row.finished_at,
        result_json=row.result_json,
        error_code=row.error_code,
        error_message=row.error_message,
    )
    assert set(corps) == CLES_RAPPEL
    assert corps["status"] == "succeeded"
    assert isinstance(corps["summary"], dict)
    assert set(corps["summary"]) >= CLES_RESUME_V010


@pytest.mark.unit
def test_readme_compatibilite() -> None:
    texte = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    titre = "## Compatibilité v0.1.0 → v0.2"
    assert texte.count(titre) == 1
    section = texte.split(titre, 1)[1].split("\n## ", 1)[0]
    for motif in (
        "timings",
        "snapshots",
        "bcf-write-v3",
        "group_radius = 2.0",
        "params_obsolete",
        "snapshots-skipped.json",
    ):
        assert motif in section, motif
    sortie = texte.split("\n## Sortie", 1)[1].split("\n## ", 1)[0]
    assert "titles_spatial_s" in sortie and "render_cache_misses" in sortie
