"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------

Expiring lease locks with monotonically increasing fencing tokens.

Issue #47, stage 6 groundwork. LeaseLockManager remains the single-process
implementation with an injectable clock and serialized shared-state
transitions for heartbeat threads. DurableLeaseStore adds an operator-selected
JSON file whose read/check/write transitions are serialized across processes
by the existing controller/ledger_lock.py lock. This is a local/shared-file
store, not a network lock protocol.

Fencing guarantee: every lease carries a token that strictly increases per
lock, even across expiry and re-acquisition. If a paused holder wakes up
after its lease expired and someone else took over, the old token is lower
than the last issued token and every guarded action is rejected
(is_fenced -> True). Late writes from stale holders cannot win. Invalid,
boolean, future and otherwise unknown tokens are rejected fail-closed.

Honest limits:
- LeaseLockManager state is in memory: restarting the process forgets leases.
  Thread safety applies to ONE manager instance in ONE process.
- DurableLeaseStore persists leases and token floors, but only for callers
  that can open the same file and its companion lock. Network filesystems,
  clock skew between nodes and partition tolerance are NOT_VERIFIED.
- The durable store uses wall time by default so persisted expiry values do
  not become meaningless after a reboot. An injectable clock supports tests.
- Holder IDs are claims, not signed identities or scopes. Process identity,
  Ed25519 lease signatures, authorization and production deployment remain
  separate later stages.
- Clock and duration values must be finite. Invalid clock reads make
  validate_action fail closed; acquire and renew raise LeaseLockError.
