"""Tests fuer die Crash-Durability des Alarm-Outbox (flush + os.fsync,
Multiprozess-Nachweis; Fremd-Entwurf-Aufnahme 28.11.2026, PR-gesperrt
in docs/V91-ALARM-OUTBOX-DURABILITY.md).

Ehrliche Grenzen dieser Tests:
- MOCK != STROMAUSFALL: Der fsync-Zaehler beweist den AUFRUF, keinen
  echten Power-Loss (FSYNC != STROMAUSFALLTEST, NICHT_GEPRUEFT).
- MULTIPROZESS != NETZWEIT: 4 Prozesse auf EINEM Rechner; verteilte
  Sperren bleiben controller/lease_lock.py.
- SYNTHETISCH != MESSUNG: Es werden keine realen Versorgungsdaten
  erzeugt; alle Ereignisse sind synthetisch.
"""
import datetime
import json
import multiprocessing
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

# Spawn-Kinder erben sys.path inklusive controller/ (Skript-Modus-Pfad
# aus controller/alarm_outbox.py). Dort verdeckt controller/controller.py
# das Namespace-Package 'controller'; geerbte controller/-Pfade werden
# deshalb vor dem Import entfernt (nur im Kind-Prozess wirksam).
sys.path = [
    entry
    for entry in sys.path
    if pathlib.Path(entry or ".").resolve().name != "controller"
]

from controller.alarm_outbox import (  # noqa: E402
    AlarmOutboxError,
    SCHEMA_EVENT,
    create_event,
    event_id_from,
    read_state,
    record_transition,
)

NOW = datetime.datetime(2026, 11, 28, 18, 0, 0, tzinfo=datetime.timezone.utc)
MP_WORKERS = 4
MP_EVENTS_PER_WORKER = 25


def _alert(event_id: str, source_ref: str = "ledger::durability-test") -> dict:
    return {
        "event_id": event_id,
        "source_ref": source_ref,
        "severity": "WARNUNG",
        "begruendung": "synthetischer Durability-Test, keine reale Messung",
        "payload": {"bereich": "energie"},
    }


def _mp_worker(outbox_str: str, worker_id: int) -> None:
    """Worker fuer ECHTE getrennte Prozesse (spawn): 25 Events + je 1 Duplikat."""
    outbox = pathlib.Path(outbox_str)
    for idx in range(MP_EVENTS_PER_WORKER):
        eid = event_id_from(
            f"ledger::mp-worker-{worker_id}", "versorgung", f"fenster-{idx:04d}"
        )
        first = create_event(outbox, _alert(eid, f"ledger::mp-worker-{worker_id}"), NOW)
        if first["status"] != "ANGELEGT":
            raise RuntimeError(f"worker {worker_id}: unexpected status {first}")
        dup = create_event(outbox, _alert(eid, f"ledger::mp-worker-{worker_id}"), NOW)
        if dup["status"] != "BEREITS_BEKANNT":
            raise RuntimeError(f"worker {worker_id}: duplicate leaked as {dup}")


