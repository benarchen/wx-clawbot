import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

from wx_clawbot.agents.queue import NativeQueue
from wx_clawbot.agents.rpc import OutcomeUnknown


class NativeQueueTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1] / ".tmp" / "tests" / "queue-tests"
        root.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=root)
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)
        self.connection = AsyncMock()
        self.connection.inspect.return_value = {"cwd": str(self.project), "status": {"type": "active"}}
        self.items = []
        self.calls = []
        self.connection.rpc.request.side_effect = self.peer
        self.queue = NativeQueue(self.connection, "thread-a", self.project)

    async def peer(self, method, params):
        self.calls.append((method, params))
        self.assertEqual(params["threadId"], "thread-a")
        if method == "thread/queue/list":
            return {"data": list(self.items), "nextCursor": None}
        if method == "thread/queue/add":
            item = {"id": "queue-1", "clientUserMessageId": params["clientUserMessageId"]}
            self.items.append(item)
            return {"queuedSubmission": item}
        if method == "thread/queue/delete":
            self.items = [item for item in self.items if item["id"] != params["queuedSubmissionId"]]
            return {"deleted": True}
        if method == "thread/turns/list":
            return {"data": [{"id": "turn-running", "status": "inProgress"}]}
        if method == "turn/interrupt":
            return {}
        raise AssertionError(method)

    async def test_busy_input_is_queued_and_existing_submission_is_not_resubmitted(self):
        item = await self.queue.add("a real task", "client-1")
        self.assertEqual(item["clientUserMessageId"], "client-1")
        with self.assertRaisesRegex(ValueError, "already queued"):
            await self.queue.add("changed task", "client-1")
        self.assertEqual(sum(method == "thread/queue/add" for method, _ in self.calls), 1)

    async def test_full_queue_rejects_without_add(self):
        self.items = [{"id": str(i), "clientUserMessageId": "client-" + str(i)} for i in range(10)]
        with self.assertRaisesRegex(ValueError, "full"):
            await self.queue.add("eleventh task", "client-11")
        self.assertFalse(any(method == "thread/queue/add" for method, _ in self.calls))

    async def test_image_and_text_enter_one_original_queue_submission(self):
        path = self.project / 'synthetic-image.png'
        path.write_bytes(b'file-identity-fixture')
        content = [{'type': 'text', 'text': 'describe'}, {'type': 'localImage', 'path': str(path)}]
        await self.queue.add('describe', 'image-client', input_items=content)
        submitted = [(method, params) for method, params in self.calls if method == 'thread/queue/add']
        self.assertEqual(len(submitted), 1)
        self.assertEqual(submitted[0][1]['input'], content)
        self.assertEqual(submitted[0][1]['threadId'], 'thread-a')

    async def test_missing_image_or_untrusted_input_shape_refuses_before_any_rpc(self):
        samples = [[{'type': 'localImage', 'path': str(self.project / 'missing.png')}],
                   [{'type': 'localImage', 'path': None}], [{'type': 'image', 'url': 'https://untrusted.test/'}],
                   [{'type': 'text', 'text': ''}], [{'type': 'text', 'text': 'x' * 32001}]]
        for content in samples:
            with self.subTest(content_type=content[0]['type']), self.assertRaises(ValueError):
                await self.queue.add('bounded task', 'client', input_items=content)
        self.connection.rpc.request.assert_not_awaited()

    async def test_image_queue_pages_keep_only_identity_and_detect_repeated_cursors(self):
        async def paged(method, params):
            self.assertEqual(params['limit'], 1)
            index = int(params.get('cursor', '0'))
            return {'data': [{'id': str(index), 'clientUserMessageId': 'client-'+str(index),
                              'input': [{'type': 'image', 'url': 'data:image/png;base64,discard-body'}]}],
                    'nextCursor': str(index+1) if index < 2 else None}
        self.connection.rpc.request.side_effect = paged
        result = await self.queue.list()
        self.assertEqual(len(result), 3)
        self.assertTrue(all(set(item) == {'id', 'clientUserMessageId'} for item in result))

    async def test_cancel_requires_matching_native_queue_identity(self):
        await self.queue.add("task", "client-1")
        self.assertTrue(await self.queue.delete("queue-1"))
        self.assertFalse(await self.queue.delete("queue-1"))
        self.assertEqual(sum(method == "thread/queue/delete" for method, _ in self.calls), 1)

    async def test_wrong_project_or_unloaded_thread_never_queues(self):
        for thread in ({"cwd": str(self.project.parent), "status": {"type": "active"}},
                       {"cwd": str(self.project), "status": {"type": "notLoaded"}}):
            self.connection.inspect.return_value = thread
            with self.assertRaises(ValueError):
                await self.queue.add("task", "client-1")
        self.connection.rpc.request.assert_not_awaited()

    async def test_unknown_add_outcome_is_not_replayed(self):
        async def lost(method, params):
            if method == "thread/queue/add":
                raise OutcomeUnknown("accepted but receipt lost")
            return await self.peer(method, params)
        self.connection.rpc.request.side_effect = lost
        with self.assertRaises(OutcomeUnknown):
            await self.queue.add("task", "client-1")
        self.assertEqual(sum(call.args[0] == "thread/queue/add"
                             for call in self.connection.rpc.request.await_args_list), 1)

    async def test_interrupt_is_independent_of_a_blocked_ordinary_submission(self):
        entered, release = asyncio.Event(), asyncio.Event()
        async def slow_add(method, params):
            if method == "thread/queue/add":
                entered.set()
                await release.wait()
            return await self.peer(method, params)
        self.connection.rpc.request.side_effect = slow_add
        task = asyncio.create_task(self.queue.add("task", "client-1"))
        try:
            await asyncio.wait_for(entered.wait(), .5)
            receipt = await asyncio.wait_for(self.queue.request_interrupt("turn-running"), .5)
            self.assertEqual(receipt, {})  # Not a claim that execution has stopped.
            self.assertFalse(task.done())
        finally:
            release.set()
            await task

    async def test_wrong_active_turn_is_not_interrupted(self):
        with self.assertRaises(ValueError):
            await self.queue.request_interrupt("turn-old")
        self.assertFalse(any(method == "turn/interrupt" for method, _ in self.calls))

    async def test_invalid_snapshot_and_receipt_fail_closed(self):
        self.connection.rpc.request.side_effect = None
        for result in ({"data": [], "nextCursor": "more"}, {"data": [{}]},
                       {"data": [{"id": "same", "clientUserMessageId": "a"},
                                 {"id": "same", "clientUserMessageId": "b"}]}):
            self.connection.rpc.request.return_value = result
            with self.assertRaises(ValueError):
                await self.queue.list()

    async def test_error_state_admits_new_request_only_if_original_thread_still_loaded(self):
        self.connection.inspect.return_value.update(id="thread-a", status={"type": "systemError"}, canAcceptDirectInput=True)
        self.connection.is_loaded.return_value = False
        with self.assertRaises(ValueError):
            await self.queue.add("new task after failure", "new-id")
        self.connection.rpc.request.assert_not_awaited()
        self.connection.is_loaded.return_value = True
        receipt = await self.queue.add("new task after failure", "new-id")
        self.assertEqual(receipt["clientUserMessageId"], "new-id")
