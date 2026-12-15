# SPDX-License-Identifier: MIT
"""Cache disque de géométrie par fichier IFC : segments immuables, lecture memmap, éviction.

Disposition : `<racine>/v1/<clé>/seg-<uuid>/` avec `verts.npy` (float64, n x 3), `faces.npy`
(int32, m x 3), `index.npy`, `meta.jsonl` et `manifest.json` (écrit en dernier). Un segment
est écrit dans `tmp-<uuid>` puis publié par renommage atomique : deux processus qui écrivent
la même clé publient deux segments lisibles, sans verrou. Le cache ne fait jamais échouer
son appelant : toute erreur d'entrée-sortie marque l'écrivain `failed` ou le segment ignoré.
Seuls numpy et la bibliothèque standard sont importés (ni IfcOpenShell ni le cœur).
"""

from __future__ import annotations

import contextlib
import gc
import hashlib
import json
import os
import shutil
import uuid
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Any

import numpy as np
from numpy.lib import format as npf

FORMAT_VERSION = 1
USAGES = ("detect", "render")
DEFAULT_MAX_MB = 8192
RECENT_S = 14400.0  # 4 h : strictement > timeout d'un job (3 600 s mesurés)
LAYOUT = "v1"
HEADER_BYTES = 128
VERTS_DTYPE = np.dtype("<f8")
FACES_DTYPE = np.dtype("<i4")
INDEX_DTYPE = np.dtype(
    [
        ("step_id", "<i8"),
        ("guid", "S22"),
        ("parent_id", "<i8"),
        ("v_start", "<i8"),
        ("v_count", "<i8"),
        ("f_start", "<i8"),
        ("f_count", "<i8"),
    ]
)
_LAST_USED = "last_used"


