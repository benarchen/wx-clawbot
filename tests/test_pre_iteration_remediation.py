"""Deterministic regression tests for pre-iteration health remediation (G01/G02)."""

import asyncio
import copy
import io
import json
import signal
import sqlite3
import subprocess
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from test_antigravity_acp import FakeAcpServerProcess, FIXTURE
from test_antigravity_manager import FakeClock
from test_multi_agent import FakeCodexAgent, FakeDirectory, FakeStarter
from test_runtime_state import RuntimeFixture
from test_wechat_state import message

from wx_clawbot import cli
from wx_clawbot.agents.acp_rpc import StdioJsonRpc
from wx_clawbot.agents.antigravity import AntigravityConnection
from wx_clawbot.agents.antigravity_manager import AntigravityBusyError, AntigravityManager
from wx_clawbot.agents.rpc import ConnectionLost, RpcError
from wx_clawbot.catalog import SessionCatalog
from wx_clawbot.channels.messages import IncomingText
from wx_clawbot.config import Project, load_config
from wx_clawbot.controller import Controller, RouteCommitFailed
from wx_clawbot.execution import Execution
from wx_clawbot.hosts.lifecycle import HostLifecycle
from wx_clawbot.interactions import ACP_APPROVAL
from wx_clawbot.project_registry import ProjectManager, ProjectStore, ledger_blockers
from wx_clawbot.runtime_lifecycle import BridgeRuntime, UnavailableNative
from wx_clawbot.service import poll