"""
from __future__ import annotations

import json
import math
import os
import tempfile
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterator, Optional

try:
    from controller.ledger_lock import (
        LedgerLockError,
        exclusive_ledger_lock,
        ledger_lock_path,
    )
except ImportError:  # direct script-style import from controller/
    from ledger_lock import (  # type: ignore
        LedgerLockError,
        exclusive_ledger_lock,
        ledger_lock_path,
    )

DURABLE_LEASE_SCHEMA = "v91.durable_lease_store.v1"
MAX_FENCING_TOKEN = 2 ** 63 - 1
MAX_DURABLE_LEASE_BYTES = 1024 * 1024
MAX_DURABLE_LOCKS = 1024
MAX_DURABLE_ID_CHARS = 256


class LeaseLockError(ValueError):
    """Raised when the lease contract is violated."""


def _read_finite_clock(clock: Callable[[], float]) -> float:
    """Read one finite clock value or fail closed at the clock boundary."""
    try:
        value = clock()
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


def _require_fencing_token(value: object) -> int:
    """Return a strict integer token; bool and all other types are invalid."""
    if type(value) is not int or not 1 <= value <= MAX_FENCING_TOKEN:
        raise LeaseLockError(
            "fencing_token must be an integer between 1 and MAX_FENCING_TOKEN")
    return value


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
        return _read_finite_clock(self._clock)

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
            last_token = self._last_token.get(lock_id, 0)
            if last_token >= MAX_FENCING_TOKEN:
                raise LeaseLockError("fencing token space exhausted")
            token = last_token + 1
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
        _require_fencing_token(fencing_token)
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
        _require_fencing_token(fencing_token)
        with self._mutex:
            lease = self._leases.get(lock_id)
            if lease is None:
                raise LeaseLockError("no lease held for this lock")
            if lease.holder_id != holder_id or lease.fencing_token != fencing_token:
                raise LeaseLockError("only the current lease holder with the matching fencing token can release")
            del self._leases[lock_id]

    def validate_action(self, lock_id: str, holder_id: str, fencing_token: int) -> bool:
        """Guard for every guarded action: current holder, matching token, not expired."""
        try:
            self._require_id("lock_id", lock_id)
            self._require_id("holder_id", holder_id)
            _require_fencing_token(fencing_token)
        except LeaseLockError:
            return False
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
        """True unless this exact, valid token is the current lease token.

        Stale, future, boolean, malformed and unknown tokens are all fenced.
        Expiry is checked separately by validate_action.
        """
        try:
            self._require_id("lock_id", lock_id)
            _require_fencing_token(fencing_token)
        except LeaseLockError:
            return True
        with self._mutex:
            last = self._last_token.get(lock_id, 0)
            if fencing_token != last:
                return True
            lease = self._leases.get(lock_id)
            return lease is None or lease.fencing_token != fencing_token


class DurableLeaseStore:
    """File-backed leases with atomic read/check/write across processes.

    The companion lock from controller/ledger_lock.py serializes the whole
    transition, not only the final write. Every operation reloads the latest
    JSON state after acquiring that lock. Writes use a unique temporary file,
    file fsync, atomic os.replace and, on POSIX, directory fsync.

    Scope is ONE operator-selected file and its companion lock in an
    operator-controlled directory. Atomicity applies to cooperating callers
    using this lock, not to attackers or writers that bypass it. This class
    does not prove network-filesystem semantics, distributed clock agreement,
    holder authenticity, scoped authorization or production readiness. Wall
    clock adjustments can shorten or extend leases; recovery after manual
    file deletion or replacement is a separate operator process.
    """

    def __init__(
            self, path: Path | str,
            clock: Optional[Callable[[], float]] = None) -> None:
        if not isinstance(path, (str, Path)) or not str(path).strip():
            raise LeaseLockError("path must be a non-empty file path")
        self._path = Path(path)
        if not self._path.name:
            raise LeaseLockError("path must name a file, not a directory")
        self._clock: Callable[[], float] = clock if clock is not None else time.time
        if not callable(self._clock):
            raise LeaseLockError("clock must be callable")

    def _now(self) -> float:
        return _read_finite_clock(self._clock)

    @staticmethod
    def _require_id(name: str, value: object) -> str:
        checked = LeaseLockManager._require_id(name, value)
        if len(checked) > MAX_DURABLE_ID_CHARS or any(
                ord(char) < 32 or ord(char) == 127 for char in checked):
            raise LeaseLockError(
                f"{name} must be bounded text without control characters")
        return checked

    @staticmethod
    def _empty_state() -> dict[str, Any]:
        return {"schema": DURABLE_LEASE_SCHEMA, "locks": {}}

    def _reject_symlinks(self) -> None:
        if self._path.is_symlink() or ledger_lock_path(self._path).is_symlink():
            raise LeaseLockError("durable lease and lock paths must not be symbolic links")

    @contextmanager
    def _locked(self) -> Iterator[None]:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._reject_symlinks()
            with exclusive_ledger_lock(self._path):
                self._reject_symlinks()
                yield
        except LeaseLockError:
            raise
        except (LedgerLockError, OSError, ImportError) as exc:
            raise LeaseLockError(
                "durable lease lock unavailable; fail closed") from exc

    @staticmethod
    def _json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise LeaseLockError("duplicate JSON object key; fail closed")
            result[key] = value
        return result

    @staticmethod
    def _json_constant(value: str) -> None:
        raise LeaseLockError(f"non-finite JSON number {value}; fail closed")

    def _validate_state(self, data: Any) -> dict[str, Any]:
        if not isinstance(data, dict) or set(data) != {"schema", "locks"}:
            raise LeaseLockError("durable lease state schema violated")
        if data["schema"] != DURABLE_LEASE_SCHEMA:
            raise LeaseLockError("unsupported durable lease schema")
        locks = data["locks"]
        if not isinstance(locks, dict) or len(locks) > MAX_DURABLE_LOCKS:
            raise LeaseLockError("durable lease locks must be a bounded object")
        for lock_id, entry in locks.items():
            self._require_id("lock_id", lock_id)
            if not isinstance(entry, dict) or set(entry) != {"last_token", "lease"}:
                raise LeaseLockError("durable lease entry schema violated")
            last_token = entry["last_token"]
            if type(last_token) is not int or not 0 <= last_token <= MAX_FENCING_TOKEN:
                raise LeaseLockError("invalid durable last_token")
            record = entry["lease"]
            if record is None:
                continue
            if not isinstance(record, dict) or set(record) != {
                    "holder_id", "fencing_token", "expires_at"}:
                raise LeaseLockError("durable lease record schema violated")
            self._require_id("holder_id", record["holder_id"])
            token = _require_fencing_token(record["fencing_token"])
            if token != last_token:
                raise LeaseLockError("current lease token must equal last_token")
            expiry = record["expires_at"]
            if isinstance(expiry, bool) or not isinstance(expiry, (int, float)):
                raise LeaseLockError("expires_at must be a finite number")
            try:
                finite_expiry = float(expiry)
            except (OverflowError, ValueError) as exc:
                raise LeaseLockError("expires_at must be a finite number") from exc
            if not math.isfinite(finite_expiry):
                raise LeaseLockError("expires_at must be a finite number")
        return data

    def _load_locked(self) -> dict[str, Any]:
        """Load and fully validate state; caller must hold the companion lock."""
        try:
            raw = self._path.read_bytes()
        except FileNotFoundError:
            return self._empty_state()
        except OSError as exc:
            raise LeaseLockError("durable lease state is unreadable") from exc
        if not raw:
            raise LeaseLockError("empty durable lease file; fail closed")
        if len(raw) > MAX_DURABLE_LEASE_BYTES:
            raise LeaseLockError("durable lease file exceeds its size bound")
        try:
            text = raw.decode("utf-8")
            data = json.loads(
                text,
                object_pairs_hook=self._json_object,
                parse_constant=self._json_constant,
            )
        except LeaseLockError:
            raise
        except (UnicodeDecodeError, ValueError) as exc:
            raise LeaseLockError("malformed durable lease JSON; fail closed") from exc
        return self._validate_state(data)

    @staticmethod
    def _lease_from_entry(lock_id: str, entry: Optional[dict[str, Any]]) -> Optional[Lease]:
        if entry is None or entry["lease"] is None:
            return None
        record = entry["lease"]
        return Lease(
            lock_id=lock_id,
            holder_id=record["holder_id"],
            fencing_token=record["fencing_token"],
            expires_at=float(record["expires_at"]),
        )

    @staticmethod
    def _lease_record(lease: Lease) -> dict[str, Any]:
        return {
            "holder_id": lease.holder_id,
            "fencing_token": lease.fencing_token,
            "expires_at": lease.expires_at,
        }

    def _fsync_directory(self) -> None:
        """Persist the renamed directory entry; Windows has no dir fsync."""
        if os.name == "nt":
            return
        fd = os.open(str(self._path.parent), os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def _write_locked(self, state: dict[str, Any]) -> None:
        """Atomically replace state; caller must hold the companion lock."""
        self._validate_state(state)
        try:
            payload = (json.dumps(
                state, sort_keys=True, separators=(",", ":"),
                ensure_ascii=True, allow_nan=False) + "\n").encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise LeaseLockError("durable lease state is not finite JSON") from exc
        if len(payload) > MAX_DURABLE_LEASE_BYTES:
            raise LeaseLockError("durable lease state exceeds its size bound")
        try:
            fd, tmp_name = tempfile.mkstemp(
                prefix=".lease-store-", suffix=".partial",
                dir=str(self._path.parent))
        except OSError as exc:
            raise LeaseLockError(
                "durable lease temporary file could not be created") from exc
        tmp_path = Path(tmp_name)
        replaced = False
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_path, self._path)
            replaced = True
            self._fsync_directory()
        except OSError as exc:
            raise LeaseLockError(
                "durable lease write failed; re-read state before retry") from exc
        finally:
            if not replaced:
                try:
                    tmp_path.unlink()
                except OSError:
                    pass

    def acquire(self, lock_id: str, holder_id: str, duration: float) -> Optional[Lease]:
        """Atomically acquire a free or expired lock; None means actively held."""
        lock_id = self._require_id("lock_id", lock_id)
        holder_id = self._require_id("holder_id", holder_id)
        duration_seconds = LeaseLockManager._require_duration(duration)
        with self._locked():
            state = self._load_locked()
            now = self._now()
            locks = state["locks"]
            entry = locks.get(lock_id)
            current = self._lease_from_entry(lock_id, entry)
            if current is not None and not current.is_expired(now):
                return None
            if entry is None and len(locks) >= MAX_DURABLE_LOCKS:
                raise LeaseLockError("durable lease lock capacity exhausted")
            last_token = entry["last_token"] if entry is not None else 0
            if last_token >= MAX_FENCING_TOKEN:
                raise LeaseLockError("fencing token space exhausted")
            expires_at = LeaseLockManager._expiry_after(now, duration_seconds)
            lease = Lease(
                lock_id=lock_id,
                holder_id=holder_id,
                fencing_token=last_token + 1,
                expires_at=expires_at,
            )
            locks[lock_id] = {
                "last_token": lease.fencing_token,
                "lease": self._lease_record(lease),
            }
            self._write_locked(state)
            return lease

    def current(self, lock_id: str) -> Optional[Lease]:
        """Return the latest persisted lease, including an expired one."""
        lock_id = self._require_id("lock_id", lock_id)
        with self._locked():
            state = self._load_locked()
            return self._lease_from_entry(lock_id, state["locks"].get(lock_id))

    def renew(
            self, lock_id: str, holder_id: str,
            fencing_token: int, duration: float) -> Lease:
        """Extend only the latest matching, unexpired persisted lease."""
        lock_id = self._require_id("lock_id", lock_id)
        holder_id = self._require_id("holder_id", holder_id)
        _require_fencing_token(fencing_token)
        duration_seconds = LeaseLockManager._require_duration(duration)
        with self._locked():
            state = self._load_locked()
            now = self._now()
            entry = state["locks"].get(lock_id)
            lease = self._lease_from_entry(lock_id, entry)
            if (lease is None or lease.holder_id != holder_id
                    or lease.fencing_token != fencing_token):
                raise LeaseLockError(
                    "only the current lease holder with the matching fencing token can renew")
            if lease.is_expired(now):
                raise LeaseLockError(
                    "lease already expired; renew refused (fail-closed)")
            renewal_base = max(lease.expires_at, now)
            expires_at = LeaseLockManager._expiry_after(
                renewal_base, duration_seconds)
            renewed = Lease(
                lock_id=lock_id,
                holder_id=holder_id,
                fencing_token=fencing_token,
                expires_at=expires_at,
            )
            entry["lease"] = self._lease_record(renewed)
            self._write_locked(state)
            return renewed

    def release(self, lock_id: str, holder_id: str, fencing_token: int) -> None:
        """Release only the matching lease and retain its token floor."""
        lock_id = self._require_id("lock_id", lock_id)
        holder_id = self._require_id("holder_id", holder_id)
        _require_fencing_token(fencing_token)
        with self._locked():
            state = self._load_locked()
            entry = state["locks"].get(lock_id)
            lease = self._lease_from_entry(lock_id, entry)
            if lease is None:
                raise LeaseLockError("no lease held for this lock")
            if (lease.holder_id != holder_id
                    or lease.fencing_token != fencing_token):
                raise LeaseLockError(
                    "only the current lease holder with the matching fencing token can release")
            entry["lease"] = None
            self._write_locked(state)

    def validate_action(self, lock_id: str, holder_id: str, fencing_token: int) -> bool:
        """Fail closed on every input, clock, lock, I/O or state error."""
        try:
            lock_id = self._require_id("lock_id", lock_id)
            holder_id = self._require_id("holder_id", holder_id)
            _require_fencing_token(fencing_token)
            with self._locked():
                state = self._load_locked()
                now = self._now()
                lease = self._lease_from_entry(
                    lock_id, state["locks"].get(lock_id))
                if (lease is None or lease.holder_id != holder_id
                        or lease.fencing_token != fencing_token):
                    return False
                return not lease.is_expired(now)
        except Exception:  # noqa: BLE001 - public safety boundary fails closed
            return False

    def is_fenced(self, lock_id: str, fencing_token: int) -> bool:
        """True unless this exact valid token is the latest persisted token."""
        try:
            lock_id = self._require_id("lock_id", lock_id)
            _require_fencing_token(fencing_token)
            with self._locked():
                state = self._load_locked()
                entry = state["locks"].get(lock_id)
                last_token = entry["last_token"] if entry is not None else 0
                if fencing_token != last_token:
                    return True
                lease = self._lease_from_entry(lock_id, entry)
                return lease is None or lease.fencing_token != fencing_token
        except Exception:  # noqa: BLE001 - public safety boundary fails closed
            return True
