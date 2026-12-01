"""Keep WeChat alive while host and existing native connections recover."""

import asyncio
import hashlib
from pathlib import Path

from .agents.antigravity import AntigravityConnection
from .agents.antigravity_manager import AntigravityManager
from .agents.base import Capabilities
from .agents.codex import CodexConnection
from .agents.rpc import ConnectionLost
from .catalog import SessionCatalog
from .commands import CommandError, parse_command, parse_project
from .controller import Controller, RouteCommitFailed
from .execution import Execution
_EXECUTION_TYPE = Execution
from .hosts.discovery import ItermDirectory
from .hosts.launch import native_tui_command
from .hosts.lifecycle import HostUnavailable
from .interactions import ACP_APPROVAL
from .routing import RouteError
from .runtime_discovery import RuntimeDiscoveryError, classify_native_error, discover_runtime


def native_failure_report(error):
    """Bounded exception classes only; never forward exception messages or paths."""
    report = {"status": "native_unavailable", "error_type": type(error).__name__}
    if isinstance(error, BaseExceptionGroup):
        stack, names = [iter((error,))], set()
        for _ in range(64):
            while stack:
                child = next(stack[-1], None)
                if child is not None:
                    break
                stack.pop()
            else:
                break
            if isinstance(child, BaseExceptionGroup):
                stack.append(iter(child.exceptions))
            else:
                names.add(type(child).__name__)
                if len(names) > 8:
                    break
        report["error_types"] = sorted(names)[:8]
        report["classification_truncated"] = bool(stack)
    return report


class UnavailableNative:
    capabilities = Capabilities()
    runtime_identity = None

    async def list_project_threads(self, *_):
        return {"data": []}

    async def loaded_threads(self):
        return frozenset()


class OfflineExecution:
    def __init__(self, controller):
        self.controller = controller

    async def reconcile(self):
        pass

    async def control(self, command):
        state = self.controller.state
        if command.name == "status":
            if command.argument:
                task = await state.tasks(task_id=command.argument)
                if task is None:
                    raise CommandError("任务不存在。")
                return (f"{task['target']['project_alias']}｜{task['id']}：{task['state']}。\n"
                        + await state.describe_admission(task) + '\n原生离线，以上为最后保存的记录。')
            tasks = await state.tasks(active_only=True)
            occupancy = await state.occupancy_counts()
            return ("执行目标尚未重新核验；原生运行时未就绪，不会自动重放任务。\n"
                    + ("\n".join(f"{t['id']}：{t['state']}" for t in tasks[:20]) or "暂无未结束任务。")
                    + f"\n历史未知且已释放占用：{occupancy.get('released_unknown',0)} 条；以上为最后记录。")
        if command.name == "stop" and command.argument:
            task = await state.tasks(task_id=command.argument)
            if task and task["state"] == "received":
                if await state.task_finish(task["id"], "cancelled", f"已撤销尚未提交的任务：{task['id']}。",
                                           only_if={"received"}, reply_priority=0):
                    return None
        raise CommandError("原生连接不可用，操作未发送；旧交互不能答复，请查询 /status。")


