"""Thread `engine` : jusqu'à `max_parallel_jobs` tâches, chacune dans son Job Object.

L'engine est le seul écrivain des transitions `running -> *` (la recovery au démarrage écrit
`running -> interrupted`). `tick()` fait un tour complet et se teste sans thread, avec un
launcher et des horloges injectés ; `run()` n'est que la boucle de réveil autour de `tick()`.

Politique d'erreur : une erreur SQLite transitoire (`OperationalError` : verrou, occupation, E/S)
est journalisée, la connexion rouverte et le tour rejoué avec back-off sans toucher au Job en
cours, un verdict non écrit étant rejoué au tour suivant ; au-delà de `MAX_DB_ERRORS` erreurs
consécutives, ou sur toute autre erreur interne, le thread meurt (`failed`, `on_fatal`) et le
superviseur du runner conclut la tâche en `interrupted` puis recrée le thread. Limite connue : un
thread bloqué (et non mort) n'est pas recréé ; /health le signale en `stale`.
"""

from __future__ import annotations

import contextlib
import json
import logging
import os
import shutil
import stat
import sys
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PureWindowsPath
from typing import Any, Protocol

from deskgate import store
from deskgate.core.admission import admissible, cpu_share
from deskgate.core.config import RunnerConfig
from deskgate.core.env import build_env, mcp_env_var
from deskgate.core.health import (
    ENGINE_STALE_FLOOR_S,
    ThreadState,
    stale_threshold,
    thread_state,
)
from deskgate.core.jobspec import JOB_ID_RE
from deskgate.core.outcome import (
    ENGINE_ERROR,
    MEMORY_LIMIT,
    PLUGIN_ERROR,
    SPAWN_FAILED,
    Verdict,
    kill_verdict,
    memory_exhausted,
    verdict,
)
from deskgate.core.paths import (
    PathDenied,
    Resolver,
    convert_mcp_arguments,
    convert_path_params,
    default_resolver,
    host_to_container,
    validate_artifact_path,
)
from deskgate.core.payload import CALLBACK_MAX_BYTES, build_callback, encode
from deskgate.core.states import (
    CANCELLED,
    FAILED,
    RUNNING,
    SUCCEEDED,
    Observation,
    step,
)
from deskgate.core.worker_protocol import (
    PROTOCOL,
    RESULT_MAX_BYTES,
    ProgressEvent,
    ResultError,
    ResultOk,
    WorkerInput,
    parse_event,
    parse_result,
)
from deskgate.jobobject import create_job, spawn_in_job

logger = logging.getLogger("deskgate.engine")

EVENTS_READ_MAX = 1_048_576
WAIT_AFTER_KILL_S = 5.0
RELEASE_WAIT_S = 2.0  # attente des processus du Job avant d'effacer leur dossier courant
MAX_DB_ERRORS = 5
CPU_SHARE_VAR = "DESKGATE_CPU_SHARE"


def _default_backoff(errors: int) -> float:
    return float(min(30, 2**errors))


@dataclass(frozen=True)
class LaunchSpec:
    argv: list[str]
    cwd: str
    log_path: str
    env: dict[str, str]
    memory_mb: int | None


class ProcLike(Protocol):
    pid: int

    def poll(self) -> int | None: ...

    def wait(self, timeout: float | None = None) -> int: ...


class JobLike(Protocol):
    def terminate(self, exit_code: int = 1) -> None: ...

    def active_processes(self) -> int: ...

    def peak_memory(self) -> int: ...

    def close(self) -> None: ...


Launcher = Callable[[LaunchSpec], tuple[JobLike, ProcLike]]


def default_launcher(spec: LaunchSpec) -> tuple[JobLike, ProcLike]:
    """Crée le Job Object puis lance le worker dedans ; en cas d'échec, ferme le Job."""
    job = create_job(spec.memory_mb)
    try:
        proc = spawn_in_job(job, spec.argv, cwd=spec.cwd, log_path=spec.log_path, env=spec.env)
    except BaseException:
        job.close()
        raise
    return job, proc


