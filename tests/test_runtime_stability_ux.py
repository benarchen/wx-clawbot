"""Regression tests for Codex/agy runtime stability, /project auto-prune, /cd guards, and /status UX."""

import asyncio
import json
import shutil
import subprocess
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from test_antigravity_acp import FakeAcpServerProcess, FIXTURE
from test_runtime_state import RuntimeFixture
from test_wechat_state import message
from wx_clawbot.agents.antigravity import AntigravityConnection
from wx_clawbot.agents.rpc import ConnectionLost
from wx_clawbot.catalog import SessionCatalog
from wx_clawbot.channels.private import write_json
from wx_clawbot.config import Project, load_config
from wx_clawbot.controller import Controller
from wx_clawbot.hosts.lifecycle import HostLifecycle
from wx_clawbot.hosts.visible import LaunchRegistry
from wx_clawbot.project_registry import ProjectManager, ProjectStore
from wx_clawbot.routing import RouteError, Routes, Target
from wx_clawbot.runtime_discovery import RuntimeDiscoveryError, discover_runtime
from wx_clawbot.runtime_lifecycle import BridgeRuntime

_REAL_AGY_CONNECT = AntigravityConnection.connect


class FakeAgyConnectionFactory:
    def __init__(self, executable: Path, *, session_id: str = "60de4070-8e2e-4d01-b2bb-b6091e77ce16"):
        self.executable = executable
        self.session_id = session_id

    async def connect(self, executable: Path, **_kwargs):
        factory = self

        async def handler(proc, msg):
            method = msg.get("method")
            req_id = msg.get("id")
            if method == "initialize":
                proc.send({"jsonrpc": "2.0", "id": req_id, "result": FIXTURE["initialize_result"]})
            elif method == "session/new":
                res = dict(FIXTURE["session_new_result"], sessionId=factory.session_id)
                proc.send({"jsonrpc": "2.0", "id": req_id, "result": res})
            elif method == "session/resume":
                sid = (msg.get("params") or {}).get("sessionId") or factory.session_id
                res = dict(FIXTURE["session_new_result"], sessionId=sid)
                proc.send({"jsonrpc": "2.0", "id": req_id, "result": res})
            elif method == "session/prompt":
                sid = (msg.get("params") or {}).get("sessionId") or factory.session_id
                proc.send({
                    "jsonrpc": "2.0",
                    "method": "session/update",
                    "params": {
                        "sessionId": sid,
                        "update": {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": "已完成。"}},
                    },
                })
                proc.send({"jsonrpc": "2.0", "id": req_id, "result": {"stopReason": "end_turn"}})

        async def spawn(_exe, _cwd):
            return FakeAcpServerProcess(handler=handler)

        return await _REAL_AGY_CONNECT(self.executable, spawn=spawn)


class FakeEmptyDirectory:
    async def discover(self):
        return []

    async def cwd(self, endpoint):
        return None


class RuntimeStabilityAndUxTests(RuntimeFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.workspace = self.root / "workspace"
        self.workspace.mkdir()
        self.demo = self.workspace / "demo"
        self.demo.mkdir()
        self.fake_agy = self.root / "fake-agy"
        self.fake_agy.write_text("#!/bin/sh\nexit 0\n")
        self.fake_agy.chmod(0o755)
        self.backend = SimpleNamespace(
            identity=AsyncMock(return_value=None),
            connect=AsyncMock(),
            launch=AsyncMock(),
            probe=AsyncMock(),
            wait_ready=AsyncMock(),
        )
        self.host = HostLifecycle(self.backend)
        self.addAsyncCleanup(self.host.close)
        self.starter = SimpleNamespace(registry=LaunchRegistry(self.root / "launches"), start=AsyncMock())
        self.index = 500

    async def send_cmd(self, runtime, text):
        self.index += 1
        batch = await self.state.accept_batch({"ret": 0, "msgs": [message(self.index, text=text)]}, phase="runtime")
        await runtime.prepare(batch["accepted"][0])

    async def outbox_texts(self):
        return await self.state._call(
            lambda: [row[0] for row in self.state.db.execute("SELECT text FROM outbox ORDER BY rowid")]
        )

    def _make_runtime(self, projects=None, *, agy=True):
        projs = projects if projects is not None else (Project("demo", self.demo),)
        return BridgeRuntime(
            projs,
            self.state,
            self.starter,
            self.host,
            None,
            None,
            self.root,
            agy_executable=self.fake_agy if agy else None,
        )

    async def test_t01_codex_offline_retries_preserve_agy_target_sessions_list_and_zero_task_leak(self):
        """T-01: Repeated Codex connect failures keep controller, agy target, /sessions list, and 0 task leaks."""
        runtime = self._make_runtime()
        await runtime.initialize()

        factory = FakeAgyConnectionFactory(self.fake_agy, session_id="60de4070-8e2e-4d01-b2bb-b6091e77ce16")
        attempts = 0
        five_failures = asyncio.Event()

        async def fail_codex():
            nonlocal attempts
            attempts += 1
            if attempts >= 5:
                five_failures.set()
            raise RuntimeDiscoveryError("Existing daemon is not running", code="daemon_not_running")

        real_sleep = asyncio.sleep

        async def fast_sleep(delay):
            await real_sleep(0.01 if delay >= 1 else delay)

        with patch("wx_clawbot.runtime_lifecycle.AntigravityConnection.connect", side_effect=factory.connect), \
                patch.object(runtime, "connect_native", side_effect=fail_codex), \
                patch("wx_clawbot.runtime_lifecycle.asyncio.sleep", side_effect=fast_sleep):
            agy_task = asyncio.create_task(runtime.watch_agy())
            try:
                async with asyncio.timeout(2):
                    while not runtime.controller.agy_ready:
                        await real_sleep(0.01)

                # Focus an Antigravity session and list /sessions before Codex retry loop runs
                await self.send_cmd(runtime, "/cd demo agy")
                self.assertIsNotNone(runtime.controller.routes.target)
                self.assertEqual(runtime.controller.routes.target.agent, "antigravity")
                await self.send_cmd(runtime, "/sessions")
                self.assertIsNotNone(runtime.controller.routes.list)

                initial_controller = runtime.controller
                initial_target = runtime.controller.routes.target
                initial_list = runtime.controller.routes.list
                baseline_tasks = len(asyncio.all_tasks())

                codex_task = asyncio.create_task(runtime.run())
                try:
                    await asyncio.wait_for(five_failures.wait(), 3)
                    await real_sleep(0.05)
                    # Controller, agy focus, and /sessions list must all survive untouched
                    self.assertIs(runtime.controller, initial_controller)
                    self.assertEqual(runtime.controller.routes.target, initial_target)
                    self.assertEqual(runtime.controller.routes.list, initial_list)
                    self.assertEqual(runtime.controller.native_error_code, "daemon_not_running")
                    # Exactly 2 engine tasks, zero coroutine leak across 5 retries
                    self.assertEqual(len(runtime._agy_engine_tasks), 2)
                    self.assertLessEqual(len(asyncio.all_tasks()) - baseline_tasks, 2)
                    # /focus 1 must still succeed using the preserved /sessions list!
                    await self.send_cmd(runtime, "/focus 1")
                    texts = await self.outbox_texts()
                    self.assertIn("已选择会话", texts[-1])
                finally:
                    codex_task.cancel()
                    await asyncio.gather(codex_task, return_exceptions=True)
            finally:
                agy_task.cancel()
                await asyncio.gather(agy_task, return_exceptions=True)

    async def test_t02_online_codex_disconnect_cleanly_falls_back_and_restores_agy_target(self):
        """T-02: Dropping from online Codex to offline stops old engines cleanly and preserves agy focus."""
        runtime = self._make_runtime()
        await runtime.initialize()

        factory = FakeAgyConnectionFactory(self.fake_agy, session_id="60de4070-8e2e-4d01-b2bb-b6091e77ce16")
        drop_codex = asyncio.Event()
        second_attempt = asyncio.Event()
        connects = 0

        async def connect_codex():
            nonlocal connects
            connects += 1
            if connects > 1:
                second_attempt.set()
                await asyncio.Event().wait()

            async def next_event(**_):
                await drop_codex.wait()
                raise ConnectionLost("codex dropped")

            peer = SimpleNamespace(
                rpc=SimpleNamespace(next_event=next_event),
                close=AsyncMock(),
                runtime_identity=(9, 1),
                server_version="0.172.0",
                loaded_threads=AsyncMock(return_value=frozenset()),
                list_project_threads=AsyncMock(return_value={"data": []}),
            )
            return peer, Path("/fixture/codex")

        real_sleep = asyncio.sleep

        async def fast_sleep(delay):
            await real_sleep(0.01 if delay >= 1 else delay)

        with patch("wx_clawbot.runtime_lifecycle.AntigravityConnection.connect", side_effect=factory.connect), \
                patch.object(runtime, "connect_native", side_effect=connect_codex), \
                patch("wx_clawbot.runtime_lifecycle.asyncio.sleep", side_effect=fast_sleep):
            agy_task = asyncio.create_task(runtime.watch_agy())
            codex_task = asyncio.create_task(runtime.run())
            try:
                async with asyncio.timeout(2):
                    while not (runtime.controller.native_ready and runtime.controller.agy_ready):
                        await real_sleep(0.01)
                await self.send_cmd(runtime, "/cd demo agy")
                saved_target = runtime.controller.routes.target
                self.assertIsNotNone(saved_target)
                self.assertEqual(saved_target.agent, "antigravity")

                # Drop Codex and wait for fallback to offline controller
                drop_codex.set()
                await asyncio.wait_for(second_attempt.wait(), 3)
                self.assertFalse(runtime.controller.native_ready)
                self.assertTrue(runtime.controller.agy_ready)
                self.assertEqual(len(runtime._agy_engine_tasks), 2)
                # Antigravity target must be restored on the offline controller
                self.assertIsNotNone(runtime.controller.routes.target)
                self.assertEqual(runtime.controller.routes.target.session_id, saved_target.session_id)
            finally:
                codex_task.cancel()
                agy_task.cancel()
                await asyncio.gather(codex_task, agy_task, return_exceptions=True)

    async def test_t03_codex_outage_notice_ignores_antigravity_target_and_tasks(self):
        """T-03: Codex disconnect never sends 'Codex 连接暂时不可用' for an Antigravity target or task."""
        now = [1000.0]
        notices = self.state.session_notifications
        notices.wall = lambda: now[0]
        notices.clock = lambda: now[0]

        agy_snapshot = {
            "version": 2,
            "revision": 1,
            "mode": "managed",
            "project": "demo",
            "cwd": str(self.demo),
            "target": {
                "agent": "antigravity",
                "session_id": "s-agy-only",
                "project_alias": "demo",
                "cwd": str(self.demo),
                "origin": "managed",
                "thread_id": "60de4070-8e2e-4d01-b2bb-b6091e77ce16",
                "native_session_id": "60de4070-8e2e-4d01-b2bb-b6091e77ce16",
                "runtime_identity": [1, 2],
            },
            "observer": None,
            "last_managed": [],
        }
        await self.state.save_routes(agy_snapshot)
        # Also create an active Antigravity task
        batch = await self.state.accept_batch({"ret": 0, "msgs": [message(701, text="hello agy")]}, phase="runtime")
        await self.state.task_intent(
            batch["accepted"][0].message_id,
            {**agy_snapshot["target"], "repository": str(self.demo)},
            "hello agy",
        )
        await notices.begin("connection_lost", snapshot=agy_snapshot)
        now[0] += 35.0
        await notices.tick()
        self.assertEqual(await self.outbox_texts(), [])

        # Now switch target to Codex -> after 30s, outage notice MUST fire
        codex_snapshot = {
            **agy_snapshot,
            "target": {
                "session_id": "s-codex-1",
                "project_alias": "demo",
                "cwd": str(self.demo),
                "origin": "managed",
                "thread_id": "thr-codex-1",
                "native_session_id": "ns-codex-1",
                "runtime_identity": [1, 2],
            },
        }
        await self.state.save_routes(codex_snapshot)
        await notices.begin("connection_lost", snapshot=codex_snapshot)
        now[0] += 35.0
        await notices.tick()
        texts = await self.outbox_texts()
        self.assertEqual(len(texts), 1)
        self.assertIn("Codex 连接暂时不可用", texts[0])
        self.assertIn("s-codex-1", texts[0])

    async def test_t04_cd_codex_when_unavailable_fails_fast_without_launching_iterm_or_processing_msg(self):
        """T-04: /cd demo while Codex offline never launches iTerm2, never sends processing msg, explains why."""
        runtime = self._make_runtime(agy=False)
        runtime.native_error_code = "daemon_not_running"
        runtime.controller.native_error_code = "daemon_not_running"
        await runtime.initialize()

        await self.send_cmd(runtime, "/cd demo")
        texts = await self.outbox_texts()
        self.assertEqual(len(texts), 1)
        self.assertNotIn("正在核验", texts[0])
        self.assertIn("没有创建 Codex 会话", texts[0])
        self.assertIn("codex app-server daemon start", texts[0])
        self.backend.launch.assert_not_awaited()
        self.backend.identity.assert_not_awaited()
        self.backend.connect.assert_not_awaited()
        self.starter.start.assert_not_awaited()

    async def test_t05_cd_distinguishes_unknown_alias_from_missing_path_and_select_distinguishes_empty_vs_expired(self):
        """T-05: /cd **demo** reports unknown alias; /focus distinguishes empty list vs expired list."""
        now = [0.0]
        routes = Routes((Project("demo", self.demo),), ttl=10, clock=lambda: now[0])
        routes.project, routes.cwd = Project("demo", self.demo), self.demo

        with self.assertRaises(RouteError) as cm_bold:
            routes.resolve_cd("**demo**")
        self.assertIn("未找到已注册项目", str(cm_bold.exception))
        self.assertNotIn("目录不可访问", str(cm_bold.exception))

        with self.assertRaises(RouteError) as cm_path:
            routes.resolve_cd("./does-not-exist")
        self.assertIn("目录不可访问", str(cm_path.exception))

        with self.assertRaises(RouteError) as cm_empty:
            routes.select(1)
        self.assertIn("当前没有可用的会话列表", str(cm_empty.exception))

        routes.snapshot((Target("s-1", "demo", self.demo),))
        now[0] = 15.0
        with self.assertRaises(RouteError) as cm_expired:
            routes.select(1)
        self.assertIn("会话列表已过期", str(cm_expired.exception))

    async def test_t06_project_refresh_auto_prunes_missing_directories_with_blocker_and_safety_guards(self):
        """T-06: /project auto-prunes deleted unblocked projects, skips blocked/broken-symlink, CLI stays read-only."""
        gone_free = self.workspace / "gone-free"
        gone_busy = self.workspace / "gone-busy"
        bad_link = self.workspace / "bad-link"
        gone_free.mkdir()
        gone_busy.mkdir()
        bad_target = self.workspace / "nonexistent-target"
        bad_link.symlink_to(bad_target)

        cfg_path = self.root / "config.json"
        cfg_data = {
            "version": 1,
            "workspace_root": str(self.workspace),
            "revision": 1,
            "projects": [
                {"alias": "demo", "root": str(self.demo)},
                {"alias": "gone-free", "root": str(gone_free)},
                {"alias": "gone-busy", "root": str(gone_busy)},
                {"alias": "bad-link", "root": str(bad_link)},
            ],
            "operations": [],
        }
        cfg_path.write_text(json.dumps(cfg_data))
        cfg_path.chmod(0o600)
        store = ProjectStore(cfg_path, self.root)
        runtime = self._make_runtime(projects=store.config.projects, agy=False)
        manager = ProjectManager(store, runtime)
        runtime.project_manager = manager
        runtime.controller.project_manager = manager

        # Make gone-busy blocked as the active input target
        runtime.controller.routes.target = Target("s-busy", "gone-busy", gone_busy)

        # Delete both directories from disk
        shutil.rmtree(gone_free)
        shutil.rmtree(gone_busy)

        # 1. Offline/CLI list without --prune stays read-only (test via ProjectManager execute("list"))
        ro_result = await manager.execute("list")
        self.assertEqual(len(ro_result["projects"]), 4)
        self.assertEqual(load_config(cfg_path).revision, 1)

        # 2. WeChat /project triggers protected auto-prune
        await self.send_cmd(runtime, "/project")
        texts = await self.outbox_texts()
        reply = texts[-1]
        # gone-free was auto-pruned; gone-busy skipped due to blocker; bad-link kept as unavailable
        cfg_after = load_config(cfg_path)
        aliases_after = [p.alias for p in cfg_after.projects]
        self.assertEqual(aliases_after, ["demo", "gone-busy", "bad-link"])
        self.assertEqual(cfg_after.revision, 2)
        self.assertEqual(cfg_after.operations[-1]["removed"], "gone-free")
        self.assertIn("`demo`", reply)
        self.assertIn("已自动撤销 1 个本机已删除项目：`gone-free`。", reply)
        self.assertIn("暂未撤销：`gone-busy`（输入目标）", reply)
        self.assertIn("`bad-link` · ⚠️ 目录不可访问", reply)

        # 3. Backup file was created with 0600 permissions
        backups = list((self.root / "project-backups").glob("*.json"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].stat().st_mode & 0o777, 0o600)

        # 4. If workspace_root itself is temporarily gone, NEVER mass-prune remaining projects
        shutil.rmtree(self.workspace)
        rev_before = load_config(cfg_path).revision
        await self.send_cmd(runtime, "/project")
        self.assertEqual(load_config(cfg_path).revision, rev_before)
        self.assertEqual(len(load_config(cfg_path).projects), 3)

    async def test_t07_status_card_shows_diagnostics_host_chinese_and_delivery_context(self):
        """T-07: /status shows version, default agent, Codex error hint, agy sessions, Chinese host, delivery context."""
        missing_dir = self.workspace / "missing-proj"
        missing_dir.mkdir()
        runtime = self._make_runtime(
            projects=(Project("demo", self.demo), Project("missing-proj", missing_dir)),
            agy=True,
        )
        shutil.rmtree(missing_dir)
        runtime.native_error_code = "daemon_not_running"
        runtime.controller.native_error_code = "daemon_not_running"
        self.host.state, self.host.phase = "ready", "ready"

        # Seed 2 historical rejected outbox entries
        await self.state._call(
            lambda: self.state.db.executemany(
                "INSERT INTO outbox(id,text,priority,state,context,server_id,task_id,kind,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                [
                    ("old-rej-1", "x", 0, "rejected", None, None, None, "reply", 1.0),
                    ("old-rej-2", "y", 0, "rejected", None, None, None, "reply", 2.0),
                ],
            )
        )

        factory = FakeAgyConnectionFactory(self.fake_agy, session_id="60de4070-8e2e-4d01-b2bb-b6091e77ce16")
        with patch("wx_clawbot.runtime_lifecycle.AntigravityConnection.connect", side_effect=factory.connect):
            agy_task = asyncio.create_task(runtime.watch_agy())
            try:
                async with asyncio.timeout(2):
                    while not runtime.controller.agy_ready:
                        await asyncio.sleep(0.01)
                await self.send_cmd(runtime, "/cd demo agy")
                await self.state._call(lambda: self.state.db.execute("UPDATE outbox SET state='accepted' WHERE state='pending'"))
                await self.send_cmd(runtime, "/status")
                reply = (await self.outbox_texts())[-1]
                self.assertIn("**运行状态**", reply)
                self.assertIn("默认 Agent：codex", reply)
                self.assertIn("Codex 运行时：未就绪（Codex 本地后台服务未启动", reply)
                self.assertIn("Antigravity 运行时：", reply)
                self.assertIn("逻辑会话 1 个", reply)
                self.assertIn("iTerm2 宿主：已连接", reply)
                self.assertNotIn("ready (ready)", reply)
                self.assertNotIn("ready（ready）", reply)
                self.assertIn("已注册项目：2 个（其中 1 个不可访问", reply)
                self.assertIn("另有历史已拒绝 2 条，不影响当前使用", reply)
            finally:
                agy_task.cancel()
                await asyncio.gather(agy_task, return_exceptions=True)

    async def test_t08_agy_card_aligns_native_short_id_and_auto_summarizes_first_task_title(self):
        """T-08: agy card short ID matches native conversation UUID prefix; first task summarizes default title."""
        runtime = self._make_runtime(agy=True)
        factory = FakeAgyConnectionFactory(self.fake_agy, session_id="60de4070-8e2e-4d01-b2bb-b6091e77ce16")
        with patch("wx_clawbot.runtime_lifecycle.AntigravityConnection.connect", side_effect=factory.connect):
            agy_task = asyncio.create_task(runtime.watch_agy())
            try:
                async with asyncio.timeout(2):
                    while not runtime.controller.agy_ready:
                        await asyncio.sleep(0.01)
                await self.send_cmd(runtime, "/cd demo agy")
                card = (await self.outbox_texts())[-1]
                # Card header short ID matches native conversation UUID prefix 60de4070!
                self.assertIn("` 60de4070 `", card)
                self.assertIn("agy --conversation 60de4070-8e2e-4d01-b2bb-b6091e77ce16", card)

                # Submit first text task -> default title auto-updates to sanitized summary
                await self.send_cmd(runtime, "帮我排查登录接口超时的根本原因并给出修复方案")
                async with asyncio.timeout(3):
                    while True:
                        tasks = await self.state.tasks()
                        if tasks and tasks[0]["state"] == "completed":
                            break
                        await asyncio.sleep(0.02)

                await self.send_cmd(runtime, "/sessions")
                listing = (await self.outbox_texts())[-1]
                self.assertIn("帮我排查登录接口超时的根本原因", listing)
                self.assertNotIn("demo · Antigravity 会话", listing)

                # Explicit /new agy custom title is NOT overwritten by first message
                factory.session_id = "71ef5181-9f3f-4e12-c3cc-c7102f88df27"
                await self.send_cmd(runtime, "/new agy 我的专属会话")
                await self.send_cmd(runtime, "随便发一条测试消息")
                async with asyncio.timeout(3):
                    while len([t for t in await self.state.tasks() if t["state"] == "completed"]) < 2:
                        await asyncio.sleep(0.02)
                await self.send_cmd(runtime, "/sessions")
                listing2 = (await self.outbox_texts())[-1]
                self.assertIn("我的专属会话", listing2)
                self.assertNotIn("随便发一条测试消息", listing2)
            finally:
                agy_task.cancel()
                await asyncio.gather(agy_task, return_exceptions=True)

    async def test_t09_runtime_discovery_classifies_errors_without_leaking_paths(self):
        """T-09: discover_runtime returns bounded RuntimeDiscoveryError codes without leaking local paths."""
        with patch("wx_clawbot.runtime_discovery.shutil.which", return_value=None):
            with self.assertRaises(RuntimeDiscoveryError) as cm:
                discover_runtime(self.root)
            self.assertEqual(cm.exception.code, "cli_missing")

        missing_home = self.root / "no-such-codex-home"
        with patch("wx_clawbot.runtime_discovery.shutil.which", return_value="/usr/bin/codex"):
            with self.assertRaises(RuntimeDiscoveryError) as cm:
                discover_runtime(missing_home)
            self.assertEqual(cm.exception.code, "codex_home_missing")
            self.assertNotIn(str(missing_home), str(cm.exception))

        not_running = subprocess.CompletedProcess(
            ["codex"], 1, stdout="", stderr="Error: failed to connect to /secret/path/app-server-control.sock (os error 2)"
        )
        with patch("wx_clawbot.runtime_discovery.shutil.which", return_value="/usr/bin/codex"), \
                patch("wx_clawbot.runtime_discovery.subprocess.run", return_value=not_running):
            with self.assertRaises(RuntimeDiscoveryError) as cm:
                discover_runtime(self.root)
            self.assertEqual(cm.exception.code, "daemon_not_running")
            self.assertNotIn("/secret/path", str(cm.exception))

        bad_json = subprocess.CompletedProcess(["codex"], 0, stdout="not-json", stderr="")
        with patch("wx_clawbot.runtime_discovery.shutil.which", return_value="/usr/bin/codex"), \
                patch("wx_clawbot.runtime_discovery.subprocess.run", return_value=bad_json):
            with self.assertRaises(RuntimeDiscoveryError) as cm:
                discover_runtime(self.root)
            self.assertEqual(cm.exception.code, "daemon_metadata_invalid")

    async def test_t10_stale_deleted_launch_records_never_break_codex_restore_or_refresh(self):
        """T-10: Historical launches/*.json pointing to deleted subdirs never crash restore() or /sessions."""
        deleted_sub = self.demo / "removed-subdir"
        deleted_sub.mkdir()
        launch_id = "a" * 32
        write_json(self.starter.registry.root / (launch_id + ".json"), {
            "version": 1,
            "launch_id": launch_id,
            "phase": "ready",
            "project_alias": "demo",
            "project_root": str(self.demo),
            "cwd": str(deleted_sub),
            "executable": "/fixture/codex",
            "codex_home": str(self.root),
            "title": "old",
        })
        shutil.rmtree(deleted_sub)

        native = SimpleNamespace(
            runtime_identity=(1, 1),
            server_version="0.172.0",
            loaded_threads=AsyncMock(return_value=frozenset()),
            list_project_threads=AsyncMock(return_value={"data": []}),
        )
        catalog = SessionCatalog((Project("demo", self.demo),), FakeEmptyDirectory(), native)
        controller = Controller(
            (Project("demo", self.demo),),
            catalog,
            self.state,
            self.starter,
            Path("/fixture/codex"),
            self.root,
            host=self.host,
        )
        controller.routes.cwd = deleted_sub  # Deleted current working directory too

        # Neither restore() nor _refresh() should raise RouteError or ValueError
        await controller._refresh()
        await controller.restore()

    async def test_t11_regression_review_hardening_guards(self):
        """T-11: Guard against duplicate/long prune request IDs, failed manager readonly list, deep ExceptionGroup, ELOOP."""
        from wx_clawbot.runtime_discovery import classify_native_error

        # 1. Deep 1000-level ExceptionGroup never triggers RecursionError
        err = RuntimeDiscoveryError("daemon off", code="daemon_not_running")
        for _ in range(1000):
            err = ExceptionGroup("nest", [err])
        self.assertEqual(classify_native_error(err), "connection_failed")

        # 2. Repeated/long request IDs in plan_prune_missing stay unique & valid <=128 chars; failed manager degrades list to readonly
        d1, d2 = self.workspace / "p-one", self.workspace / "p-two"
        d1.mkdir()
        d2.mkdir()
        cfg_path = self.root / "cfg-hardening.json"
        cfg_path.write_text(json.dumps({
            "version": 1,
            "workspace_root": str(self.workspace),
            "revision": 1,
            "projects": [
                {"alias": "demo", "root": str(self.demo)},
                {"alias": "p-one", "root": str(d1)},
                {"alias": "p-two", "root": str(d2)},
            ],
            "operations": [],
        }))
        cfg_path.chmod(0o600)
        store = ProjectStore(cfg_path, self.root)
        runtime = self._make_runtime(projects=store.config.projects, agy=False)
        manager = ProjectManager(store, runtime)
        runtime.project_manager = manager
        runtime.controller.project_manager = manager

        long_req = "r" * 128
        shutil.rmtree(d1)
        res1 = await manager.execute("list", prune=True, request=long_req)
        self.assertEqual(res1.get("pruned"), ["p-one"])
        # Reusing the exact same 128-char request ID on a second prune must NOT crash load_config()
        shutil.rmtree(d2)
        res2 = await manager.execute("list", prune=True, request=long_req)
        self.assertEqual(res2.get("pruned"), ["p-two"])
        self.assertEqual([p.alias for p in load_config(cfg_path).projects], ["demo"])

        # When manager.failed is True, list with prune=True degrades cleanly to read-only instead of raising
        manager.failed = True
        ro = await manager.execute("list", prune=True, request=long_req)
        self.assertEqual(ro["status"], "ok")

        # 3. Circular symlink in registered project does not crash /status
        loop_a = self.workspace / "loop-a"
        loop_b = self.workspace / "loop-b"
        loop_a.symlink_to(loop_b)
        loop_b.symlink_to(loop_a)
        rt2 = self._make_runtime(projects=(Project("demo", self.demo), Project("loop-a", loop_a)), agy=False)
        await self.send_cmd(rt2, "/status")
        reply = (await self.outbox_texts())[-1]
        self.assertIn("已注册项目：2 个（其中 1 个不可访问", reply)

    async def test_t12_stale_launch_records_do_not_permanently_block_project_prune_or_remove(self):
        """T-12: Deleted-dir or expired dead launch records stop blocking; fresh or live-process launches still block."""
        import os
        import time
        from wx_clawbot.hosts.process import read_process
        from wx_clawbot.project_registry import launch_blockers

        launches = self.root / "launches"
        launches.mkdir(exist_ok=True)
        now = time.time()

        # 1. Deleted directory + old handshaking with no boot.json -> stale, does NOT block
        deleted_dir = self.workspace / "deleted-launch-proj"
        deleted_dir.mkdir()
        write_json(launches / ("1" * 32 + ".json"), {
            "version": 1, "launch_id": "1" * 32, "phase": "handshaking",
            "project_alias": "gone-proj", "project_root": str(deleted_dir),
            "cwd": str(deleted_dir), "created_at": now - 3600,
        })
        shutil.rmtree(deleted_dir)
        self.assertEqual(launch_blockers(self.root, "gone-proj", now=now), set())

        # 2. Existing directory + fresh handshaking (< 10 min) -> STILL blocks!
        write_json(launches / ("2" * 32 + ".json"), {
            "version": 1, "launch_id": "2" * 32, "phase": "handshaking",
            "project_alias": "fresh-proj", "project_root": str(self.demo),
            "cwd": str(self.demo), "created_at": now - 60,
        })
        self.assertEqual(launch_blockers(self.root, "fresh-proj", now=now), {"尚未结束的可见创建"})

        # 3. Existing directory + expired (> 10 min) with dead PID in boot.json -> stale, does NOT block
        write_json(launches / ("3" * 32 + ".json"), {
            "version": 1, "launch_id": "3" * 32, "phase": "handshaking",
            "project_alias": "expired-dead", "project_root": str(self.demo),
            "cwd": str(self.demo), "created_at": now - 900,
        })
        write_json(launches / ("3" * 32 + ".boot.json"), {
            "launch_id": "3" * 32, "pid": 999999, "started": [1, 1], "tty_device": 0,
        })
        self.assertEqual(launch_blockers(self.root, "expired-dead", now=now), set())

        # 4. Expired (> 10 min) BUT matching live process (current test process) -> STILL blocks!
        me = read_process(os.getpid())
        self.assertIsNotNone(me)
        write_json(launches / ("4" * 32 + ".json"), {
            "version": 1, "launch_id": "4" * 32, "phase": "handshaking",
            "project_alias": "expired-alive", "project_root": str(self.demo),
            "cwd": str(self.demo), "created_at": now - 900,
        })
        write_json(launches / ("4" * 32 + ".boot.json"), {
            "launch_id": "4" * 32, "pid": me.pid, "started": list(me.started), "tty_device": me.tty_device,
        })
        self.assertEqual(launch_blockers(self.root, "expired-alive", now=now), {"尚未结束的可见创建"})

        # 5. Conservative fallback: minimal record without cwd/created_at -> STILL blocks!
        write_json(launches / ("5" * 32 + ".json"), {"project_alias": "minimal-proj", "phase": "unknown"})
        self.assertEqual(launch_blockers(self.root, "minimal-proj", now=now), {"尚未结束的可见创建"})


if __name__ == "__main__":
    unittest.main()
