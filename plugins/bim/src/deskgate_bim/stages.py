# SPDX-License-Identifier: MIT
"""Mesure par étape d'un job : durée, temps processeur, mémoire engagée, pic d'étape.

Module autonome (bibliothèque standard et `ctypes`), jamais d'import du cœur ni d'IfcOpenShell.
Décisions du conseil : mémoire *engagée* uniquement (`PeakJobMemoryUsed` du Job et `PrivateUsage`
du processus), jamais le working set, `tracemalloc` ni `psutil` ; durée par `perf_counter` ;
temps processeur par `GetProcessTimes` (via `time.process_time`).

Le journal `stages.jsonl` est vidé à chaque ligne : un processus tué au milieu d'une étape laisse
une ligne `begin` sans `end` pour cette étape. Aucune erreur de mesure ne fait échouer l'appelant.
"""

from __future__ import annotations

import ctypes
import json
import math
import os
import sys
import threading
import time
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager, suppress
from ctypes import wintypes
from typing import Any

SCHEMA = 1
MIB = 1024 * 1024
BLIND_GAP_S = 1.0
DEFAULT_SAMPLER_HZ = 10.0
MAX_NOTES = 20
MAX_NOTE_CHARS = 300
SAMPLER_THREAD = "deskgate-stages-sampler"

JobObjectBasicAccountingInformation = 1
JobObjectExtendedLimitInformation = 9


# --- Lecteurs Windows (structures dupliquées de deskgate.jobobject, jamais importé) -------------


class JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", wintypes.LARGE_INTEGER),
        ("PerJobUserTimeLimit", wintypes.LARGE_INTEGER),
        ("LimitFlags", wintypes.DWORD),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", wintypes.DWORD),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", wintypes.DWORD),
        ("SchedulingClass", wintypes.DWORD),
    ]


class IO_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("ReadOperationCount", ctypes.c_ulonglong),
        ("WriteOperationCount", ctypes.c_ulonglong),
        ("OtherOperationCount", ctypes.c_ulonglong),
        ("ReadTransferCount", ctypes.c_ulonglong),
        ("WriteTransferCount", ctypes.c_ulonglong),
        ("OtherTransferCount", ctypes.c_ulonglong),
    ]


class JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", JOBOBJECT_BASIC_LIMIT_INFORMATION),
        ("IoInfo", IO_COUNTERS),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),  # jamais lu : seul le pic nous intéresse
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


class JOBOBJECT_BASIC_ACCOUNTING_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("TotalUserTime", wintypes.LARGE_INTEGER),
        ("TotalKernelTime", wintypes.LARGE_INTEGER),
        ("ThisPeriodTotalUserTime", wintypes.LARGE_INTEGER),
        ("ThisPeriodTotalKernelTime", wintypes.LARGE_INTEGER),
        ("TotalPageFaultCount", wintypes.DWORD),
        ("TotalProcesses", wintypes.DWORD),
        ("ActiveProcesses", wintypes.DWORD),
        ("TotalTerminatedProcesses", wintypes.DWORD),
    ]


class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
        ("PrivateUsage", ctypes.c_size_t),
    ]


_win: tuple[Any, Any] | None = None
_win_tried = False


def _libs() -> tuple[Any, Any] | None:
    """Charge kernel32 et psapi une fois ; None hors Windows ou si le chargement échoue."""
    global _win, _win_tried
    if _win_tried:
        return _win
    _win_tried = True
    if sys.platform != "win32":
        return None
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        k32.GetCurrentProcess.argtypes = []
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        k32.QueryInformationJobObject.argtypes = [
            wintypes.HANDLE,
            ctypes.c_int,
            wintypes.LPVOID,
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
        ]
        k32.QueryInformationJobObject.restype = wintypes.BOOL
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(PROCESS_MEMORY_COUNTERS_EX),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        _win = (k32, psapi)
    except (OSError, AttributeError):
        _win = None
    return _win


def _memory_counters() -> PROCESS_MEMORY_COUNTERS_EX | None:
    libs = _libs()
    if libs is None:
        return None
    k32, psapi = libs
    try:
        info = PROCESS_MEMORY_COUNTERS_EX()
        info.cb = ctypes.sizeof(info)
        if not psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(info), info.cb):
            return None
        return info
    except (OSError, ValueError, ctypes.ArgumentError):
        return None


