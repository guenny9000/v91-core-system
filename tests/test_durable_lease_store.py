"""Tests for strict fencing and the local durable lease store.

Scope: one operator-selected JSON file and its companion lock. Multiprocess
tests use fresh Python subprocesses on ONE machine. They do not prove network
filesystem semantics, distributed clocks, signed holder identity, scoped
authorization, production deployment or real-world failover effects.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from controller.lease_lock import (  # noqa: E402
    DURABLE_LEASE_SCHEMA,
    MAX_FENCING_TOKEN,
    DurableLeaseStore,
    LeaseLockError,
    LeaseLockManager,
)


_WORKER_SOURCE = r'''
import json
import sys
import time
from pathlib import Path

root, mode, path, lock_id, holder_id, token, gate = sys.argv[1:]
sys.path.insert(0, root)
from controller.lease_lock import DurableLeaseStore

deadline = time.monotonic() + 10.0
while not Path(gate).exists():
    if time.monotonic() >= deadline:
        raise RuntimeError("start gate timeout")
    time.sleep(0.005)

store = DurableLeaseStore(path, clock=lambda: 100.0)
if mode == "acquire":
    lease = store.acquire(lock_id, holder_id, 10.0)
    result = {
        "holder_id": holder_id,
        "token": lease.fencing_token if lease is not None else None,
    }
elif mode == "renew":
    renewed = store.renew(lock_id, holder_id, int(token), 1.0)
    result = {"expires_at": renewed.expires_at}
else:
    raise RuntimeError("unknown worker mode")
print(json.dumps(result, sort_keys=True))
'''


class ProcessTestMixin:
    """Run bounded fresh Python subprocesses without daemon loops.

    A file gate starts all workers together. Unlike multiprocessing.spawn,
    this starter does not re-import the pytest console entry point in children.
    stdout, stderr and exit status are captured for actionable CI failures.
    """

    def run_subprocess_workers(self, mode, args_for_workers):
        root = str(Path(__file__).resolve().parents[1])
        with tempfile.TemporaryDirectory() as gate_dir:
            gate = Path(gate_dir) / "start.gate"
            workers = []
            try:
                for path, lock_id, holder_id, token in args_for_workers:
                    command = [
                        sys.executable, "-c", _WORKER_SOURCE,
                        root, mode, path, lock_id, holder_id, str(token), str(gate),
                    ]
                    workers.append(subprocess.Popen(
                        command,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                    ))
                gate.touch()
                results = []
                for worker in workers:
                    try:
                        stdout, stderr = worker.communicate(timeout=30)
                    except subprocess.TimeoutExpired as exc:
                        raise AssertionError("subprocess worker did not finish") from exc
                    self.assertEqual(
                        0, worker.returncode,
                        "worker failed\nstdout:\n" + stdout + "\nstderr:\n" + stderr)
                    results.append(json.loads(stdout))
                return results
            finally:
                for worker in workers:
                    if worker.poll() is None:
                        worker.terminate()
                    try:
                        worker.communicate(timeout=5)
                    except subprocess.TimeoutExpired:
                        worker.kill()
                        worker.communicate(timeout=5)


class StrictFencingTokenTests(unittest.TestCase):
    def test_invalid_and_future_tokens_fail_closed_in_memory(self):
        manager = LeaseLockManager(clock=lambda: 100.0)
        lease = manager.acquire("task", "node-a", 10.0)
        self.assertEqual(1, lease.fencing_token)
        for bad in (True, False, 1.0, "1", None, 0, -1, 2,
                    MAX_FENCING_TOKEN + 1):
            with self.subTest(bad=repr(bad)):
                self.assertFalse(manager.validate_action("task", "node-a", bad))
                self.assertTrue(manager.is_fenced("task", bad))
        self.assertTrue(manager.validate_action("task", "node-a", 1))
        self.assertFalse(manager.is_fenced("task", 1))

    def test_renew_and_release_reject_invalid_tokens_without_mutation(self):
        manager = LeaseLockManager(clock=lambda: 100.0)
        lease = manager.acquire("task", "node-a", 10.0)
        for bad in (True, 1.0, "1", None, 0, -1, 2, MAX_FENCING_TOKEN + 1):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(LeaseLockError):
                    manager.renew("task", "node-a", bad, 1.0)
                with self.assertRaises(LeaseLockError):
                    manager.release("task", "node-a", bad)
                self.assertEqual(lease, manager.current("task"))
        self.assertTrue(manager.validate_action("task", "node-a", 1))

    def test_token_space_exhaustion_does_not_create_lease(self):
        manager = LeaseLockManager(clock=lambda: 100.0)
        manager._last_token["task"] = MAX_FENCING_TOKEN
        with self.assertRaises(LeaseLockError):
            manager.acquire("task", "node-a", 10.0)
        self.assertIsNone(manager.current("task"))


class DurableLeaseStoreTests(ProcessTestMixin, unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.path = self.root / "leases.json"

    def store(self, clock=lambda: 100.0, path=None):
        return DurableLeaseStore(path or self.path, clock=clock)

    def test_separate_instances_share_acquire_renew_and_validation(self):
        first = self.store()
        second = self.store()
        lease = first.acquire("task", "node-a", 10.0)
        self.assertEqual(1, lease.fencing_token)
        self.assertIsNone(second.acquire("task", "node-b", 10.0))
        self.assertEqual(lease, second.current("task"))
        renewed = first.renew("task", "node-a", 1, 10.0)
        self.assertEqual(120.0, renewed.expires_at)
        self.assertEqual(renewed, second.current("task"))
        self.assertTrue(second.validate_action("task", "node-a", 1))
        self.assertFalse(second.validate_action("task", "node-b", 1))

    def test_failed_active_acquire_does_not_consume_token(self):
        first = self.store()
        second = self.store()
        first.acquire("task", "node-a", 10.0)
        self.assertIsNone(second.acquire("task", "node-b", 10.0))
        first.release("task", "node-a", 1)
        lease = second.acquire("task", "node-b", 10.0)
        self.assertEqual(2, lease.fencing_token)

    def test_restart_preserves_token_floor_after_release(self):
        first = self.store()
        first.acquire("task", "node-a", 10.0)
        first.release("task", "node-a", 1)
        second = self.store()
        lease = second.acquire("task", "node-b", 10.0)
        self.assertEqual(2, lease.fencing_token)
        self.assertFalse(second.validate_action("task", "node-a", 1))
        self.assertTrue(second.is_fenced("task", 1))
        self.assertTrue(second.validate_action("task", "node-b", 2))
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(DURABLE_LEASE_SCHEMA, data["schema"])
        self.assertEqual(2, data["locks"]["task"]["last_token"])

    def test_expiry_takeover_fences_old_holder(self):
        state = {"now": 100.0}
        first = self.store(clock=lambda: state["now"])
        second = self.store(clock=lambda: state["now"])
        first.acquire("task", "node-a", 10.0)
        state["now"] = 111.0
        second_lease = second.acquire("task", "node-b", 10.0)
        self.assertEqual(2, second_lease.fencing_token)
        self.assertFalse(first.validate_action("task", "node-a", 1))
        self.assertTrue(first.is_fenced("task", 1))
        with self.assertRaises(LeaseLockError):
            first.renew("task", "node-a", 1, 1.0)
        self.assertTrue(second.validate_action("task", "node-b", 2))

    def test_expired_current_lease_is_not_an_allowed_action(self):
        state = {"now": 100.0}
        store = self.store(clock=lambda: state["now"])
        lease = store.acquire("task", "node-a", 10.0)
        state["now"] = 110.0
        self.assertEqual(lease, store.current("task"))
        self.assertFalse(store.validate_action("task", "node-a", 1))
        self.assertFalse(store.is_fenced("task", 1))

    def test_unknown_and_future_tokens_are_fenced(self):
        store = self.store()
        self.assertTrue(store.is_fenced("missing", 1))
        self.assertFalse(store.validate_action("missing", "node-a", 1))
        store.acquire("task", "node-a", 10.0)
        self.assertTrue(store.is_fenced("task", 2))
        self.assertFalse(store.validate_action("task", "node-a", 2))

    def test_release_requires_match_and_preserves_floor(self):
        store = self.store()
        store.acquire("task", "node-a", 10.0)
        before = self.path.read_bytes()
        with self.assertRaises(LeaseLockError):
            store.release("task", "node-b", 1)
        with self.assertRaises(LeaseLockError):
            store.release("task", "node-a", 2)
        self.assertEqual(before, self.path.read_bytes())
        store.release("task", "node-a", 1)
        self.assertIsNone(store.current("task"))
        self.assertTrue(store.is_fenced("task", 1))

    def test_corrupt_state_fails_closed_without_rewrite(self):
        valid_prefix = '{"schema":"' + DURABLE_LEASE_SCHEMA + '","locks":{}}'
        payloads = {
            "empty": b"",
            "malformed": b"{",
            "duplicate": valid_prefix.replace(
                '"locks"', '"schema":"duplicate","locks"', 1).encode("utf-8"),
            "non_finite": b'{"schema":"' + DURABLE_LEASE_SCHEMA.encode("ascii")
            + b'","locks":{"task":{"last_token":1,"lease":{"holder_id":"n",'
            + b'"fencing_token":1,"expires_at":NaN}}}}',
            "unknown_field": valid_prefix.replace(
                '"locks"', '"unexpected":true,"locks"', 1).encode("utf-8"),
        }
        for name, payload in payloads.items():
            with self.subTest(name=name):
                path = self.root / (name + ".json")
                path.write_bytes(payload)
                store = self.store(path=path)
                self.assertFalse(store.validate_action("task", "node-a", 1))
                self.assertTrue(store.is_fenced("task", 1))
                with self.assertRaises(LeaseLockError):
                    store.current("task")
                with self.assertRaises(LeaseLockError):
                    store.acquire("task", "node-a", 10.0)
                self.assertEqual(payload, path.read_bytes())

    @unittest.skipIf(os.name == "nt", "symlink creation needs extra Windows rights")
    def test_symlink_state_is_refused_without_target_mutation(self):
        target = self.root / "target.json"
        target.write_text(
            json.dumps({"schema": DURABLE_LEASE_SCHEMA, "locks": {}}) + "\n",
            encoding="utf-8")
        before = target.read_bytes()
        link = self.root / "link.json"
        link.symlink_to(target)
        store = self.store(path=link)
        with self.assertRaises(LeaseLockError):
            store.acquire("task", "node-a", 10.0)
        self.assertFalse(store.validate_action("task", "node-a", 1))
        self.assertEqual(before, target.read_bytes())

    def test_atomic_replace_failure_preserves_previous_bytes(self):
        store = self.store()
        store.acquire("task", "node-a", 10.0)
        before = self.path.read_bytes()
        with mock.patch("controller.lease_lock.os.replace",
                        side_effect=OSError("injected replace failure")):
            with self.assertRaises(LeaseLockError):
                store.renew("task", "node-a", 1, 1.0)
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual([], list(self.root.glob(".lease-store-*.partial")))
        self.assertEqual(110.0, store.current("task").expires_at)

    def test_lock_failure_fails_closed(self):
        store = self.store()
        with mock.patch("controller.lease_lock.exclusive_ledger_lock",
                        side_effect=OSError("injected lock failure")):
            with self.assertRaises(LeaseLockError):
                store.acquire("task", "node-a", 10.0)
            self.assertFalse(store.validate_action("task", "node-a", 1))
            self.assertTrue(store.is_fenced("task", 1))
        self.assertFalse(self.path.exists())

    def test_tempfile_failure_is_wrapped_and_writes_no_state(self):
        store = self.store()
        with mock.patch("controller.lease_lock.tempfile.mkstemp",
                        side_effect=OSError("injected tempfile failure")):
            with self.assertRaises(LeaseLockError):
                store.acquire("task", "node-a", 10.0)
        self.assertFalse(self.path.exists())

    def test_post_replace_fsync_failure_requires_reread(self):
        store = self.store()
        store.acquire("task", "node-a", 10.0)
        with mock.patch.object(store, "_fsync_directory",
                               side_effect=OSError("injected dir fsync failure")):
            with self.assertRaises(LeaseLockError) as caught:
                store.renew("task", "node-a", 1, 1.0)
        self.assertIn("re-read state before retry", str(caught.exception))
        self.assertEqual(111.0, store.current("task").expires_at)

    def test_non_finite_clock_and_duration_fail_closed(self):
        for bad in (float("nan"), float("inf"), float("-inf"), True, 10 ** 1000):
            with self.subTest(duration=repr(bad)):
                path = self.root / ("duration-" + str(len(list(self.root.iterdir()))) + ".json")
                with self.assertRaises(LeaseLockError):
                    self.store(path=path).acquire("task", "node-a", bad)
                self.assertFalse(path.exists())
        state = {"now": 100.0}
        store = self.store(clock=lambda: state["now"])
        lease = store.acquire("task", "node-a", 10.0)
        state["now"] = float("nan")
        self.assertFalse(store.validate_action("task", "node-a", 1))
        with self.assertRaises(LeaseLockError):
            store.renew("task", "node-a", 1, 1.0)
        self.assertEqual(lease, store.current("task"))

    def test_multiprocess_acquire_has_exactly_one_winner(self):
        worker_args = [
            (str(self.path), "task", "node-%d" % index, "")
            for index in range(6)
        ]
        results = self.run_subprocess_workers("acquire", worker_args)
        winners = [result for result in results if result["token"] is not None]
        self.assertEqual(1, len(winners), results)
        self.assertEqual(1, winners[0]["token"])
        current = self.store().current("task")
        self.assertEqual(winners[0]["holder_id"], current.holder_id)
        self.assertEqual(1, current.fencing_token)
        for result in results:
            expected = result["holder_id"] == winners[0]["holder_id"]
            self.assertEqual(
                expected,
                self.store().validate_action("task", result["holder_id"], 1))

    def test_multiprocess_renewals_are_not_lost(self):
        lease = self.store().acquire("task", "node-a", 10.0)
        worker_args = [
            (str(self.path), "task", "node-a", lease.fencing_token)
            for _ in range(4)
        ]
        results = self.run_subprocess_workers("renew", worker_args)
        self.assertEqual(
            [111.0, 112.0, 113.0, 114.0],
            sorted(result["expires_at"] for result in results))
        self.assertEqual(114.0, self.store().current("task").expires_at)
        self.assertTrue(self.store().validate_action("task", "node-a", 1))


if __name__ == "__main__":
    unittest.main()
