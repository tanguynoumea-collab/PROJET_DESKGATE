"""BCF v3 : un seul point de vue par sujet, objets du conflit seuls, un commentaire."""

from __future__ import annotations

import copy
import hashlib
import uuid
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

import pytest

from _support.plugin_envs import run_json

pytestmark = [pytest.mark.bim]

SONDE = Path(__file__).parent / "envside" / "read_bcf.py"
ROUGE, BLEU = "FFE53935", "FF1E88E5"


def _tag(e: ET.Element) -> str:
    return e.tag.rsplit("}", 1)[-1]


def _guids(parent: ET.Element) -> list[str]:
    return sorted(c.get("IfcGuid", "") for c in parent if _tag(c) == "Component")


def _exceptions(root: ET.Element) -> list[str]:
    for e in root.iter():
        if _tag(e) == "Exceptions":
            return _guids(e)
    return []


def _couleurs(root: ET.Element) -> dict[str, list[str]]:
    res: dict[str, list[str]] = {}
    for e in root.iter():
        if _tag(e) == "Color" and e.get("Color"):
            res[(e.get("Color") or "").upper()] = _guids(e)
    return res


def _visibilite(root: ET.Element) -> str | None:
    for e in root.iter():
        if _tag(e) == "Visibility":
            return e.get("DefaultVisibility")
    raise AssertionError("Visibility absent")


def _markup(z: zipfile.ZipFile, guid: str) -> ET.Element:
    return ET.fromstring(z.read(f"{guid}/markup.bcf"))  # noqa: S314


def _membres(z: zipfile.ZipFile, guid: str) -> set[str]:
    return {n.split("/", 1)[1] for n in z.namelist() if n.startswith(guid + "/") and n[-1] != "/"}


def test_v3_un_seul_point_de_vue(ecrire, doc_v3, tmp_path):
    assert ecrire(doc_v3).returncode == 0
    g = doc_v3["topics"][0]["guid"]
    with zipfile.ZipFile(tmp_path / "out.bcf") as z:
        assert _membres(z, g) == {"markup.bcf", "viewpoint.bcfv", "snapshot.png"}
        vps = [e for e in _markup(z, g).iter() if _tag(e) == "Viewpoints"]
        assert len(vps) == 1
        assert next(c.text for c in vps[0] if _tag(c) == "Index") == "0"
        assert next(c.text for c in vps[0] if _tag(c) == "Viewpoint") == "viewpoint.bcfv"
        assert next(c.text for c in vps[0] if _tag(c) == "Snapshot") == "snapshot.png"
        assert z.read(f"{g}/snapshot.png") == (tmp_path / "snapshots" / "s1-1.png").read_bytes()


def test_v3_couleurs_a_b_sans_gris(ecrire, doc_v3, tmp_path):
    assert ecrire(doc_v3).returncode == 0
    t = doc_v3["topics"][0]
    with zipfile.ZipFile(tmp_path / "out.bcf") as z:
        brut = z.read(f"{t['guid']}/viewpoint.bcfv")
    racine = ET.fromstring(brut)  # noqa: S314
    assert _visibilite(racine) == "false"
    assert _exceptions(racine) == sorted(t["guids_a"] + t["guids_b"])
    assert _couleurs(racine) == {ROUGE: sorted(t["guids_a"]), BLEU: sorted(t["guids_b"])}
    assert "Selection" not in {_tag(e) for e in racine.iter()}
    assert b"40B0B0B0" not in brut


def test_v3_un_commentaire_lie(ecrire, doc_v3, tmp_path):
    assert ecrire(doc_v3).returncode == 0
    t = doc_v3["topics"][0]
    attendu = str(uuid.uuid5(uuid.UUID(t["guid"]), "viewpoint-1-only"))
    with zipfile.ZipFile(tmp_path / "out.bcf") as z:
        m = _markup(z, t["guid"])
    comments = [e for e in m if _tag(e) == "Comment"]
    assert len(comments) == 1
    ref = next(e for e in comments[0] if _tag(e) == "Viewpoint")
    vp = next(e for e in m.iter() if _tag(e) == "Viewpoints")
    assert ref.get("Guid") == attendu == vp.get("Guid")


def test_v3_sujet_sans_image(ecrire, doc_v3, tmp_path):
    assert ecrire(doc_v3).returncode == 0
    g = doc_v3["topics"][1]["guid"]
    with zipfile.ZipFile(tmp_path / "out.bcf") as z:
        assert _membres(z, g) == {"markup.bcf", "viewpoint.bcfv"}
        assert "Snapshot" not in {_tag(e) for e in _markup(z, g).iter()}