class PreIterationRemediationTests(RuntimeFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.root = self.root.resolve(strict=True)
        self.proj = self.root / "sample-one"
        self.proj.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.proj, check=True)
        self.fake_bin = self.root / "agy"
        self.fake_bin.write_text("#!/bin/sh\nexit 0\n")
        self.fake_bin.chmod(0o755)
        self.projects = (Project("sample-one", self.proj),)
        self._msg_seq = 0
        self.engine_tasks = []
        self.managers = []

    async def asyncTearDown(self):
        for task in self.engine_tasks:
            task.cancel()
        if self.engine_tasks:
            await asyncio.gather(*self.engine_tasks, return_exceptions=True)
        for manager in self.managers:
            await manager.close()
        await super().asyncTearDown()

    async def send_wx(self, controller: Controller, text: str):
        self._msg_seq += 1
        raw = message(self._msg_seq, text=text, created=self._msg_seq * 100)
        batch = await self.state.accept_batch(
            {"ret": 0, "msgs": [raw], "get_updates_buf": f"c-{self._msg_seq}"},
            phase="runtime",
        )
        msg = batch["accepted"][0]
        await controller.prepare(msg)
        return str(self._msg_seq)

    async def outbox_texts(self):
        return await self.state._call(
            lambda: [r[0] for r in self.state.db.execute("SELECT text FROM outbox ORDER BY rowid")]
        )

    def make_approval_connect_factory(self):
        spawns = []

        async def connect(executable: Path):
            spawn_index = len(spawns) + 1
            perm_futures: dict[int, asyncio.Future] = {}

            async def handle(proc: FakeAcpServerProcess, msg: dict):
                method = msg.get("method")
                req_id = msg.get("id")
                params = msg.get("params") or {}
                if method is None and "id" in msg:
                    fut = perm_futures.pop(msg["id"], None)
                    if fut is not None and not fut.done():
                        fut.set_result(msg.get("result"))
                    return
                if method == "initialize":
                    proc.send({"jsonrpc": "2.0", "id": req_id, "result": copy.deepcopy(FIXTURE["initialize_result"])})
                elif method == "session/new":
                    res = copy.deepcopy(FIXTURE["session_new_result"])
                    res["sessionId"] = "agy-sess-1"
                    proc.send({"jsonrpc": "2.0", "id": req_id, "result": res})
                elif method == "session/resume":
                    res = copy.deepcopy(FIXTURE["session_new_result"])
                    res["sessionId"] = params["sessionId"]
                    proc.send({"jsonrpc": "2.0", "id": req_id, "result": res})
                elif method == "session/prompt":
                    sid = params["sessionId"]
                    loop = asyncio.get_running_loop()
                    # Every fresh subprocess reuses JSON-RPC request id=1 for permission!
                    fut = loop.create_future()
                    perm_futures[1] = fut
                    proc.send({
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "session/request_permission",
                        "params": {
                            "sessionId": sid,
                            "toolCall": {"toolCallId": f"tc-{spawn_index}", "title": f"run step {spawn_index}",
                                         "rawInput": {"CommandLine": f"echo step-{spawn_index}"}},
                            "options": [
                                {"optionId": "allow-once", "kind": "allow_once", "name": "Allow once"},
                                {"optionId": "reject-once", "kind": "reject_once", "name": "Reject once"},
                            ],
                        },
                    })
                    decision = await fut
                    proc.send({
                        "jsonrpc": "2.0",
                        "method": "session/update",
                        "params": {
                            "sessionId": sid,
                            "update": {
                                "sessionUpdate": "agent_message_chunk",
                                "content": {"type": "text", "text": f"APPROVED_SPAWN_{spawn_index}:{decision['outcome']['optionId']}"},
                            },
                        },
                    })
                    proc.send({"jsonrpc": "2.0", "id": req_id, "result": {"stopReason": "end_turn"}})

            proc = FakeAcpServerProcess(handler=handle)

            async def spawn(_e, _c):
                return proc

            conn = await AntigravityConnection.connect(executable, cwd=self.proj, spawn=spawn)
            spawns.append((conn, proc))
            return conn

        return connect, spawns

    async def test_p0_agy_approval_across_idle_recycle_restart_and_crash_with_reused_request_id(self):
        """T-01 / C-01: Reused ACP request id=1 across idle recycle, /agy restart and crash never kills Execution."""
        clock = FakeClock(1000.0)
        connect, spawns = self.make_approval_connect_factory()
        manager = AntigravityManager(self.fake_bin, connect=connect, clock=clock, idle_ttl=300, max_lifetime=2400)
        self.managers.append(manager)

        catalog = SessionCatalog(self.projects, FakeDirectory(), UnavailableNative(), extra_agents={"antigravity": manager})
        controller = Controller(
            self.projects, catalog, self.state, FakeStarter(self.root), None, None,
            host=HostLifecycle(), default_agent="antigravity",
        )
        controller.native_ready = False
        controller.agy_enabled = True
        controller.agy_ready = True
        controller.agy_state = "standby"
        engine = Execution(controller)
        run_task = asyncio.create_task(engine.run())
        self.engine_tasks.append(run_task)

        await self.send_wx(controller, "/cd sample-one agy")

        async def run_approved_turn(prompt_text: str, expected_marker: str):
            before_count = len(await self.outbox_texts())
            await self.send_wx(controller, prompt_text)
            public_id = None
            for _ in range(60):
                self.assertFalse(run_task.done(), "Execution.run() must stay alive across ACP approvals")
                texts = (await self.outbox_texts())[before_count:]
                for text in texts:
                    if "/approve r-" in text:
                        public_id = text.split("/approve ", 1)[1].splitlines()[0].strip()
                        break
                if public_id:
                    break
                await asyncio.sleep(0.03)
            self.assertIsNotNone(public_id, f"Expected approval prompt for {prompt_text}")
            await self.send_wx(controller, f"/approve {public_id}")
            for _ in range(60):
                self.assertFalse(run_task.done())
                texts = (await self.outbox_texts())[before_count:]
                if any(expected_marker in t for t in texts):
                    return
                await asyncio.sleep(0.03)
            self.fail(f"Did not receive {expected_marker}; outbox={await self.outbox_texts()}")

        # Turn 1 on subprocess #1 (request id=1)
        await run_approved_turn("step-1", "APPROVED_SPAWN_1:allow-once")
        self.assertEqual(len(spawns), 1)

        # Idle TTL recycle -> subprocess #1 closed, broker still cached in engine.brokers
        clock.advance(301.0)
        self.assertEqual(await manager.maintain(), "idle_ttl")
        self.assertFalse(manager.process_running)

        # Turn 2 on subprocess #2 (reuses request id=1!)
        await run_approved_turn("step-2", "APPROVED_SPAWN_2:allow-once")
        self.assertEqual(len(spawns), 2)

        # Explicit /agy restart -> subprocess #2 recycled
        await manager.recycle(reason="manual_restart")
        self.assertFalse(manager.process_running)

        # Turn 3 on subprocess #3 (again reuses request id=1!)
        await run_approved_turn("step-3", "APPROVED_SPAWN_3:allow-once")
        self.assertEqual(len(spawns), 3)

        # Unexpected disconnect marks old broker disconnected; recovery -> Turn 4 on subprocess #4
        spawns[2][1].crash()
        for _ in range(50):
            if manager.process_state == "unavailable":
                break
            await asyncio.sleep(0.03)
        for broker in engine.brokers.values():
            broker.disconnect()
        await manager.enter_standby()
        await run_approved_turn("step-4", "APPROVED_SPAWN_4:allow-once")
        self.assertEqual(len(spawns), 4)
        self.assertFalse(run_task.done())

    async def test_p1_manager_lease_and_recycle_never_swallow_unexpected_crash(self):
        """T-02 / C-02: _lease() and recycle() trigger unexpected disconnect callback if conn died first."""
        clock = FakeClock(1000.0)
        connect, spawns = self.make_approval_connect_factory()
        disconnects = []

        async def on_disconnect(err_type: str):
            disconnects.append(err_type)

        manager = AntigravityManager(
            self.fake_bin, connect=connect, clock=clock, on_unexpected_disconnect=on_disconnect,
        )
        self.managers.append(manager)

        # 1) Crash while _forward_events hasn't processed yet -> _lease() sees dead conn first
        await manager.create_session(self.proj, title="s1")
        ident_before = manager.runtime_identity
        conn1, proc1 = spawns[0]
        # Force conn1.rpc.failure directly so conn1.runtime_identity is None immediately before _forward_events wakes
        conn1.rpc._fail(ConnectionLost("simulated crash"))
        with self.assertRaises(ConnectionLost):
            async with manager._lease():
                pass
        self.assertNotEqual(manager.runtime_identity, ident_before)
        self.assertEqual(manager.process_state, "unavailable")
        self.assertEqual(disconnects, ["ConnectionLost"])

        # 2) Recover to standby, spawn #2, crash conn2 -> recycle() sees dead conn first
        await manager.enter_standby()
        await manager.resume_session("agy-sess-1", self.proj)
        ident_before_2 = manager.runtime_identity
        conn2, _ = spawns[1]
        conn2.rpc._fail(ConnectionLost("simulated crash 2"))
        with self.assertRaises(ConnectionLost):
            await manager.recycle(reason="manual_restart")
        self.assertNotEqual(manager.runtime_identity, ident_before_2)
        self.assertEqual(manager.process_state, "unavailable")
        self.assertEqual(disconnects, ["ConnectionLost", "ConnectionLost"])

    async def test_p1_agy_unexpected_disconnect_persists_stale_interactions_and_rebuilds_catalog(self):
        """T-03 / C-03: Crash persists stale SQLite interactions and recovery rebuilds catalog without clearing target."""
        orig_connect = AntigravityConnection.connect
        procs = []

        async def fake_connect(executable: Path, **kwargs):
            async def handle(proc: FakeAcpServerProcess, msg: dict):
                method = msg.get("method")
                req_id = msg.get("id")
                params = msg.get("params") or {}
                if method == "initialize":
                    proc.send({"jsonrpc": "2.0", "id": req_id, "result": copy.deepcopy(FIXTURE["initialize_result"])})
                elif method == "session/new":
                    res = copy.deepcopy(FIXTURE["session_new_result"])
                    res["sessionId"] = "agy-sess-1"
                    proc.send({"jsonrpc": "2.0", "id": req_id, "result": res})
                elif method == "session/resume":
                    res = copy.deepcopy(FIXTURE["session_new_result"])
                    res["sessionId"] = params["sessionId"]
                    proc.send({"jsonrpc": "2.0", "id": req_id, "result": res})
                elif method == "session/prompt":
                    sid = params["sessionId"]
                    proc.send({
                        "jsonrpc": "2.0",
                        "id": 7,
                        "method": "session/request_permission",
                        "params": {
                            "sessionId": sid,
                            "toolCall": {"toolCallId": "tc-1", "title": "run", "rawInput": {"CommandLine": "echo hi"}},
                            "options": [{"optionId": "allow-once", "kind": "allow_once", "name": "Allow once"}],
                        },
                    })

            proc = FakeAcpServerProcess(handler=handle)

            async def spawn(_e, _c):
                return proc

            conn = await orig_connect(self.fake_bin, cwd=self.proj, spawn=spawn)
            procs.append((conn, proc))
            return conn

        runtime = BridgeRuntime(
            self.projects, self.state, FakeStarter(self.root), HostLifecycle(),
            None, None, None, agy_executable=self.fake_bin, default_agent="antigravity",
        )
        with patch("wx_clawbot.runtime_lifecycle.AntigravityConnection.connect", side_effect=fake_connect):
            watch_task = asyncio.create_task(runtime.watch_agy())
            run_task = asyncio.create_task(runtime.run())
            try:
                for _ in range(40):
                    if runtime.agy_state == "standby":
                        break
                    await asyncio.sleep(0.03)
                await self.send_wx(runtime.controller, "/cd sample-one agy")
                await self.send_wx(runtime.controller, "trigger approval")
                for _ in range(60):
                    rows = await self.state.interaction_rows(active_only=True)
                    if rows:
                        break
                    await asyncio.sleep(0.03)
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]["method"], ACP_APPROVAL)

                # Crash ACP subprocess while interaction is pending and routes.target stays focused
                procs[0][1].crash()
                for _ in range(60):
                    if runtime.agy_state == "unavailable":
                        break
                    await asyncio.sleep(0.03)

                # SQLite interaction must now be stale (no zombie row blocking /project remove or Codex /model set)
                active_rows = await self.state.interaction_rows(active_only=True)
                self.assertEqual(active_rows, [])
                blockers = await self.state._call(ledger_blockers, self.state.db, "sample-one")
                self.assertNotIn("未完成交互", blockers)
                self.assertEqual(runtime.controller.engine.brokers, {})

                # Wait for automatic standby recovery WITHOUT clearing routes.target
                self.assertIsNotNone(runtime.controller.routes.target)
                for _ in range(60):
                    if runtime.agy_state == "standby" and runtime.controller.routes.target.session_id in runtime.controller.catalog.sessions:
                        break
                    await asyncio.sleep(0.04)
                self.assertEqual(runtime.agy_state, "standby")
                self.assertIn(runtime.controller.routes.target.session_id, runtime.controller.catalog.sessions)

                # /agy status works directly without needing /sessions
                before = len(await self.outbox_texts())
                await self.send_wx(runtime.controller, "/agy status")
                replies = (await self.outbox_texts())[before:]
                self.assertTrue(any("Antigravity" in r and "未绑定" not in r for r in replies), replies)
            finally:
                watch_task.cancel()
                run_task.cancel()
                await asyncio.gather(watch_task, run_task, return_exceptions=True)
                await runtime._stop_agy_engine()
                for conn, _ in procs:
                    await conn.close()

    async def test_p1_complete_agy_bounds_oversized_text_and_rpc_error(self):
        """T-04 / C-04: complete_agy bounds 600 KiB output and oversized errors; RpcError message is bounded."""
        catalog = SessionCatalog(self.projects, FakeDirectory(), UnavailableNative())
        controller = Controller(
            self.projects, catalog, self.state, FakeStarter(self.root), None, None,
            host=HostLifecycle(), default_agent="antigravity",
        )
        controller.native_ready = False
        controller.agy_enabled = True
        controller.agy_ready = True
        controller.agy_state = "standby"
        engine = Execution(controller)

        # Create two durable tasks
        for idx, (status, payload) in enumerate([
            ("completed", {"text": "X" * 600_000, "error": ""}),
            ("failed", {"text": "Y" * 500_000, "error": "E" * 25_000}),
        ], start=1):
            raw = message(idx, text=f"task {idx}", created=idx * 100)
            batch = await self.state.accept_batch({"ret": 0, "msgs": [raw], "get_updates_buf": f"b-{idx}"}, phase="runtime")
            msg = batch["accepted"][0]
            target = {"session_id": f"s-{idx}", "project_alias": "sample-one", "cwd": str(self.proj),
                      "origin": "managed", "agent": "antigravity", "thread_id": f"agy-t-{idx}"}
            task = await self.state.task_intent(msg.message_id, target, f"task {idx}")
            await self.state.task_update(task["id"], "running", turn_id=f"turn-{idx}")
            await engine.complete_agy({"threadId": f"agy-t-{idx}", "turnId": f"turn-{idx}", "status": status, **payload})
            finished = await self.state.tasks(task_id=task["id"])
            self.assertEqual(finished["state"], status)
            outbox = await self.outbox_texts()
            self.assertTrue(outbox)
            self.assertLessEqual(len(outbox[-1]), 512000)

        # Verify StdioJsonRpc truncates oversized RpcError messages
        proc = FakeAcpServerProcess()
        rpc = StdioJsonRpc(proc)
        try:
            req_task = asyncio.create_task(rpc.request("test/method", {}, timeout=5))
            await asyncio.sleep(0.01)
            sent_id = proc.received[0]["id"]
            proc.send({"jsonrpc": "2.0", "id": sent_id, "error": {"code": -32000, "message": "Z" * 20_000}})
            with self.assertRaises(RpcError) as ctx:
                await req_task
            self.assertLessEqual(len(str(ctx.exception)), 8300)
        finally:
            await rpc.close()

    async def test_p1_supervise_agy_engine_restarts_nonfatal_and_propagates_fatal(self):
        """T-05 / C-05: _supervise_agy_engine restarts non-fatal crashes and propagates fatal storage errors."""
        emitted = []
        runtime = BridgeRuntime(
            self.projects, self.state, FakeStarter(self.root), HostLifecycle(),
            None, None, None, emit=emitted.append, agy_executable=self.fake_bin, default_agent="antigravity",
        )
        runtime.controller.agy_ready = True
        runtime.controller.native_ready = False
        runtime.controller.engine = Execution(runtime.controller)

        # Non-fatal exit -> emits agy_unavailable and restarts fresh tasks
        async def fail_nonfatal():
            raise RuntimeError("transient bug")

        dead = asyncio.create_task(fail_nonfatal())
        await asyncio.sleep(0.01)
        runtime._agy_engine_tasks = [dead]
        started = []

        def fake_start(ctrl):
            started.append(ctrl)
            runtime._agy_engine_tasks = [asyncio.create_task(asyncio.sleep(10))]

        with patch.object(runtime, "_start_agy_engine", side_effect=fake_start):
            await runtime._supervise_agy_engine()
        self.assertEqual(len(started), 1)
        self.assertTrue(any(e.get("status") == "agy_unavailable" and e.get("error_type") == "RuntimeError" for e in emitted))
        await runtime._stop_agy_engine()

        # Fatal sqlite3.OperationalError inside ExceptionGroup -> re-raises
        async def fail_fatal():
            raise ExceptionGroup("eg", [sqlite3.OperationalError("disk full")])

        fatal_task = asyncio.create_task(fail_fatal())
        await asyncio.sleep(0.01)
        runtime._agy_engine_tasks = [fatal_task]
        with self.assertRaises(ExceptionGroup):
            await runtime._supervise_agy_engine()

    async def test_p1_manager_lease_existing_blocks_recycle_during_observe_and_cancel(self):
        """T-06 / C-06: _lease_existing prevents maintain()/recycle() from killing conn mid observe_loaded/cancel_turn."""
        clock = FakeClock(1000.0)
        connect, spawns = self.make_approval_connect_factory()
        manager = AntigravityManager(self.fake_bin, connect=connect, clock=clock, idle_ttl=60, max_lifetime=120)
        self.managers.append(manager)

        await manager.create_session(self.proj, title="s1")
        conn, _ = spawns[0]
        entered = asyncio.Event()
        release = asyncio.Event()

        async def slow_cancel(session_id: str):
            entered.set()
            await release.wait()

        with patch.object(conn, "cancel_turn", side_effect=slow_cancel):
            cancel_task = asyncio.create_task(manager.cancel_turn("agy-sess-1"))
            await entered.wait()
            clock.advance(500.0)
            self.assertIsNone(await manager.maintain())
            with self.assertRaises(AntigravityBusyError):
                await manager.recycle(reason="manual_restart")
            self.assertTrue(manager.process_running)
            release.set()
            await cancel_task

    async def test_p1_set_model_and_effort_rejects_no_effort_model_and_marks_step2_failure_unknown(self):
        """T-07 / C-07: No-effort model rejects reasoning before RPC; step-2 failure raises ValueError (unknown)."""
        set_calls = []
        fail_step2 = {"flag": False}

        async def handle(proc: FakeAcpServerProcess, msg: dict):
            method = msg.get("method")
            req_id = msg.get("id")
            params = msg.get("params") or {}
            if method == "initialize":
                proc.send({"jsonrpc": "2.0", "id": req_id, "result": copy.deepcopy(FIXTURE["initialize_result"])})
            elif method == "session/new":
                res = copy.deepcopy(FIXTURE["session_new_result"])
                res["sessionId"] = "agy-sess-1"
                # Add a model with NO effort variants
                res["models"]["availableModels"].append({"modelId": "plain-no-effort", "name": "Plain Model"})
                for opt in res["configOptions"]:
                    if opt["id"] == "model":
                        opt["options"].append({"value": "plain-no-effort", "name": "Plain Model"})
                proc.send({"jsonrpc": "2.0", "id": req_id, "result": res})
            elif method == "session/set_config_option":
                set_calls.append(params)
                if params["configId"] == "model":
                    opts = copy.deepcopy(FIXTURE["session_new_result"]["configOptions"])
                    for opt in opts:
                        if opt["id"] == "model":
                            opt["currentValue"] = params["value"]
                        elif opt["id"] == "thought_level" and fail_step2["flag"]:
                            opt["options"] = [{"value": "low", "name": "Low"}]
                    proc.send({"jsonrpc": "2.0", "id": req_id, "result": {"configOptions": opts}})
                else:
                    proc.send({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32000, "message": "failed"}})

        proc = FakeAcpServerProcess(handler=handle)

        async def spawn(_e, _c):
            return proc

        conn = await AntigravityConnection.connect(self.fake_bin, cwd=self.proj, spawn=spawn)
        try:
            await conn.create_session(self.proj, title="s1")
            # 1) No-effort model with reasoning -> rejected with LookupError BEFORE any RPC
            with self.assertRaises(LookupError) as ctx:
                await conn.set_model_and_effort("agy-sess-1", self.proj, "plain-no-effort", "high")
            self.assertIn("无可选思考等级", str(ctx.exception))
            self.assertEqual(set_calls, [])

            # 2) Step-1 model succeeds, step-2 thought_level fails validation -> raises ValueError (NOT LookupError)
            fail_step2["flag"] = True
            with self.assertRaises(ValueError):
                await conn.set_model_and_effort("agy-sess-1", self.proj, "gemini-3.8-flash", "high")
            self.assertEqual(len(set_calls), 1)
            self.assertEqual(set_calls[0]["configId"], "model")
        finally:
            await conn.close()

    async def test_p1_poll_propagates_route_commit_failed_and_sqlite_error(self):
        """T-08 / C-08: poll() propagates RouteCommitFailed and sqlite3.Error instead of swallowing."""
        for fatal_exc in (RouteCommitFailed("route write failed"), sqlite3.OperationalError("db locked")):
            controller = MagicMock()
            controller.state = AsyncMock()
            controller.state.credentials = self.credentials
            controller.state.cursor = AsyncMock(side_effect=["c1", "c2", "c3"])
            msg = IncomingText("1", "/focus 1", "ctx", 100, 1)
            controller.state.accept_batch = AsyncMock(side_effect=[{"accepted": [msg]}, {"accepted": []}, {"accepted": []}])
            controller.state.handled = AsyncMock()
            controller.reply = AsyncMock()

            async def failing_work(exc=fatal_exc):
                raise exc

            controller.prepare = MagicMock(return_value=failing_work())
            api = MagicMock()

            async def fake_updates(_creds, _cursor):
                await asyncio.sleep(0)
                return {"ret": 0, "msgs": []}

            api.updates = AsyncMock(side_effect=fake_updates)

            with self.assertRaises(type(fatal_exc)):
                await poll(controller, api)

    async def test_p2_early_acp_approval_cli_stderr_and_blockers(self):
        """T-09 / C-09..C-13: Early ACP approval, CLI flags/doctor, stderr overflow, blockers no duplicate SQLite."""
        # 1) Early ACP_APPROVAL updates waiting_interaction using self.turn_tasks before DB turn_id is written (C-11)
        connect, spawns = self.make_approval_connect_factory()
        manager = AntigravityManager(self.fake_bin, connect=connect)
        self.managers.append(manager)
        await manager.create_session(self.proj, title="s1")

        catalog = SessionCatalog(self.projects, FakeDirectory(), UnavailableNative(), extra_agents={"antigravity": manager})
        controller = Controller(
            self.projects, catalog, self.state, FakeStarter(self.root), None, None,
            host=HostLifecycle(), default_agent="antigravity",
        )
        controller.native_ready = False
        controller.agy_enabled = True
        controller.agy_ready = True
        controller.agy_state = "ready"
        engine = Execution(controller)
        await self.send_wx(controller, "/cd sample-one agy")
        raw = message(99, text="early approval task", created=9900)
        batch = await self.state.accept_batch({"ret": 0, "msgs": [raw], "get_updates_buf": "c-99"}, phase="runtime")
        target = {"session_id": controller.routes.target.session_id, "project_alias": "sample-one",
                  "cwd": str(self.proj), "origin": "managed", "agent": "antigravity", "thread_id": "agy-sess-1"}
        task = await self.state.task_intent(batch["accepted"][0].message_id, target, "early approval task")
        # Deliberately register turn_tasks WITHOUT persisting turn_id into SQLite yet
        engine.turn_tasks[("agy-sess-1", "early-turn-1")] = task["id"]
        await engine.event({
            "id": 42,
            "method": ACP_APPROVAL,
            "params": {
                "threadId": "agy-sess-1",
                "turnId": "early-turn-1",
                "itemId": "item-1",
                "command": "echo early",
                "options": [{"optionId": "allow-once", "kind": "allow_once"}],
            },
        })
        updated = await self.state.tasks(task_id=task["id"])
        self.assertEqual(updated["state"], "waiting_interaction")

        # 2) Explicit invalid --agy-executable fails with exit code 1 (C-12)
        cfg = self.root / "config.json"
        cfg.write_text(json.dumps({"default_agent": "antigravity", "projects": [{"alias": "sample-one", "root": str(self.proj)}]}))
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli.main(["serve", "--config", str(cfg), "--state-dir", str(self.root),
                             "--agy-executable", str(self.root / "does-not-exist")])
        self.assertEqual(code, 1)
        self.assertIn("failed", buf.getvalue())

        # 3) doctor with default_agent=antigravity only calls doctor_antigravity once (C-12)
        calls = []

        def fake_doc_agy():
            calls.append(1)
            return {"status": "available", "executable": str(self.fake_bin), "version": "1.5.20"}

        with patch("wx_clawbot.cli.doctor_antigravity", side_effect=fake_doc_agy), \
             patch("wx_clawbot.cli.shutil.which", side_effect=lambda name: "/usr/bin/git" if name == "git" else None):
            out = io.StringIO()
            with redirect_stdout(out):
                code = cli.main(["doctor", "--config", str(cfg)])
        self.assertEqual(code, 0)
        self.assertEqual(len(calls), 1)

        # 4) StdioJsonRpc._read_stderr handles > 64 KiB single line without ValueError (C-13)
        proc = FakeAcpServerProcess()
        rpc = StdioJsonRpc(proc)
        try:
            proc.stderr.feed_data(b"A" * 100_000 + b"\ntail-ok\n")
            proc.stderr.feed_eof()
            await asyncio.wait_for(rpc.stderr_task, timeout=2)
            self.assertIn("tail-ok", list(rpc.stderr_tail))
        finally:
            await rpc.close()

        # 5) ProjectManager.blockers() does not invoke stopped_blockers (avoids duplicate SQLite open) (C-09)
        store = ProjectStore(cfg, self.root)
        runtime = MagicMock()
        runtime.controller = controller
        manager_prj = ProjectManager(store, runtime)
        with patch("wx_clawbot.project_registry.stopped_blockers", side_effect=AssertionError("must not call stopped_blockers")):
            blockers = await manager_prj.blockers("sample-one")
        self.assertIn("输入目标", blockers)


if __name__ == "__main__":
    unittest.main()