def process_commit() -> int | None:
    """Mémoire engagée (`PrivateUsage`, octets) du processus courant."""
    info = _memory_counters()
    return int(info.PrivateUsage) if info is not None else None


def process_peak_commit() -> int | None:
    """Pic de mémoire engagée (`PeakPagefileUsage`, octets) du processus courant."""
    info = _memory_counters()
    return int(info.PeakPagefileUsage) if info is not None else None


# Le Job lu par un handle NULL est le Job *immédiat* du processus (celui du lanceur du venv),
# pas forcément celui de Deskgate. On ne lit jamais `JobMemoryLimit`.
def job_peak() -> int | None:
    """`PeakJobMemoryUsed` (octets) du Job immédiat ; 0 ou échec -> None."""
    libs = _libs()
    if libs is None:
        return None
    try:
        info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        if not libs[0].QueryInformationJobObject(
            None, JobObjectExtendedLimitInformation, ctypes.byref(info), ctypes.sizeof(info), None
        ):
            return None
        peak = int(info.PeakJobMemoryUsed)
        return peak if peak > 0 else None
    except (OSError, ValueError, ctypes.ArgumentError):
        return None


def job_cpu_seconds() -> float | None:
    """Temps processeur cumulé (utilisateur + noyau) du Job immédiat, en secondes."""
    libs = _libs()
    if libs is None:
        return None
    try:
        info = JOBOBJECT_BASIC_ACCOUNTING_INFORMATION()
        if not libs[0].QueryInformationJobObject(
            None,
            JobObjectBasicAccountingInformation,
            ctypes.byref(info),
            ctypes.sizeof(info),
            None,
        ):
            return None
        return (int(info.TotalUserTime) + int(info.TotalKernelTime)) / 1e7
    except (OSError, ValueError, ctypes.ArgumentError):
        return None


def process_cpu_seconds() -> float:
    """Temps processeur du processus : `GetProcessTimes` sous Windows (`time.process_time`)."""
    return time.process_time()


# --- Outils numériques ---------------------------------------------------------------------------


def _num(x: Any, digits: int | None = 3) -> float | None:
    """Flottant fini arrondi, sinon None (JSON strict : jamais de NaN ni d'infini)."""
    if x is None or isinstance(x, bool):
        return None
    try:
        v = float(x)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(v):
        return None
    return round(v, digits) if digits is not None else v


def _mb(nbytes: Any) -> int | None:
    v = _num(nbytes, None)
    return None if v is None else round(v / MIB)


