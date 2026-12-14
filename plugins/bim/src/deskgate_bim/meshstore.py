# SPDX-License-Identifier: MIT
"""Magasin de maillages `deskgate-meshes` v1 : écrivain au fil de l'eau, lecteur memmap.

Fichier intermédiaire du dossier de tâche (jamais un artefact) : les sommets sont écrits
en float32 relatifs à une origine float64 par élément, les faces en int32 locales à
l'élément, l'index est trié par GUID et le manifeste est écrit en dernier. Seuls numpy et
la bibliothèque standard sont importés : le module se charge sans IfcOpenShell.
Format figé dans `docs/contrats/deskgate-meshes-v1.md`.
"""

from __future__ import annotations

import contextlib
import gc
import json
import os
import shutil
import time
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from typing import IO, Any

import numpy as np
from numpy.lib import format as npf

FORMAT = "deskgate-meshes"
VERSION = 1
UNIT = "m"
STORE_DIR = "meshes"
MANIFEST = "manifest.json"
HEADER_BYTES = 128
VERTS_DTYPE = np.dtype("<f4")
FACES_DTYPE = np.dtype("<i4")
INDEX_DTYPE = np.dtype(
    [
        ("guid", "S22"),
        ("origin", "<f8", (3,)),
        ("bbox_max", "<f8", (3,)),
        ("v_start", "<i8"),
        ("v_count", "<i8"),
        ("f_start", "<i8"),
        ("f_count", "<i8"),
    ]
)
ARRAYS = {"verts": "verts.npy", "faces": "faces.npy", "index": "index.npy"}

_EMPTY_VERTS = np.zeros((0, 3), dtype=VERTS_DTYPE)
_EMPTY_FACES = np.zeros((0, 3), dtype=FACES_DTYPE)


class MeshStoreError(ValueError):
    """Magasin illisible ou invalide."""


class MeshStoreBroken(OSError):
    """L'écrivain est cassé après une erreur d'écriture."""


def _write_header(fh: IO[bytes], dtype: np.dtype[Any], rows: int) -> None:
    fh.seek(0)
    npf.write_array_header_1_0(
        fh,
        {"descr": npf.dtype_to_descr(dtype), "fortran_order": False, "shape": (rows, 3)},
    )
    if fh.tell() != HEADER_BYTES:
        raise MeshStoreError("en-tête .npy de taille inattendue")


