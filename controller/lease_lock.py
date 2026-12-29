"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------

Expiring lease locks with monotonically increasing fencing tokens.

Issue #47, stage 6 groundwork. This is the single-process protocol
implementation with an injectable clock and serialized shared-state
transitions for heartbeat threads. A networked state store (real
distributed locks across nodes) is a later stage - NO distributed claim
is made here.

Fencing guarantee: every lease carries a token that strictly increases per
lock, even across expiry and re-acquisition. If a paused holder wakes up
after its lease expired and someone else took over, the old token is lower
than the last issued token and every guarded action is rejected
(is_fenced -> True). Late writes from stale holders cannot win.

Honest limits:
- In-memory state: restarting the process forgets leases (durable store is
  a later stage).
- Thread safety applies to ONE manager instance in ONE process. Separate
  manager instances and processes do not share leases or fencing tokens.
- Clock and duration values must be finite. Invalid clock reads make
  validate_action fail closed; acquire and renew raise LeaseLockError.
- A monotonic clock source must be injectable for deterministic tests;
  wall-clock drift between real nodes is not solved by this module.
"""
from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional


class LeaseLockError(ValueError):
    """Raised when the lease contract is violated."""


@dataclass(frozen=True)
class Lease:
    lock_id: str
    holder_id: str
    fencing_token: int
    expires_at: float

    def is_expired(self, now: float) -> bool:
        """Expiry check that treats every non-finite input as expired."""
        if isinstance(now, bool) or not isinstance(now, (int, float)):
            return True
        if isinstance(self.expires_at, bool) or not isinstance(
                self.expires_at, (int, float)):
            return True
        try:
            now_value = float(now)
            expiry_value = float(self.expires_at)
        except (OverflowError, ValueError):
            return True
        if not math.isfinite(now_value) or not math.isfinite(expiry_value):
            return True
        return now_value >= expiry_value


class LeaseLockManager:
    """Expiring leases with per-lock, strictly monotonic fencing tokens."""

    def __init__(self, clock: Optional[Callable[[], float]] = None) -> None:
        self._clock: Callable[[], float] = clock if clock is not None else time.monotonic
        self._leases: dict[str, Lease] = {}
        self._last_token: dict[str, int] = {}
        self._mutex = threading.RLock()

    def _now(self) -> float:
        try:
            value = self._clock()
        except Exception as exc:  # noqa: BLE001 - clock boundary fails closed
            raise LeaseLockError("clock read failed") from exc
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise LeaseLockError("clock must return a finite number")
        try:
            now = float(value)
        except (OverflowError, ValueError) as exc:
            raise LeaseLockError("clock must return a finite number") from exc
        if not math.isfinite(now):
            raise LeaseLockError("clock must return a finite number")
        return now

    @staticmethod
    def _require_duration(duration: float) -> float:
        if isinstance(duration, bool) or not isinstance(duration, (int, float)):
            raise LeaseLockError(
                "duration must be a positive finite number of seconds")
        try:
            value = float(duration)
        except (OverflowError, ValueError) as exc:
            raise LeaseLockError(
                "duration must be a positive finite number of seconds") from exc
        if not math.isfinite(value) or value <= 0:
            raise LeaseLockError(
                "duration must be a positive finite number of seconds")
        return value

    @staticmethod
    def _expiry_after(base: float, duration: float) -> float:
        expires_at = base + duration
        if not math.isfinite(expires_at) or expires_at <= base:
            raise LeaseLockError(
                "lease expiry must be finite and later than its base time")
        return expires_at

    @staticmethod
    def _require_id(name: str, value: object) -> str:
        if not isinstance(value, str) or not value.strip():
            raise LeaseLockError(f"{name} must be a non-empty string")
        return value

    def acquire(self, lock_id: str, holder_id: str, duration: float) -> Optional[Lease]:
        """Acquire a free or expired lock; returns None if actively held."""
        self._require_id("lock_id", lock_id)
        self._require_id("holder_id", holder_id)
        duration_seconds = self._require_duration(duration)
        with self._mutex:
            now = self._now()
            current = self._leases.get(lock_id)
            if current is not None and not current.is_expired(now):
                return None
            expires_at = self._expiry_after(now, duration_seconds)
            token = self._last_token.get(lock_id, 0) + 1
            self._last_token[lock_id] = token
            lease = Lease(lock_id=lock_id, holder_id=holder_id,
                          fencing_token=token, expires_at=expires_at)
            self._leases[lock_id] = lease
            return lease

    def current(self, lock_id: str) -> Optional[Lease]:
        with self._mutex:
            return self._leases.get(lock_id)

    def renew(self, lock_id: str, holder_id: str, fencing_token: int, duration: float) -> Lease:
        """Extend a live lease; only the current holder with the matching token may renew."""
        self._require_id("lock_id", lock_id)
        self._require_id("holder_id", holder_id)
        duration_seconds = self._require_duration(duration)
        with self._mutex:
            now = self._now()
            lease = self._leases.get(lock_id)
            if lease is None or lease.holder_id != holder_id or lease.fencing_token != fencing_token:
                raise LeaseLockError("only the current lease holder with the matching fencing token can renew")
            if lease.is_expired(now):
                raise LeaseLockError("lease already expired; renew refused (fail-closed)")
            # Renewal extends the lease: duration is added to the later of the
            # current expiry and 'now', so a holder never loses remaining time
            # by renewing early (renewal is an extension, not a restart).
            renewal_base = max(lease.expires_at, now)
            expires_at = self._expiry_after(renewal_base, duration_seconds)
            renewed = Lease(lock_id=lock_id, holder_id=holder_id,
                            fencing_token=fencing_token,
                            expires_at=expires_at)
            self._leases[lock_id] = renewed
            return renewed

    def release(self, lock_id: str, holder_id: str, fencing_token: int) -> None:
        """Release a held lease; only the current holder with the matching token may release."""
        self._require_id("lock_id", lock_id)
        self._require_id("holder_id", holder_id)
        with self._mutex:
            lease = self._leases.get(lock_id)
            if lease is None:
                raise LeaseLockError("no lease held for this lock")
            if lease.holder_id != holder_id or lease.fencing_token != fencing_token:
                raise LeaseLockError("only the current lease holder with the matching fencing token can release")
            del self._leases[lock_id]

    def validate_action(self, lock_id: str, holder_id: str, fencing_token: int) -> bool:
        """Guard for every guarded action: current holder, matching token, not expired."""
        with self._mutex:
            try:
                now = self._now()
            except LeaseLockError:
                return False
            lease = self._leases.get(lock_id)
            if lease is None:
                return False
            if lease.holder_id != holder_id or lease.fencing_token != fencing_token:
                return False
            return not lease.is_expired(now)

    def is_fenced(self, lock_id: str, fencing_token: int) -> bool:
        """True if the token is stale - reject the action (fail-closed for late writers).

        A token is stale when a strictly newer token was issued for this lock,
        or when no live lease is held under this exact token (released lock,
        takeover with a newer token). Only the current lease holder with the
        matching token is not fenced.
        """
        with self._mutex:
            last = self._last_token.get(lock_id, 0)
            if fencing_token < last:
                return True
            if fencing_token == last:
                lease = self._leases.get(lock_id)
                if lease is None or lease.fencing_token != fencing_token:
                    return True
            return False
