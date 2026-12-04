"""Offline lifecycle tests for AntigravityManager (standby, singleflight, idle TTL, rotation, /agy restart)."""

import asyncio
import copy
import json
import os
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from test_antigravity_acp import FakeAcpServerProcess, FIXTURE
from test_multi_agent import FakeCodexAgent, FakeDirectory, FakeStarter
from test_runtime_state import RuntimeFixture
from test_wechat_state import message

from wx_clawbot.agents.antigravity import AntigravityConnection
from wx_clawbot.agents.antigravity_manager import (
    AntigravityBusyError,
    AntigravityManager,
    parse_bounded_seconds,
)
from wx_clawbot.catalog import SessionCatalog
from wx_clawbot.config import Project
from wx_clawbot.controller import Controller
from wx_clawbot.execution import Execution
from wx_clawbot.hosts.lifecycle import HostLifecycle
from wx_clawbot.managed import EventStream, STATES as MANAGED_STATES
from wx_clawbot.runtime_lifecycle import UnavailableNative


class FakeClock:
    def __init__(self, start: float = 1000.0):
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class AntigravityManagerTests(RuntimeFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.root = self.root.resolve(strict=True)
        self.proj = self.root / "wx-clawbot"
        self.proj.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.proj, check=True)
        self.fake_bin = self.root / "agy"
        self.fake_bin.write_text("#!/bin/sh\nexit 0\n")
        self.fake_bin.chmod(0o755)
        self.projects = (Project("wx-clawbot", self.proj),)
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

    async def latest_outbox(self):
        return await self.state._call(
            lambda: [r[0] for r in self.state.db.execute("SELECT text FROM outbox ORDER BY rowid")]
        )

    def make_connect_factory(self, *, delay: float = 0.0, prompt_hook=None, fail_connect=None, fail_resume=None):
        spawns = []
        resumes = []
        session_counter = {"n": 0}

        async def connect(executable: Path):
            if fail_connect is not None and fail_connect():
                raise OSError("simulated connect failure")
            if delay > 0:
                await asyncio.sleep(delay)
            spawn_index = len(spawns) + 1

            async def handle(proc: FakeAcpServerProcess, msg: dict):
                method = msg.get("method")
                req_id = msg.get("id")
                params = msg.get("params") or {}
                if method == "initialize":
                    proc.send({"jsonrpc": "2.0", "id": req_id, "result": copy.deepcopy(FIXTURE["initialize_result"])})
                elif method == "session/new":
                    session_counter["n"] += 1
                    res = copy.deepcopy(FIXTURE["session_new_result"])
                    res["sessionId"] = f"agy-sess-{session_counter['n']}"
                    proc.send({"jsonrpc": "2.0", "id": req_id, "result": res})
                elif method == "session/resume":
                    sid = params["sessionId"]
                    resumes.append((spawn_index, sid))
                    if fail_resume is not None and fail_resume(sid):
                        proc.send({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32000, "message": "not found"}})
                        return
                    res = copy.deepcopy(FIXTURE["session_new_result"])
                    res["sessionId"] = sid
                    proc.send({"jsonrpc": "2.0", "id": req_id, "result": res})
                elif method == "session/prompt":
                    if prompt_hook is not None:
                        await prompt_hook(proc, msg, spawn_index)
                    else:
                        sid = params["sessionId"]
                        prompt_text = next((b.get("text", "") for b in params["prompt"] if b.get("type") == "text"), "")
                        proc.send({"jsonrpc": "2.0", "method": "session/update", "params": {
                            "sessionId": sid,
                            "update": {"sessionUpdate": "agent_message_chunk",
                                       "content": {"type": "text", "text": f"SPAWN#{spawn_index}:{prompt_text}"}},
                        }})
                        proc.send({"jsonrpc": "2.0", "id": req_id, "result": {"stopReason": "end_turn"}})

            proc = FakeAcpServerProcess(handler=handle)
            proc.pid = 50000 + spawn_index

            async def spawn(_exe, _cwd):
                return proc

            conn = await AntigravityConnection.connect(executable, cwd=self.proj, spawn=spawn)
            spawns.append((conn, proc))
            return conn

        return connect, spawns, resumes

    def test_parse_bounded_seconds_defaults_and_bounds(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("WX_CLAWBOT_TEST_TTL", None)
            self.assertEqual(parse_bounded_seconds("WX_CLAWBOT_TEST_TTL", 300, minimum=30, maximum=3000), 300)
        with patch.dict(os.environ, {"WX_CLAWBOT_TEST_TTL": "180"}):
            self.assertEqual(parse_bounded_seconds("WX_CLAWBOT_TEST_TTL", 300, minimum=30, maximum=3000), 180.0)
        with patch.dict(os.environ, {"WX_CLAWBOT_TEST_TTL": "5"}):
            self.assertEqual(parse_bounded_seconds("WX_CLAWBOT_TEST_TTL", 300, minimum=30, maximum=3000), 300)
        with patch.dict(os.environ, {"WX_CLAWBOT_TEST_TTL": "not-a-number"}):
            self.assertEqual(parse_bounded_seconds("WX_CLAWBOT_TEST_TTL", 300, minimum=30, maximum=3000), 300)

    async def test_standby_on_init_and_singleflight_concurrent_wakeup(self):
        clock = FakeClock()
        connect, spawns, resumes = self.make_connect_factory(delay=0.05)
        manager = AntigravityManager(self.fake_bin, connect=connect, clock=clock, idle_ttl=300, max_lifetime=2400)
        self.managers.append(manager)

        # Starts in standby with zero spawned subprocesses
        self.assertEqual(manager.process_state, "standby")
        self.assertFalse(manager.process_running)
        self.assertIsNotNone(manager.runtime_identity)
        self.assertEqual(len(spawns), 0)

        # Registering a restored session does NOT wake subprocess
        manager.register_restored_session("agy-restored-1", self.proj, managed=True)
        self.assertEqual(len(spawns), 0)
        self.assertEqual(len(manager.list_active_sessions({self.proj})), 1)
        self.assertEqual(len(spawns), 0)

        # Five concurrent operations wake only ONE subprocess (singleflight)
        results = await asyncio.gather(
            *(manager.read_settings("agy-restored-1", self.proj) for _ in range(5))
        )
        self.assertEqual(len(results), 5)
        self.assertEqual(len(spawns), 1)
        self.assertEqual(manager.process_state, "ready")
        self.assertTrue(manager.process_running)
        self.assertGreaterEqual(len(resumes), 1)

    async def test_idle_ttl_recycles_process_and_resumes_session_seamlessly(self):
        clock = FakeClock()
        connect, spawns, resumes = self.make_connect_factory()
        manager = AntigravityManager(self.fake_bin, connect=connect, clock=clock, idle_ttl=300, max_lifetime=2400)
        self.managers.append(manager)

        created = await manager.create_session(self.proj, title="上下文延续")
        self.assertEqual(len(spawns), 1)
        self.assertEqual(manager.process_state, "ready")

        # Idle for 299s: stays alive
        clock.advance(299)
        self.assertIsNone(await manager.maintain())
        self.assertTrue(manager.process_running)

        # Idle reaches 300s: gracefully recycled to standby without losing logical session
        clock.advance(2)
        self.assertEqual(await manager.maintain(), "idle_ttl")
        self.assertEqual(manager.process_state, "standby")
        self.assertFalse(manager.process_running)
        self.assertEqual(spawns[0][1].returncode, 0)

        # Listing active sessions does NOT wake subprocess
        active_rows = manager.list_active_sessions({self.proj})
        self.assertEqual([r["id"] for r in active_rows], [created.session_id])
        self.assertEqual(len(spawns), 1)

        # Next submit wakes subprocess #2 and resumes the exact same conversation_id
        receipt = await manager.submit_idle(created.session_id, self.proj, "第二轮消息", "c-2")
        ev = await manager.next_event(timeout=5)
        self.assertEqual(ev["method"], "agy/turn/completed")
        self.assertEqual(ev["params"]["turnId"], receipt.turn_id)
        self.assertEqual(ev["params"]["text"], "SPAWN#2:第二轮消息")
        self.assertEqual(len(spawns), 2)
        self.assertIn((2, created.session_id), resumes)

    async def test_never_kills_active_turn_pending_approval_or_external_busy(self):
        clock = FakeClock()
        hold = asyncio.Event()
        external_busy = False
        pending_approval = False

        async def hook(proc, msg, spawn_idx):
            await hold.wait()
            proc.send({"jsonrpc": "2.0", "method": "session/update", "params": {
                "sessionId": msg["params"]["sessionId"],
                "update": {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": f"DONE#{spawn_idx}"}},
            }})
            proc.send({"jsonrpc": "2.0", "id": msg["id"], "result": {"stopReason": "end_turn"}})

        connect, spawns, _ = self.make_connect_factory(prompt_hook=hook)
        manager = AntigravityManager(
            self.fake_bin,
            connect=connect,
            clock=clock,
            idle_ttl=300,
            max_lifetime=2400,
            is_busy=lambda: external_busy,
            has_pending_approvals=lambda: pending_approval,
        )
        self.managers.append(manager)

        created = await manager.create_session(self.proj)
        await manager.submit_idle(created.session_id, self.proj, "长工具任务", "c-long")

        # Advance 50 minutes (past both 5m idle_ttl and 40m max_lifetime) while turn is active
        clock.advance(3000)
        self.assertTrue(manager.rotation_pending)
        self.assertIsNone(await manager.maintain())
        self.assertTrue(manager.process_running)
        with self.assertRaises(AntigravityBusyError):
            await manager.recycle(reason="manual_restart")

        # Complete the turn and consume completion event
        hold.set()
        ev = await manager.next_event(timeout=5)
        self.assertEqual(ev["params"]["text"], "DONE#1")

        # While pending approval is True, still refuses to kill
        pending_approval = True
        self.assertIsNone(await manager.maintain())
        self.assertTrue(manager.process_running)
        with self.assertRaises(AntigravityBusyError):
            await manager.recycle(reason="manual_restart")
        pending_approval = False

        # While external_busy (e.g., queued SQLite task) is True, maintain refuses to kill
        external_busy = True
        self.assertIsNone(await manager.maintain())
        self.assertTrue(manager.process_running)
        external_busy = False

        # Once completely safe, maintain rotates/recycles immediately due to max_lifetime
        self.assertEqual(await manager.maintain(), "max_lifetime")
        self.assertEqual(manager.process_state, "standby")
        self.assertFalse(manager.process_running)

    async def test_max_lifetime_rotates_safely_between_continuous_turns(self):
        clock = FakeClock()
        connect, spawns, resumes = self.make_connect_factory()
        manager = AntigravityManager(self.fake_bin, connect=connect, clock=clock, idle_ttl=300, max_lifetime=2400)
        self.managers.append(manager)

        created = await manager.create_session(self.proj)
        # Send messages every 2 minutes (always < 5m idle_ttl) for 42 minutes
        for i in range(1, 21):
            clock.advance(120)
            await manager.submit_idle(created.session_id, self.proj, f"turn-{i}", f"c-{i}")
            ev = await manager.next_event(timeout=5)
            self.assertEqual(ev["params"]["status"], "completed")
            # Up to 38m (i=19 -> 38m), still on spawn #1
            if i <= 19:
                self.assertEqual(len(spawns), 1)
                self.assertTrue(ev["params"]["text"].startswith("SPAWN#1:"))
            else:
                # At 40m (i=20 -> 2400s), _lease rotates cleanly BEFORE dispatching turn-20
                self.assertEqual(len(spawns), 2)
                self.assertTrue(ev["params"]["text"].startswith("SPAWN#2:"))
                self.assertIn((2, created.session_id), resumes)

    async def test_manual_agy_restart_command_and_status_display_and_codex_focus(self):
        clock = FakeClock()
        hold = asyncio.Event()

        async def hook(proc, msg, spawn_idx):
            text = next(b["text"] for b in msg["params"]["prompt"] if b["type"] == "text")
            if text == "HOLD_TURN":
                await hold.wait()
            proc.send({"jsonrpc": "2.0", "method": "session/update", "params": {
                "sessionId": msg["params"]["sessionId"],
                "update": {"sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": f"OK#{spawn_idx}:{text}"}},
            }})
            proc.send({"jsonrpc": "2.0", "id": msg["id"], "result": {"stopReason": "end_turn"}})

        connect, spawns, _ = self.make_connect_factory(prompt_hook=hook)
        manager = AntigravityManager(self.fake_bin, connect=connect, clock=clock, idle_ttl=300, max_lifetime=2400)
        self.managers.append(manager)
        codex = FakeCodexAgent(self.proj, online=True)
        host = HostLifecycle()
        catalog = SessionCatalog(self.projects, FakeDirectory(), codex, extra_agents={"antigravity": manager})
        controller = Controller(self.projects, catalog, self.state, FakeStarter(self.root), self.fake_bin, self.root, host=host)
        controller.native_ready = True
        controller.native_generation = 1
        controller.agy_enabled = True
        controller.agy_state = "standby"
        controller.agy_ready = True
        controller.agy_generation = 1
        engine = Execution(controller)
        self.engine_tasks = [asyncio.create_task(engine.run()), asyncio.create_task(engine.maintain())]

        # 1. /status and /agy restart while in standby (unfocused)
        await self.send_wx(controller, "/status")
        texts = await self.latest_outbox()
        self.assertIn("待机（按需启动，0 进程）", texts[-1])

        await self.send_wx(controller, "/agent restart")
        texts = await self.latest_outbox()
        self.assertIn("已处于待机状态", texts[-1])
        self.assertEqual(len(spawns), 0)

        # 2. Create agy session -> running; /status shows running uptime
        await self.send_wx(controller, "/cd wx-clawbot agy")
        self.assertEqual(len(spawns), 1)
        clock.advance(185)
        await self.send_wx(controller, "/status")
        texts = await self.latest_outbox()
        self.assertIn("运行中（已存活 3 分钟", texts[-1])

        # 3. Start a long agy turn -> /agent restart MUST be rejected while busy
        await self.send_wx(controller, "HOLD_TURN")
        await asyncio.sleep(0.1)
        await self.send_wx(controller, "/agent restart")
        texts = await self.latest_outbox()
        self.assertIn("未重启子进程", texts[-1])
        self.assertTrue(manager.process_running)

        # Finish turn
        hold.set()
        for _ in range(40):
            if len(await self.state.tasks(active_only=True)) == 0:
                break
            await asyncio.sleep(0.05)

        # 4. Focus Codex session, then issue /agent restart -> succeeds without disturbing Codex focus!
        await self.send_wx(controller, "/sessions")
        codex_idx = next(i for i, t in enumerate(controller.routes.list.targets, 1) if t.agent == "codex")
        await self.send_wx(controller, f"/focus {codex_idx}")
        self.assertEqual(controller.routes.target.agent, "codex")

        await self.send_wx(controller, "/agent restart")
        texts = await self.latest_outbox()
        self.assertIn("已回收 Antigravity 子进程", texts[-1])
        self.assertEqual(manager.process_state, "standby")
        self.assertEqual(controller.routes.target.agent, "codex")

        # 5. Re-focus agy session via /cd wx-clawbot agy -> reuses SAME logical session without waking until message
        await self.send_wx(controller, "/cd wx-clawbot agy")
        self.assertEqual(len(spawns), 1)
        await self.send_wx(controller, "AFTER_RESTART")
        for _ in range(40):
            texts = await self.latest_outbox()
            if any("OK#2:AFTER_RESTART" in t for t in texts):
                break
            await asyncio.sleep(0.05)
        self.assertEqual(len(spawns), 2)
        self.assertTrue(any("OK#2:AFTER_RESTART" in t for t in texts))

    async def test_prepare_session_failure_marks_task_failed_not_unknown(self):
        clock = FakeClock()
        should_fail = True
        connect, spawns, _ = self.make_connect_factory(fail_connect=lambda: should_fail)
        manager = AntigravityManager(self.fake_bin, connect=connect, clock=clock, idle_ttl=300, max_lifetime=2400)
        self.managers.append(manager)
        manager.register_restored_session("agy-persisted-1", self.proj, managed=True)

        catalog = SessionCatalog(self.projects, FakeDirectory(), UnavailableNative(), extra_agents={"antigravity": manager})
        controller = Controller(self.projects, catalog, self.state, FakeStarter(self.root), self.fake_bin, self.root)
        controller.native_ready = False
        controller.agy_enabled = True
        controller.agy_state = "standby"
        controller.agy_ready = True
        controller.agy_generation = 1
        engine = Execution(controller)
        self.engine_tasks = [asyncio.create_task(engine.run()), asyncio.create_task(engine.maintain())]

        # Focus the logically restored session in standby
        await self.send_wx(controller, "/cd wx-clawbot agy")
        self.assertEqual(len(spawns), 0)

        # Send message while connect fails -> must be 'failed', NOT 'unknown' locking the repo!
        await self.send_wx(controller, "FAIL_ON_WAKE")
        all_tasks = await self.state.tasks(active_only=False)
        self.assertEqual(len(all_tasks), 1)
        self.assertEqual(all_tasks[0]["state"], "failed")
        self.assertEqual(await self.state.tasks(active_only=True), [])

        # Once connect recovers, next message succeeds cleanly
        should_fail = False
        await self.send_wx(controller, "SUCCEED_ON_WAKE")
        for _ in range(40):
            texts = await self.latest_outbox()
            if any("SPAWN#1:SUCCEED_ON_WAKE" in t for t in texts):
                break
            await asyncio.sleep(0.05)
        texts = await self.latest_outbox()
        self.assertTrue(any("SPAWN#1:SUCCEED_ON_WAKE" in t for t in texts))

    def test_managed_and_operations_accept_standby_state(self):
        self.assertIn("standby", MANAGED_STATES)
        records = []

        class StubLogger:
            def info(self, line):
                records.append(json.loads(line))

        stream = EventStream(StubLogger())
        stream.write(json.dumps({
            "status": "capabilities",
            "host": {"state": "not_running"},
            "native": {"state": "ready"},
            "antigravity": {"state": "standby"},
        }) + "\n")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["antigravity"]["state"], "standby")
