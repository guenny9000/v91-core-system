#!/usr/bin/env python3
"""Tests fuer controller/alarm_delivery_adapter.py (Issue #520-Rest).

Diese Tests sichern den Adapter-Vertrag OHNE Netz (SYNTHETISCH !=
MESSUNG): (a) Erfolg -> VERSANDT nur mit bestaetigtem Transport,
(b) Idempotenz: kein Doppelversand nach VERSANDT, Terminal bleibt
Terminal, (c) ohne Transport bleibt alles lokal (NICHT_AUSGEFUEHRT),
(d) Fehlschlag -> begrenzter Retry mit Backoff und Frist,
max_retries -> DEAD_LETTER (NIE endlos), (e) Deadline verstrichen ->
DEAD_LETTER ohne Transport-Call, (f) Guard-Nachpruefung TOCTOU-fest
(Allowlist, SSRF), (g) Payload-Redaktion im Transport, (h) Payload-
Limit fail-closed. pytest-kompatibel und ohne pytest lauffaehig.
NUR tempfile/eigene Erzeugung (Dauerregel #525)."""

from __future__ import annotations

import datetime
import os
import sys
import tempfile
import pathlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "controller"))

from alarm_outbox import (  # noqa: E402
    DEFAULT_MAX_RETRIES,
    create_event,
    event_id_from,
    read_state,
)
from alarm_delivery_adapter import (  # noqa: E402
    DeliveryAdapterError,
    fuehre_versand_aus,
)
from alarm_delivery_guard import DeliveryGuardError  # noqa: E402

JETZT = datetime.datetime(2026, 11, 28, 23, 0, 0, tzinfo=datetime.timezone.utc)
CONFIG = {
    "ziel": "https://ops.example/warnungen",
    "destination_allowlist": ["https://ops.example/warnungen"],
    "timeout_s": 5,
    "payload_limit_bytes": 4096,
}


def _outbox_mit_event(tmp, payload=None):
    pfad = pathlib.Path(tmp) / "v91_alarm_outbox.jsonl"
    eid = event_id_from("ledger::test", "versorgung", "2026-11-28T23:00:00Z")
    alert = {
        "event_id": eid,
        "source_ref": "ledger::test",
        "severity": "WARNUNG",
        "begruendung": "Adapter-Test",
        "payload": payload if payload is not None else {"bereich": "energie"},
    }
    create_event(pfad, alert, JETZT)
    return pfad, eid


def test_erfolg_wird_versandt():
    with tempfile.TemporaryDirectory() as tmp:
        pfad, eid = _outbox_mit_event(tmp)
        ergebnis = fuehre_versand_aus(
            pfad, eid, CONFIG, JETZT,
            send_fn=lambda plan, payload: {"status": "OK", "http_status": 204},
            resolve_fn=lambda host: ["93.184.216.34"],
        )
        assert ergebnis["status"] == "VERSANDT"
        assert read_state(pfad, eid)["state"] == "VERSANDT"


def test_idempotenz_kein_doppelversand():
    with tempfile.TemporaryDirectory() as tmp:
        pfad, eid = _outbox_mit_event(tmp)
        send = lambda plan, payload: {"status": "OK"}
        fuehre_versand_aus(pfad, eid, CONFIG, JETZT, send_fn=send)
        zweiter = fuehre_versand_aus(pfad, eid, CONFIG, JETZT, send_fn=send)
        assert zweiter["status"] == "BEREITS_VERSANDT"
        # Auch ohne Transport aendert sich nichts mehr.
        assert fuehre_versand_aus(pfad, eid, CONFIG, JETZT)["status"] == "BEREITS_VERSANDT"


def test_ohne_transport_bleibt_alles_lokal():
    with tempfile.TemporaryDirectory() as tmp:
        pfad, eid = _outbox_mit_event(tmp)
        ergebnis = fuehre_versand_aus(pfad, eid, CONFIG, JETZT)
        assert ergebnis["status"] == "NICHT_AUSGEFUEHRT"
        assert read_state(pfad, eid)["state"] == "ANGELEGT"


def test_fehlschlag_plant_retry_mit_backoff():
    with tempfile.TemporaryDirectory() as tmp:
        pfad, eid = _outbox_mit_event(tmp)
        ergebnis = fuehre_versand_aus(
            pfad, eid, CONFIG, JETZT,
            send_fn=lambda plan, payload: {"status": "FEHLER", "detail": "http 503"},
            rng=lambda: 0.5,
        )
        assert ergebnis["status"] == "RETRY_VERPLANT"
        assert ergebnis["retry_count"] == 1
        assert ergebnis["backoff_s"] == 22.5  # 30 * 2^0 * (0.5 + 0.5*0.5)
        state = read_state(pfad, eid)
        assert state["state"] == "RETRY_VERPLANT"
        assert state["deadline"] is not None


