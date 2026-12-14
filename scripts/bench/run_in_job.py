# SPDX-License-Identifier: MIT
"""Pilote de banc : lance le worker du SDK (ou un script) dans un Job Object et le mesure.

Sans runner, sans base, sans n8n : le plafond mémoire et le délai sont des arguments, le
`runner.toml` de l'utilisateur n'est jamais lu ni modifié. Le pilote échantillonne le Job depuis
son propre processus (pic du Job, somme des mémoires engagées, mémoire physique libre), ce qui le
rend insensible au verrou Python du plugin. `run.json` ne contient aucun chemin.

Usage :
    run_in_job.py worker --python <exe> --params <params.json> --out <dossier> [...]
    run_in_job.py script --python <exe> --out <dossier> [...] -- <script.py> [arguments ...]
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import threading
import time
from ctypes import wintypes
from pathlib import Path
from typing import Any

from deskgate.core.env import build_env
from deskgate.jobobject import (
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION,
    JobHandle,
    JobObjectExtendedLimitInformation,
    create_job,
    k32,
    spawn_in_job,
)

REPO = Path(__file__).resolve().parents[2]
WORKER = REPO / "src" / "deskgate_sdk" / "run.py"
MIB = 1024 * 1024
DEFAULT_MEMORY_MB = 24576
DEFAULT_TIMEOUT_S = 10800
JobObjectBasicProcessIdList = 3
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PROCESS_VM_READ = 0x0010


class JOBOBJECT_BASIC_PROCESS_ID_LIST(ctypes.Structure):
    _fields_ = [
        ("NumberOfAssignedProcesses", wintypes.DWORD),
        ("NumberOfProcessIdsInList", wintypes.DWORD),
        ("ProcessIdList", ctypes.c_size_t * 64),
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


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
k32.OpenProcess.restype = wintypes.HANDLE
k32.K32GetProcessMemoryInfo.argtypes = [
    wintypes.HANDLE,
    ctypes.POINTER(PROCESS_MEMORY_COUNTERS_EX),
    wintypes.DWORD,
]
k32.K32GetProcessMemoryInfo.restype = wintypes.BOOL
k32.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(MEMORYSTATUSEX)]
k32.GlobalMemoryStatusEx.restype = wintypes.BOOL


def _job_peak_bytes(job: JobHandle) -> int:
    info = JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
    ok = k32.QueryInformationJobObject(
        job.handle,
        JobObjectExtendedLimitInformation,
        ctypes.byref(info),
        ctypes.sizeof(info),
        None,
    )
    return int(info.PeakJobMemoryUsed) if ok else 0


def _job_pids(job: JobHandle) -> list[int]:
    lst = JOBOBJECT_BASIC_PROCESS_ID_LIST()
    if not k32.QueryInformationJobObject(
        job.handle, JobObjectBasicProcessIdList, ctypes.byref(lst), ctypes.sizeof(lst), None
    ):
        return []
    n = min(int(lst.NumberOfProcessIdsInList), 64)
    return [int(lst.ProcessIdList[i]) for i in range(n)]


def _private_usage(pid: int) -> int:
    h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ, False, pid)
    if not h:
        return 0
    try:
        c = PROCESS_MEMORY_COUNTERS_EX()
        c.cb = ctypes.sizeof(c)
        if k32.K32GetProcessMemoryInfo(h, ctypes.byref(c), c.cb):
            return int(c.PrivateUsage)
        return 0
    finally:
        k32.CloseHandle(h)


def _phys_mb() -> tuple[int, int]:
    """(disponible, total) en Mio ; (0, 0) si la lecture échoue."""
    s = MEMORYSTATUSEX()
    s.dwLength = ctypes.sizeof(s)
    if not k32.GlobalMemoryStatusEx(ctypes.byref(s)):
        return 0, 0
    return int(s.ullAvailPhys // MIB), int(s.ullTotalPhys // MIB)


class JobSampler(threading.Thread):
    """Échantillonne le Job à `hz` Hz et écrit une ligne JSON par échantillon."""

    def __init__(self, job: JobHandle, path: Path, hz: float) -> None:
        super().__init__(daemon=True)
        self._job = job
        self._path = path
        self._period = 1.0 / hz
        self._stop_evt = threading.Event()
        self.samples = 0
        self.peak_commit_sum_mb = 0
        self.avail_start: int | None = None
        self.avail_min: int | None = None

    def run(self) -> None:
        avail = 0
        last_avail = 0.0
        with self._path.open("w", encoding="utf-8") as out:
            while True:
                now = time.perf_counter()
                if now - last_avail >= 1.0:
                    avail = _phys_mb()[0]
                    last_avail = now
                    if self.avail_start is None:
                        self.avail_start = avail
                    self.avail_min = avail if self.avail_min is None else min(self.avail_min, avail)
                try:
                    pids = _job_pids(self._job)
                    commit = sum(_private_usage(p) for p in pids) // MIB
                    peak = _job_peak_bytes(self._job) // MIB
                except ValueError:  # poignée fermée
                    break
                self.peak_commit_sum_mb = max(self.peak_commit_sum_mb, commit)
                self.samples += 1
                out.write(
                    json.dumps(
                        {
                            "t": now,
                            "t_wall": time.time(),
                            "job_peak_mb": peak,
                            "commit_sum_mb": commit,
                            "processes": len(pids),
                            "avail_mb": avail,
                        }
                    )
                    + "\n"
                )
                out.flush()
                if self._stop_evt.wait(self._period):
                    break

    def stop(self) -> None:
        self._stop_evt.set()
        self.join(2)


def _run_text(argv: list[str], cwd: Path | None = None) -> str | None:
    try:
        r = subprocess.run(  # noqa: S603  argv en liste, sans shell
            argv,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
            cwd=cwd,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    out = (r.stdout or r.stderr).strip()
    return out if r.returncode == 0 and out else None


def _git(*args: str) -> str | None:
    exe = shutil.which("git")
    return _run_text([exe, *args], cwd=REPO) if exe else None


def _sha256(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def _usage(msg: str) -> int:
    print(f"Erreur d'usage : {msg}", file=sys.stderr)
    return 2


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _prepare_worker(args: argparse.Namespace, out: Path) -> tuple[list[str], Path, str]:
    params = _load_json(Path(args.params))
    settings = _load_json(Path(args.settings)) if args.settings else {}
    work = out / "work"
    work.mkdir(parents=True, exist_ok=True)
    if any(work.iterdir()):
        raise FileExistsError("le dossier work n'est pas vide")
    payload = {
        "protocol": 1,
        "job_id": args.label,
        "capability": "ifc.clash",
        "entry": args.entry,
        "params": params,
        "work_dir": str(work.resolve()).replace("\\", "/"),
        "sys_path": [str(Path(p).resolve()) for p in (args.sys_path or [])],
        "settings": settings,
    }
    (work / "input.json").write_text(json.dumps(payload), encoding="utf-8")
    argv = [args.python, "-X", "utf8", str(WORKER), "--input", str(work / "input.json")]
    sha = hashlib.sha256(json.dumps(params, sort_keys=True).encode("utf-8")).hexdigest()
    return argv, work, sha


def _classify_worker(work: Path) -> tuple[str, str | None]:
    try:
        res = _load_json(work / "result.json")
    except (OSError, ValueError):
        return "crash", None
    if isinstance(res, dict) and res.get("ok") is True:
        return "ok", None
    err = res.get("error") if isinstance(res, dict) else None
    etype = err.get("type") if isinstance(err, dict) else None
    return "error", str(etype) if etype is not None else "unknown"


def _drive(args: argparse.Namespace) -> int:
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    params_sha: str | None = None
    work: Path | None = None
    try:
        if args.mode == "worker":
            argv, work, params_sha = _prepare_worker(args, out)
            cwd = work
        else:
            script = list(args.script)
            if not script:
                return _usage("script manquant après « -- »")
            argv = [args.python, "-X", "utf8", str(Path(script[0]).resolve()), *script[1:]]
            cwd = out
    except FileExistsError as exc:
        return _usage(str(exc))
    except (OSError, ValueError) as exc:
        return _usage(f"fichier de paramètres illisible ({type(exc).__name__})")

    memory_mb = int(args.memory_mb)
    avail0, total_mb = _phys_mb()
    t_wall_start = time.time()
    t0 = time.perf_counter()
    job = create_job(memory_mb or None)
    sampler: JobSampler | None = None
    timed_out = False
    exit_code: int | None = None
    peak_mb = 0
    try:
        proc = spawn_in_job(
            job,
            argv,
            cwd=str(cwd),
            log_path=str(cwd / "job.log"),
            env=build_env(os.environ),
        )
        sampler = JobSampler(job, out / "jobsamples.jsonl", float(args.sample_hz))
        sampler.start()
        deadline = t0 + float(args.timeout_s)
        try:
            while True:
                try:
                    exit_code = proc.wait(timeout=0.5)
                    break
                except subprocess.TimeoutExpired:
                    if time.perf_counter() >= deadline:
                        job.terminate(1)
                        exit_code = proc.wait()
                        timed_out = True
                        break
        except KeyboardInterrupt:
            job.terminate(1)
            raise
    finally:
        wall = time.perf_counter() - t0
        if sampler is not None:
            sampler.stop()
        try:
            peak_mb = job.peak_memory() // MIB
        except (ValueError, OSError):
            peak_mb = 0
        job.close()
    t_wall_end = time.time()

    error_type: str | None = None
    if timed_out:
        status = "timeout"
    elif args.mode == "worker" and work is not None:
        status, error_type = _classify_worker(work)
    elif exit_code == 0:
        status = "ok"
    else:
        status, error_type = "error", f"exit_{exit_code}"

    py_version = _run_text([args.python, "--version"])
    run = {
        "schema": 1,
        "label": args.label,
        "mode": args.mode,
        "status": status,
        "error_type": error_type,
        "exit_code": exit_code,
        "wall_s": round(wall, 3),
        "peak_job_mb": peak_mb,
        "sampler": {
            "hz": float(args.sample_hz),
            "samples": sampler.samples if sampler else 0,
            "peak_commit_sum_mb": sampler.peak_commit_sum_mb if sampler else 0,
            "avail_mb_start": (sampler.avail_start if sampler else None) or avail0,
            "avail_mb_min": sampler.avail_min if sampler else None,
        },
        "limits": {"memory_mb": memory_mb, "timeout_s": float(args.timeout_s)},
        "params_sha256": params_sha,
        "machine": {
            "cpu": platform.processor(),
            "logical_cpus": os.cpu_count(),
            "ram_mb": total_mb,
            "windows": platform.version(),
            "python": py_version,
        },
        "git": {
            "commit": _git("rev-parse", "HEAD"),
            "describe": _git("describe", "--tags", "--always", "--dirty"),
            "uv_lock_sha256": _sha256(REPO / "uv.lock"),
        },
        "t_wall_start": t_wall_start,
        "t_wall_end": t_wall_end,
    }
    (out / "run.json").write_text(
        json.dumps(run, allow_nan=False, indent=1) + "\n", encoding="utf-8"
    )
    print(json.dumps({"status": status, "out": "run.json"}))
    return 0


def _common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--python", required=True, help="interpréteur du plugin (chemin absolu)")
    p.add_argument("--out", required=True, help="dossier de sortie, hors dépôt")
    p.add_argument(
        "--memory-mb",
        type=int,
        default=DEFAULT_MEMORY_MB,
        help=f"plafond mémoire du Job en Mio, 0 = sans plafond (défaut {DEFAULT_MEMORY_MB})",
    )
    p.add_argument(
        "--timeout-s",
        type=float,
        default=DEFAULT_TIMEOUT_S,
        help=f"délai en secondes (défaut {DEFAULT_TIMEOUT_S})",
    )
    p.add_argument("--sample-hz", type=float, default=10.0, help="fréquence d'échantillonnage")
    p.add_argument("--label", default="run", help="étiquette du run")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pilote de banc en Job Object")
    sub = parser.add_subparsers(dest="mode", required=True)
    w = sub.add_parser("worker", help="lance le worker réel du SDK")
    _common(w)
    w.add_argument("--params", required=True, help="params.json de la tâche")
    w.add_argument("--entry", default="deskgate_bim.clash:run", help="module:fonction du plugin")
    w.add_argument("--settings", help="settings.json du plugin")
    w.add_argument("--sys-path", action="append", help="dossier ajouté à sys.path (répétable)")
    s = sub.add_parser("script", help="lance un script quelconque")
    _common(s)
    s.add_argument("script", nargs=argparse.REMAINDER, help="-- script.py [arguments ...]")
    args = parser.parse_args(argv)
    if args.mode == "script" and args.script and args.script[0] == "--":
        args.script = args.script[1:]
    return _drive(args)


if __name__ == "__main__":
    sys.exit(main())
