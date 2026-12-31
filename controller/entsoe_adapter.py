"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
ENTSO-E-Adapter: OPTIONALER Live-Ingest fuer Transparency-Platform-
Daten (Total Load A65, Erneuerbaren-Anteil aus Generation per Type
A75) in den HashChainLedger. Umsetzung des Entwurfs C aus Issue #526
(DESIGNED -> SCRIPTED; KEIN echter Lauf ohne Betreiber-Token/Timer,
SCRIPTED != RUNNING).

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/measurement_ingest.py bleibt ALLEINVERBINDLICH fuer die
  fail-closed Messwert-Validierung (dieser Adapter ruft NUR
  validate_measurement auf, keine zweite Prueflogik).
- controller/ledger.py (HashChainLedger) bleibt ALLEINVERBINDLICH fuer
  die append-only Hash-Kette; der Adapter schreibt NUR payloads.
- controller/iea_stats_adapter.py ist das MUSTER (PR #536/#537); beide
  folgen ADAPTER_PROTOCOL, ohne dessen Code zu duplizieren.
- messwerte_ingest/mess_pilot bleiben der ROHDAUFPFAD fuer lokale
  Sensoren; dieser Adapter ist der PFAD FUER EXTERNE KATALOG-/NETZ-
  DATEN (ABRUF != MESSUNG).

Verbindliche Regeln:
- CLAIM != EVIDENCE: ein abgerufener Wert ist ein CLAIM der Quelle,
  kein Beleg. Jede Aufnahme traegt Quelle, Zeitstempel der Quelle,
  Abrufzeitstempel und eigene Validierungsgrenzen.
- UNKNOWN != PASS: fehlende, ungueltige, quarantaene oder
  nicht-konfigurierte Werte werden EXPLIZIT als UNKNOWN-Record in
  den Ledger geschrieben (wert: null, status NICHT_GEPRUEFT) und
  NIE still verworfen und NIE durch 0 ersetzt.
- KEIN_NETZ_IM_MODULKERN: der Poll verwendet ein injiziertes
  fetch callable. Der reale urlopen-Fetcher liegt getrennt; Tests
  und Betrieb koennen einen Stub uebergeben (SCRIPTED != RUNNING,
  RECHNER/SAMPLER != NETZDAEMON).
- KEINE_SECRETS_IM_REPO: der ENTSO-E-Sicherheitstoken wird NUR aus
  der Umgebungsvariable gelesen; fehlt sie, ist der Adapter
  NOT_CONFIGURED und schreibt ehrliche UNKNOWN-Records. Der Token
  wandert NIE in URLs (auch nicht geloggt).
- Nicht-endliche Werte fail-closed NICHT_GEPRUEFT (Lektion PR #538).

Ehrliche Grenzen:
- ABRUF == MOMENTAUFNAHME: ENTSO-E-Daten sind veroeffentlichte
  Netz-Katalogdaten (15-Min-/Stundenwerte), KEINE eigene Messung
  (KATALOG != SENSOR, NETZDATEN != EIGENE_ERZEUGUNG).
- Der Adapter erhaelt die Werte in EINER normalisierten Huelle
  ({"values": {<metrik>: wert, ...}, "as_of": <quell_ts>}); die
  Uebersetzung der nativen ENTSO-E-Antworten (A65/A75) ist Teil des
  BETREIBER-Betriebsrezepts, NICHT des Modulkerns (ADAPTER_PROTOCOL).
  Fehlt die Huelle oder ist sie unstrukturiert -> UNKNOWN, nie raten.
- Inbetriebnahme NUR Betreiber: Token (Transparency-Platform-Regist
  rierung), Timer (OS-cron/Taskplaner), Lizenzpruefung je Nutzung
  (FREIGABE != BERECHTIGUNG Dritter).

REUSE-Abgrenzung: keine zweite Prueflogik, kein Zweit-Ledger, kein
Schluessel im Repo oder in URLs; Ablehnungen aus dem fremden IEA-Plan
gelten hier unveraendert (siehe docs/V91-IEA-PLAN-REVIEW-2026-11-25.md).
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import urllib.request
from datetime import datetime, timezone
from typing import Any, Callable, Optional

_SCRIPT_DIR = str(pathlib.Path(__file__).resolve().parent)
while _SCRIPT_DIR in sys.path:
    sys.path.remove(_SCRIPT_DIR)
_ROOT = str(pathlib.Path(__file__).resolve().parents[1])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from controller import measurement_ingest  # REUSE: alleinverbindlich

NICHT_GEPRUEFT = "NICHT_GEPRUEFT"
UNKNOWN = "UNKNOWN"
STATUS_VALID = "VALID"
STATUS_QUARANTINE = "QUARANTINE"
STATUS_REJECTED = "REJECTED"
STATUS_NOT_CONFIGURED = "NOT_CONFIGURED"

SOURCE_ID = "entsoe-transparency"

# Wertebereiche je Metrik: BEWEISGRENZEN, keine Meinungen.
# Total Load DE-LU: historisch 35.000..85.000 MW; 0..200.000 MW
# deckt alle plausiblen Werte ab, ohne jeden Wert zuzulassen.
METRIC_SPECS = {
    "total_last_mw": measurement_ingest.SensorSpec(
        metric="total_last_mw", unit="MW", minimum=0.0,
        maximum=200000.0),
    "erneuerbar_anteil_erzeugung": measurement_ingest.SensorSpec(
        metric="erneuerbar_anteil_erzeugung", unit="anteil",
        minimum=0.0, maximum=1.0),
}

HONESTY_LIMITS = (
    "CLAIM != EVIDENCE, NETZDATEN != EIGENE_MESSUNG, ABRUF == "
    "MOMENTAUFNAHME, UNKNOWN != PASS, KEINE_STUMME_KORREKTUR, "
    "SCRIPTED != RUNNING, kein Daemon, Sicherheitstoken NUR aus "
    "Umgebung (ENTSOE_API_KEY), Token NIE in URLs, Inbetriebnahme "
    "NUR Betreiber (Token/Timer/Lizenz)"
)

ADAPTER_PROTOCOL = {
    "poll_once": "poll_once(ledger, metric, region, fetch, url_builder)",
    "metric_specs": "Wertebereiche je Metrik (SensorSpec, REUSE)",
    "unknown_record": "wert=null, status NICHT_GEPRUEFT, grund",
    "aenderungen": "JEDE Quelle ein eigener Sensor_ID-Namensraum",
    "payload_huelle": (
        "Betriebsbruecke liefert {'values': {<metrik>: wert}, "
        "'as_of': <quell_ts>}; native ENTSO-E-A65/A75-Uebersetzung "
        "ist Betreiber-Rezept, NICHT Modulkern"
    ),
}


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def real_fetch(url: str, api_key: str, timeout: float = 30.0) -> str:
    """Realer Abruf; NUR vom Betrieb aufzurufen, nie von Tests.
    Token wandert in den Authorization-Header, NIE in die URL."""
    req = urllib.request.Request(
        url, headers={"Authorization": "Bearer " + api_key})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8")


def parse_entsoe_payload(text: str) -> dict[str, Any]:
    """Extrahiert Werte aus der normalisierten Betriebsbruecke.

    Fail-closed: unbekannte Struktur -> leeres dict, NICHT raten."""
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return {}
    if not isinstance(data, dict):
        return {}
    werte = data.get("values")
    if not isinstance(werte, dict):
        return {}
    return werte


def poll_once(ledger: Any, metric: str, region: str,
              api_key_env: str = "ENTSOE_API_KEY",
              fetch: Optional[Callable[[str, str], str]] = None,
              url_builder: Optional[Callable[[str, str], str]] = None
              ) -> dict[str, Any]:
    """Ein Abruf, eine Validierung, EIN Ledger-Record (nie still).

    Der Record ist immer genau einer, mit status NICHT_GEPRUEFT
    falls irgend etwas fehlt oder ungueltig ist. Das ist das
    EXPLIZITE UNKNOWN-Protokoll gegen leere Basin."""
    if metric not in METRIC_SPECS:
        raise ValueError("unbekannte Metrik: %r" % metric)
    if not isinstance(region, str) or not region.strip():
        raise ValueError("region ungueltig: %r" % (region,))
    spec = METRIC_SPECS[metric]
    abruf_ts = _utc_now_iso()
    api_key = os.environ.get(api_key_env, "").strip()
    if not api_key:
        record = _unknown_record(metric, region, abruf_ts,
                                 STATUS_NOT_CONFIGURED,
                                 "api_key fehlt (%s)" % api_key_env)
        _append(ledger, record)
        return record
    if fetch is None or url_builder is None:
        record = _unknown_record(metric, region, abruf_ts,
                                 STATUS_NOT_CONFIGURED,
                                 "fetch oder url_builder nicht injiziert"
                                 " (Betrieb muss liefern)")
        _append(ledger, record)
        return record
    try:
        url = url_builder(metric, region)
        text = fetch(url, api_key)
    except Exception as exc:  # Netz/HTTP: NICHT geprueft, kein Crash
        record = _unknown_record(metric, region, abruf_ts,
                                 STATUS_QUARANTINE,
                                 "abruf fehlgeschlagen: " + str(exc)[:200])
        _append(ledger, record)
        return record
    werte = parse_entsoe_payload(text)
    roh = werte.get(metric)
    quelle_ts = werte.get("as_of")
    quelle_ts_s = quelle_ts if isinstance(quelle_ts, str) else None
    roh_messung = measurement_ingest.RawMeasurement(
        sensor_id=SOURCE_ID + ":" + region, metric=metric,
        value=roh, unit=spec.unit,
        timestamp=quelle_ts_s or abruf_ts, source=SOURCE_ID)
    ergebnis = measurement_ingest.validate_measurement(
        roh_messung, {metric: spec})
    if ergebnis.status.value == STATUS_VALID:
        record = {
            "sensor_id": roh_messung.sensor_id, "quelle": SOURCE_ID,
            "metrik": metric, "region": region,
            "wert": ergebnis.normalized_value, "status": STATUS_VALID,
            "einheit": spec.unit, "quelle_ts": quelle_ts_s,
            "ablauf_ts_utc": abruf_ts,
            "validierungs_grenzen": {"min": spec.minimum,
                                     "max": spec.maximum},
            "honesty_limits": HONESTY_LIMITS,
        }
    else:
        record = _unknown_record(
            metric, region, abruf_ts, ergebnis.status.value,
            "; ".join(ergebnis.errors) or "validierung fehlgeschlagen",
            rohwert=_safe(roh), quelle_ts=quelle_ts_s)
    _append(ledger, record)
    return record


def _safe(wert: Any) -> Any:
    if isinstance(wert, (dict, list)):
        return json.dumps(wert, ensure_ascii=True)[:200]
    return wert if isinstance(wert, (int, float, str)) else str(wert)[:200]


def _unknown_record(metric: str, region: str, abruf_ts: str,
                    fehler_status: str, grund: str,
                    rohwert: Any = None,
                    quelle_ts: Optional[str] = None) -> dict[str, Any]:
    """EXPLIZITER UNKNOWN-Record: wert=null, NIEMALS 0."""
    return {
        "sensor_id": SOURCE_ID + ":" + region, "quelle": SOURCE_ID,
        "metrik": metric, "region": region, "wert": None,
        "status": NICHT_GEPRUEFT, "fehler_status": fehler_status,
        "grund": grund, "rohwert": _safe(rohwert), "quelle_ts": quelle_ts,
        "ablauf_ts_utc": abruf_ts, "honesty_limits": HONESTY_LIMITS,
    }


def _append(ledger: Any, record: dict[str, Any]) -> Any:
    """Ledger-Append:Payload bei INVALID-Kette fail-closed (Exception)."""
    return ledger.append(record, timestamp=_utc_now_iso())


def poll_batch(ledger: Any, metrics: list, region: str,
               api_key_env: str = "ENTSOE_API_KEY",
               fetch: Optional[Callable[[str, str], str]] = None,
               url_builder: Optional[Callable[[str, str], str]] = None
               ) -> list:
    """SEQUENZIELLER Batch-Poll (REPRODUZIERBARKEIT > SCHNELLIGKEIT)."""
    if not isinstance(metrics, list) or not metrics:
        raise ValueError("metrics muss eine nicht-leere Liste sein")
    return [poll_once(ledger, m, region, api_key_env=api_key_env,
                      fetch=fetch, url_builder=url_builder)
            for m in metrics]


def _self_check() -> dict:
    """Lokale Selbstpruefung mit Sonden; KEINE realen Messdaten."""
    fehler: list = []
    if set(METRIC_SPECS) != {"total_last_mw",
                             "erneuerbar_anteil_erzeugung"}:
        fehler.append("METRIC_SPECS_ABWEICHEND")
    probe = parse_entsoe_payload("{\"values\": {\"total_last_mw\": 5.0}}")
    if probe.get("total_last_mw") != 5.0:
        fehler.append("PARSE_SONDE_FEHLGESCHLAGEN")
    if parse_entsoe_payload("kein json") != {}:
        fehler.append("PARSE_FAIL_CLOSED_VERLETZT")
    if fehler:
        raise ValueError("SELF_CHECK_FEHLER: " + "; ".join(fehler))
    return {
        "mechanismus": "getestet",
        "reale_messungen": "NICHT_GEPRUEFT",
        "echter_abruf": "NICHT_AUSGEFUEHRT (SCRIPTED != RUNNING)",
        "fehler": [],
        "honesty_limits": HONESTY_LIMITS,
    }


def main(argv: Any = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(
        description=(
            "ENTSO-E-Adapter (optional, nur-lesend via Betriebsbruecke, "
            "fail-closed). EIN Abruf -> EIN Ledger-Record "
            "VALID oder NICHT_GEPRUEFT."
        )
    )
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args(argv)

    if args.self_check:
        print(json.dumps(_self_check(), ensure_ascii=False, indent=2))
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