def test_v3_header_et_camera_monde(ecrire, doc_v3, tmp_path):
    assert ecrire(doc_v3).returncode == 0
    t = doc_v3["topics"][0]
    with zipfile.ZipFile(tmp_path / "out.bcf") as z:
        files = [e for e in _markup(z, t["guid"]).iter() if _tag(e) == "File"]
        racine = ET.fromstring(z.read(f"{t['guid']}/viewpoint.bcfv"))  # noqa: S314
    assert len(files) == 2
    for nom, cle in (
        ("CameraViewPoint", "position"),
        ("CameraDirection", "direction"),
        ("CameraUpVector", "up"),
    ):
        el = next(e for e in racine.iter() if _tag(e) == nom)
        xyz = [float(next(c.text for c in el if _tag(c) == k)) for k in ("X", "Y", "Z")]
        assert xyz == pytest.approx(t["camera"][cle], abs=1e-9)


def test_v3_determinisme(ecrire, doc_v3, tmp_path):
    assert ecrire(doc_v3, nom="a.bcf").returncode == 0
    assert ecrire(doc_v3, nom="b.bcf").returncode == 0
    with zipfile.ZipFile(tmp_path / "a.bcf") as za, zipfile.ZipFile(tmp_path / "b.bcf") as zb:
        assert sorted(za.namelist()) == sorted(zb.namelist())
        for n in za.namelist():
            assert za.read(n) == zb.read(n), n


def test_v3_relecture_bcf_client(ecrire, doc_v3, plugin_envs, tmp_path):
    assert ecrire(doc_v3).returncode == 0
    res = run_json(plugin_envs["bcf"], SONDE, str(tmp_path / "out.bcf"))
    assert isinstance(res, dict)
    assert len(res["topics"]) == 2
    for t in res["topics"]:
        assert len(t["viewpoints"]) == 1
        assert not t["viewpoints"][0]["has_selection"]


# Empreintes du contenu du BCF (noms et octets des entrées), figées avec le code d'avant
# le partage du gestionnaire XML : le correctif de performance ne doit changer aucun octet.
EMPREINTE_V1 = "69c18e52863d90e369462a27898f477ba01a91e17ee64c42392dc099e8cc32c8"
EMPREINTE_V2 = "177dee667f888e35c8bf632aa9464ee37710ce2d78cb0568286bb47df84bacde"
EMPREINTE_V3 = "df9f653a7bc5fde96e65ba8cee742c7c577b05561a48440fa119367b50831918"
EMPREINTE_V3_20 = "df2361381aaf29c0897efa5c66451b6188ca5583b30591ed9681d0c3f9ac715d"


def empreinte_bcf(chemin: Path) -> str:
    h = hashlib.sha256()
    with zipfile.ZipFile(chemin) as z:
        for nom in sorted(z.namelist()):
            h.update(nom.encode("utf-8"))
            h.update(z.read(nom))
    return h.hexdigest()


def _doc_vingt_sujets(doc: dict[str, Any]) -> dict[str, Any]:
    base = doc["topics"][0]
    topics = [base]
    for i in range(1, 20):
        t = copy.deepcopy(base)
        t["guid"] = str(uuid.uuid5(uuid.UUID(base["guid"]), f"copie-{i}"))
        t["title"] = f"{base['title']} {i}"
        topics.append(t)
    doc = copy.deepcopy(doc)
    doc["topics"] = topics
    return doc


def test_empreinte_v1(ecrire, doc_valide, tmp_path):
    assert ecrire(doc_valide).returncode == 0
    assert empreinte_bcf(tmp_path / "out.bcf") == EMPREINTE_V1


def test_empreinte_v2(ecrire, doc_v2, tmp_path):
    assert ecrire(doc_v2).returncode == 0
    assert empreinte_bcf(tmp_path / "out.bcf") == EMPREINTE_V2


def test_empreinte_v3(ecrire, doc_v3, tmp_path):
    assert ecrire(doc_v3).returncode == 0
    assert empreinte_bcf(tmp_path / "out.bcf") == EMPREINTE_V3


def test_empreinte_v3_vingt_sujets(ecrire, doc_v3, tmp_path):
    assert ecrire(_doc_vingt_sujets(doc_v3)).returncode == 0
    assert empreinte_bcf(tmp_path / "out.bcf") == EMPREINTE_V3_20