class BridgeRuntime:
    def __init__(self, projects, state, starter, host, socket, executable, codex_home, *,
                 emit=None, agy_executable=None, default_agent="codex"):
        self.projects, self.state, self.starter, self.host = projects, state, starter, host
        self.socket, self.executable, self.codex_home = socket, executable, codex_home
        self.agy_executable, self.default_agent = agy_executable, default_agent
        self.emit = emit
        self.native_state, self.native_generation = "unavailable", 0
        self.native_error_code = None
        self.agy_state, self.agy_generation = "unavailable", 0
        self.agy_agent = None
        self._agy_engine_tasks = []
        self.controller = self.offline_controller()
        self.pending_restore = False
        self.host_generation = None
        self.transition = asyncio.Lock()
        self.project_manager = None
        self.notices_ready = False

    def offline_controller(self):
        extra = {"antigravity": self.agy_agent} if self.agy_agent is not None else {}
        catalog = SessionCatalog(self.projects, ItermDirectory(lifecycle=self.host), UnavailableNative(),
                                 extra_agents=extra)
        controller = Controller(self.projects, catalog, self.state, self.starter,
                                self.executable, self.codex_home, host=self.host,
                                default_agent=self.default_agent)
        controller.native_ready = False
        controller.native_error_code = self.native_error_code
        controller.agy_enabled = self.agy_executable is not None
        controller.agy_state = self.agy_state
        controller.agy_ready = bool(self.agy_agent is not None and self.agy_agent.runtime_identity is not None)
        controller.agy_generation = self.agy_generation
        controller.engine = Execution(controller) if controller.agy_ready else OfflineExecution(controller)
        controller.project_manager = getattr(self, "project_manager", None)
        return controller

    async def _stop_agy_engine(self):
        tasks = list(self._agy_engine_tasks)
        self._agy_engine_tasks.clear()
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _start_agy_engine(self, controller):
        await self._stop_agy_engine()
        if not isinstance(controller.engine, _EXECUTION_TYPE):
            return
        self._agy_engine_tasks = [
            asyncio.create_task(controller.engine.run()),
            asyncio.create_task(controller.engine.maintain()),
        ]

    async def _supervise_agy_engine(self):
        if not self._agy_engine_tasks:
            return
        exited = [task for task in self._agy_engine_tasks if task.done()]
        if not exited:
            return
        from .channels.http import ProtocolError
        import sqlite3

        def state_failure(error):
            if isinstance(error, BaseExceptionGroup):
                return any(state_failure(e) for e in error.exceptions)
            return isinstance(error, (ProtocolError, RouteCommitFailed, sqlite3.Error))

        error = None
        for task in exited:
            if not task.cancelled():
                exc = task.exception()
                if exc is not None:
                    if state_failure(exc):
                        await self._stop_agy_engine()
                        raise exc
                    if error is None:
                        error = exc
        if self.emit and error is not None:
            self.emit({"status": "agy_unavailable", "error_type": type(error).__name__})
        async with self.transition:
            await self._stop_agy_engine()
            if not self.controller.native_ready and self.controller.agy_ready:
                if isinstance(self.controller.engine, _EXECUTION_TYPE):
                    await self._start_agy_engine(self.controller)

    def _cleanup_agy_brokers(self):
        if isinstance(self.controller.engine, _EXECUTION_TYPE):
            for thread_id, broker in list(self.controller.engine.brokers.items()):
                if any(r.method == ACP_APPROVAL for r in broker.records.values()):
                    broker.disconnect()
                    self.controller.engine.brokers.pop(thread_id, None)

    async def initialize(self, *, notice_reason="connection_lost"):
        snapshot = await self.state.load_routes()
        if self.project_manager is not None:
            from .project_registry import sanitize_routes
            snapshot = sanitize_routes(snapshot, self.project_manager.store.config)
        if snapshot and isinstance(snapshot.get("cwd"), str):
            try:
                project, cwd = self.controller.routes.resolve_cd(snapshot["cwd"])
                self.controller.routes.project, self.controller.routes.cwd = project, cwd
                revision = snapshot.get("revision")
                if type(revision) is int and revision >= 0:
                    self.controller.routes.revision = revision + 1
            except RouteError:
                pass
        if not self.controller.native_ready and notice_reason is not None:
            await self.state.session_notifications.begin(notice_reason, snapshot=snapshot)

    def prepare(self, message):
        if not getattr(message, "content", ()) and not getattr(message, "error", None):
            command = parse_command(message.text)
            if command.name in {"project", "projects"} and self.project_manager is not None:
                args = parse_project(command.argument) if command.name == "project" else {"action": "list"}
                if args.get("action") == "list":
                    args["prune"] = True
                return self.project_command(message, args)
        return self.controller.prepare(message)

    async def project_command(self, message, args):
        from .project_registry import ProjectError, describe
        from .config import ConfigError
        action = args.pop("action")
        if action in {"add", "remove"} or (action == "list" and args.get("prune")):
            args["request"] = "wx-prj-" + hashlib.sha256(message.message_id.encode()).hexdigest()[:32]
        try:
            async with asyncio.timeout(30):
                result = await self.project_manager.execute(action, **args)
            await self.reply(message, describe(result))
        except (ProjectError, ConfigError) as exc:
            await self.reply(message, str(exc), priority=0)
        except (OSError, TimeoutError):
            await self.reply(message, "项目变更未确认，请检查请求记录，不要自动重试。\n请求：" + args.get("request", "无"), priority=0)
        finally:
            await self.state.handled(message.message_id)

    async def reply(self, *args, **kwargs):
        await self.controller.reply(*args, **kwargs)

    def report(self):
        result = {"host": self.host.report(), "native": {"state": self.native_state,
                                                         "generation": self.native_generation}}
        if self.agy_executable is not None:
            result["antigravity"] = {"state": self.agy_state, "generation": self.agy_generation}
        return result

    def _agy_has_pending_approvals(self) -> bool:
        engine = getattr(self.controller, "engine", None)
        if not isinstance(engine, Execution):
            return False
        for broker in engine.brokers.values():
            for record in broker.records.values():
                if record.method == ACP_APPROVAL and record.state not in {"resolved", "stale"}:
                    return True
        return False

    async def _agy_is_busy(self) -> bool:
        controller = self.controller
        if controller.selection_pending > 0:
            return True
        if any(getattr(t, "agent", "codex") == "antigravity" for t in controller.task_reservations.values()):
            return True
        engine = getattr(controller, "engine", None)
        if isinstance(engine, Execution):
            if self._agy_has_pending_approvals():
                return True
            agy = self.agy_agent
            agy_sessions = getattr(agy, "_sessions", {}) if agy is not None else {}
            if any(tid in agy_sessions for tid in engine.inflight):
                return True
            if any(tid in agy_sessions for tid, _ in engine.turn_tasks):
                return True
        active = await self.state.tasks(active_only=True)
        for task in active:
            if task["target"].get("agent") == "antigravity" and task["state"] in {
                "received", "prepared", "dispatching", "queued", "running", "waiting_interaction", "stopping",
            }:
                return True
        return False

    def _on_agy_state_change(self, state: str) -> None:
        self.agy_state = state
        controller = self.controller
        if controller is not None:
            controller.agy_state = state
            controller.agy_ready = bool(
                self.agy_agent is not None and state in {"standby", "connecting", "ready"}
            )
        if self.emit:
            self.emit({"status": "capabilities", **self.report()})

    async def _on_agy_unexpected_disconnect(self, error_type: str) -> None:
        if self.emit:
            self.emit({"status": "agy_unavailable", "error_type": error_type})
        async with self.transition:
            self.agy_state = "unavailable"
            self.agy_generation += 1
            self.controller.agy_state = "unavailable"
            self.controller.agy_ready = False
            self.controller.agy_generation = self.agy_generation
            self.controller.catalog.sessions = {
                k: s for k, s in self.controller.catalog.sessions.items()
                if s.target.agent != "antigravity"
            }
            self._cleanup_agy_brokers()
            await self.state.stale_interactions(method=ACP_APPROVAL)
            await self.state.native_disconnected(agent="antigravity")
        if self.emit:
            self.emit({"status": "capabilities", **self.report()})
        self._agy_recover_event.set()

    async def watch_agy(self):
        if self.agy_executable is None:
            return
        self._agy_recover_event = asyncio.Event()

        async def connect_agy(executable):
            return await AntigravityConnection.connect(executable)

        manager = AntigravityManager(
            self.agy_executable,
            connect=connect_agy,
            is_busy=self._agy_is_busy,
            has_pending_approvals=self._agy_has_pending_approvals,
            on_state_change=self._on_agy_state_change,
            on_unexpected_disconnect=self._on_agy_unexpected_disconnect,
        )
        try:
            self.agy_generation += 1
            self.agy_state = "standby"
            async with self.transition:
                self.agy_agent = manager
                self.controller.catalog.extra_agents["antigravity"] = manager
                self.controller.agy_enabled = True
                self.controller.agy_state = "standby"
                self.controller.agy_ready = True
                self.controller.agy_generation = self.agy_generation
                if isinstance(self.controller.engine, OfflineExecution):
                    await self._stop_agy_engine()
                    self.controller.engine = Execution(self.controller)
                    await self._start_agy_engine(self.controller)
            try:
                await self.controller.restore_agy_target()
            except Exception:
                pass
            if self.emit:
                self.emit({"status": "capabilities", **self.report()})
            while True:
                if self._agy_recover_event.is_set():
                    self._agy_recover_event.clear()
                    await asyncio.sleep(0.5)
                    await manager.enter_standby()
                    async with self.transition:
                        self.agy_generation += 1
                        self.agy_state = manager.process_state
                        self.controller.agy_state = self.agy_state
                        self.controller.agy_ready = self.agy_state in {"standby", "connecting", "ready"}
                        self.controller.agy_generation = self.agy_generation
                    try:
                        restored = await self.controller.restore_agy_target()
                        target = self.controller.routes.target
                        if (not restored and target is not None and target.agent == "antigravity"
                                and target.session_id not in self.controller.catalog.sessions):
                            await self.controller.catalog.discover()
                    except Exception:
                        pass
                    if self.emit:
                        self.emit({"status": "capabilities", **self.report()})
                await self._supervise_agy_engine()
                try:
                    await manager.maintain()
                except asyncio.CancelledError:
                    raise
                except Exception:
                    pass
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            raise
        finally:
            self.agy_state = "unavailable"
            async with self.transition:
                self.agy_agent = None
                self.agy_generation += 1
                self.controller.agy_state = "unavailable"
                self.controller.agy_ready = False
                self.controller.agy_generation = self.agy_generation
                self.controller.catalog.extra_agents.pop("antigravity", None)
                self.controller.catalog.sessions = {
                    k: s for k, s in self.controller.catalog.sessions.items()
                    if s.target.agent != "antigravity"
                }
                self._cleanup_agy_brokers()
                await self.state.stale_interactions(method=ACP_APPROVAL)
                await self.state.native_disconnected(agent="antigravity")
                if not self.controller.native_ready:
                    await self._stop_agy_engine()
                    if isinstance(self.controller.engine, Execution):
                        await self.controller.engine.close()
                    self.controller.engine = OfflineExecution(self.controller)
                await manager.close()
            if self.emit:
                self.emit({"status": "capabilities", **self.report()})

    async def restore_host(self):
        async with self.transition:
            return await self._restore_host()

    async def _restore_host(self):
        controller = self.controller
        if not controller.native_ready:
            return False
        if self.host._connection is None and not self.pending_restore:
            return False
        if not self.pending_restore and self.host_generation == self.host.generation:
            return False
        async with asyncio.timeout(25):
            async with controller.changes:
                if controller is not self.controller:
                    raise HostUnavailable("changed")
                generation = self.host.generation
                controller.recovering = True
                try:
                    if self.pending_restore:
                        await controller.restore()
                        if not controller.catalog.sessions:
                            await controller._refresh()
                        await controller.engine.reconcile()
                    else:
                        await controller.recover_host()
                    if self.host._connection is not None:
                        self.host.verified(generation)
                        self.host_generation = generation
                    self.pending_restore = False
                finally:
                    controller.recovering = False
        return True

    async def watch_host(self):
        delay = 1
        while True:
            try:
                generation = await self.host.ensure()
                if not self.controller.native_ready:
                    self.host.verified(generation)
                # Explicit commands perform the same restore before mutating;
                # the watchdog must not wait behind a long visible handshake.
                if not self.controller.changes.locked() and not self.controller.selection_pending:
                    await self.restore_host()
                delay = 1
            except (HostUnavailable, TimeoutError, OSError):
                delay = min(delay * 2, 15)
            if self.emit:
                self.emit({"status": "capabilities", **self.report()})
            await asyncio.sleep(delay if self.host.state != "ready" else 5)

    async def watch_notifications(self):
        while True:
            if not self.notices_ready:
                await self.state.session_notifications.tick()
            await asyncio.sleep(1)

    async def connect_native(self):
        socket, executable = self.socket, self.executable
        if self.codex_home is None:
            raise FileNotFoundError("Codex home directory is absent")
        if socket is None or executable is None:
            found_socket, found_executable = await asyncio.to_thread(discover_runtime, self.codex_home)
            socket, executable = socket or found_socket, executable or found_executable
        executable = executable.resolve(strict=True)
        native_tui_command(executable, self.codex_home, self.codex_home)
        native = await CodexConnection.connect(socket)
        if Path(native.server_info["codexHome"]).resolve(strict=True) != self.codex_home:
            await native.close()
            raise RuntimeDiscoveryError("Native runtime belongs to another Codex home", code="codex_home_mismatch")
        return native, executable

    async def run(self):
        if self.codex_home is None and self.socket is None:
            self.native_state = "unavailable"
            await asyncio.Event().wait()
            return
        delay = 1
        while True:
            native = engine = None
            controller = None
            notice_reason = None
            try:
                self.native_state = "connecting"
                native, executable = await self.connect_native()
                self.native_generation += 1
                self.native_state = "ready"
                self.native_error_code = None
                async with self.transition:
                    extra = {"antigravity": self.agy_agent} if self.agy_agent is not None else {}
                    catalog = SessionCatalog(self.projects, ItermDirectory(lifecycle=self.host), native,
                                             extra_agents=extra)
                    new_controller = Controller(self.projects, catalog, self.state, self.starter,
                                                executable, self.codex_home, host=self.host,
                                                default_agent=self.default_agent)
                    new_controller.native_generation = self.native_generation
                    new_controller.native_error_code = None
                    new_controller.agy_enabled = self.agy_executable is not None
                    new_controller.agy_state = self.agy_state
                    new_controller.agy_ready = bool(self.agy_agent is not None and self.agy_agent.runtime_identity is not None)
                    new_controller.agy_generation = self.agy_generation
                    new_controller.project_manager = self.project_manager
                    engine = Execution(new_controller)
                    await self._stop_agy_engine()
                    old_controller = self.controller
                    await old_controller.retire()
                    if isinstance(old_controller.engine, _EXECUTION_TYPE):
                        await old_controller.engine.close()
                    await self.state.drain()
                    controller = new_controller
                    self.controller = controller
                    self.pending_restore = True
                    self.host_generation = None
                    controller.before_change = self.restore_host
                    await self.initialize()
                await self.restore_host()  # Native targets do not wait for a host connection.
                await self.state.session_notifications.recovered()
                self.notices_ready = True
                try:
                    await self.host.ensure()
                    await self.restore_host()
                except (HostUnavailable, TimeoutError):
                    pass
                delay = 1
                async with asyncio.TaskGroup() as tasks:
                    tasks.create_task(engine.run())
                    tasks.create_task(engine.maintain())
                    async def recover_uncertain_selection():
                        await controller.recovery_requested.wait()
                        raise ConnectionLost("Selection cleanup requires a fresh native subscription")
                    tasks.create_task(recover_uncertain_selection())
            except RouteCommitFailed:
                raise
            except Exception as exc:
                # Transport/protocol availability is independent of WeChat.
                # Persisting state errors must still fail instead of being
                # silently retried as connection errors.
                from .channels.http import ProtocolError
                import sqlite3
                def state_failure(error):
                    if isinstance(error, BaseExceptionGroup):
                        return any(state_failure(e) for e in error.exceptions)
                    return isinstance(error, (ProtocolError, RouteCommitFailed, sqlite3.Error))
                if state_failure(exc):
                    raise
                self.native_error_code = classify_native_error(exc)
                report = native_failure_report(exc)
                disconnected = report.get("error_type") == "ConnectionLost" or "ConnectionLost" in report.get("error_types", [])
                notice_reason = "connection_lost" if native is None or disconnected else "verification_pending"
                if self.emit:
                    self.emit(native_failure_report(exc))
            finally:
                self.native_state = "unavailable"
                self.notices_ready = False
                if controller is not None:
                    controller.native_ready = False
                    controller.native_error_code = self.native_error_code
                async with self.transition:
                    if controller is not None:
                        await controller.retire()
                    if engine is not None:
                        await engine.close()
                        await self.state.native_disconnected(agent="codex" if self.agy_agent is not None else None)
                    if native is not None:
                        await native.close()
                    await self.state.drain()
                    if controller is not None:
                        await self._stop_agy_engine()
                        self.controller = self.offline_controller()
                        if self.controller.agy_ready:
                            await self._start_agy_engine(self.controller)
                        await self.initialize(notice_reason=notice_reason)
                        if self.controller.agy_ready:
                            try:
                                await self.controller.restore_agy_target()
                            except Exception:
                                pass
                    else:
                        self.controller.native_error_code = self.native_error_code
                        if not self.controller.native_ready and notice_reason is not None:
                            snapshot = await self.state.load_routes()
                            if self.project_manager is not None:
                                from .project_registry import sanitize_routes
                                snapshot = sanitize_routes(snapshot, self.project_manager.store.config)
                            await self.state.session_notifications.begin(notice_reason, snapshot=snapshot)
            await asyncio.sleep(delay)
            delay = min(delay * 2, 15)
