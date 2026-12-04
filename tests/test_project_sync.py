"""Tests for /project workspace auto-sync (add + prune), CLI --sync, and streamlined WeChat commands."""

import asyncio
import json
import os
import shutil
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from test_project_registry import RegistryFixture
from test_wechat_state import message
from wx_clawbot.channels.wechat import Credentials
from wx_clawbot.config import Project, load_config
from wx_clawbot.hosts.lifecycle import HostLifecycle
from wx_clawbot.hosts.visible import LaunchRegistry
from wx_clawbot.project_control import ProjectServer, project_operation
from wx_clawbot.project_registry import ProjectManager, describe
from wx_clawbot.operations import ForegroundInstance
from wx_clawbot.routing import Target
from wx_clawbot.runtime_lifecycle import BridgeRuntime
from wx_clawbot.runtime_state import RuntimeState


class ProjectSyncTests(RegistryFixture, unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.setup_registry()
        self.initialize()
        self.credentials = Credentials(
            "fixture-bot", "fixture-owner", "https://ilinkai.weixin.qq.com/", "fixture-token"
        )
        self.state = await RuntimeState.open(self.private / "runtime.sqlite3", self.credentials)
        self.addAsyncCleanup(self.state.close)
        backend = SimpleNamespace(
            identity=AsyncMock(return_value=None),
            connect=AsyncMock(),
            launch=AsyncMock(),
            probe=AsyncMock(),
            wait_ready=AsyncMock(),
        )
        self.host = HostLifecycle(backend)
        self.addAsyncCleanup(self.host.close)
        self.starter = SimpleNamespace(registry=LaunchRegistry(self.private / "launches"), start=AsyncMock())
        self.runtime = BridgeRuntime(self.store.config.projects, self.state, self.starter, self.host, None, None, self.base)
        self.manager = ProjectManager(self.store, self.runtime)
        self.runtime.project_manager = self.manager
        await self.runtime.initialize()
        self.seq = 0

    async def send_wx(self, text: str) -> str:
        self.seq += 1
        batch = await self.state.accept_batch({"ret": 0, "msgs": [message(self.seq, text=text)]}, phase="runtime")
        await self.runtime.prepare(batch["accepted"][0])
        rows = await self.state._call(lambda: [r[0] for r in self.state.db.execute("SELECT text FROM outbox ORDER BY rowid")])
        return rows[-1]

    async def test_wechat_project_auto_adds_new_dirs_and_prunes_deleted_in_one_transaction(self):
        # Create new valid dir, delete unblocked 'two', and keep blocked 'one' deleted
        fresh = self.workspace / "sample-new"
        fresh.mkdir()
        self.runtime.controller.routes.target = Target("s-one", "one", self.a)
        shutil.rmtree(self.a)
        shutil.rmtree(self.b)

        reply = await self.send_wx("/project")
        cfg = load_config(self.config)
        self.assertEqual([p.alias for p in cfg.projects], ["one", "sample-new"])
        self.assertEqual(set(self.runtime.controller.routes.projects), {"one", "sample-new"})
        self.assertIn("`sample-new`", reply)
        self.assertIn("已自动注册 1 个新增项目：`sample-new`。", reply)
        self.assertIn("已自动撤销 1 个本机已删除项目：`two`。", reply)
        self.assertIn("暂未撤销：`one`（输入目标）", reply)

        # Backup created with 0600 permissions
        backups = list((self.private / "project-backups").glob("*.json"))
        self.assertTrue(backups)
        self.assertEqual(backups[0].stat().st_mode & 0o777, 0o600)

        # Second /project with no further changes does NOT rewrite config and omits add/prune notices
        raw_before = self.config.read_bytes()
        reply2 = await self.send_wx("/project")
        self.assertEqual(self.config.read_bytes(), raw_before)
        self.assertNotIn("已自动注册", reply2)
        self.assertNotIn("已自动撤销", reply2)

    async def test_sync_excludes_forbidden_hidden_files_and_bad_symlinks_without_leaking(self):
        # Forbidden dirs & case variant + alias symlink must never be stat'd or mentioned
        for name in ("openclaw-local", "OPENCLAW-LOCAL"):
            d = self.workspace / name
            d.mkdir(exist_ok=True)
            (d / "secret.txt").write_text("DO_NOT_READ")
        (self.workspace / "alias-forbidden").symlink_to(self.workspace / "openclaw-local", target_is_directory=True)
        # Dotfiles / hidden dirs / regular files / external & broken & duplicate symlinks
        (self.workspace / ".hidden-dir").mkdir()
        (self.workspace / ".DS_Store").write_text("x")
        (self.workspace / "notes.txt").write_text("x")
        outside = self.base / "outside"
        outside.mkdir()
        (self.workspace / "escape-link").symlink_to(outside, target_is_directory=True)
        (self.workspace / "broken-link").symlink_to(self.base / "missing", target_is_directory=True)
        (self.workspace / "dup-one").symlink_to(self.a, target_is_directory=True)
        # Valid new project + invalid-alias project
        (self.workspace / "fresh-app").mkdir()
        (self.workspace / "中文项目").mkdir()

        original_lstat = Path.lstat

        def guarded_lstat(path_self, *args, **kwargs):
            if any(part.casefold() == "openclaw-local" for part in path_self.parts):
                raise AssertionError("Forbidden directory must never be lstat'd")
            return original_lstat(path_self, *args, **kwargs)

        with patch.object(Path, "lstat", autospec=True, side_effect=guarded_lstat):
            reply = await self.send_wx("/project")

        cfg = load_config(self.config)
        self.assertEqual([p.alias for p in cfg.projects], ["one", "two", "fresh-app"])
        self.assertIn("已自动注册 1 个新增项目：`fresh-app`。", reply)
        self.assertIn("另有 1 个新增目录未自动注册：`中文项目`", reply)
        for hidden in ("openclaw", "OPENCLAW", "alias-forbidden", ".hidden-dir", ".DS_Store",
                       "notes.txt", "escape-link", "broken-link", "dup-one"):
            self.assertNotIn(hidden, reply)

    async def test_custom_alias_directory_is_not_duplicated_or_flagged_as_skipped(self):
        spaced = self.workspace / "sample app"
        spaced.mkdir()
        await self.send_wx('/project add "sample app" --alias sample-app')
        raw_before = self.config.read_bytes()
        reply = await self.send_wx("/project")
        self.assertEqual(self.config.read_bytes(), raw_before)
        self.assertIn("`sample-app`", reply)
        self.assertNotIn("未自动注册", reply)
        self.assertNotIn("已自动注册", reply)

    async def test_sync_handles_scan_limit_and_256_capacity_gracefully(self):
        # 1. >1024 entries emits sync_warning without crashing or mutating config
        raw_before = self.config.read_bytes()
        fake_entries = [SimpleNamespace(name=f"e-{i}") for i in range(1025)]

        class FakeScan:
            def __enter__(self):
                return iter(fake_entries)

            def __exit__(self, *args):
                return False

        with patch("wx_clawbot.project_registry.os.scandir", return_value=FakeScan()):
            reply = await self.send_wx("/project")
        self.assertEqual(self.config.read_bytes(), raw_before)
        self.assertIn("超过 1024 个目录项", reply)
        self.assertIn("`one`", reply)

        # 2. Capacity cap at 256 skips overflow cleanly
        extras = []
        for i in range(255):
            d = self.workspace / f"p-{i:03d}"
            d.mkdir()
            extras.append(Project(f"p-{i:03d}", d))
        result, payload = self.store.plan_sync_workspace(extras, (), request="cap-test")
        self.assertIsNotNone(payload)
        self.assertEqual(len(result["projects"]), 256)
        self.assertEqual(len(result["added"]), 254)
        self.assertEqual(len(result["add_skipped"]), 1)
        self.assertIn("256 项", result["add_skipped"][0]["reason"])
        text = describe(result)
        self.assertIn("已达 256 项注册上限", text)

    async def test_cli_list_default_readonly_prune_only_and_sync_both_offline_and_live_ipc(self):
        # 1-3. Stopped offline path uses an isolated state dir without an active channel consumer lock
        offline_private = self.base / "offline-private"
        offline_private.mkdir(mode=0o700)
        offline_cfg = offline_private / "config.json"
        shutil.copy2(self.config, offline_cfg)
        offline_cfg.chmod(0o600)

        added_dir = self.workspace / "cli-added"
        added_dir.mkdir()
        shutil.rmtree(self.b)

        # 1. Default list is strictly read-only
        ro = await project_operation(offline_cfg, offline_private, "list")
        self.assertEqual({p["alias"] for p in ro["projects"]}, {"one", "two"})

        # 2. --prune only prunes deleted 'two', does NOT auto-add 'cli-added'
        pruned = await project_operation(offline_cfg, offline_private, "list", prune=True)
        self.assertEqual(pruned.get("pruned"), ["two"])
        self.assertNotIn("added", pruned)
        self.assertEqual({p.alias for p in load_config(offline_cfg).projects}, {"one"})

        # 3. --sync adds 'cli-added' via stopped offline path
        synced = await project_operation(offline_cfg, offline_private, "list", sync=True)
        self.assertEqual(synced.get("added"), ["cli-added"])
        self.assertEqual({p.alias for p in load_config(offline_cfg).projects}, {"one", "cli-added"})

        # 4. Real CLI --sync against a live running ProjectServer IPC (syncs both add + prune)
        live_added = self.workspace / "live-added"
        live_added.mkdir()
        instance = ForegroundInstance(self.private)
        self.addCleanup(instance.close)
        server = ProjectServer(self.manager, instance)
        await server.start()
        self.addAsyncCleanup(server.close)

        proc = await asyncio.create_subprocess_exec(
            sys.executable, "-I", "-m", "wx_clawbot", "project", "list", "--sync",
            "--config", str(self.config), "--state-dir", str(self.private),
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), 5)
        self.assertEqual(proc.returncode, 0, stderr.decode())
        payload = json.loads(stdout)
        self.assertEqual(payload.get("pruned"), ["two"])
        self.assertEqual(payload.get("added"), ["cli-added", "live-added"])
        self.assertEqual(set(self.runtime.controller.routes.projects), {"one", "cli-added", "live-added"})

    async def test_status_overview_omits_observer_line(self):
        from wx_clawbot.execution import Execution
        self.runtime.controller.engine = Execution(self.runtime.controller)
        reply = await self.send_wx("/status")
        self.assertIn("输入会话：", reply)
        self.assertNotIn("观察会话：", reply)


if __name__ == "__main__":
    unittest.main()
