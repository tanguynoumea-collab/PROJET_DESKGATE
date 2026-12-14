"""Contrôle automatique d'un BCF v3 réel et de son clashes.json (stdlib seule).

BCF v3 : un point de vue par sujet (objets A et B seuls, A rouge, B bleu, aucune
sélection), une image `snapshot.png` par sujet ou le sujet listé dans
`snapshots-skipped.json`. Ce contrôle est le proxy automatique de la lecture
dans BIMcollab Zoom.

Usage : bcf_check.py --bcf X.bcf --clashes clashes.json --template GABARIT
        --allowed building=BaJ,BaT --snapshot-size 800x450 [--skip-titles] --out preuve.json
Code de sortie 0 si le verdict est vrai, 1 sinon.
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

PNG = bytes.fromhex("89504e470d0a1a0a")
FIELDS = ("building", "storey", "trade_a", "trade_b", "type_a", "type_b")
DEFAULT_TEMPLATE = "{building}/{storey}/{trade_a}-{trade_b}/{type_a} x {type_b}"
COLOR_A = "FFE53935"
COLOR_B = "FF1E88E5"
OPENINGS = {"IfcOpeningElement", "IfcOpeningStandardCase"}
SKIP_KEYS = ("capped", "over_budget", "no_geometry")


def _tag(el: ET.Element) -> str:
    return el.tag.rsplit("}", 1)[-1]


def _kids(el: ET.Element, name: str) -> list[ET.Element]:
    return [c for c in el if _tag(c) == name]


def _text(el: ET.Element | None) -> str:
    return (el.text or "").strip() if el is not None else ""


def _first(el: ET.Element | None, name: str) -> ET.Element | None:
    return next(iter(_kids(el, name)), None) if el is not None else None


def template_regex(template: str) -> re.Pattern[str]:
    """Regex du gabarit : un groupe nommé par champ, la reprise d'un champ doit être identique."""
    seen: set[str] = set()
    out = ""
    pos = 0
    for m in re.finditer(r"\{([^{}]*)\}", template):
        name = m.group(1)
        if name not in FIELDS:
            raise SystemExit(f"champ inconnu dans le gabarit : {name!r}")
        out += re.escape(template[pos : m.start()])
        out += f"(?P={name})" if name in seen else f"(?P<{name}>[^/]+?)"
        seen.add(name)
        pos = m.end()
    out += re.escape(template[pos:])
    return re.compile(f"^{out}$")


def _skipped(clashes: Path) -> set[str]:
    path = clashes.parent / "snapshots-skipped.json"
    if not path.is_file():
        return set()
    data = json.loads(path.read_text(encoding="utf-8"))
    out: set[str] = set()
    for key in SKIP_KEYS:
        out |= {str(g) for g in data.get(key, [])}
    out |= {str(f.get("guid")) for f in data.get("failed", []) if isinstance(f, dict)}
    return out


def _png_size(blob: bytes) -> tuple[int, int] | None:
    if len(blob) < 24 or not blob.startswith(PNG):
        return None
    w, h = struct.unpack(">II", blob[16:24])
    return int(w), int(h)


def _check_viewpoint(
    root: ET.Element, ab: tuple[set[str], set[str]], tag: str, fails: list[str]
) -> None:
    a, b = ab
    vis = next((e for e in root.iter() if _tag(e) == "Visibility"), None)
    if vis is None or vis.get("DefaultVisibility", "true").lower() != "false":
        fails.append(f"{tag} visibilité par défaut vraie")
    exceptions = {
        c.get("IfcGuid", "")
        for e in (vis.iter() if vis is not None else [])
        if _tag(e) == "Exceptions"
        for c in _kids(e, "Component")
    }
    if exceptions != a | b:
        fails.append(f"{tag} exceptions {sorted(exceptions)[:4]} != objets A et B")
    colored: dict[str, set[str]] = {}
    for col in (e for e in root.iter() if _tag(e) == "Color"):
        value = (col.get("Color") or "").upper()
        colored.setdefault(value, set()).update(
            c.get("IfcGuid", "") for c in _kids(col, "Component")
        )
    for value in sorted(set(colored) - {COLOR_A, COLOR_B}):
        fails.append(f"{tag} coloration non admise {value}")
    if colored.get(COLOR_A, set()) != a:
        fails.append(f"{tag} couleur A {COLOR_A} != objets A")
    if colored.get(COLOR_B, set()) != b:
        fails.append(f"{tag} couleur B {COLOR_B} != objets B")
    if any(_tag(e) == "Selection" for e in root.iter()):
        fails.append(f"{tag} sélection enregistrée")
    if not any(_tag(e) == "PerspectiveCamera" for e in root.iter()):
        fails.append(f"{tag} caméra absente")


