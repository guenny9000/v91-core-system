#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Ein-Knoten-Foederations-Drill (Issue #103, Betreiber-Freigabe 05.12.2026).

Runs the CI-verified federation chain on ONE machine with REAL
PROCESS SEPARATION, exactly as the Betreiber released it on
2026-12-05 ("ein Rechner reicht"): KNOTEN B is a REAL child process
with its own replay store and quarantine ledger; KNOTEN A (the parent
orchestrator) sends real Ed25519-signed envelopes over real loopback
UDP and measures every outcome.

REUSE_BEFORE_BUILD: binds ONLY existing modules, no new federation
protocol code: controller/federation_receiver.py (#111, hardened
#760), controller/federation_sender.py (#117),
controller/federation_transport.py (#113, loopback-only),
controller/ledger_lock.py (#529).

Drill steps (adapted from the two-node runbook, PR #760):
  1. Envelope sequence 1          -> expected ACCEPTED
  2. Same wire bytes again        -> expected REJECTED (duplicate)
  3. Tampered payload byte        -> expected REJECTED (signature),
                                      quarantined in the hash chain
  4. Child process RESTARTED (same durable state), step-1 wire
     sent again                   -> expected REJECTED (replay floor
                                      survives the restart)
  5. Fresh envelope sequence 2    -> expected ACCEPTED (node healthy)

Honest limits (DOCUMENTED != IMPLEMENTED elsewhere):
- PROZESS-TRENNUNG != RECHNER-TRENNUNG: this drill proves the
  mechanism on one host; the TWO-HOST proof for Issue #103 stays
  NICHT_GEPRUEFT until a second physical machine runs the runbook.
- CI != PRODUCTION: a green drill in CI proves the contract, not a
  host installation on SOLAR-DESKTOP-01 (SCRIPTED != INSTALLED).
- Throwaway keys mean throwaway trust: fresh Ed25519 keys per run,
  only the public half is registered with the child; NO key
  material is written to the repository.
- Loopback ONLY (127.0.0.1). No external bind, no daemon, no
  autostart, no listener beyond the drill lifetime
  (FREIGABE != BERECHTIGUNG remains untouched).
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# This module lives IN controller/, so when it is executed as a script,
# Python puts controller/ itself at sys.path[0]. That would make
# `import controller` resolve to the legacy module
# controller/controller.py instead of the package (see
# tests/conftest.py: "controller/controller.py can shadow the package
# name"). Remove the script directory so the repository package wins.
_script_dir = str(Path(__file__).resolve().parent)
sys.path[:] = [p for p in sys.path if p != _script_dir and p != ""]

from controller.federation_receiver import (  # noqa: E402
    FederationReceiver,
    FederationReplayStore,
    QuarantineLedger,
    _HAS_CRYPTOGRAPHY,
)

try:  # fail-closed optional dependency (mirrors federation_receiver)
    from controller.federation_sender import (  # noqa: E402
        EnvelopeSender,
        SequenceStore,
    )
except ImportError:  # pragma: no cover - depends on environment
    EnvelopeSender = None  # type: ignore[assignment,misc]
    SequenceStore = None  # type: ignore[assignment,misc]
from controller.federation_transport import UdpEnvelopeListener  # noqa: E402

DRILL_SCHEMA = "v91.ein_knoten_foederations_drill.v1"
LOOPBACK_HOST = "127.0.0.1"
VERDICT_PASS = "EIN_KNOTEN_DRILL_PASS"
VERDICT_FAIL = "EIN_KNOTEN_DRILL_FAIL"
PEER_A = "drill-knoten-a"
PEER_B = "drill-knoten-b"
MAX_WAIT_SECONDS = 10.0

if _HAS_CRYPTOGRAPHY:  # pragma: no cover - import guard mirrors receiver
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey,
    )
else:  # pragma: no cover
    Ed25519PrivateKey = None


class DrillError(Exception):
    """Fail-closed drill error (setup, transport or invalid usage)."""


def _now() -> int:
    return int(time.time())


# ---------------------------------------------------------------------------
# Child node (KNOTEN B): real process, own durable state, loopback listener
# ---------------------------------------------------------------------------

class _ReceiptRecorder(FederationReceiver):
    """Pass-through receiver wrapper that appends every receipt to a file.

    Subclasses FederationReceiver so the transport's fail-closed
    isinstance gate accepts it (pattern: examples/
    two_node_status_demo.py CapturingReceiver). Adds observability
    only; every byte still flows through the real receiver.
    """

    def __init__(self, inner: FederationReceiver, receipts_path: Path) -> None:
        self._inner = inner
        self._path = receipts_path

    def receive(self, raw: bytes):
        receipt = self._inner.receive(raw)
        entry = {
            "status": receipt.status,
            "reason": receipt.reason,
            "quarantined": receipt.quarantined,
            "raw_sha256": hashlib.sha256(raw).hexdigest(),
            "received_at_unix": _now(),
        }
        with open(self._path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, sort_keys=True) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        return receipt


def _run_child_node(workdir: Path, receipts_path: Path) -> int:
    """KNOTEN B child mode: loopback listener until SIGTERM/SIGINT."""
    if not _HAS_CRYPTOGRAPHY:
        print("cryptography backend unavailable; child refuses to operate",
              file=sys.stderr)
        return 2

    # The child reads the sender public key from a file the parent
    # wrote; private material never crosses this boundary.
    key_file = workdir / "knoten_a_public.b64"
    if not key_file.exists():
        print("sender public key file missing; refusing to start",
              file=sys.stderr)
        return 2
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    public_key = Ed25519PublicKey.from_public_bytes(
        base64.b64decode(key_file.read_text(encoding="ascii"))
    )

    receiver = FederationReceiver(
        peer_keys={PEER_A: public_key},
        replay_store=FederationReplayStore(workdir / "knoten_b_replay.sqlite"),
        quarantine=QuarantineLedger(workdir / "knoten_b_quarantine.jsonl"),
        now_provider=_now,
    )
    wrapped = _ReceiptRecorder(receiver, receipts_path)
    listener = UdpEnvelopeListener(receiver=wrapped, port=0,
                                   host=LOOPBACK_HOST).start()

    _stop_requested = {"flag": False}

    def _stop(signum, frame):  # pragma: no cover - signal path
        _stop_requested["flag"] = True

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    port_file = workdir / "knoten_b_port.json"
    addr = listener.bound_address()
    port_file.write_text(
        json.dumps({"port": int(addr[1])}), encoding="ascii")
    # No endless loop (Dauerbetrieb = OS-Timer/OS): the child parks in
    # a BOUNDED poll loop and exits as soon as the operator signal or
    # the parent terminate() sets the stop flag.
    for _ in range(60 * 60 * 24):
        if _stop_requested["flag"]:
            break
        time.sleep(0.2)
    listener.stop()
    return 0


def _wait_for_file(path: Path, timeout: float = MAX_WAIT_SECONDS) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="ascii"))
            except (json.JSONDecodeError, OSError):
                pass
        time.sleep(0.05)
    raise DrillError(f"timed out waiting for {path}")


def _read_receipts(path: Path) -> list[dict]:
    if not path.exists():
        return []
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            entries.append(json.loads(line))
    return entries


def _wait_for_receipts(path: Path, count: int,
                       timeout: float = MAX_WAIT_SECONDS) -> list[dict]:
    deadline = time.monotonic() + timeout
    receipts = _read_receipts(path)
    while len(receipts) < count and time.monotonic() < deadline:
        time.sleep(0.05)
        receipts = _read_receipts(path)
    return receipts


def _send(wire: bytes, port: int) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.sendto(wire, (LOOPBACK_HOST, port))


def _start_child(workdir: Path, receipts: Path) -> subprocess.Popen:
    child = subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()),
         "--child-node", "--workdir", str(workdir),
         "--receipts", str(receipts)],
        cwd=str(Path(__file__).resolve().parents[1]),
    )
    return child