def _utcnow() -> datetime:
    return datetime.now(UTC)


@dataclass
class _Running:
    job_id: str
    capability: str
    work_dir: Path
    job: JobLike
    proc: ProcLike
    deadline: float
    cancel_sent_at: float | None = None
    events_off: int = 0
    memory_mb: int | None = None
    control_dir: Path | None = None


@dataclass(frozen=True)
class _Unsettled:
    """Verdict calculé mais non écrit (base occupée) : rejoué au tour suivant."""

    job_id: str
    outcome: Verdict
    result_json: str | None


MCP_ENTRY = "deskgate.workers.mcp_call:run"


class Engine:
    def __init__(
        self,
        *,
        db_path: Path,
        config: RunnerConfig,
        worker_script: Path,
        launcher: Launcher = default_launcher,
        clock: Callable[[], float] = time.monotonic,
        wall: Callable[[], datetime] = _utcnow,
        poll: float = 0.5,
        grace: float = 10.0,
        base_env: Mapping[str, str] | None = None,
        resolver: Resolver = default_resolver,
        callback_max_bytes: int = CALLBACK_MAX_BYTES,
        runner_python: str | None = None,
        connect: Callable[[Path], store.Connection] = store.connect,
        backoff: Callable[[int], float] = _default_backoff,
        max_db_errors: int = MAX_DB_ERRORS,
        control_root: Path | None = None,
        keep_control_dirs: bool = False,
    ) -> None:
        self._connect = connect
        self._backoff = backoff
        self._max_db_errors = max_db_errors
        self._unsettled: list[_Unsettled] = []
        self._db_path = db_path
        self._control_root = (
            control_root if control_root is not None else db_path.parent / "control"
        )
        self._keep_control_dirs = keep_control_dirs  # réservé aux tests
        self._config = config
        self._worker_script = worker_script
        self._launcher = launcher
        self._clock = clock
        self._wall = wall
        self._poll = poll
        self._grace = grace
        self._base_env = base_env
        self._resolver = resolver
        self._runner_python = runner_python or sys.executable
        self._callback_max_bytes = callback_max_bytes
        self._conn: store.Connection | None = None
        self._running: dict[str, _Running] = {}
        self._stop = threading.Event()
        self._wake = threading.Event()
        self._thread: threading.Thread | None = None
        self.on_fatal: Callable[[], None] | None = None
        self.failed = False
        self.last_tick_at: float | None = None
        self._started_at: float | None = None

    @property
    def running_job_ids(self) -> tuple[str, ...]:
        return tuple(self._running)

    @property
    def running_job_id(self) -> str | None:
        """Première tâche en cours (ordre de lancement), None si aucune."""
        return next(iter(tuple(self._running)), None)

    # ------------------------------------------------------------------ tour

    def _connection(self) -> store.Connection:
        if self._conn is None:
            self._conn = self._connect(self._db_path)
        return self._conn

    def _drop_connection(self) -> None:
        if self._conn is not None:
            with contextlib.suppress(Exception):
                self._conn.close()
            self._conn = None

    def tick(self) -> None:
        """Un tour : rejouer les verdicts, remplir les places libres, observer chaque tâche."""
        self.last_tick_at = self._clock()
        conn = self._connection()
        if self._unsettled:
            self._settle_all(conn)
            return
        self._fill(conn)
        busy: store.OperationalError | None = None
        for cur in list(self._running.values()):
            try:
                self._observe(conn, cur)
            except store.OperationalError as exc:
                # Les autres tâches sont suivies quand même : chaque verdict non écrit est gardé.
                busy = busy or exc
        if busy is not None:
            raise busy

    def _fill(self, conn: store.Connection) -> None:
        """Lance dans l'ordre d'arrivée strict tant que places et budget le permettent."""
        ex = self._config.execution
        last_refused: str | None = None
        while len(self._running) < ex.max_parallel_jobs:
            head = store.peek_next(conn)
            if head is None:
                return
            job_id, cap_id = head
            cap = self._config.capabilities.get(cap_id)
            if cap is not None and not admissible(
                [r.memory_mb for r in self._running.values()],
                cap.memory_mb,
                ex.max_parallel_jobs,
                ex.memory_budget_mb,
            ):
                return  # la tête attend ; jamais de plus récente à sa place
            row = store.claim_job(conn, job_id, ex.max_parallel_jobs, self._wall())
            if row is None:
                if last_refused == job_id:  # garde en base (lignes running orphelines)
                    return
                last_refused = job_id
                continue  # annulée entre-temps : regarder la nouvelle tête
            self._launch(conn, row)

    # -------------------------------------------------------------- lancement

    def _store_verdict(
        self, conn: store.Connection, job_id: str, outcome: Verdict, result_json: str | None
    ) -> None:
        try:
            store.finish(
                conn,
                job_id,
                from_status=RUNNING,
                to_status=outcome.status,
                result_json=result_json,
                error_code=outcome.error_code,
                error_message=outcome.error_message,
                now=self._wall(),
            )
        except store.StaleTransition:
            logger.warning("Transition obsolète pour la tâche %s.", job_id)
        except store.OperationalError:
            self._unsettled.append(_Unsettled(job_id, outcome, result_json))
            logger.warning(
                "Verdict de la tâche %s non écrit (base occupée) : nouvel essai au prochain tour.",
                job_id,
            )
            raise

    def _settle_all(self, conn: store.Connection) -> None:
        for pending in list(self._unsettled):
            try:
                store.finish(
                    conn,
                    pending.job_id,
                    from_status=RUNNING,
                    to_status=pending.outcome.status,
                    result_json=pending.result_json,
                    error_code=pending.outcome.error_code,
                    error_message=pending.outcome.error_message,
                    now=self._wall(),
                )
            except store.StaleTransition:
                logger.warning("Transition obsolète pour la tâche %s.", pending.job_id)
            self._unsettled.remove(pending)

    def _fail(self, conn: store.Connection, job_id: str, code: str, message: str) -> None:
        self._store_verdict(conn, job_id, Verdict(FAILED, code, message), None)

    def _launch(self, conn: store.Connection, row: store.JobRow) -> None:
        try:
            self._launch_inner(conn, row)
        except store.OperationalError:
            raise
        except Exception:
            logger.exception("Erreur interne au lancement de la tâche %s.", row.id)
            self._running.pop(row.id, None)
            self._fail(conn, row.id, ENGINE_ERROR, "Erreur interne de l'engine.")

    def _launch_inner(self, conn: store.Connection, row: store.JobRow) -> None:
        cap = self._config.capabilities.get(row.capability)
        if cap is None:
            self._fail(conn, row.id, SPAWN_FAILED, "Capacité absente de la configuration.")
            return
        try:
            # Revalidation au lancement : une jonction a pu changer depuis la soumission.
            raw = _params(row.params_json)
            if cap.kind == "mcp":
                params = convert_mcp_arguments(
                    raw,
                    self._config.mcp_path_arguments(),
                    self._config.mappings(),
                    self._config.paths.allowed_roots,
                    self._resolver,
                )
            else:
                params = convert_path_params(
                    raw,
                    cap.path_params,
                    self._config.mappings(),
                    self._config.paths.allowed_roots,
                    self._resolver,
                )
        except PathDenied as exc:
            self._fail(conn, row.id, exc.code, exc.message)
            return
        python: str
        entry: str
        sys_path: list[str]
        settings: dict[str, object]
        extra_env: dict[str, str]
        if cap.kind == "mcp":
            servers = self._config.mcp_servers
            python = self._runner_python
            entry = MCP_ENTRY
            sys_path = []
            settings = {
                "servers": {
                    name: {
                        "command": s.command,
                        "args": list(s.args),
                        "allowed_tools": list(s.allowed_tools),
                        "env_keys": sorted(s.env),
                    }
                    for name, s in servers.items()
                }
            }
            # Valeurs d'env : mémoire et environnement du worker seulement, jamais sur disque.
            # D-13 : seules les variables du serveur visé par params.server.
            target = params.get("server")
            srv = servers.get(target) if isinstance(target, str) else None
            extra_env = (
                {mcp_env_var(target, key): value for key, value in srv.env.items()}
                if srv is not None and isinstance(target, str)
                else {}
            )
        else:
            if cap.python is None or cap.entry is None:
                raise ValueError("capacité python incomplète")
            python, entry = cap.python, cap.entry
            sys_path = list(cap.pythonpath)
            settings = dict(cap.settings)
            extra_env = {}
        extra_env[CPU_SHARE_VAR] = str(
            cpu_share(os.cpu_count(), self._config.execution.max_parallel_jobs)
        )
        work_dir = Path(row.work_dir)
        created: Path | None = None
        try:
            work_dir.mkdir(parents=True, exist_ok=False)
            # Dossier de contrôle hors du partage : une jonction ou un reste à cet emplacement
            # lève FileExistsError (spawn_failed), on n'écrit jamais à travers.
            self._control_root.mkdir(parents=True, exist_ok=True)
            if _is_reparse_point(self._control_root):
                raise OSError("racine des dossiers de contrôle : point d'analyse refusé")
            control = self._control_root / row.id
            control.mkdir(exist_ok=False)
            created = control
            payload = WorkerInput(
                protocol=PROTOCOL,
                job_id=row.id,
                capability=row.capability,
                entry=entry,
                params=params,
                work_dir=str(work_dir.resolve()).replace("\\", "/"),
                sys_path=sys_path,
                settings=settings,
                control_dir=str(control.resolve()).replace("\\", "/"),
                deadline_unix=self._wall().timestamp() + row.timeout_s,
            )
            input_path = control / "input.json"
            input_path.write_text(payload.model_dump_json(), encoding="utf-8")
            spec = LaunchSpec(
                argv=[
                    python,
                    "-X",
                    "utf8",
                    str(self._worker_script),
                    "--input",
                    str(input_path),
                ],
                # dossier courant privé : aucun enfant (python -c, spawn) ne charge du partage
                cwd=str(control.resolve()),
                log_path=str(work_dir / "job.log"),
                env=build_env(
                    self._base_env if self._base_env is not None else os.environ, extra_env
                ),
                memory_mb=cap.memory_mb,
            )
            job, proc = self._launcher(spec)
        except (OSError, ValueError) as exc:
            logger.warning(
                "Lancement impossible pour la tâche %s : %s.", row.id, type(exc).__name__
            )
            if created is not None:
                _remove_tree(created)
            self._fail(
                conn,
                row.id,
                SPAWN_FAILED,
                f"Lancement du plugin impossible : {type(exc).__name__}.",
            )
            return
        self._running[row.id] = _Running(
            job_id=row.id,
            capability=row.capability,
            work_dir=work_dir,
            job=job,
            proc=proc,
            deadline=self._clock() + row.timeout_s,
            memory_mb=cap.memory_mb,
            control_dir=created,
        )

    # ------------------------------------------------------------ observation

    def _observe(self, conn: store.Connection, cur: _Running) -> None:
        try:
            self._observe_inner(conn, cur)
        except store.OperationalError:
            raise
        except Exception:
            if cur.job_id not in self._running:  # conclusion échouée : erreur d'infrastructure
                raise
            logger.exception("Erreur interne pendant le suivi de la tâche %s.", cur.job_id)
            with contextlib.suppress(Exception):
                cur.job.terminate(1)
            try:
                self._fail(conn, cur.job_id, ENGINE_ERROR, "Erreur interne de l'engine.")
            finally:
                self._release(cur)

    def _release(self, cur: _Running) -> None:
        limit = time.monotonic() + RELEASE_WAIT_S
        with contextlib.suppress(Exception):
            while cur.job.active_processes() > 0 and time.monotonic() < limit:
                time.sleep(0.05)
        try:
            cur.job.close()
        finally:
            self._running.pop(cur.job_id, None)
            if cur.control_dir is not None and not self._keep_control_dirs:
                _remove_tree(cur.control_dir)

    def _observe_inner(self, conn: store.Connection, cur: _Running) -> None:
        rc = cur.proc.poll()
        cancel = store.is_cancel_requested(conn, cur.job_id)
        self._read_progress(conn, cur)
        decision = step(
            Observation(rc, cancel, cur.cancel_sent_at, cur.deadline), self._clock(), self._grace
        )
        if decision.action == "wait":
            return
        if decision.action == "write_cancel_flag":
            (cur.work_dir / "cancel.flag").write_bytes(b"")
            cur.cancel_sent_at = self._clock()
            return
        if decision.action == "kill":
            self._reap(cur)
            if decision.status is None:
                raise RuntimeError("décision d'arrêt sans statut")
            self._conclude(conn, cur, kill_verdict(decision.status), None)
            return
        # "exited" : pic mémoire lu avant de tuer le Job, nettoyage des orphelins, puis verdict.
        peak = self._peak(cur)
        self._reap(cur)
        if decision.status == CANCELLED:
            self._conclude(conn, cur, kill_verdict(CANCELLED), None)
            return
        if rc is None:
            raise RuntimeError("sortie sans code de retour")
        outcome, result_json = self._evaluate(cur, rc, peak)
        self._conclude(conn, cur, outcome, result_json)

    def _peak(self, cur: _Running) -> int | None:
        if cur.memory_mb is None:
            return None
        try:
            return cur.job.peak_memory()
        except Exception as exc:
            logger.warning(
                "Pic mémoire illisible pour la tâche %s : %s.", cur.job_id, type(exc).__name__
            )
            return None

    def _reap(self, cur: _Running) -> None:
        cur.job.terminate(1)
        try:
            cur.proc.wait(WAIT_AFTER_KILL_S)
        except Exception:
            logger.warning("Le processus de la tâche %s n'a pas rendu la main à temps.", cur.job_id)

    def _read_progress(self, conn: store.Connection, cur: _Running) -> None:
        try:
            with open(cur.work_dir / "events.jsonl", "rb") as f:
                f.seek(cur.events_off)
                data = f.read(EVENTS_READ_MAX)
        except FileNotFoundError:
            return
        end = data.rfind(b"\n")
        if end < 0:
            return
        cur.events_off += end + 1
        last: ProgressEvent | None = None
        for line in data[: end + 1].splitlines():
            event = parse_event(line)
            if isinstance(event, ProgressEvent):
                last = event
        if last is not None:
            store.update_progress(conn, cur.job_id, last.pct, last.message)

    def _evaluate(
        self, cur: _Running, rc: int, peak: int | None = None
    ) -> tuple[Verdict, str | None]:
        try:
            with open(cur.work_dir / "result.json", "rb") as f:
                raw: bytes | None = f.read(RESULT_MAX_BYTES + 1)
        except FileNotFoundError:
            raw = None
        state, parsed = parse_result(raw)
        artifacts: list[dict[str, str]] = []
        artifacts_ok = True
        if isinstance(parsed, ResultOk):
            for art in parsed.artifacts:
                host = _artifact_host_path(cur.work_dir, art.path)
                try:
                    container = validate_artifact_path(
                        host,
                        self._config.mappings(),
                        self._config.paths.allowed_roots,
                        self._resolver,
                    )
                except PathDenied:
                    artifacts_ok = False
                    break
                artifacts.append({"kind": art.kind, "path": container})
        outcome = verdict(
            exit_code=rc,
            result_state=state,
            artifacts_ok=artifacts_ok,
            memory_limit_mb=cur.memory_mb if memory_exhausted(peak, cur.memory_mb) else None,
        )
        if isinstance(parsed, ResultError) and outcome.error_code == PLUGIN_ERROR:
            message = f"{parsed.error.type} : {parsed.error.message}"[:2000]
            outcome = Verdict(outcome.status, outcome.error_code, message)
        elif isinstance(parsed, ResultError) and outcome.error_code == MEMORY_LIMIT:
            message = f"{outcome.error_message} (plugin : {parsed.error.type})"[:2000]
            outcome = Verdict(outcome.status, outcome.error_code, message)
        result_json: str | None = None
        if outcome.status == SUCCEEDED and isinstance(parsed, ResultOk):
            result_json = json.dumps(
                {"summary": parsed.summary, "data": parsed.data, "artifacts": artifacts},
                ensure_ascii=False,
                allow_nan=False,
            )
            result_json = self._cap_result(cur, parsed, result_json)
        return outcome, result_json

    def _cap_result(self, cur: _Running, parsed: ResultOk, result_json: str) -> str:
        """Déporte data puis summary dans data.json / summary.json si le corps dépasse le plafond.

        Décidé une fois, figé dans result_json : rappel et GET ont la même forme.
        """

        def size(rj: str) -> int:
            body = build_callback(
                job_id=cur.job_id,
                capability=cur.capability,
                status=SUCCEEDED,
                started_at=None,
                finished_at=None,
                result_json=rj,
                error_code=None,
                error_message=None,
                max_bytes=None,
            )
            return len(encode(body))

        if size(result_json) <= self._callback_max_bytes:
            return result_json
        result = json.loads(result_json)
        if parsed.data:  # un data vide n'est jamais écrit
            result["data"] = self._offload(cur, "data.json", parsed.data, "data_write_failed")
            rj = json.dumps(result, ensure_ascii=False, allow_nan=False)
            if size(rj) <= self._callback_max_bytes:
                return rj
        result["summary"] = self._offload(
            cur, "summary.json", parsed.summary, "summary_write_failed"
        )
        return json.dumps(result, ensure_ascii=False, allow_nan=False)

    def _offload(self, cur: _Running, name: str, obj: object, error_code: str) -> dict[str, Any]:
        """Écrit obj dans le dossier de la tâche ; marqueur de repli, dégradé si échec."""
        try:
            return {"path": self._write_json_file(cur, name, obj), "truncated": True}
        except OSError as exc:
            logger.warning(
                "Écriture de %s impossible pour la tâche %s : %s.",
                name,
                cur.job_id,
                type(exc).__name__,
            )
            return {"truncated": True, "error": error_code}

    def _write_json_file(self, cur: _Running, name: str, obj: object) -> str:
        tmp = cur.work_dir / f"{name}.tmp"
        try:
            with open(tmp, "wb") as f:
                f.write(json.dumps(obj, ensure_ascii=False, allow_nan=False).encode("utf-8"))
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, cur.work_dir / name)
        except OSError:
            with contextlib.suppress(OSError):
                tmp.unlink()
            raise
        host = str(cur.work_dir).replace("\\", "/") + "/" + name
        try:
            return host_to_container(host, self._config.mappings())
        except PathDenied:
            logger.warning(
                "Aucun mapping ne couvre le dossier de la tâche %s : chemin hôte transmis.",
                cur.job_id,
            )
            return host

    def _conclude(
        self,
        conn: store.Connection,
        cur: _Running,
        outcome: Verdict,
        result_json: str | None,
    ) -> None:
        try:
            self._store_verdict(conn, cur.job_id, outcome, result_json)
        finally:
            self._release(cur)

    # ------------------------------------------------- boucle, réveil, arrêt

    def wake(self) -> None:
        self._wake.set()

    def run(self) -> None:
        errors = 0
        try:
            while not self._stop.is_set():
                self._wake.wait(self._poll)
                self._wake.clear()  # avant la lecture de la base : aucun réveil perdu
                if self._stop.is_set():
                    break
                try:
                    self.tick()
                    errors = 0
                except store.OperationalError:
                    errors += 1
                    self._drop_connection()
                    if errors >= self._max_db_errors:
                        logger.exception(
                            "Base indisponible : %d erreurs consécutives, thread engine arrêté.",
                            errors,
                        )
                        raise
                    if errors == 1:
                        logger.warning(
                            "Base occupée ou indisponible : nouvel essai (%d/%d).",
                            errors,
                            self._max_db_errors,
                            exc_info=True,
                        )
                    else:
                        logger.warning(
                            "Base occupée ou indisponible : nouvel essai (%d/%d).",
                            errors,
                            self._max_db_errors,
                        )
                    self._stop.wait(self._backoff(errors))
        except BaseException:
            logger.exception("Thread engine arrêté sur erreur.")
            self.failed = True
            if self.on_fatal is not None:
                self.on_fatal()
        finally:
            self._drop_connection()

    def status(self) -> ThreadState:
        """ok, failed ou stale (dernier tour trop ancien) : lu par /health."""
        ref = self.last_tick_at if self.last_tick_at is not None else self._started_at
        age = None if ref is None else self._clock() - ref
        return thread_state(
            failed=self.failed,
            age_s=age,
            threshold_s=stale_threshold(self._poll, ENGINE_STALE_FLOOR_S),
        )

    def start(self) -> None:
        self._started_at = self._clock()
        thread = threading.Thread(target=self.run, name="deskgate-engine", daemon=True)
        self._thread = thread
        thread.start()

    def stop(self, timeout: float = 5.0) -> None:
        """Arrête la boucle et tue les Job en cours ; les lignes restent `running` (recovery).

        Idempotent : appelé par le lifespan puis par le `finally` de `serve`.
        """
        already = self._stop.is_set()
        self._stop.set()
        self._wake.set()
        thread = self._thread
        if thread is not None:
            thread.join(timeout)
        if thread is None or not thread.is_alive():
            self._drop_connection()
        for cur in list(self._running.values()):
            with contextlib.suppress(Exception):
                cur.job.terminate(1)
            with contextlib.suppress(Exception):
                cur.proc.wait(2.0)  # récolte le processus (pas de ResourceWarning)
            with contextlib.suppress(Exception):
                cur.job.close()
        if not already:
            logger.info("Engine arrêté.")