class MeshStoreWriter:
    """Écrit verts.npy et faces.npy au fil de l'eau ; index et manifeste à la fermeture."""

    def __init__(
        self,
        directory: str | os.PathLike[str],
        *,
        ifcopenshell_version: str | None = None,
        geometry_settings: Mapping[str, Any] | None = None,
    ) -> None:
        self._dir = Path(directory)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._ifcopenshell = ifcopenshell_version
        self._settings = dict(geometry_settings or {})
        self._rows: dict[bytes, tuple[Any, ...]] = {}
        self._vertices = 0
        self._triangles = 0
        self._duplicates = 0
        self._broken: str | None = None
        self._closed = False
        self._manifest: dict[str, Any] | None = None
        self._verts_fh: Any = open(self._dir / ARRAYS["verts"], "wb")  # noqa: SIM115
        self._faces_fh: Any = open(self._dir / ARRAYS["faces"], "wb")  # noqa: SIM115
        self._verts_fh.write(b"\0" * HEADER_BYTES)
        self._faces_fh.write(b"\0" * HEADER_BYTES)

    def __contains__(self, guid: object) -> bool:
        return isinstance(guid, str) and guid.encode("ascii", "ignore") in self._rows

    @property
    def elements(self) -> int:
        return len(self._rows)

    @property
    def vertices(self) -> int:
        return self._vertices

    @property
    def triangles(self) -> int:
        return self._triangles

    @property
    def duplicates(self) -> int:
        return self._duplicates

    @property
    def broken(self) -> str | None:
        return self._broken

    def add(self, guid: str, verts: np.ndarray, faces: np.ndarray) -> bool:
        """Ajoute un maillage monde float64 ; False si le GUID existe déjà (premier gagnant)."""
        try:
            key = guid.encode("ascii")
        except UnicodeEncodeError as exc:
            raise ValueError("GUID non ASCII") from exc
        if not 1 <= len(key) <= 22:
            raise ValueError("GUID de 1 à 22 octets attendu")
        if self._broken is not None:
            raise MeshStoreBroken(self._broken)
        if key in self._rows:
            self._duplicates += 1
            return False
        world = np.asarray(verts, dtype="<f8").reshape(-1, 3)
        tris = np.asarray(faces, dtype=FACES_DTYPE).reshape(-1, 3)
        if len(world):
            origin = world.min(axis=0)
            bbox_max = world.max(axis=0)
        else:
            origin = np.zeros(3)
            bbox_max = np.zeros(3)
        rel = (world - origin).astype(VERTS_DTYPE)
        try:
            self._verts_fh.write(rel.tobytes())
            self._faces_fh.write(tris.tobytes())
        except OSError as exc:
            self._broken = type(exc).__name__
            self._close_files()
            raise MeshStoreBroken(self._broken) from exc
        self._rows[key] = (
            key,
            tuple(origin),
            tuple(bbox_max),
            self._vertices,
            len(rel),
            self._triangles,
            len(tris),
        )
        self._vertices += len(rel)
        self._triangles += len(tris)
        return True

    def _close_files(self) -> None:
        for fh in (self._verts_fh, self._faces_fh):
            with contextlib.suppress(OSError):
                fh.close()

    def close(self, *, complete: bool = True) -> dict[str, Any]:
        """Réécrit les en-têtes, écrit l'index puis le manifeste ; idempotent."""
        if self._manifest is not None:
            return self._manifest
        if self._broken is not None:
            raise MeshStoreBroken(self._broken)
        try:
            self._verts_fh.flush()
            self._faces_fh.flush()
            _write_header(self._verts_fh, VERTS_DTYPE, self._vertices)
            _write_header(self._faces_fh, FACES_DTYPE, self._triangles)
        finally:
            self._close_files()
        index = np.array(list(self._rows.values()), dtype=INDEX_DTYPE)
        index = index[np.argsort(index["guid"], kind="stable")]
        np.save(self._dir / ARRAYS["index"], index, allow_pickle=False)
        manifest: dict[str, Any] = {
            "format": FORMAT,
            "version": VERSION,
            "unit": UNIT,
            "complete": bool(complete),
            "elements": len(self._rows),
            "vertices": self._vertices,
            "triangles": self._triangles,
            "arrays": dict(ARRAYS),
            "ifcopenshell": self._ifcopenshell,
            "geometry_settings": self._settings,
        }
        text = json.dumps(manifest, ensure_ascii=False, allow_nan=False, sort_keys=True)
        tmp = self._dir / (MANIFEST + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, self._dir / MANIFEST)
        self._manifest = manifest
        return manifest

    def abort(self) -> None:
        """Ferme les fichiers sans manifeste : le magasin reste illisible, c'est voulu."""
        self._close_files()