def _check_topic(
    z: zipfile.ZipFile,
    folder: str,
    members: set[str],
    group: dict[str, Any] | None,
    exempt: bool,
    size: tuple[int, int],
    fails: list[str],
) -> tuple[str, bool]:
    """Contrôle un sujet ; renvoie (titre, image présente)."""
    tag = f"[{folder[:8]}]"
    expected = {"markup.bcf", "viewpoint.bcfv"} | (set() if exempt else {"snapshot.png"})
    has_png = "snapshot.png" in members
    if exempt and has_png:
        fails.append(f"{tag} image présente pour un sujet listé sans image")
    if not exempt and not has_png:
        fails.append(f"{tag} PNG manquant")
    for extra in sorted(members - expected - {"snapshot.png"}):
        fails.append(f"{tag} membre inattendu : {extra}")
    for missing in sorted({"markup.bcf", "viewpoint.bcfv"} - members):
        fails.append(f"{tag} membre absent : {missing}")
    if has_png:
        got = _png_size(z.read(f"{folder}/snapshot.png"))
        if got != size:
            fails.append(f"{tag} taille de l'image {got} != {size}")
    title = ""
    if "markup.bcf" in members:
        markup_text = z.read(f"{folder}/markup.bcf").decode("utf-8")
        markup = ET.fromstring(markup_text)  # noqa: S314
        title = _text(_first(_first(markup, "Topic"), "Title"))
        if "(+" in title:
            fails.append(f"{tag} titre non conforme (suffixe) : {title!r}")
        files = _kids(_first(markup, "Header"), "File") if "<Header" in markup_text else []
        if not any(len(f.get("IfcProject", "")) == 22 for f in files):
            fails.append(f"{tag} Header/File sans IfcProject de 22 caractères")
        views = _kids(markup, "Viewpoints")
        if len(views) != 1:
            fails.append(f"{tag} {len(views)} points de vue au lieu de 1")
        guid = views[0].get("Guid", "") if views else ""
        for v in views[:1]:
            if _text(_first(v, "Index")) != "0":
                fails.append(f"{tag} Index {_text(_first(v, 'Index'))!r} au lieu de 0")
            if _text(_first(v, "Viewpoint")) != "viewpoint.bcfv":
                fails.append(f"{tag} Viewpoint != viewpoint.bcfv")
            snap = _text(_first(v, "Snapshot"))
            if not exempt and snap != "snapshot.png":
                fails.append(f"{tag} Snapshot {snap!r} != snapshot.png")
        comments = _kids(markup, "Comment")
        linked = [
            c for c in comments if any(_tag(x) == "Viewpoint" and x.get("Guid") == guid for x in c)
        ]
        if len(comments) != 1 or len(linked) != 1:
            fails.append(
                f"{tag} commentaires : {len(comments)} dont {len(linked)} liés (attendu 1)"
            )
    if "viewpoint.bcfv" in members:
        pairs = group.get("clashes", []) if group else []
        ab = (
            {str(p.get("a_global_id", "")) for p in pairs},
            {str(p.get("b_global_id", "")) for p in pairs},
        )
        root = ET.fromstring(z.read(f"{folder}/viewpoint.bcfv"))  # noqa: S314
        _check_viewpoint(root, ab, tag, fails)
    return title, has_png