class DurabilitySyncTests(unittest.TestCase):
    """fsync-Aufruf je Append, Verzeichnis-fsync bei Neuanlage, fail-closed."""

    def test_fsync_gerufen_beim_angelegen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "v91_alarm_outbox.jsonl"
            with mock.patch("os.fsync") as fsync_mock:
                result = create_event(path, _alert("evt-dur-1"), NOW)
            self.assertEqual(result["status"], "ANGELEGT")
            self.assertGreaterEqual(fsync_mock.call_count, 1)
            record = json.loads(path.read_text(encoding="utf-8").strip())
            self.assertEqual(record["schema"], SCHEMA_EVENT)
            self.assertEqual(record["delivery_stadium"], "DEAKTIVIERT")

    def test_fsync_gerufen_beim_uebergang(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "v91_alarm_outbox.jsonl"
            create_event(path, _alert("evt-dur-2"), NOW)
            with mock.patch("os.fsync") as fsync_mock:
                record_transition(path, "evt-dur-2", "CANCELLED", NOW)
            self.assertGreaterEqual(fsync_mock.call_count, 1)

    @unittest.skipIf(sys.platform.startswith("win"), "Verzeichnis-fsync ist POSIX-only")
    def test_verzeichnis_fsync_nur_bei_neuanlage(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "v91_alarm_outbox.jsonl"
            with mock.patch("os.fsync") as fsync_mock:
                create_event(path, _alert("evt-dur-3a"), NOW)
            self.assertEqual(
                fsync_mock.call_count, 2, "Neuanlage: Datei-fsync + Verzeichnis-fsync"
            )
            with mock.patch("os.fsync") as fsync_mock:
                create_event(path, _alert("evt-dur-3b"), NOW)
            self.assertEqual(
                fsync_mock.call_count, 1, "Bestehende Datei: nur Datei-fsync"
            )

    def test_fsync_fehler_fail_closed_und_retry_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "v91_alarm_outbox.jsonl"
            with mock.patch("os.fsync", side_effect=OSError(5, "Input/output error")):
                with self.assertRaises(AlarmOutboxError):
                    create_event(path, _alert("evt-dur-4"), NOW)
            state_after_fail = path.read_text(encoding="utf-8")
            retry = create_event(path, _alert("evt-dur-4"), NOW)
            self.assertIn(
                retry["status"],
                ("ANGELEGT", "BEREITS_BEKANNT"),
                "Retry nach fsync-Fehler muss idempotent sein",
            )
            lines = [
                ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()
            ]
            event_lines = [
                json.loads(ln)
                for ln in lines
                if json.loads(ln).get("event_id") == "evt-dur-4"
            ]
            self.assertEqual(
                len(event_lines), 1, "kein Doppel-Ereignis nach Retry"
            )
            if state_after_fail.strip():
                self.assertEqual(
                    path.read_text(encoding="utf-8"),
                    state_after_fail,
                    "gueltige Historie wird durch den Retry nicht veraendert",
                )


class CrashTailTests(unittest.TestCase):
    """Abgerissene Zeile nach Absturz: fail-closed, Byte-Erhalt (ISOLATE_NOT_DESTROY)."""

    def test_abgerissene_zeile_fail_closed_und_erhalten(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "v91_alarm_outbox.jsonl"
            create_event(path, _alert("evt-crash-1"), NOW)
            good_bytes = path.read_bytes()
            torn_tail = b'{"id": "evt-broken", "type": "alarm"\n'
            with open(path, "ab") as fh:
                fh.write(torn_tail)
            with self.assertRaises(AlarmOutboxError):
                create_event(path, _alert("evt-crash-2"), NOW)
            with self.assertRaises(AlarmOutboxError):
                read_state(path, "evt-crash-1")
            self.assertTrue(
                path.read_bytes().startswith(good_bytes),
                "gueltige Historie bleibt byte-genau erhalten",
            )
            self.assertTrue(
                path.read_bytes().endswith(torn_tail),
                "abgerissene Zeile bleibt byte-genau erhalten (NICHT geloescht)",
            )


class MultiprocessTests(unittest.TestCase):
    """ECHTE getrennte Prozesse (spawn): Dedup + keine zerrissenen Zeilen."""

    def test_vier_prozesse_100_events_0_duplikate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            outbox = pathlib.Path(tmp) / "v91_alarm_outbox.jsonl"
            ctx = multiprocessing.get_context("spawn")
            workers = [
                ctx.Process(target=_mp_worker, args=(str(outbox), w_id))
                for w_id in range(MP_WORKERS)
            ]
            for proc in workers:
                proc.start()
            for proc in workers:
                proc.join(timeout=90)
                self.assertFalse(proc.is_alive(), "Worker haengt (Timeout)")
                self.assertEqual(proc.exitcode, 0, "Worker nicht sauber beendet")
            lines = [
                ln
                for ln in outbox.read_text(encoding="utf-8").splitlines()
                if ln.strip()
            ]
            self.assertEqual(len(lines), MP_WORKERS * MP_EVENTS_PER_WORKER)
            records = [json.loads(ln) for ln in lines]
            event_ids = [r["event_id"] for r in records]
            self.assertEqual(len(set(event_ids)), len(event_ids), "Duplikat geleakt")
            self.assertTrue(
                all(r.get("schema") == SCHEMA_EVENT for r in records),
                "alle Zeilen sind gueltige Event-Schemata (keine zerrissenen Writes)",
            )
            self.assertTrue(
                all(r.get("delivery_stadium") == "DEAKTIVIERT" for r in records),
                "Versand bleibt standardmaessig deaktiviert",
            )


if __name__ == "__main__":
    unittest.main()