def _stop_child(child: subprocess.Popen) -> None:
    if child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:  # pragma: no cover
            child.kill()
            child.wait(timeout=10)


# ---------------------------------------------------------------------------
# Parent orchestrator (KNOTEN A): sends, measures, reports
# ---------------------------------------------------------------------------

def run_drill(workdir: Path) -> dict:
    """Execute the five drill steps; returns the measurement protocol.

    The protocol is a MEASUREMENT, not a promise: every expectation is
    compared against what the child actually recorded, and the
    two-host proof is reported NICHT_GEPRUEFT regardless of outcome.
    """
    if not _HAS_CRYPTOGRAPHY or EnvelopeSender is None:
        raise DrillError(
            "cryptography backend unavailable; drill refuses to operate "
            "(OPTIONAL_DEPENDENCY != SILENT_DEGRADE)")

    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    receipts = workdir / "knoten_b_receipts.jsonl"

    private_key = Ed25519PrivateKey.generate()
    (workdir / "knoten_a_public.b64").write_text(
        base64.b64encode(
            private_key.public_key().public_bytes_raw()
        ).decode("ascii"), encoding="ascii")

    sender = EnvelopeSender(
        peer_id=PEER_A,
        private_key=private_key,
        sequence_store=SequenceStore(workdir / "knoten_a_seq.sqlite"),
        now_provider=_now,
    )

    child = _start_child(workdir, receipts)
    try:
        port_info = _wait_for_file(workdir / "knoten_b_port.json")
        port = int(port_info["port"])

        steps: list[dict] = []

        def expect(name: str, wire: bytes, wanted: str, wanted_reason_part: str,
                   receipt_index: int) -> None:
            _send(wire, port)
            got = _wait_for_receipts(receipts, receipt_index + 1)
            if len(got) <= receipt_index:
                steps.append({"schritt": name, "erwartet": wanted,
                              "gemessen": "KEINE_ANTSIGNAL",
                              "erfuellt": False})
                return
            receipt = got[receipt_index]
            ok = (receipt["status"] == wanted
                  and wanted_reason_part in receipt["reason"])
            steps.append({
                "schritt": name,
                "erwartet": wanted,
                "gemessen": receipt["status"],
                "grund": receipt["reason"],
                "erfuellt": ok,
            })

        payload = {"kind": "V91_EIN_KNOTEN_DRILL", "drill": "ping"}
        envelope1 = sender.build_envelope(dict(payload))
        expect("1_seq1_akzeptiert", envelope1.wire, "ACCEPTED", "",
               0)
        expect("2_replay_abgelehnt", envelope1.wire, "REJECTED",
               "duplicate", 1)

        # Tamper: flip one payload byte inside the envelope JSON,
        # signature stays stale -> signature verification must fail.
        manipulated = json.loads(envelope1.wire.decode("utf-8"))
        manipulated["payload"]["drill"] = "ping-verfaelscht"
        tampered_wire = json.dumps(
            manipulated, sort_keys=True, ensure_ascii=False,
            allow_nan=False).encode("utf-8")
        expect("3_manipulation_abgelehnt", tampered_wire, "REJECTED",
               "signature verification failed", 2)

        # Restart KNOTEN B with the SAME durable state, then replay
        # sequence 1 again: the floor must survive the restart.
        _stop_child(child)
        # The child binds a NEW ephemeral port on restart; the old
        # port file must go first so the parent cannot race ahead and
        # send into the dead socket (measured, not assumed).
        (workdir / "knoten_b_port.json").unlink(missing_ok=True)
        child = _start_child(workdir, receipts)
        port = int(_wait_for_file(workdir / "knoten_b_port.json")["port"])
        expect("4_replay_nach_neustart_abgelehnt", envelope1.wire,
               "REJECTED", "duplicate", 3)

        envelope2 = sender.build_envelope(
            {"kind": "V91_EIN_KNOTEN_DRILL", "drill": "nach-neustart"})
        expect("5_seq2_nach_neustart_akzeptiert", envelope2.wire,
               "ACCEPTED", "", 4)
    finally:
        _stop_child(child)

    quarantine_path = workdir / "knoten_b_quarantine.jsonl"
    quarantine_entries = 0
    chain_valid = False
    try:
        QuarantineLedger(quarantine_path)  # constructor verifies the chain
        chain_valid = True
        quarantine_entries = sum(
            1 for line in quarantine_path.read_text(encoding="utf-8").splitlines()
            if line.strip())
    except Exception as exc:  # noqa: BLE001 - protocol must record failure
        chain_valid = False
        quarantine_entries = -1
        quarantine_error = str(exc)

    all_ok = all(s.get("erfuellt") for s in steps) and chain_valid
    protocol: dict = {
        "schema": DRILL_SCHEMA,
        "datum_unix": _now(),
        "host_anzahl": 1,
        "knoten_trennung": "PROZESSE",
        "schritte": steps,
        "quarantaene": {
            "eintraege": quarantine_entries,
            "kette_gueltig": chain_valid,
        },
        "befund": VERDICT_PASS if all_ok else VERDICT_FAIL,
        "zwei_host_nachweis_issue_103": "NICHT_GEPRUEFT",
        "grenzen": [
            "PROZESS_TRENNUNG != RECHNER_TRENNUNG",
            "CI != PRODUCTION",
            "SCRIPTED != INSTALLED",
            "WEGWERFSCHLUESSEL != VERTRAUEN",
            "LOOPBACK != NETZ",
        ],
    }
    if not chain_valid:
        protocol["quarantaene"]["fehler"] = quarantine_error
    return protocol


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _self_check() -> int:
    """Cheap static self-check; NEVER claims a drill ran (UNKNOWN != PASS)."""
    if not _HAS_CRYPTOGRAPHY or EnvelopeSender is None:
        print("self-check FAIL: cryptography backend unavailable")
        return 2
    assert DRILL_SCHEMA == "v91.ein_knoten_foederations_drill.v1"
    assert LOOPBACK_HOST == "127.0.0.1"
    print("self-check OK: module constants intact; "
          "drill run: NICHT_GEPRUEFT (run --run for a real measurement)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="V91 Ein-Knoten-Foederations-Drill (Issue #103, "
                    "Betreiber-Freigabe 05.12.2026)")
    parser.add_argument("--child-node", action="store_true",
                        help=argparse.SUPPRESS)
    parser.add_argument("--workdir", default=None)
    parser.add_argument("--receipts", default=None,
                        help=argparse.SUPPRESS)
    parser.add_argument("--run", action="store_true",
                        help="run the full drill and print the protocol")
    parser.add_argument("--protocol-out", default=None,
                        help="write the protocol JSON to this path")
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args(argv)

    if args.child_node:
        if not args.workdir or not args.receipts:
            parser.error("--child-node needs --workdir and --receipts")
        return _run_child_node(Path(args.workdir), Path(args.receipts))
    if args.self_check:
        return _self_check()
    if args.run:
        if not args.workdir:
            parser.error("--run needs --workdir")
        try:
            protocol = run_drill(Path(args.workdir))
        except DrillError as exc:
            print(f"drill failed (fail-closed): {exc}", file=sys.stderr)
            return 2
        text = json.dumps(protocol, sort_keys=True, ensure_ascii=True,
                          indent=2)
        print(text)
        if args.protocol_out:
            Path(args.protocol_out).write_text(text + "\n",
                                               encoding="ascii")
        return 0 if protocol["befund"] == VERDICT_PASS else 1
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
