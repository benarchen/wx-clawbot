"""On-demand lifecycle manager for Antigravity (agy acp --stdio) subprocesses."""

from __future__ import annotations

import asyncio
import copy
import inspect
import os
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Awaitable, Callable

from ..config import forbidden
from .antigravity import AntigravityConnection, IDLE_TTL_SECONDS
from .antigravity_codec import (
    DEFAULT_AGY_TITLE,
    build_thread_dict,
    clean_title,
    in_hidden_temp,
    resolve_model_request_from_catalog,
)
from .base import Capabilities, SubmissionReceipt
from .rpc import ConnectionLost


PROCESS_IDLE_TTL_SECONDS = 5 * 60
PROCESS_MAX_LIFETIME_SECONDS = 40 * 60


def parse_bounded_seconds(env_name: str, default: float, *, minimum: float, maximum: float) -> float:
    raw = os.environ.get(env_name)
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw.strip())
    except ValueError:
        return default
    if not minimum <= value <= maximum:
        return default
    return value


@dataclass
class LogicalAgySession:
    session_id: str
    cwd: Path
    title: str = "Antigravity 会话"
    managed: bool = False
    last_active_at: float = field(default_factory=time.monotonic)


class AntigravityBusyError(RuntimeError):
    """Raised when an explicit recycle/restart is requested while Antigravity is busy."""


