"""Regression tests for finite-time and threaded LeaseLockManager use.

Scope: ONE manager in ONE process. These tests do not claim distributed
locks, durable leases, network-partition handling or production deployment.
"""
import math
import sys
import threading
import unittest

from controller.lease_lock import Lease, LeaseLockError, LeaseLockManager


class LeaseLockHardeningTest(unittest.TestCase):
    def run_workers(self, worker, count=8):
        barrier = threading.Barrier(count + 1)
        errors = []
        error_lock = threading.Lock()

        def wrapped(index):
            try:
                barrier.wait(timeout=10)
                worker(index)
            except Exception as exc:  # surfaced in the main test thread
                with error_lock:
                    errors.append(exc)

        threads = [threading.Thread(target=wrapped, args=(index,), daemon=True)
                   for index in range(count)]
        for thread in threads:
            thread.start()
        barrier.wait(timeout=10)
        for thread in threads:
            thread.join(timeout=10)
        self.assertFalse(any(thread.is_alive() for thread in threads),
                         "worker thread did not finish")
        self.assertEqual([], errors)

    def test_acquire_rejects_non_finite_duration_without_consuming_token(self):
        for bad in (float("nan"), float("inf"), float("-inf"), 10 ** 1000):
            with self.subTest(bad=repr(bad)):
                manager = LeaseLockManager(clock=lambda: 100.0)
                with self.assertRaises(LeaseLockError):
                    manager.acquire("task", "node-a", bad)
                self.assertIsNone(manager.current("task"))
                lease = manager.acquire("task", "node-a", 10.0)
                self.assertEqual(1, lease.fencing_token)
                self.assertEqual(110.0, lease.expires_at)

    def test_renew_rejects_non_finite_duration_without_changes(self):
        for bad in (float("nan"), float("inf"), float("-inf"), 10 ** 1000):
            with self.subTest(bad=repr(bad)):
                manager = LeaseLockManager(clock=lambda: 100.0)
                lease = manager.acquire("task", "node-a", 10.0)
                with self.assertRaises(LeaseLockError):
                    manager.renew("task", "node-a", lease.fencing_token, bad)
                self.assertEqual(lease, manager.current("task"))
                self.assertTrue(manager.validate_action(
                    "task", "node-a", lease.fencing_token))

    def test_non_finite_clock_fails_closed(self):
        for bad in (float("nan"), float("inf"), float("-inf"), 10 ** 1000):
            with self.subTest(bad=repr(bad)):
                invalid = LeaseLockManager(clock=lambda bad=bad: bad)
                with self.assertRaises(LeaseLockError):
                    invalid.acquire("task", "node-a", 10.0)

                state = {"now": 100.0}
                manager = LeaseLockManager(clock=lambda: state["now"])
                lease = manager.acquire("task", "node-a", 10.0)
                state["now"] = bad
                self.assertFalse(manager.validate_action(
                    "task", "node-a", lease.fencing_token))
                with self.assertRaises(LeaseLockError):
                    manager.renew("task", "node-a", lease.fencing_token, 1.0)
                self.assertEqual(lease, manager.current("task"))

    def test_clock_exceptions_fail_closed(self):
        for error in (OSError("clock unavailable"), RuntimeError("clock broken")):
            with self.subTest(error=repr(error)):
                state = {"fail": False}

                def clock():
                    if state["fail"]:
                        raise error
                    return 100.0

                manager = LeaseLockManager(clock=clock)
                lease = manager.acquire("task", "node-a", 10.0)
                state["fail"] = True
                self.assertFalse(manager.validate_action(
                    "task", "node-a", lease.fencing_token))
                with self.assertRaises(LeaseLockError):
                    manager.renew("task", "node-a", lease.fencing_token, 1.0)
                with self.assertRaises(LeaseLockError):
                    manager.acquire("other", "node-a", 10.0)

    def test_expiry_overflow_and_float_no_progress_are_rejected(self):
        manager = LeaseLockManager(clock=lambda: 1e308)
        with self.assertRaises(LeaseLockError):
            manager.acquire("task", "node-a", 1e308)
        with self.assertRaises(LeaseLockError):
            manager.acquire("task", "node-a", 1.0)
        self.assertIsNone(manager.current("task"))

        lease = manager.acquire("task", "node-a", 1e307)
        self.assertIsNotNone(lease)
        self.assertEqual(1, lease.fencing_token)
        self.assertTrue(math.isfinite(lease.expires_at))
        with self.assertRaises(LeaseLockError):
            manager.renew("task", "node-a", lease.fencing_token, 1e308)
        self.assertEqual(lease, manager.current("task"))

    def test_lease_is_expired_treats_invalid_values_as_expired(self):
        for expiry in (float("nan"), float("inf"), float("-inf")):
            lease = Lease("task", "node-a", 1, expiry)
            self.assertTrue(lease.is_expired(0.0))
        lease = Lease("task", "node-a", 1, 10.0)
        for bad in (float("nan"), float("inf"), float("-inf"), True,
                    "10", None, 10 ** 1000):
            with self.subTest(bad=repr(bad)):
                self.assertTrue(lease.is_expired(bad))
        self.assertFalse(lease.is_expired(9.0))
        self.assertTrue(lease.is_expired(10.0))

    def test_concurrent_renewals_are_serialized(self):
        previous_interval = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            for round_no in range(100):
                manager = LeaseLockManager(clock=lambda: 100.0)
                lease = manager.acquire("task", "node-a", 10.0)

                def renew(_index):
                    manager.renew("task", "node-a", lease.fencing_token, 1.0)

                self.run_workers(renew)
                current = manager.current("task")
                self.assertEqual(118.0, current.expires_at,
                                 "lost renewal update in round %d" % round_no)
                self.assertEqual(lease.fencing_token, current.fencing_token)
        finally:
            sys.setswitchinterval(previous_interval)

    def test_concurrent_acquire_has_one_winner_and_monotonic_tokens(self):
        previous_interval = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            state = {"now": 100.0}
            manager = LeaseLockManager(clock=lambda: state["now"])
            previous_holder = None
            previous_token = None
            for round_no in range(50):
                acquired = []
                acquired_lock = threading.Lock()

                def acquire(index):
                    lease = manager.acquire(
                        "task", "node-%d-%d" % (round_no, index), 10.0)
                    if lease is not None:
                        with acquired_lock:
                            acquired.append(lease)

                self.run_workers(acquire)
                self.assertEqual(1, len(acquired),
                                 "acquire race in round %d" % round_no)
                lease = acquired[0]
                self.assertEqual(round_no + 1, lease.fencing_token)
                if previous_holder is not None:
                    self.assertFalse(manager.validate_action(
                        "task", previous_holder, previous_token))
                    self.assertTrue(manager.is_fenced("task", previous_token))
                self.assertTrue(manager.validate_action(
                    "task", lease.holder_id, lease.fencing_token))
                previous_holder = lease.holder_id
                previous_token = lease.fencing_token
                state["now"] += 11.0
        finally:
            sys.setswitchinterval(previous_interval)


if __name__ == "__main__":
    unittest.main()