def check(
    bcf: Path,
    clashes: Path,
    template: str | None = DEFAULT_TEMPLATE,
    allowed: dict[str, set[str]] | None = None,
    snapshot_size: tuple[int, int] = (800, 450),
) -> dict[str, Any]:
    fails: list[str] = []
    data = json.loads(clashes.read_text(encoding="utf-8"))
    counts = data.get("counts", {})
    groups = {str(g.get("id")): g for g in data.get("groups", [])}
    exempt_guids = _skipped(clashes)
    titles: list[str] = []
    n_png = n_exempt = 0
    with zipfile.ZipFile(bcf) as z:
        by_folder: dict[str, set[str]] = {}
        for name in z.namelist():
            folder, _, member = name.partition("/")
            if member:
                by_folder.setdefault(folder, set()).add(member)
        for folder in sorted(by_folder):
            exempt = folder in exempt_guids
            title, has_png = _check_topic(
                z, folder, by_folder[folder], groups.get(folder), exempt, snapshot_size, fails
            )
            titles.append(title)
            n_png += has_png
            n_exempt += exempt
    topics = set(by_folder)
    if topics != set(groups):
        fails.append(
            f"sujets {len(topics)} != groupes {len(groups)} : "
            f"{sorted(topics - set(groups))[:3]} / {sorted(set(groups) - topics)[:3]}"
        )
    if data.get("truncated") is not False:
        fails.append("clashes.json tronqué")
    if counts.get("clashes") != counts.get("returned"):
        fails.append(f"clashes {counts.get('clashes')} != returned {counts.get('returned')}")
    if any(
        c.get("a_ifc_class") in OPENINGS or c.get("b_ifc_class") in OPENINGS
        for g in data.get("groups", [])
        for c in g.get("clashes", [])
    ):
        fails.append("paire IfcOpeningElement présente")
    result = clashes.parent / "result.json"
    warnings: list[str] = []
    if result.is_file():
        summary = json.loads(result.read_text(encoding="utf-8")).get("summary", {})
        warnings = [str(w) for w in summary.get("warnings", [])]
        if "snapshots_unavailable" in warnings:
            fails.append("avertissement snapshots_unavailable dans le résumé")
        snaps = summary.get("snapshots")
        if isinstance(snaps, dict):
            others = sum(
                int(snaps.get(k, 0)) for k in ("no_geometry", "failed", "capped", "over_budget")
            )
            if snaps.get("rendered") != n_png or snaps.get("requested") != n_png + others:
                fails.append(f"comptes d'images incohérents : {snaps} pour {n_png} PNG")
    out: dict[str, Any] = {
        "verdict": False,
        "topics": len(topics),
        "groups": counts.get("groups"),
        "clashes": counts.get("clashes"),
        "snapshots": {"png": n_png, "exempt": n_exempt},
        "template": template,
        "warnings": warnings,
    }
    if template is not None:
        fails.extend(_check_titles(titles, template, allowed or {}, out))
    out["verdict"] = not fails
    out["failures"] = fails[:50]
    return out


def _check_titles(
    titles: list[str], template: str, allowed: dict[str, set[str]], out: dict[str, Any]
) -> list[str]:
    fails: list[str] = []
    regex = template_regex(template)
    for name in allowed:
        if name not in FIELDS:
            raise SystemExit(f"champ inconnu dans --allowed : {name!r}")
    matches = [regex.match(title) for title in titles]
    outside = [title for title, m in zip(titles, matches, strict=True) if m is None]
    if outside:
        fails.append(f"titre hors gabarit : {outside[:10]}")
    ok_allowed = 0
    bad: Counter[tuple[str, str]] = Counter()
    values: dict[str, Counter[str]] = {"building": Counter(), "storey": Counter()}
    for m in matches:
        if m is None:
            continue
        groups = m.groupdict()
        good = True
        for name, vals in allowed.items():
            if name in groups and groups[name] not in vals:
                bad[(name, groups[name])] += 1
                good = False
        ok_allowed += good
        for name, counter in values.items():
            if name in groups:
                counter[groups[name]] += 1
    for (name, value), n in sorted(bad.items()):
        fails.append(f"champ {name} hors valeurs admises : {value!r} ({n})")
    out["titles_matching"] = len(titles) - len(outside)
    out["titles_allowed"] = ok_allowed
    out["sample_titles"] = sorted(titles)[:10]
    out["values_by_field"] = {k: dict(sorted(v.items())) for k, v in values.items() if v}
    return fails


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--bcf", required=True)
    ap.add_argument("--clashes", required=True)
    ap.add_argument("--template", default=DEFAULT_TEMPLATE)
    ap.add_argument("--skip-titles", action="store_true")
    ap.add_argument("--snapshot-size", default="800x450", metavar="LxH")
    ap.add_argument("--allowed", action="append", default=[], metavar="CHAMP=V1,V2")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    allowed: dict[str, set[str]] = {}
    for item in a.allowed:
        name, _, vals = item.partition("=")
        allowed.setdefault(name, set()).update(v for v in vals.split(",") if v)
    w, _, h = a.snapshot_size.lower().partition("x")
    res = check(
        Path(a.bcf),
        Path(a.clashes),
        None if a.skip_titles else a.template,
        allowed,
        (int(w), int(h)),
    )
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("verdict", "failures", "topics", "groups", "snapshots")}))
    return 0 if res["verdict"] else 1


if __name__ == "__main__":
    sys.exit(main())