class AntigravityManager:
    """Manage `agy acp --stdio` on demand with idle TTL recycling and safe lifetime rotation.

    Design invariants:
    - Starts in `standby` (0 subprocesses) so idle bridges never hold stale Keychain credentials.
    - Concurrent callers share a singleflight `_lifecycle_lock` when spawning a subprocess.
    - Active turns, in-flight RPC leases, pending approvals, or queued/active tasks are never killed.
    - Expected recycling/rotation preserves logical sessions and focused routing; unexpected crashes
      still trigger disconnect cleanup and mark uncertain tasks `unknown` without replay.
    """

    agent_kind = "antigravity"

    def __init__(
        self,
        executable: Path,
        *,
        connect: Callable[..., Awaitable[AntigravityConnection]] | None = None,
        clock: Callable[[], float] = time.monotonic,
        idle_ttl: float | None = None,
        max_lifetime: float | None = None,
        session_idle_ttl: float = IDLE_TTL_SECONDS,
        is_busy: Callable[[], Awaitable[bool] | bool] | None = None,
        has_pending_approvals: Callable[[], bool] | None = None,
        on_state_change: Callable[[str], None] | None = None,
        on_unexpected_disconnect: Callable[[str], Awaitable[None]] | None = None,
    ):
        self.executable = executable
        self._connect_fn = connect or AntigravityConnection.connect
        self.clock = clock
        self.process_idle_ttl = (
            parse_bounded_seconds("WX_CLAWBOT_AGY_IDLE_TTL", PROCESS_IDLE_TTL_SECONDS, minimum=30, maximum=3000)
            if idle_ttl is None
            else float(idle_ttl)
        )
        self.process_max_lifetime = (
            parse_bounded_seconds(
                "WX_CLAWBOT_AGY_MAX_LIFETIME", PROCESS_MAX_LIFETIME_SECONDS, minimum=60, maximum=3000
            )
            if max_lifetime is None
            else float(max_lifetime)
        )
        self.session_idle_ttl = float(session_idle_ttl)
        self._is_busy_cb = is_busy
        self._has_pending_approvals_cb = has_pending_approvals
        self._on_state_change = on_state_change
        self._on_unexpected_disconnect = on_unexpected_disconnect

        self.capabilities: Capabilities = AntigravityConnection.capabilities
        self.server_version: str = ""
        self._lifecycle_lock = asyncio.Lock()
        self._active_ops = 0
        self._conn: AntigravityConnection | None = None
        self._forward_task: asyncio.Task | None = None
        self._retiring_conns: set[int] = set()
        self._started_at: float | None = None
        self._last_activity_at: float = self.clock()
        self._process_state: str = "standby"
        self._closed: bool = False
        self._generation_counter: int = max(1, int(time.time_ns() % (2**31 - 1)))
        self._logical_identity: tuple[int, int] = (os.getpid() or 1, self._generation_counter)
        self._sessions: dict[str, LogicalAgySession] = {}
        self._cached_catalog: dict[str, dict] = {}
        self.events: asyncio.Queue[dict] = asyncio.Queue(maxsize=512)

    @property
    def runtime_identity(self) -> tuple[int, int] | None:
        if self._closed or self._process_state == "unavailable":
            return None
        return self._logical_identity

    @property
    def process_state(self) -> str:
        if self._closed:
            return "unavailable"
        return self._process_state

    @property
    def process_running(self) -> bool:
        return self._conn is not None and self._conn.runtime_identity is not None

    @property
    def process_pid(self) -> int | None:
        if not self.process_running or self._conn is None:
            return None
        pid = getattr(self._conn.rpc.process, "pid", None)
        return pid if type(pid) is int and pid > 0 else None

    @property
    def process_uptime_seconds(self) -> float | None:
        if not self.process_running or self._started_at is None:
            return None
        return max(0.0, self.clock() - self._started_at)

    @property
    def idle_seconds(self) -> float | None:
        if not self.process_running:
            return None
        return max(0.0, self.clock() - self._last_activity_at)

    @property
    def rotation_pending(self) -> bool:
        uptime = self.process_uptime_seconds
        return uptime is not None and uptime >= self.process_max_lifetime

    @property
    def rpc(self):
        conn = self._conn
        if conn is None or conn.runtime_identity is None:
            raise ConnectionLost("Antigravity ACP subprocess is not currently running")
        return conn.rpc

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "state": self.process_state,
            "running": self.process_running,
            "pid": self.process_pid,
            "uptime_seconds": self.process_uptime_seconds,
            "idle_seconds": self.idle_seconds,
            "idle_ttl_seconds": self.process_idle_ttl,
            "max_lifetime_seconds": self.process_max_lifetime,
            "rotation_pending": self.rotation_pending,
            "logical_sessions": len(self._sessions),
        }

    def _set_state(self, state: str) -> None:
        if self._process_state == state:
            return
        self._process_state = state
        if self._on_state_change is not None:
            try:
                self._on_state_change(state)
            except Exception:
                pass

    def _bump_identity(self) -> None:
        self._generation_counter = (self._generation_counter % (2**31 - 2)) + 1
        self._logical_identity = (os.getpid() or 1, self._generation_counter)

    def _touch(self, session_id: str | None = None) -> None:
        now = self.clock()
        self._last_activity_at = now
        if session_id is not None and session_id in self._sessions:
            self._sessions[session_id].last_active_at = now

    @staticmethod
    def _conn_has_active_turns(conn: AntigravityConnection | None) -> bool:
        if conn is None:
            return False
        for session in conn._sessions.values():
            if session.active_turn_id is not None:
                return True
            if session.active_task is not None and not session.active_task.done():
                return True
        return False

    def _has_pending_approvals(self) -> bool:
        if self._has_pending_approvals_cb is None:
            return False
        try:
            return bool(self._has_pending_approvals_cb())
        except Exception:
            return True

    async def _external_busy(self) -> bool:
        if self._is_busy_cb is None:
            return False
        try:
            result = self._is_busy_cb()
            if inspect.isawaitable(result):
                return bool(await result)
            return bool(result)
        except Exception:
            return True

    def _can_safely_rotate_conn_locked(self, conn: AntigravityConnection) -> bool:
        if self._active_ops > 0:
            return False
        if self._conn_has_active_turns(conn):
            return False
        if not self.events.empty():
            return False
        if self._has_pending_approvals():
            return False
        return True

    async def _close_conn_locked(
        self,
        conn: AntigravityConnection,
        *,
        expected: bool,
        next_state: str = "standby",
    ) -> None:
        if expected:
            self._retiring_conns.add(id(conn))
        if self._conn is conn:
            self._conn = None
            self._started_at = None
        forward = self._forward_task
        if forward is not None and getattr(forward, "_agy_conn_id", None) == id(conn):
            self._forward_task = None
            if forward is not asyncio.current_task():
                forward.cancel()
                await asyncio.gather(forward, return_exceptions=True)
        try:
            await conn.close()
        finally:
            self._retiring_conns.discard(id(conn))
            if not self._closed and self._conn is None:
                self._set_state(next_state)

    async def _forward_events(self, conn: AntigravityConnection) -> None:
        error_type = "ConnectionLost"
        try:
            while True:
                try:
                    event = await conn.next_event(timeout=0.5)
                except TimeoutError:
                    if conn.runtime_identity is None:
                        raise ConnectionLost("Antigravity ACP subprocess exited")
                    continue
                self._touch()
                params = event.get("params") if isinstance(event.get("params"), dict) else {}
                sid = params.get("threadId") or params.get("sessionId")
                if isinstance(sid, str):
                    self._sync_logical_from_conn(conn, sid)
                await self.events.put(event)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            error_type = type(exc).__name__
            if self._closed or id(conn) in self._retiring_conns:
                return
            await self._handle_unexpected_disconnect(conn, error_type)

    async def _retire_unexpected_conn_locked(self, conn: AntigravityConnection) -> bool:
        if self._closed or id(conn) in self._retiring_conns:
            return False
        triggered = False
        if self._conn is conn:
            self._conn = None
            self._started_at = None
            forward = self._forward_task
            if forward is not None and getattr(forward, "_agy_conn_id", None) == id(conn):
                self._forward_task = None
                if forward is not asyncio.current_task():
                    forward.cancel()
                    await asyncio.gather(forward, return_exceptions=True)
            self._bump_identity()
            triggered = True
        await conn.close()
        if triggered and not self._closed:
            self._set_state("unavailable")
        return triggered

    async def _notify_unexpected_disconnect(self, error_type: str) -> None:
        if self._on_unexpected_disconnect is not None:
            try:
                await self._on_unexpected_disconnect(error_type)
            except Exception:
                pass

    async def _handle_unexpected_disconnect(self, conn: AntigravityConnection, error_type: str) -> None:
        async with self._lifecycle_lock:
            triggered = await self._retire_unexpected_conn_locked(conn)
        if triggered:
            await self._notify_unexpected_disconnect(error_type)

    async def enter_standby(self) -> None:
        async with self._lifecycle_lock:
            if self._closed or self._conn is not None:
                return
            self._set_state("standby")

    def _sync_logical_from_conn(self, conn: AntigravityConnection, session_id: str) -> None:
        live = conn._sessions.get(session_id)
        if live is None:
            return
        existing = self._sessions.get(session_id)
        if existing is None:
            self._sessions[session_id] = LogicalAgySession(
                session_id=live.session_id,
                cwd=live.cwd,
                title=live.title,
                managed=live.managed,
                last_active_at=self.clock(),
            )
        else:
            existing.cwd = live.cwd
            if live.title and (live.title != DEFAULT_AGY_TITLE or existing.title == DEFAULT_AGY_TITLE):
                existing.title = live.title
            elif existing.title and existing.title != DEFAULT_AGY_TITLE:
                live.title = existing.title
            existing.managed = existing.managed or live.managed
            existing.last_active_at = self.clock()
        if conn._cached_catalog:
            self._cached_catalog = copy.deepcopy(conn._cached_catalog)

    @asynccontextmanager
    async def _lease_existing(self):
        conn = None
        async with self._lifecycle_lock:
            if not self._closed and self._conn is not None and self._conn.runtime_identity is not None:
                conn = self._conn
                self._active_ops += 1
                self._last_activity_at = self.clock()
        try:
            yield conn
        finally:
            if conn is not None:
                self._active_ops = max(0, self._active_ops - 1)
                self._last_activity_at = self.clock()

    @asynccontextmanager
    async def _lease(self):
        unexpected_disconnect = False
        async with self._lifecycle_lock:
            if self._closed:
                raise ConnectionLost("Antigravity manager is closed")
            conn = self._conn
            if conn is not None and conn.runtime_identity is None:
                if id(conn) not in self._retiring_conns:
                    unexpected_disconnect = await self._retire_unexpected_conn_locked(conn)
                    conn = None
                else:
                    await self._close_conn_locked(conn, expected=True)
                    conn = None
            elif (
                conn is not None
                and self._started_at is not None
                and (self.clock() - self._started_at) >= self.process_max_lifetime
                and self._can_safely_rotate_conn_locked(conn)
            ):
                await self._close_conn_locked(conn, expected=True)
                conn = None
            if not unexpected_disconnect:
                if conn is None:
                    self._set_state("connecting")
                    try:
                        conn = await self._connect_fn(self.executable)
                    except BaseException:
                        if not self._closed and self._conn is None:
                            self._set_state("standby")
                        raise
                    self._conn = conn
                    self._started_at = self.clock()
                    self._last_activity_at = self._started_at
                    self.capabilities = conn.capabilities
                    self.server_version = conn.server_version
                    forward = asyncio.create_task(self._forward_events(conn))
                    setattr(forward, "_agy_conn_id", id(conn))
                    self._forward_task = forward
                    self._set_state("ready")
                self._active_ops += 1
                self._last_activity_at = self.clock()
        if unexpected_disconnect:
            await self._notify_unexpected_disconnect("ConnectionLost")
            raise ConnectionLost("Antigravity ACP subprocess exited")
        try:
            yield conn
        finally:
            self._active_ops = max(0, self._active_ops - 1)
            self._last_activity_at = self.clock()

    def register_restored_session(
        self,
        session_id: str,
        project: Path,
        *,
        managed: bool = False,
        title: str = "Antigravity 会话",
    ) -> LogicalAgySession:
        """Register a persisted session logically without spawning `agy acp --stdio`."""
        if not isinstance(session_id, str) or not 0 < len(session_id) <= 256:
            raise ValueError("Invalid Antigravity session identity")
        cwd = project.resolve(strict=True)
        if not cwd.is_dir() or forbidden(cwd):
            raise ValueError("Existing allowed project directory required")
        existing = self._sessions.get(session_id)
        now = self.clock()
        if existing is None:
            session = LogicalAgySession(
                session_id=session_id,
                cwd=cwd,
                title=clean_title(title),
                managed=managed,
                last_active_at=now,
            )
            self._sessions[session_id] = session
            return session
        existing.cwd = cwd
        existing.managed = existing.managed or managed
        existing.last_active_at = now
        if title and title != "Antigravity 会话":
            existing.title = clean_title(title, default=existing.title)
        return existing

    async def prepare_session(self, session_id: str, project: Path) -> None:
        """Spawn subprocess on demand and hydrate session before marking a task attempted."""
        async with self._lease() as conn:
            logical = self._sessions.get(session_id)
            managed = logical.managed if logical is not None else None
            await conn.resume_session(session_id, project, managed=managed)
            self._sync_logical_from_conn(conn, session_id)

    async def next_event(self, *, timeout: float = 10) -> dict:
        async with asyncio.timeout(timeout):
            while True:
                if self._closed and self.events.empty():
                    raise ConnectionLost("Antigravity manager is closed")
                try:
                    return await asyncio.wait_for(self.events.get(), 0.1)
                except TimeoutError:
                    continue

    async def create_session(self, project: Path, *, title: str = "") -> LogicalAgySession:
        async with self._lease() as conn:
            created = await conn.create_session(project, title=title)
            self._sync_logical_from_conn(conn, created.session_id)
            return self._sessions[created.session_id]

    async def resume_session(self, session_id: str, project: Path, *, managed: bool | None = None):
        async with self._lease() as conn:
            resumed = await conn.resume_session(session_id, project, managed=managed)
            self._sync_logical_from_conn(conn, session_id)
            return resumed

    def _thread_dict(
        self,
        session_id: str,
        cwd: Path,
        *,
        title: str = "Antigravity 会话",
        loaded: bool = True,
        active: bool = False,
    ) -> dict:
        return build_thread_dict(session_id, cwd, title=title, loaded=loaded, active=active)

    def _is_active_live(self, session_id: str) -> bool:
        conn = self._conn
        if conn is None or conn.runtime_identity is None:
            return False
        live = conn._sessions.get(session_id)
        return bool(live is not None and live.active_turn_id is not None)

    def _current_title(self, session: LogicalAgySession) -> str:
        conn = self._conn
        if conn is not None and conn.runtime_identity is not None:
            live = conn._sessions.get(session.session_id)
            if live is not None and live.title and (live.title != DEFAULT_AGY_TITLE or session.title == DEFAULT_AGY_TITLE):
                session.title = live.title
        return session.title

    def list_active_sessions(self, allowed_roots: set[Path]) -> list[dict]:
        """Return logically active sessions without waking the subprocess."""
        if self.runtime_identity is None:
            raise ConnectionLost("Antigravity ACP runtime is unavailable")
        ordered: list[dict] = []
        for sid, session in self._sessions.items():
            if not any(session.cwd.is_relative_to(root) for root in allowed_roots):
                continue
            if in_hidden_temp(session.cwd, allowed_roots):
                continue
            ordered.append(
                self._thread_dict(
                    sid,
                    session.cwd,
                    title=self._current_title(session),
                    loaded=True,
                    active=self._is_active_live(sid),
                )
            )
        return ordered

    async def inspect(self, thread_id: str) -> dict:
        if self.runtime_identity is None:
            raise ConnectionLost("Antigravity ACP runtime is unavailable")
        session = self._sessions.get(thread_id)
        if session is not None:
            return self._thread_dict(
                session.session_id,
                session.cwd,
                title=self._current_title(session),
                loaded=True,
                active=self._is_active_live(thread_id),
            )
        raise ValueError("Antigravity session identity not found in active sessions")

    async def is_loaded(self, thread_id: str) -> bool:
        if self.runtime_identity is None:
            raise ConnectionLost("Antigravity ACP runtime is unavailable")
        return thread_id in self._sessions

    async def loaded_threads(self) -> frozenset[str]:
        if self.runtime_identity is None:
            raise ConnectionLost("Antigravity ACP runtime is unavailable")
        return frozenset(self._sessions)

    async def observe_loaded(self, thread_id: str, project: Path) -> dict:
        if self.runtime_identity is None:
            raise ConnectionLost("Antigravity ACP runtime is unavailable")
        cwd = project.resolve(strict=True)
        if not cwd.is_dir() or forbidden(cwd):
            raise ValueError("Existing allowed project directory required")
        async with self._lease_existing() as conn:
            if conn is not None and thread_id in conn._sessions:
                res = await conn.observe_loaded(thread_id, cwd)
                self._sync_logical_from_conn(conn, thread_id)
                return res
        logical = self._sessions.get(thread_id)
        if logical is not None:
            if logical.cwd != cwd:
                raise ValueError("Antigravity session project directory mismatch")
            logical.last_active_at = self.clock()
            return self._thread_dict(
                logical.session_id,
                logical.cwd,
                title=self._current_title(logical),
                loaded=True,
                active=self._is_active_live(thread_id),
            )
        session = await self.resume_session(thread_id, cwd)
        return self._thread_dict(
            session.session_id,
            session.cwd,
            title=session.title,
            loaded=True,
            active=self._is_active_live(thread_id),
        )

    async def unsubscribe(self, thread_id: str) -> str:
        return "unsubscribed"

    def is_busy(self, session_id: str) -> bool:
        return self._is_active_live(session_id)

    async def submit_idle(
        self,
        thread_id: str,
        project: Path,
        text: str,
        client_submission_id: str,
        *,
        input_items: list[dict] | None = None,
    ) -> SubmissionReceipt:
        async with self._lease() as conn:
            receipt = await conn.submit_idle(
                thread_id,
                project,
                text,
                client_submission_id,
                input_items=input_items,
            )
            self._sync_logical_from_conn(conn, thread_id)
            return receipt

    async def cancel_turn(self, session_id: str) -> None:
        async with self._lease_existing() as conn:
            if conn is None:
                raise ValueError("Antigravity session is not active")
            await conn.cancel_turn(session_id)

    async def read_settings(self, session_id: str, project: Path) -> dict:
        async with self._lease() as conn:
            settings = await conn.read_settings(session_id, project)
            self._sync_logical_from_conn(conn, session_id)
            return settings

    def model_catalog(self, session_id: str | None = None) -> dict[str, dict]:
        if self.runtime_identity is None:
            raise ConnectionLost("Antigravity ACP runtime is unavailable")
        conn = self._conn
        if conn is not None and conn.runtime_identity is not None:
            try:
                catalog = conn.model_catalog(session_id)
                if catalog:
                    self._cached_catalog = copy.deepcopy(catalog)
                return catalog
            except ValueError:
                pass
        if self._cached_catalog:
            return copy.deepcopy(self._cached_catalog)
        raise ValueError("No loaded Antigravity session available to inspect model catalog")

    def resolve_model_request(
        self,
        session_id: str,
        model_name: str,
        reasoning: str | None = None,
    ) -> tuple[str, str | None, dict]:
        catalog = self.model_catalog(session_id)
        return resolve_model_request_from_catalog(catalog, model_name, reasoning)

    async def set_model_and_effort(
        self,
        session_id: str,
        project: Path,
        model_name: str,
        reasoning: str | None = None,
    ) -> dict:
        async with self._lease() as conn:
            updated = await conn.set_model_and_effort(session_id, project, model_name, reasoning)
            self._sync_logical_from_conn(conn, session_id)
            return updated

    async def evict_idle_sessions(
        self,
        *,
        protected_session_ids: set[str] | frozenset[str] = frozenset(),
        ttl: float | None = None,
    ) -> list[str]:
        """Evict unfocused logical sessions past 24h TTL without waking the subprocess."""
        if self.runtime_identity is None:
            return []
        limit = self.session_idle_ttl if ttl is None else ttl
        now = self.clock()
        evicted: list[str] = []
        async with self._lease_existing() as conn:
            for sid, session in list(self._sessions.items()):
                if sid in protected_session_ids or self._is_active_live(sid):
                    continue
                if now - session.last_active_at < limit:
                    continue
                self._sessions.pop(sid, None)
                evicted.append(sid)
                if conn is not None and sid in conn._sessions:
                    conn._sessions.pop(sid, None)
                    try:
                        await conn.rpc.request("session/close", {"sessionId": sid}, timeout=5)
                    except Exception:
                        pass
        return evicted

    async def maintain(self) -> str | None:
        """Recycle idle or max-lifetime subprocesses when completely safe."""
        if self._closed or self._conn is None:
            return None
        async with self._lifecycle_lock:
            conn = self._conn
            if conn is None or self._closed:
                return None
            if conn.runtime_identity is None:
                return None
            if self._active_ops > 0 or self._conn_has_active_turns(conn) or not self.events.empty():
                return None
            now = self.clock()
            idle_elapsed = now - self._last_activity_at
            uptime = (now - self._started_at) if self._started_at is not None else 0.0
            reason = None
            if uptime >= self.process_max_lifetime:
                reason = "max_lifetime"
            elif idle_elapsed >= self.process_idle_ttl:
                reason = "idle_ttl"
            if reason is None:
                return None
            if self._has_pending_approvals() or await self._external_busy():
                return None
            await self._close_conn_locked(conn, expected=True, next_state="standby")
            return reason

    async def recycle(self, *, reason: str = "manual_restart") -> dict[str, Any]:
        """Gracefully terminate a running subprocess when idle so the next turn reads fresh auth."""
        unexpected_disconnect = False
        async with self._lifecycle_lock:
            if self._closed:
                raise ConnectionLost("Antigravity manager is closed")
            conn = self._conn
            if conn is None:
                self._set_state("standby")
                return {"recycled": False, "state": "standby", "reason": reason}
            if conn.runtime_identity is None:
                if id(conn) not in self._retiring_conns:
                    unexpected_disconnect = await self._retire_unexpected_conn_locked(conn)
                else:
                    await self._close_conn_locked(conn, expected=True, next_state="standby")
                    return {"recycled": False, "state": "standby", "reason": reason}
            if not unexpected_disconnect:
                if (
                    self._active_ops > 0
                    or self._conn_has_active_turns(conn)
                    or not self.events.empty()
                    or self._has_pending_approvals()
                    or await self._external_busy()
                ):
                    raise AntigravityBusyError("Antigravity 当前有执行中任务、排队任务或待处理审批，未重启子进程。")
                prev_pid = getattr(conn.rpc.process, "pid", None)
                await self._close_conn_locked(conn, expected=True, next_state="standby")
                return {"recycled": True, "state": "standby", "previous_pid": prev_pid, "reason": reason}
        await self._notify_unexpected_disconnect("ConnectionLost")
        raise ConnectionLost("Antigravity ACP subprocess exited unexpectedly")

    async def close(self) -> None:
        self._closed = True
        async with self._lifecycle_lock:
            conn = self._conn
            if conn is not None:
                await self._close_conn_locked(conn, expected=True, next_state="unavailable")
            else:
                self._set_state("unavailable")
