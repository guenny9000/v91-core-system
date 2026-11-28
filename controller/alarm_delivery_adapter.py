"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Alarm-Versand-Adapter (Issue #520-Rest, Anforderungen 3-4 + 7): fuehrt
geplante Versandauftraege des Alarm-Outbox AUS, ohne selbst Netz-Logik
oder eine zweite Sicherheits-Logik zu definieren. Der Adapter ist die
fehlende Ausfuehrungs-Instanz zwischen Outbox-Kern (controller/
alarm_outbox.py), Delivery-Guard (controller/alarm_delivery_guard.py)
und zukuenftigem, getrennt geprueftem echtem Transport.

Vertrag (fail-closed, Issue #520):
- TRANSPORT WIRD INJIZIERT (send_fn): der Modulkern baut selbst KEINE
  Netzverbindung (SCRIPTED != INSTALLED; Tests bleiben offline
  deterministisch, SYNTHETISCH != MESSUNG).
- GUARD-NACHPRUEFUNG vor JEDEM Versuch (TOCTOU: Aufloesungen aendern
  sich; PRUEFUNG != GEOFORT): plan_delivery des Outbox-Kerns wird
  erneut aufgerufen, inkl. Allowlist, HTTPS-Pflicht, Grenzen und
  SSRF-Schutz der aufgeloesten Adressen (REUSE, keine zweite Logik).
- ohne send_fn bleibt alles LOKAL: Zustand unveraendert,
  NICHT_AUSGEFUEHRT (Netzverfuegbarkeit blockiert lokale Pruefungen
  nie und loescht nichts; Issue #520 Anforderung 7).
- Erfolg -> Uebergang VERSANDT (nur mit bestaetigtem Transport).
  Fehlschlag -> retry_count+1, exponentieller Backoff mit Jitter
  (next_backoff_seconds, REUSE) und neue Frist; Deadline verstrichen
  -> DEAD_LETTER; max_retries ueberschritten -> DEAD_LETTER (NIE
  endlos). Terminal bleibt Terminal (Idempotenz, kein Doppelversand).
- Der Adapter ersetzt KEINE Autorisierung und verbindet KEINEN
  offiziellen Warnkanal (MoWaS/Cell Broadcast/Sirene/Drittbieter):
  REQUEST != AUTHORIZATION, DETECTION != AUTHORIZATION.
- http_transport(...): optionale stdlib-Transport-Factory (HTTPS,
  Redirect-Ablehnung, Timeout, Payload-Limit). Sie wurde NICHT gegen
  ein echtes Ziel ausgefuehrt (NICHT_GEPRUEFT); ihr Einsatz setzt
  eine explizite Betreiber-Allowlist und einen getrennten Echtlauf-
  Nachweis voraus.

Ehrliche Grenzen (bewusst, keine Luecken):
- SCRIPTED != INSTALLED; kein Daemon, kein Timer, kein Polling.
- SYNTHETISCH != MESSUNG: CI-Tests pruefen den Mechanismus mit
  injizierten Mock-Transporten; die reale Auslieferung an ein
  echtes Ziel ist NICHT_GEPRUEFT (DOCUMENTED != OPERATING).
- DEAD_LETTER != ERLEDIGT; Retention bleibt Outbox-Aufgabe.
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, List, Optional

from alarm_outbox import (
    AlarmOutboxError,
    DEFAULT_MAX_RETRIES,
    lade_records,
    next_backoff_seconds,
    plan_delivery,
    record_transition,
)
from alarm_delivery_guard import bewerte_aufloesung


class DeliveryAdapterError(RuntimeError):
    """Versand-Ausfuehrung kann nicht ehrlich erfolgen (fail-closed)."""


def _require_now(now: Any) -> datetime.datetime:
    if isinstance(now, str):
        try:
            now = datetime.datetime.fromisoformat(now)
        except ValueError as exc:
            raise DeliveryAdapterError(
                f"now is not a valid ISO-8601 timestamp: {exc}"
            ) from exc
    if not isinstance(now, datetime.datetime):
        raise DeliveryAdapterError("now must be a tz-aware datetime or ISO-8601 string")
    if now.tzinfo is None:
        raise DeliveryAdapterError("now must be timezone-aware; naive timestamps are rejected")
    return now


def fuehre_versand_aus(
    outbox_path: Any,
    event_id: str,
    config: Dict[str, Any],
    now: Any,
    send_fn: Optional[Callable[[Dict[str, Any], Dict[str, Any]], Dict[str, Any]]] = None,
    resolve_fn: Optional[Callable[[str], List[str]]] = None,
    max_retries: int = DEFAULT_MAX_RETRIES,
    rng: Optional[Callable[[], float]] = None,
) -> Dict[str, Any]:
    """Fuehrt EINEN Versandauftrag aus (Guard-nachgeprueft, transport-injiziert).

    Rueckgabe-Status (alle ehrlich, UNKNOWN != PASS):
      VERSANDT - Transport bestaetigt Erfolg, Uebergang angehaengt.
      RETRY_VERPLANT - Fehlschlag, naechster Versuch mit Backoff geplant.
      DEAD_LETTER - Deadline verstrichen oder max_retries ueberschritten.
      BEREITS_VERSANDT / TERMINAL - kein Doppelversand (Idempotenz).
      NICHT_AUSGEFUEHRT - kein Transport injiziert; alles bleibt lokal.
    """
    now_dt = _require_now(now)
    records = lade_records(outbox_path)
    from alarm_outbox import current_state

    state = current_state(records, event_id)
    if state is None:
        raise AlarmOutboxError(f"unknown event_id: {event_id}")
    stadium = state.get("state")
    if stadium == "VERSANDT":
        return {"status": "BEREITS_VERSANDT", "event_id": event_id,
                "retry_count": state.get("retry_count", 0)}
    if stadium in ("CANCELLED", "DEAD_LETTER"):
        raise DeliveryAdapterError(
            f"event {event_id} is terminal ({stadium}); no delivery execution"
        )

    # Deadline-Check VOR jedem Transport (nie endlos, fail-closed).
    deadline = state.get("deadline")
    if deadline is not None:
        deadline_dt = _require_now(deadline)
        if now_dt >= deadline_dt:
            ergebnis = record_transition(
                outbox_path, event_id, "DEADLINE_VERSTRICHEN", now_dt,
                retry_count=int(state.get("retry_count", 0)),
                max_retries=max_retries,
            )
            ergebnis["status"] = "DEAD_LETTER"
            ergebnis["grund"] = "deadline verstrichen vor Ausfuehrung"
            return ergebnis

    # Ohne Transport bleibt alles lokal (Issue #520 Anforderung 7).
    if send_fn is None:
        return {"status": "NICHT_AUSGEFUEHRT", "event_id": event_id,
                "retry_count": state.get("retry_count", 0),
                "grund": "kein Transport injiziert; lokal bleibt lokal"}

    # Guard-Nachpruefung (TOCTOU): Allowlist/HTTPS/Grenzen + SSRF der
    # aktuellen Aufloesung. plan_delivery (REUSE) wirft fail-closed.
    pruef_config = dict(config)
    if resolve_fn is not None:
        aufloesung = bewerte_aufloesung(pruef_config, resolve_fn)
        if aufloesung["aufloesung"] != "PRUEFUNG_BESTANDEN":
            raise DeliveryAdapterError(
                "TOCTOU-Nachpruefung: Aufloesung unbestanden "
                f"({aufloesung['aufloesung']}); kein Versand"
            )
        pruef_config["aufloesung"] = aufloesung["adressen"]
    plan = plan_delivery(pruef_config, event_id, records)
    payload_limit = int(plan["payload_limit_bytes"])
    payload_bytes = json.dumps(state.get("payload", {}), ensure_ascii=False).encode("utf-8")
    if len(payload_bytes) > payload_limit:
        raise DeliveryAdapterError(
            f"redigierter Payload {len(payload_bytes)} Bytes ueberschreitet "
            f"Plan-Grenze {payload_limit} (fail-closed, kein Versandsversuch)"
        )

    transport_ergebnis = send_fn(plan, state.get("payload", {}))
    if not isinstance(transport_ergebnis, dict):
        raise DeliveryAdapterError("send_fn must return an object")
    transport_status = str(transport_ergebnis.get("status", ""))

    if transport_status == "OK":
        ergebnis = record_transition(
            outbox_path, event_id, "VERSANDT", now_dt,
            retry_count=int(state.get("retry_count", 0)),
            max_retries=max_retries,
        )
        ergebnis["ziel"] = plan.get("ziel")
        return ergebnis

    # Fehlschlag: begrenzter Retry mit Backoff und neuer Frist,
    # oder DEAD_LETTER wenn max_retries erreicht (NIE endlos).
    retry_count = int(state.get("retry_count", 0)) + 1
    if retry_count > max_retries:
        ergebnis = record_transition(
            outbox_path, event_id, "RETRY_VERPLANT", now_dt,
            retry_count=retry_count, max_retries=max_retries,
        )
        ergebnis["grund"] = f"max_retries ({max_retries}) ueberschritten"
        return ergebnis
    backoff = next_backoff_seconds(retry_count - 1, rng=rng)
    frist = now_dt + datetime.timedelta(seconds=backoff)
    ergebnis = record_transition(
        outbox_path, event_id, "RETRY_VERPLANT", now_dt,
        retry_count=retry_count, deadline=frist, max_retries=max_retries,
    )
    ergebnis["backoff_s"] = backoff
    ergebnis["transport_status"] = transport_status
    ergebnis["frist"] = frist.isoformat()
    return ergebnis


def http_transport(
    timeout_s: float = 10.0,
    payload_limit_bytes: int = 8192,
) -> Callable[[Dict[str, Any], Dict[str, Any]], Dict[str, Any]]:
    """stdlib-Transport-Factory: HTTPS, keine Redirect-Folge, Timeout.

    EHRLICHE GRENZE: Diese Factory wurde in CI NICHT gegen ein echtes
    Ziel ausgefuehrt (NICHT_GEPRUEFT; SYNTHETISCH != MESSUNG). Ihr
    Einsatz setzt die Guard-Planung im Adapter voraus (die der Adapter
    erzwingt) und einen getrennten Echtlauf-Nachweis durch den
    Betreiber (SCRIPTED != INSTALLED; REPORTED != INDEPENDENTLY_VERIFIED).
    """
    def transport(plan: Dict[str, Any], payload: Dict[str, Any]) -> Dict[str, Any]:
        ziel = str(plan.get("ziel", ""))
        daten = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        if len(daten) > int(payload_limit_bytes):
            return {"status": "FEHLER", "detail": "payload ueberschreitet Limit"}
        anfrage = urllib.request.Request(
            ziel, data=daten, method="POST",
            headers={"Content-Type": "application/json"},
        )

        class _KeinRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                # Redirect-Ablehnung ist Pflicht: NICHT folgen,
                # der Fehler geht an die Retry-Logik des Adapters.
                return None

        opener = urllib.request.build_opener(_KeinRedirect)
        try:
            with opener.open(anfrage, timeout=float(timeout_s)) as antwort:
                code = getattr(antwort, "status", antwort.getcode())
                if 200 <= int(code) < 300:
                    return {"status": "OK", "http_status": int(code)}
                return {"status": "FEHLER", "detail": f"http {code}"}
        except urllib.error.HTTPError as exc:
            return {"status": "FEHLER", "detail": f"http {exc.code}"}
        except (urllib.error.URLError, OSError, ValueError) as exc:
            return {"status": "FEHLER", "detail": str(exc)[:200]}

    return transport


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="V91 Alarm-Versand-Adapter (Issue #520-Rest; "
        "Transport injiziert, offline pruefbar)"
    )
    parser.add_argument(
        "--self-check", action="store_true",
        help="synthetischer Selbstpruefungs-Lauf (SYNTHETISCH != MESSUNG)",
    )
    args = parser.parse_args(argv)
    if not args.self_check:
        print("usage: --self-check", file=sys.stderr)
        return 2
    import pathlib
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        from alarm_outbox import create_event, event_id_from, read_state

        pfad = pathlib.Path(tmp) / "v91_alarm_outbox.jsonl"
        jetzt = datetime.datetime(2026, 11, 28, 23, 0, 0, tzinfo=datetime.timezone.utc)
        eid = event_id_from("ledger::selfcheck", "versorgung", "2026-11-28T23:00:00Z")
        create_event(pfad, {
            "event_id": eid,
            "source_ref": "ledger::selfcheck",
            "severity": "WARNUNG",
            "begruendung": "synthetische Adapter-Selbstpruefung",
            "payload": {"bereich": "energie", "api_key": "redigiere-mich"},
        }, jetzt)
        config = {
            "ziel": "https://ops.example/warnungen",
            "destination_allowlist": ["https://ops.example/warnungen"],
            "timeout_s": 5,
            "payload_limit_bytes": 4096,
        }

        def mock_send(plan, payload):
            assert payload.get("api_key") == "[REDACTIERT]", "Secret nicht redigiert"
            return {"status": "OK", "http_status": 204}

        ergebnis = fuehre_versand_aus(
            pfad, eid, config, jetzt, send_fn=mock_send,
            resolve_fn=lambda host: ["93.184.216.34"],
        )
        state = read_state(pfad, eid)
        ohne_transport = fuehre_versand_aus(pfad, eid, config, jetzt)
        erneut = fuehre_versand_aus(pfad, eid, config, jetzt, send_fn=mock_send)
        ok = (
            ergebnis["status"] == "VERSANDT"
            and state["state"] == "VERSANDT"
            and ohne_transport["status"] == "BEREITS_VERSANDT"
            and erneut["status"] == "BEREITS_VERSANDT"
        )
        print(json.dumps({
            "mechanismus": "getestet",
            "reale_auslieferung": "NICHT_GEPRUEFT",
            "self_check": "PASS" if ok else "FEHLER",
            "event_id": eid,
            "status": ergebnis.get("status"),
        }, indent=2))
        return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