class Recorder:
    """Enregistre des étapes séquentielles nommées ; un nom répété est agrégé."""

    def __init__(
        self,
        *,
        jsonl_path: str | os.PathLike[str] | None = None,
        sampler_hz: float = DEFAULT_SAMPLER_HZ,
        clock: Callable[[], float] = time.perf_counter,
        wall: Callable[[], float] = time.time,
        commit: Callable[[], int | None] = process_commit,
        peak: Callable[[], int | None] = job_peak,
        cpu: Callable[[], float] = process_cpu_seconds,
        job_cpu: Callable[[], float | None] = job_cpu_seconds,
        peak_commit: Callable[[], int | None] = process_peak_commit,
        line_extra: Mapping[str, Any] | None = None,
    ) -> None:
        self._line_extra: dict[str, Any] = dict(line_extra) if line_extra else {}
        self._clock = clock
        self._wall = wall
        self._commit = commit
        self._peak = peak
        self._cpu = cpu
        self._job_cpu = job_cpu
        self._peak_commit = peak_commit
        self._hz = float(sampler_hz) if sampler_hz and sampler_hz > 0 else 0.0
        self._lock = threading.Lock()
        self._stages: dict[str, dict[str, Any]] = {}
        self._counters: dict[str, float] = {}
        self._notes: list[str] = []
        self._cur: dict[str, Any] | None = None
        self._overhead = 0.0
        self._closed = False
        self._t_close: float | None = None
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._file: Any = None
        self._t0 = self._clock()
        self._cpu0 = self._safe(self._cpu)
        self._job_cpu0 = self._safe(self._job_cpu)
        self._commit0 = self._mem(self._commit)
        if jsonl_path is not None:
            try:
                self._file = open(jsonl_path, "a", encoding="utf-8", newline="\n")  # noqa: SIM115
            except OSError as exc:
                self.note(f"journal des étapes indisponible : {type(exc).__name__}")

    # --- lectures protégées ---

    @staticmethod
    def _safe(fn: Callable[[], Any]) -> Any:
        try:
            return fn()
        except Exception:
            return None

    def _mem(self, fn: Callable[[], Any]) -> Any:
        """Lecture mémoire : None et une seule note si indisponible, jamais d'exception."""
        value = self._safe(fn)
        if value is None:
            self.note("mesure mémoire indisponible")
        return value

    # --- journal ---

    def _write(self, obj: dict[str, Any]) -> None:
        if self._file is None:
            return
        try:
            line = json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            self._file.write(line + "\n")
            self._file.flush()
        except (OSError, ValueError, TypeError) as exc:
            self._file = None
            self.note(f"journal des étapes désactivé : {type(exc).__name__}")

    # --- API ---

    def note(self, message: str) -> None:
        text = str(message)[:MAX_NOTE_CHARS]
        with self._lock:
            if text in self._notes or len(self._notes) >= MAX_NOTES:
                return
            self._notes.append(text)

    def add(self, counter: str, seconds: float) -> None:
        v = _num(seconds, None)
        if v is not None:
            with self._lock:
                self._counters[counter] = self._counters.get(counter, 0.0) + v

    def count(self, counter: str, n: int = 1) -> None:
        with self._lock:
            self._counters[counter] = self._counters.get(counter, 0) + n

    def record_sample(self, t: float, commit_bytes: int | None) -> None:
        with self._lock:
            cur = self._cur
            if cur is None:
                return
            tv = _num(t, None)
            if tv is not None:
                last = cur["last_t"]
                if last is not None:
                    cur["gap_max"] = max(cur["gap_max"], tv - last)
                cur["last_t"] = tv
            cur["samples"] += 1
            cb = _num(commit_bytes, None)
            if cb is not None:
                cur["max_commit"] = cb if cur["max_commit"] is None else max(cur["max_commit"], cb)

    def _sampler(self) -> None:
        period = 1.0 / self._hz
        while not self._stop.wait(period):
            try:
                self.record_sample(self._clock(), self._commit())
            except Exception:
                self.record_sample(self._clock(), None)

    def _start_sampler(self) -> None:
        if self._hz <= 0 or self._thread is not None or self._closed:
            return
        self._thread = threading.Thread(target=self._sampler, name=SAMPLER_THREAD, daemon=True)
        self._thread.start()

    @contextmanager
    def stage(self, name: str) -> Iterator[None]:
        with self._lock:
            busy = self._cur is not None
        if busy:
            self.note(f"étape imbriquée ignorée : {name}")
            yield
            return
        r0 = time.perf_counter()
        t = self._clock()
        wall = self._safe(self._wall)
        cpu = self._safe(self._cpu)
        jcpu = self._safe(self._job_cpu)
        commit = self._mem(self._commit)
        peak = self._mem(self._peak)
        cur: dict[str, Any] = {
            "name": name,
            "t": t,
            "cpu": cpu,
            "jcpu": jcpu,
            "commit": commit,
            "peak": peak,
            "samples": 0,
            "last_t": _num(t, None),
            "gap_max": 0.0,
            "max_commit": None,
        }
        with self._lock:
            self._cur = cur
        self._write(
            {
                **self._line_extra,
                "ev": "begin",
                "stage": name,
                "t": _num(t - self._t0),
                "t_wall": _num(wall),
                "commit_mb": _mb(commit),
                "job_peak_mb": _mb(peak),
            }
        )
        self._overhead += time.perf_counter() - r0
        self._start_sampler()
        try:
            yield
        except BaseException as exc:
            self._end(cur, exc)
            raise
        else:
            self._end(cur, None)

    def _end(self, cur: dict[str, Any], exc: BaseException | None) -> None:
        try:
            self._end_unsafe(cur, exc)
        except Exception:
            with self._lock:
                self._cur = None

    def _end_unsafe(self, cur: dict[str, Any], exc: BaseException | None) -> None:
        r0 = time.perf_counter()
        t_end = self._clock()
        wall = self._safe(self._wall)
        cpu = self._safe(self._cpu)
        jcpu = self._safe(self._job_cpu)
        commit_end = self._mem(self._commit)
        peak_end = self._mem(self._peak)
        with self._lock:
            tv = _num(t_end, None)
            if tv is not None and cur["last_t"] is not None:
                cur["gap_max"] = max(cur["gap_max"], tv - cur["last_t"])
            samples = cur["samples"]
            gap = cur["gap_max"]
            max_commit = cur["max_commit"]
            self._cur = None
        commit_start, peak_start = cur["commit"], cur["peak"]
        if peak_end is not None and peak_start is not None and peak_end > peak_start:
            peak_mb: int | None = _mb(peak_end)
            exact = True
        else:
            known = [v for v in (commit_start, commit_end, max_commit) if v is not None]
            peak_mb = _mb(max(known)) if known else None
            exact = False
        seconds = _num(t_end - cur["t"])
        cpu_s = _num(cpu - cur["cpu"]) if cpu is not None and cur["cpu"] is not None else None
        jcpu_s = _num(jcpu - cur["jcpu"]) if jcpu is not None and cur["jcpu"] is not None else None
        blind = gap > BLIND_GAP_S
        name = cur["name"]
        if blind:
            self.note(f"échantillonneur aveugle pendant {name} (écart max {gap:.1f} s)")
        rec = {
            "seconds": seconds,
            "cpu_s": cpu_s,
            "job_cpu_s": jcpu_s,
            "commit_end_mb": _mb(commit_end),
            "commit_start_mb": _mb(commit_start),
            "job_peak_mb": _mb(peak_end),
            "peak_mb": peak_mb,
            "peak_exact": exact,
            "samples": samples,
            "gap": _num(gap),
            "blind": blind,
            "error": exc is not None,
        }
        line: dict[str, Any] = {
            **self._line_extra,
            "ev": "end",
            "stage": name,
            "t": _num(t_end - self._t0),
            "t_wall": _num(wall),
            "seconds": seconds,
            "cpu_s": cpu_s,
            "job_cpu_s": jcpu_s,
            "commit_mb": rec["commit_end_mb"],
            "job_peak_mb": rec["job_peak_mb"],
            "peak_mb": peak_mb,
            "peak_exact": exact,
            "samples": samples,
            "sample_gap_max_s": rec["gap"],
            "error": rec["error"],
        }
        if exc is not None:
            line["error_type"] = type(exc).__name__
        self._write(line)
        self._aggregate(name, rec)
        self._overhead += time.perf_counter() - r0

    def _aggregate(self, name: str, rec: dict[str, Any]) -> None:
        agg = self._stages.get(name)
        if agg is None:
            self._stages[name] = {"calls": 1, **rec}
            return

        def plus(a: float | None, b: float | None) -> float | None:
            return None if a is None or b is None else a + b

        agg["calls"] += 1
        for key in ("seconds", "cpu_s", "job_cpu_s"):
            agg[key] = plus(agg[key], rec[key])
        agg["commit_end_mb"] = rec["commit_end_mb"]
        agg["job_peak_mb"] = rec["job_peak_mb"]
        if rec["peak_mb"] is not None and (
            agg["peak_mb"] is None or rec["peak_mb"] > agg["peak_mb"]
        ):
            agg["peak_mb"] = rec["peak_mb"]
            agg["peak_exact"] = rec["peak_exact"]
        elif rec["peak_mb"] is not None and rec["peak_mb"] == agg["peak_mb"]:
            agg["peak_exact"] = agg["peak_exact"] or rec["peak_exact"]
        agg["samples"] += rec["samples"]
        if rec["gap"] is not None and (agg["gap"] is None or rec["gap"] > agg["gap"]):
            agg["gap"] = rec["gap"]
        agg["blind"] = agg["blind"] or rec["blind"]
        agg["error"] = agg["error"] or rec["error"]

    def absorb(self, summary: Mapping[str, Any]) -> None:
        """Reprend les étapes, compteurs et notes d'un sous-processus (jamais d'exception)."""
        try:
            stages = summary.get("stages")
            counters = summary.get("counters")
            notes = summary.get("notes")
        except AttributeError:
            return
        if isinstance(stages, list):
            for st in stages:
                with suppress(Exception):
                    self._absorb_stage(st)
        if isinstance(counters, Mapping):
            for key, value in counters.items():
                if isinstance(value, bool) or not isinstance(key, str):
                    continue
                if isinstance(value, int):
                    self.count(key, value)
                elif isinstance(value, float):
                    self.add(key, value)
        if isinstance(notes, list):
            for note in notes:
                if isinstance(note, str):
                    self.note(note)

    def _absorb_stage(self, st: Any) -> None:
        if not isinstance(st, Mapping) or not isinstance(st.get("name"), str):
            return
        name = st["name"]
        calls = int(st.get("calls") or 1)
        rec = {
            "seconds": st.get("seconds"),
            "cpu_s": st.get("cpu_s"),
            "job_cpu_s": st.get("job_cpu_s"),
            "commit_end_mb": st.get("commit_end_mb"),
            "commit_start_mb": st.get("commit_start_mb"),
            "job_peak_mb": st.get("job_peak_mb"),
            "peak_mb": st.get("peak_mb"),
            "peak_exact": bool(st.get("peak_exact")),
            "samples": int(st.get("samples") or 0),
            "gap": st.get("sample_gap_max_s"),
            "blind": bool(st.get("sampler_blind")),
            "error": bool(st.get("error")),
        }
        with self._lock:
            if name not in self._stages:
                self._stages[name] = {"calls": calls, **rec}
                return
        self._aggregate(name, rec)
        with self._lock:
            self._stages[name]["calls"] += calls - 1

    def close(self, *, write_close: bool = True) -> None:
        if self._closed:
            return
        self._closed = True
        self._stop.set()
        thread = self._thread
        if thread is not None:
            thread.join(timeout=1.0)
        self._t_close = self._clock()
        if write_close:
            self._write({"ev": "close", "total_s": _num(self._t_close - self._t0)})
        if self._file is not None:
            with suppress(OSError):
                self._file.close()
            self._file = None

    def summary(self) -> dict[str, Any]:
        t_now = self._t_close if self._t_close is not None else self._clock()
        cpu = self._safe(self._cpu)
        jcpu = self._safe(self._job_cpu)
        with self._lock:
            stages = [
                {
                    "name": name,
                    "calls": a["calls"],
                    "seconds": _num(a["seconds"]),
                    "cpu_s": _num(a["cpu_s"]),
                    "job_cpu_s": _num(a["job_cpu_s"]),
                    "commit_start_mb": a["commit_start_mb"],
                    "commit_end_mb": a["commit_end_mb"],
                    "job_peak_mb": a["job_peak_mb"],
                    "peak_mb": a["peak_mb"],
                    "peak_exact": a["peak_exact"],
                    "samples": a["samples"],
                    "sample_gap_max_s": _num(a["gap"]),
                    "sampler_blind": a["blind"],
                    "error": a["error"],
                }
                for name, a in self._stages.items()
            ]
            counters: dict[str, Any] = {
                k: (v if isinstance(v, int) else _num(v)) for k, v in self._counters.items()
            }
            notes = list(self._notes)
        derived: dict[str, float] = {}
        by_name = {s["name"]: s for s in stages}
        for stage_name, counter, key, factor in (
            ("images", "images", "image_ms", 1000.0),
            ("bcf_write", "bcf_topics", "bcf_ms_per_topic", 1000.0),
        ):
            st = by_name.get(stage_name)
            n = counters.get(counter)
            if st and st["seconds"] is not None and isinstance(n, int | float) and n > 0:
                value = _num(st["seconds"] * factor / n, 3)
                if value is not None:
                    derived[key] = value
        peaks = [s["job_peak_mb"] for s in stages if s["job_peak_mb"] is not None]
        return {
            "schema": SCHEMA,
            "clock": "perf_counter",
            "cpu_clock": "GetProcessTimes",
            "job_scope": "immediate",
            "sampler_hz": self._hz,
            "total_s": _num(t_now - self._t0),
            "cpu_s": _num(cpu - self._cpu0) if cpu is not None and self._cpu0 is not None else None,
            "job_cpu_s": (
                _num(jcpu - self._job_cpu0)
                if jcpu is not None and self._job_cpu0 is not None
                else None
            ),
            "start_commit_mb": _mb(self._commit0),
            "peak_job_mb": max(peaks) if peaks else None,
            "peak_process_commit_mb": _mb(self._safe(self._peak_commit)),
            "overhead_s": _num(self._overhead),
            "stages": stages,
            "counters": counters,
            "derived": derived,
            "notes": notes,
        }