class MeshStore(Mapping[str, tuple[np.ndarray, np.ndarray]]):
    """Lecteur : index en mémoire, sommets et faces en memmap lecture seule."""

    def __init__(self, directory: str | os.PathLike[str]) -> None:
        self._dir = Path(directory)
        self._verts: np.ndarray | None = None
        self._faces: np.ndarray | None = None
        try:
            manifest = json.loads((self._dir / MANIFEST).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise MeshStoreError("magasin sans manifeste") from exc
        if not isinstance(manifest, dict):
            raise MeshStoreError("manifeste invalide")
        if manifest.get("format") != FORMAT:
            raise MeshStoreError(f"format inattendu : {manifest.get('format')!r}")
        if manifest.get("version") != VERSION:
            raise MeshStoreError(f"version inattendue : {manifest.get('version')!r}")
        self.manifest: dict[str, Any] = manifest
        self.complete: bool = manifest.get("complete") is True
        try:
            n_v = int(manifest["vertices"])
            n_f = int(manifest["triangles"])
            n_e = int(manifest["elements"])
            index = np.load(self._dir / ARRAYS["index"], allow_pickle=False).copy()
        except (KeyError, TypeError, ValueError, OSError) as exc:
            raise MeshStoreError("index ou comptes illisibles") from exc
        if index.dtype != INDEX_DTYPE or index.ndim != 1:
            raise MeshStoreError("index de type inattendu")
        if n_e != len(index):
            raise MeshStoreError("nombre d'éléments incohérent")
        if len(index) and (
            (index["v_start"] + index["v_count"] > n_v).any()
            or (index["f_start"] + index["f_count"] > n_f).any()
            or (index["v_start"] < 0).any()
            or (index["f_start"] < 0).any()
        ):
            raise MeshStoreError("index hors des tableaux")
        self.index = index
        self._verts = self._open("verts", n_v, VERTS_DTYPE)
        self._faces = self._open("faces", n_f, FACES_DTYPE)

    def _open(self, name: str, rows: int, dtype: np.dtype[Any]) -> np.ndarray:
        if rows <= 0:
            if rows < 0:
                raise MeshStoreError("compte négatif")
            return np.zeros((0, 3), dtype=dtype)
        try:
            arr = np.load(self._dir / ARRAYS[name], mmap_mode="r")
        except (OSError, ValueError) as exc:
            raise MeshStoreError(f"tableau {name} illisible") from exc
        if arr.shape != (rows, 3) or arr.dtype != dtype:
            del arr
            raise MeshStoreError(f"forme incohérente pour {name}")
        return arr

    def __getitem__(self, guid: str) -> tuple[np.ndarray, np.ndarray]:
        if self._verts is None or self._faces is None:
            raise MeshStoreError("magasin fermé")
        key = guid.encode("ascii", "ignore")
        pos = int(np.searchsorted(self.index["guid"], key))
        if pos >= len(self.index) or self.index["guid"][pos] != key:
            raise KeyError(guid)
        row = self.index[pos]
        v0, f0 = int(row["v_start"]), int(row["f_start"])
        verts = self._verts[v0 : v0 + int(row["v_count"])].astype("<f8")
        faces = np.array(self._faces[f0 : f0 + int(row["f_count"])], dtype=FACES_DTYPE)
        return np.asarray(row["origin"], dtype="<f8") + verts, faces

    def __contains__(self, guid: object) -> bool:
        if not isinstance(guid, str):
            return False
        key = guid.encode("ascii", "ignore")
        pos = int(np.searchsorted(self.index["guid"], key))
        return pos < len(self.index) and bool(self.index["guid"][pos] == key)

    def __len__(self) -> int:
        return len(self.index)

    def __iter__(self) -> Iterator[str]:
        return (bytes(g).decode("ascii") for g in self.index["guid"])

    def close(self) -> None:
        self._verts = None
        self._faces = None
        gc.collect()

    def __enter__(self) -> MeshStore:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def remove_store(
    directory: str | os.PathLike[str],
    *,
    retries: int = 5,
    delay: float = 0.2,
    sleep: Callable[[float], None] = time.sleep,
) -> bool:
    """Efface le dossier avec réessais sur PermissionError ; jamais d'exception."""
    path = Path(directory)
    for attempt in range(max(1, retries)):
        if not path.exists():
            return True
        try:
            shutil.rmtree(path)
        except PermissionError:
            if attempt + 1 < retries:
                gc.collect()
                sleep(delay)
        except OSError:
            return not path.exists()
        else:
            return True
    return not path.exists()


def store_bytes(directory: str | os.PathLike[str]) -> int:
    """Somme des tailles des fichiers du dossier (0 s'il est absent)."""
    path = Path(directory)
    if not path.is_dir():
        return 0
    return sum(p.stat().st_size for p in path.iterdir() if p.is_file())


def contract_constants() -> dict[str, Any]:
    """Constantes du contrat, comparées par test au bloc JSON du document."""
    fields: list[list[Any]] = []
    for name in INDEX_DTYPE.names or ():
        dt = INDEX_DTYPE.fields[name][0]
        fields.append([name, dt.base.str, list(dt.shape)])
    return {
        "format": FORMAT,
        "version": VERSION,
        "unit": UNIT,
        "dir": STORE_DIR,
        "manifest": MANIFEST,
        "header_bytes": HEADER_BYTES,
        "verts_dtype": VERTS_DTYPE.str,
        "faces_dtype": FACES_DTYPE.str,
        "arrays": dict(ARRAYS),
        "index_fields": fields,
    }