def _remove_tree(path: Path) -> bool:
    """Efface un dossier de contrôle sans suivre de jonction ; ne lève jamais."""
    try:
        shutil.rmtree(path)
        return True
    except OSError:
        pass
    try:
        os.rmdir(path)  # jonction posée à la place : retirée sans toucher sa cible
        return True
    except OSError as exc:
        logger.warning("Dossier de contrôle %s non effacé : %s.", path.name, type(exc).__name__)
        return False


_REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


def _is_reparse_point(path: Path) -> bool:
    """Jonction, lien symbolique ou autre point d'analyse NTFS ; refus prudent si illisible."""
    isjunction = getattr(os.path, "isjunction", None)  # Python 3.12+
    if isjunction is not None and isjunction(path):
        return True
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & _REPARSE_POINT)


def purge_control_root(root: Path) -> int:
    """Efface les restes d'un arrêt brutal ; renvoie le nombre d'entrées retirées.

    Appelée une fois au démarrage, après recover_interrupted : aucune tâche ne tourne.
    Seules les entrées nommées comme un identifiant de tâche sont effacées ; une racine
    jonction ou lien est refusée (sa cible n'est pas touchée).
    """
    if not root.is_dir():
        return 0
    if _is_reparse_point(root):
        logger.warning(
            "Racine des dossiers de contrôle refusée : jonction ou lien (%s).", root.name
        )
        return 0
    removed = 0
    for entry in root.iterdir():
        if not JOB_ID_RE.match(entry.name):
            continue
        if entry.is_file() and not entry.is_symlink():
            try:
                entry.unlink()
            except OSError as exc:
                logger.warning("Fichier de contrôle non effacé : %s.", type(exc).__name__)
                continue
            removed += 1
        elif _remove_tree(entry):
            removed += 1
    return removed


def _params(params_json: str) -> dict[str, object]:
    data = json.loads(params_json)
    if not isinstance(data, dict):
        raise ValueError("params doit être un objet JSON")
    return data


def _artifact_host_path(work_dir: Path, raw: str) -> str:
    if PureWindowsPath(raw).drive:
        return raw
    base = str(work_dir).replace("\\", "/")
    relative = raw.lstrip("/\\")
    return f"{base}/{relative}"