def file_digest(path: str | os.PathLike[str]) -> str:
    """Empreinte sha256 (hex) du contenu du fichier."""
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def cache_key(
    digest: str, *, ifcopenshell_version: str, usage: str, settings: Mapping[str, str]
) -> str:
    """Clé sha256 du contenu, de la version, de l'usage et des réglages ; jamais du chemin."""
    if usage not in USAGES:
        raise ValueError("usage inconnu")
    payload = json.dumps(
        {
            "format": FORMAT_VERSION,
            "digest": digest,
            "ifcopenshell": ifcopenshell_version,
            "usage": usage,
            "settings": dict(sorted(settings.items())),
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def default_dir(work_dir: str | os.PathLike[str]) -> Path:
    return Path(work_dir).parent / "_cache" / "geometrie"


@dataclass(frozen=True)
class Entry:
    step_id: int
    guid: str
    parent_id: int
    name: str
    type: str
    context: str
    verts: np.ndarray | None
    faces: np.ndarray | None


def _fsync(path: Path) -> None:
    with open(path, "r+b") as f:
        os.fsync(f.fileno())


def _write_header(fh: IO[bytes], dtype: np.dtype[Any], rows: int) -> None:
    fh.seek(0)
    npf.write_array_header_1_0(
        fh, {"descr": npf.dtype_to_descr(dtype), "fortran_order": False, "shape": (rows, 3)}
    )
    if fh.tell() != HEADER_BYTES:
        raise ValueError("en-tête .npy de taille inattendue")


class CacheWriter:
    """Écrit un segment au fil de l'eau ; publié par `close()`."""

    def __init__(self, root: Path, key: str) -> None:
        self._key_dir = Path(root) / LAYOUT / key
        self._key = key
        self._tmp: Path | None = None
        self._verts_fh: Any = None
        self._faces_fh: Any = None
        self._rows: list[tuple[Any, ...]] = []
        self._meta: list[str] = []
        self._vertices = 0
        self._faces = 0
        self._done = False
        self.count = 0
        self.bytes_written = 0
        self.failed = False
        self.errors = 0

    def _fail(self) -> None:
        self.failed = True
        self.errors += 1
        self._cleanup()

    def _cleanup(self) -> None:
        for fh in (self._verts_fh, self._faces_fh):
            if fh is not None:
                with contextlib.suppress(OSError):
                    fh.close()
        self._verts_fh = self._faces_fh = None
        if self._tmp is not None:
            shutil.rmtree(self._tmp, ignore_errors=True)
            self._tmp = None

    def _ensure(self) -> bool:
        if self.failed or self._done:
            return False
        if self._tmp is not None:
            return True
        try:
            tmp = self._key_dir / f"tmp-{uuid.uuid4().hex}"
            tmp.mkdir(parents=True)
            self._tmp = tmp
            self._verts_fh = open(tmp / "verts.npy", "wb")  # noqa: SIM115
            self._faces_fh = open(tmp / "faces.npy", "wb")  # noqa: SIM115
            self._verts_fh.write(b"\0" * HEADER_BYTES)
            self._faces_fh.write(b"\0" * HEADER_BYTES)
        except OSError:
            self._fail()
            return False
        return True

    def add(
        self,
        step_id: int,
        guid: str,
        parent_id: int,
        name: str,
        type_: str,
        context: str,
        verts: np.ndarray,
        faces: np.ndarray,
    ) -> None:
        if not self._ensure():
            return
        try:
            v = np.asarray(verts, dtype=VERTS_DTYPE).reshape(-1, 3)
            f = np.asarray(faces, dtype=FACES_DTYPE).reshape(-1, 3)
            gb = guid.encode("ascii")
            if len(gb) > 22:
                raise ValueError("GUID trop long")
            self._verts_fh.write(v.tobytes())
            self._faces_fh.write(f.tobytes())
        except (OSError, ValueError):
            self._fail()
            return
        self._rows.append((step_id, gb, parent_id, self._vertices, len(v), self._faces, len(f)))
        self._meta.append(json.dumps({"name": name, "type": type_, "context": context}))
        self._vertices += len(v)
        self._faces += len(f)
        self.count += 1
        self.bytes_written += v.nbytes + f.nbytes

    def add_empty(self, step_id: int, guid: str) -> None:
        if not self._ensure():
            return
        try:
            gb = guid.encode("ascii")
        except UnicodeEncodeError:
            self._fail()
            return
        self._rows.append((step_id, gb[:22], 0, 0, -1, 0, 0))
        self._meta.append(json.dumps({"name": "", "type": "", "context": ""}))
        self.count += 1

    def close(self) -> bool:
        """Publie `seg-<uuid>` ; False si rien d'écrit ou en échec."""
        if self._done:
            return False
        self._done = True
        if self.failed or self._tmp is None or not self._rows:
            self._cleanup()
            return False
        tmp = self._tmp
        try:
            self._verts_fh.flush()
            self._faces_fh.flush()
            _write_header(self._verts_fh, VERTS_DTYPE, self._vertices)
            _write_header(self._faces_fh, FACES_DTYPE, self._faces)
            self._verts_fh.close()
            self._faces_fh.close()
            self._verts_fh = self._faces_fh = None
            index = np.array(self._rows, dtype=INDEX_DTYPE)
            np.save(tmp / "index.npy", index, allow_pickle=False)
            (tmp / "meta.jsonl").write_text("\n".join(self._meta) + "\n", encoding="utf-8")
            manifest = {
                "format": FORMAT_VERSION,
                "key": self._key,
                "count": len(self._rows),
                "vertices": self._vertices,
                "faces": self._faces,
            }
            (tmp / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            for name in ("verts.npy", "faces.npy", "index.npy", "meta.jsonl", "manifest.json"):
                _fsync(tmp / name)
            os.rename(tmp, self._key_dir / f"seg-{uuid.uuid4().hex}")
            self._tmp = None
        except (OSError, ValueError):
            self._fail()
            return False
        with contextlib.suppress(OSError):
            (self._key_dir / _LAST_USED).touch()
        return True

    def abort(self) -> None:
        self._done = True
        self._cleanup()


class _Segment:
    def __init__(
        self,
        index: np.ndarray,
        verts: np.ndarray,
        faces: np.ndarray,
        meta: list[dict[str, str]],
    ) -> None:
        self.index = index
        self.verts = verts
        self.faces = faces
        self.meta = meta


def _open_array(path: Path, rows: int, dtype: np.dtype[Any]) -> np.ndarray:
    if rows < 0:
        raise ValueError("compte négatif")
    if rows == 0:
        return np.zeros((0, 3), dtype=dtype)
    arr = np.load(path, mmap_mode="r")
    if arr.shape != (rows, 3) or arr.dtype != dtype:
        raise ValueError("forme incohérente")
    return arr


def _load_segment(seg: Path, key: str) -> _Segment:
    manifest = json.loads((seg / "manifest.json").read_text(encoding="utf-8"))
    if (
        not isinstance(manifest, dict)
        or manifest.get("format") != FORMAT_VERSION
        or manifest.get("key") != key
    ):
        raise ValueError("manifeste invalide")
    n_v, n_f, n_e = int(manifest["vertices"]), int(manifest["faces"]), int(manifest["count"])
    index = np.load(seg / "index.npy", allow_pickle=False).copy()
    if index.dtype != INDEX_DTYPE or index.ndim != 1 or len(index) != n_e:
        raise ValueError("index invalide")
    lines = (seg / "meta.jsonl").read_text(encoding="utf-8").splitlines()
    if len(lines) != n_e:
        raise ValueError("meta incohérent")
    meta = [json.loads(line) for line in lines]
    full = index["v_count"] >= 0
    if len(index) and (
        (index["v_start"][full] + index["v_count"][full] > n_v).any()
        or (index["f_start"][full] + index["f_count"][full] > n_f).any()
    ):
        raise ValueError("index hors des tableaux")
    verts = _open_array(seg / "verts.npy", n_v, VERTS_DTYPE)
    try:
        faces = _open_array(seg / "faces.npy", n_f, FACES_DTYPE)
    except (OSError, ValueError):
        del verts
        raise
    return _Segment(index, verts, faces, meta)


class CacheReader:
    """Lit tous les segments valides d'une clé ; le premier segment (ordre trié) gagne."""

    def __init__(self, root: Path, key: str) -> None:
        self.errors = 0
        self._segments: list[_Segment] = []
        self._table: dict[int, tuple[int, int]] = {}
        key_dir = Path(root) / LAYOUT / key
        try:
            names = sorted(p.name for p in key_dir.iterdir() if p.name.startswith("seg-"))
        except OSError:
            return
        for name in names:
            try:
                segment = _load_segment(key_dir / name, key)
            except (OSError, ValueError, KeyError, TypeError):
                self.errors += 1
                continue
            pos = len(self._segments)
            self._segments.append(segment)
            for row, sid in enumerate(segment.index["step_id"].tolist()):
                self._table.setdefault(int(sid), (pos, row))
        if self._segments:
            with contextlib.suppress(OSError):
                os.utime(key_dir / _LAST_USED)

    def get(self, step_id: int) -> Entry | None:
        hit = self._table.get(step_id)
        if hit is None:
            return None
        seg = self._segments[hit[0]]
        row = seg.index[hit[1]]
        meta = seg.meta[hit[1]]
        verts: np.ndarray | None = None
        faces: np.ndarray | None = None
        if int(row["v_count"]) >= 0:
            v0, f0 = int(row["v_start"]), int(row["f_start"])
            verts = seg.verts[v0 : v0 + int(row["v_count"])]
            faces = seg.faces[f0 : f0 + int(row["f_count"])]
        return Entry(
            step_id=int(row["step_id"]),
            guid=bytes(row["guid"]).decode("ascii"),
            parent_id=int(row["parent_id"]),
            name=meta.get("name", ""),
            type=meta.get("type", ""),
            context=meta.get("context", ""),
            verts=verts,
            faces=faces,
        )

    def __len__(self) -> int:
        return len(self._table)

    def close(self) -> None:
        self._segments = []
        self._table = {}
        gc.collect()


def _tree_size(path: Path) -> int:
    total = 0
    for dirpath, _dirs, files in os.walk(path):
        for name in files:
            with contextlib.suppress(OSError):
                total += os.path.getsize(os.path.join(dirpath, name))
    return total


def _mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def evict(root: Path, max_bytes: int, keep: Collection[str], now: float) -> dict[str, int]:
    """Éviction LRU sous `max_bytes` ; épargne `keep` et les clés touchées depuis RECENT_S."""
    result = {"evicted": 0, "bytes": 0, "errors": 0}
    base = Path(root) / LAYOUT
    try:
        keys = [p for p in base.iterdir() if p.is_dir()]
    except OSError:
        return result
    for key_dir in keys:
        try:
            tmps = [p for p in key_dir.iterdir() if p.name.startswith("tmp-")]
        except OSError:
            continue
        for tmp in tmps:
            if now - _mtime(tmp) > RECENT_S:
                size = _tree_size(tmp)
                shutil.rmtree(tmp, ignore_errors=True)
                if tmp.exists():
                    result["errors"] += 1
                else:
                    result["bytes"] += size
    sizes = {p: _tree_size(p) for p in keys if p.exists()}
    total = sum(sizes.values())
    used = {p: _mtime(p / _LAST_USED) or _mtime(p) for p in sizes}
    for key_dir in sorted(sizes, key=lambda p: used[p]):
        if total <= max_bytes:
            break
        if key_dir.name in keep or now - used[key_dir] < RECENT_S:
            continue
        before = sizes[key_dir]
        try:
            shutil.rmtree(key_dir)
        except OSError:
            result["errors"] += 1
        after = _tree_size(key_dir) if key_dir.exists() else 0
        total -= before - after
        result["bytes"] += before - after
        if not key_dir.exists():
            result["evicted"] += 1
    return result