def test_max_retries_fuehrt_zu_dead_letter():
    with tempfile.TemporaryDirectory() as tmp:
        pfad, eid = _outbox_mit_event(tmp)
        ergebnis = fuehre_versand_aus(
            pfad, eid, CONFIG, JETZT,
            send_fn=lambda plan, payload: {"status": "FEHLER"},
            max_retries=0,
        )
        assert ergebnis["status"] == "DEAD_LETTER"
        assert read_state(pfad, eid)["state"] == "DEAD_LETTER"


def test_deadline_verstrichen_ohne_transport_call():
    with tempfile.TemporaryDirectory() as tmp:
        pfad, eid = _outbox_mit_event(tmp)
        from alarm_outbox import record_transition
        frist = JETZT + datetime.timedelta(seconds=60)
        record_transition(pfad, eid, "RETRY_VERPLANT", JETZT,
                          retry_count=1, deadline=frist)
        spaeter = JETZT + datetime.timedelta(seconds=120)
        def kein_call(plan, payload):
            raise AssertionError("Transport darf bei verstrichener Frist nicht laufen")
        ergebnis = fuehre_versand_aus(pfad, eid, CONFIG, spaeter, send_fn=kein_call)
        assert ergebnis["status"] == "DEAD_LETTER"
        assert read_state(pfad, eid)["state"] == "DEAD_LETTER"


def test_terminal_cancelled_verweigert_ausfuehrung():
    with tempfile.TemporaryDirectory() as tmp:
        pfad, eid = _outbox_mit_event(tmp)
        from alarm_outbox import record_transition
        record_transition(pfad, eid, "CANCELLED", JETZT)
        try:
            fuehre_versand_aus(pfad, eid, CONFIG, JETZT,
                               send_fn=lambda plan, payload: {"status": "OK"})
            raise AssertionError("CANCELLED muss verweigern")
        except DeliveryAdapterError:
            pass


def test_guard_verweigert_ziel_ausserhalb_allowlist():
    from alarm_outbox import AlarmOutboxError
    with tempfile.TemporaryDirectory() as tmp:
        pfad, eid = _outbox_mit_event(tmp)
        boese = dict(CONFIG, ziel="https://boese.example/sammeln")
        calls = []
        try:
            fuehre_versand_aus(pfad, eid, boese, JETZT,
                               send_fn=lambda plan, payload: calls.append(1) or {"status": "OK"})
            raise AssertionError("Nicht-Allowlist-Ziel muss verweigern")
        except (DeliveryGuardError, AlarmOutboxError):
            pass
        assert calls == []
        assert read_state(pfad, eid)["state"] == "ANGELEGT"


def test_guard_verweigert_ssrf_adressen():
    with tempfile.TemporaryDirectory() as tmp:
        pfad, eid = _outbox_mit_event(tmp)
        try:
            fuehre_versand_aus(
                pfad, eid, CONFIG, JETZT,
                send_fn=lambda plan, payload: {"status": "OK"},
                resolve_fn=lambda host: ["203.0.113.10", "192.168.0.5"],
            )
            raise AssertionError("Private IP muss verweigern (DNS-Rebinding)")
        except DeliveryGuardError:
            pass
        assert read_state(pfad, eid)["state"] == "ANGELEGT"


def test_transport_erhaelt_redigierten_payload():
    with tempfile.TemporaryDirectory() as tmp:
        pfad, eid = _outbox_mit_event(
            tmp, payload={"bereich": "energie", "api_key": "geheim-123"})
        gesehen = {}

        def sende(plan, payload):
            gesehen.update(payload)
            return {"status": "OK"}

        fuehre_versand_aus(pfad, eid, CONFIG, JETZT,
                           send_fn=sende, resolve_fn=lambda host: ["93.184.216.34"])
        assert gesehen.get("api_key") == "[REDACTIERT]"
        assert gesehen.get("bereich") == "energie"


def test_payload_limit_fail_closed():
    from alarm_outbox import AlarmOutboxError
    with tempfile.TemporaryDirectory() as tmp:
        pfad, eid = _outbox_mit_event(tmp, payload={"bereich": "x" * 5000})
        klein = dict(CONFIG, payload_limit_bytes=64)
        try:
            fuehre_versand_aus(pfad, eid, klein, JETZT,
                               send_fn=lambda plan, payload: {"status": "OK"})
            raise AssertionError("Oversize-Payload muss fail-closed verweigern")
        except (DeliveryAdapterError, DeliveryGuardError, AlarmOutboxError):
            pass
        assert read_state(pfad, eid)["state"] == "ANGELEGT"


def test_unknown_event_fail_closed():
    with tempfile.TemporaryDirectory() as tmp:
        pfad, _eid = _outbox_mit_event(tmp)
        try:
            fuehre_versand_aus(pfad, "event-gibts-nicht", CONFIG, JETZT,
                               send_fn=lambda plan, payload: {"status": "OK"})
            raise AssertionError("Unbekanntes Event muss verweigern")
        except Exception as exc:
            assert "unknown event_id" in str(exc)


def test_max_retries_default_unveraendert():
    assert DEFAULT_MAX_RETRIES == 5


def _run_all():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for test in tests:
        test()
    print("\n%d alarm_delivery_adapter tests passed" % len(tests))


if __name__ == "__main__":
    _run_all()
