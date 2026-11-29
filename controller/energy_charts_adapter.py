#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Energy-Charts-Adapter: OPTIONALER Live-Ingest fuer die oeffentliche
Fraunhofer-ISE-API api.energy-charts.info (Endpunkt public_power,
Land 'de'): ECHTE oeffentliche Netzerzeugung im 15-Minuten-Raster,
inklusive 'Renewable share of generation' und 'Load' (Datenbasis des
Anbieters: ENTSO-E Transparency). KEIN API-Schluessel noetig.

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/measurement_ingest.py bleibt ALLEINVERBINDLICH fuer die
  fail-closed Messwert-Validierung; dieser Adapter ruft NUR
  validate_measurement auf (keine zweite Prueflogik).
- controller/ledger.py (HashChainLedger) bleibt ALLEINVERBINDLICH
  fuer die append-only Hash-Kette; der Adapter schreibt NUR payloads.
- controller/iea_stats_adapter.py ist die Referenz-Implementierung
  des Adapter-Protokolls; WHO/FAO sind Paralleladapter. Eigene
  Metriken, eigener Sensor-ID-Namensraum, KEIN gemeinsames
  verstecktes Duplikat.

Verbindliche Regeln:
- EIN ABRUF -> GENAU EIN Record (VALID oder EXPLIZITER UNKNOWN-
  Record mit wert null, NIE still verworfen, NIE 0-Ersetzung).
- FENSTER: Abfrage ist ein 24h-Zeitfenster (start=now-24h, end=now);
  RECORD ist der LETZTE 15-Minuten-Slot des Fensters (deterministisch,
  ABFRAGE == FENSTER, RECORD == LETZTER SLOT).
- UNIT-SKALA exakt: 'Renewable share of generation' kommt als
  Prozentwert (0..100) und wird mit Faktor 0.01 zum Anteil [0,1]
  umgerechnet (exakte Umrechnung, KEINE_STUMME_KORREKTUR); 'Load'
  bleibt MW (Skala 1.0).
- KEIN_NETZ_IM_MODULKERN: fetch ist injizierbar; der reale Abruf
  liegt in real_fetch (SCRIPTED != RUNNING). KEIN Daemon, KEIN
  Scheduler, KEIN Poll von selbst.
- KEINE_SECRETS: die API ist offen; abruf_ohne_key ist IMMER true
  und wird im Record ausgewiesen.

Ehrliche Grenzen (bindend):
- ANBIETERWERT != EIGENE MESSUNG: 'Renewable share of generation' ist
  eine BERECHNUNG des Anbieters aus oeffentlicher Erzeugung, ein
  Claim der Quelle; V91 misst hier NICHT selbst (CLAIM != EVIDENCE).
- ABRUF == MOMENTAUFNAHME: 15-Minuten-Slot-Daten, nahean Echtzeit,
  aber KEINE Gewaehr fuer Vollstaendigkeit des Rasters; Luecken
  bleiben Luecken (KEINE_IMPUTATION).
- NUR der oeffentliche Endpunkt public_power; keine Preis-, Markt-
  oder personenbezogenen Endpunkte (ein Ziel pro Werk).
- Namensnennung (Lizenz CC BY 4.0, Fraunhofer ISE / energy-charts;
  Datenbasis ENTSO-E Transparency) ist Betriebspflicht und in
  docs/V91-ENERGY-CHARTS-PILOT-2026-11-29.md dokumentiert.
- Der Betriebstab (cron/Task) bleibt aussen (KEIN Daemon hier).

Exit-Codes (deterministisch):
- 0 OK (self-check bzw. EIN Record geschrieben, auch UNKNOWN-Record)
- 1 Nutzungs-/Eingabefehler (unbekannte Metrik/Region, Argument)
- 3 I/O- oder Ledgerfehler (Kette INVALID, Schreibfehler)
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
import urllib.parse
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Optional

_SCRIPT_DIR = str(pathlib.Path(__file__).resolve().parent)
while _SCRIPT_DIR in sys.path:
    sys.path.remove(_SCRIPT_DIR)
_ROOT = str(pathlib.Path(__file__).resolve().parents[1])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from controller import ledger  # REUSE: HashChainLedger
from controller import measurement_ingest  # REUSE: alleinverbindlich

NICHT_GEPRUEFT = "NICHT_GEPRUEFT"
STATUS_VALID = "VALID"
STATUS_QUARANTINE = "QUARANTINE"
STATUS_REJECTED = "REJECTED"

SOURCE_ID = "energy-charts"
BASE_URL = "https://api.energy-charts.info/public_power"

# Wertebereiche je Metrik: BEWEISGRENZEN, keine Meinungen.
METRIC_SPECS = {
    "erneuerbar_anteil_erzeugung": measurement_ingest.SensorSpec(
        metric="erneuerbar_anteil_erzeugung", unit="anteil",
        minimum=0.0, maximum=1.0),
    "netzlast_mw": measurement_ingest.SensorSpec(
        metric="netzlast_mw", unit="MW", minimum=0.0,
        maximum=200000.0),
}

# Metrik -> Produktionstyp des Anbieters + exakte Skala.
METRIC_TO_TYPE = {
    "erneuerbar_anteil_erzeugung": ("Renewable share of generation", 0.01),
    "netzlast_mw": ("Load", 1.0),
}

HONESTY_LIMITS = (
    "CLAIM != EVIDENCE, ANBIETERWERT != EIGENE MESSUNG, ABRUF == "
    "MOMENTAUFNAHME, FENSTER == 24H, RECORD == LETZTER SLOT, "
    "UNKNOWN != PASS, KEINE_STUMME_KORREKTUR, KEINE_IMPUTATION, "
    "KEIN Daemon, OFFENER_ABRUF (kein Key, immer ausgewiesen), "
    "Lizenz CC BY 4.0 Fraunhofer ISE / energy-charts, Datenbasis "
    "ENTSO-E Transparency (Namensnennung Betriebspflicht)"
)

FENSTER_STUNDEN = 24


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def real_fetch(url: str, timeout: float = 30.0) -> str:
    """Realer Abruf; NUR fuer den Betrieb, nie von Tests."""
    import urllib.request
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return resp.read().decode("utf-8")


def build_url(land: str, now: datetime) -> str:
    """24h-Fenster URL; now muss tz-aware sein (fail-closed)."""
    if not isinstance(land, str) or len(land) != 2 or not land.isalpha() or not land.isascii():
        raise ValueError("land muss 2 ASCII-Buchstaben sein: %r" % (land,))
    land = land.lower()
    if not isinstance(now, datetime) or now.tzinfo is None:
        raise ValueError("now muss tz-aware datetime sein (fail-closed)")
    now = now.astimezone(timezone.utc)
    start = now - timedelta(hours=FENSTER_STUNDEN)
    query = urllib.parse.urlencode({
        "country": land,
        "start": start.isoformat(),
        "end": now.isoformat(),
    })
    return BASE_URL + "?" + query


def parse_public_power(text: str) -> dict[str, Any]:
    """Extrahiert unix-Slots und Typreihe; fail-closed, kein Raten."""
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return {}
    if not isinstance(data, dict):
        return {}
    slots = data.get("unix_seconds")
    typen = data.get("production_types")
    if not isinstance(slots, list) or not slots:
        return {}
    if not isinstance(typen, list):
        return {}
    return {"unix_seconds": slots, "production_types": typen}


def letzter_wert(text: str, metric: str) -> dict[str, Any]:
    """LETZTER 15-Minuten-Slot der Metrik inkl. Slot-Zeitstempel.

    Fail-closed: fehlender Typ, leere Reihe, nicht-endlicher Wert
    -> {} (der Aufrufer erzeugt dann einen ehrlichen UNKNOWN-Record).
    """
    if metric not in METRIC_TO_TYPE:
        raise ValueError("unbekannte Metrik: %r" % metric)
    typ_name, skala = METRIC_TO_TYPE[metric]
    geparst = parse_public_power(text)
    if not geparst:
        return {}
    slots = geparst["unix_seconds"]
    for typ in geparst["production_types"]:
        if not isinstance(typ, dict) or typ.get("name") != typ_name:
            continue
        werte = typ.get("data")
        if not isinstance(werte, list) or not werte:
            return {}
        rohwert = werte[-1]
        if not isinstance(rohwert, (int, float)) or isinstance(rohwert, bool) \
                or not math.isfinite(rohwert):
            return {}
        slot_ts = slots[-1]
        if not isinstance(slot_ts, int):
            return {}
        return {"rohwert": rohwert, "skala": skala,
                "quelle_ts": datetime.fromtimestamp(slot_ts, tz=timezone.utc).isoformat()}
    return {}


def poll_once(ledger_inst: Any, metric: str, land: str = "de",
              fetch: Optional[Callable[[str], str]] = None,
              now: Optional[datetime] = None) -> dict[str, Any]:
    """EIN Abruf (24h-Fenster), EIN Record: VALID oder UNKNOWN."""
    if metric not in METRIC_SPECS:
        raise ValueError("unbekannte Metrik: %r" % metric)
    spec = METRIC_SPECS[metric]
    bezugszeit = now if now is not None else datetime.now(timezone.utc)
    abruf_ts = _utc_now_iso()
    try:
        url = build_url(land, bezugszeit)
        text = (fetch if fetch is not None else real_fetch)(url)
    except ValueError:
        raise
    except Exception as exc:  # Netz/HTTP: NICHT geprueft, kein Crash
        record = _unknown_record(
            metric, land, abruf_ts, STATUS_QUARANTINE,
            "abruf fehlgeschlagen: " + str(exc)[:200])
        _append(ledger_inst, record)
        return record
    fund = letzter_wert(text, metric)
    roh = fund.get("rohwert") if fund else None
    skala = fund.get("skala") if fund else 1.0
    quelle_ts = fund.get("quelle_ts") if fund else None
    rohwert_skaliert = roh * skala if isinstance(roh, (int, float)) else roh
    rohwert_skaliert = (round(rohwert_skaliert, 6)
                         if isinstance(rohwert_skaliert, float) else rohwert_skaliert)
    roh_messung = measurement_ingest.RawMeasurement(
        sensor_id=SOURCE_ID + ":" + land, metric=metric,
        value=rohwert_skaliert, unit=spec.unit,
        timestamp=quelle_ts or abruf_ts, source=SOURCE_ID)
    ergebnis = measurement_ingest.validate_measurement(roh_messung, {metric: spec})
    if ergebnis.status.value == STATUS_VALID:
        record = {
            "sensor_id": roh_messung.sensor_id, "quelle": SOURCE_ID,
            "metrik": metric, "region": land,
            "wert": ergebnis.normalized_value, "status": STATUS_VALID,
            "einheit": spec.unit, "quelle_ts": quelle_ts,
            "ablauf_ts_utc": abruf_ts, "abruf_ohne_key": True,
            "zeitfenster_stunden": FENSTER_STUNDEN,
            "validierungs_grenzen": {"min": spec.minimum, "max": spec.maximum},
            "honesty_limits": HONESTY_LIMITS,
        }
    else:
        record = _unknown_record(
            metric, land, abruf_ts, ergebnis.status.value,
            "; ".join(ergebnis.errors) or "validierung fehlgeschlagen",
            rohwert=_safe(rohwert_skaliert), quelle_ts=quelle_ts)
    _append(ledger_inst, record)
    return record


def poll_batch(ledger_inst: Any, metrics: list, land: str = "de",
               **kwargs: Any) -> list:
    """SEQUENZIELL je Metrik GENAU EIN Record (reproduzierbar)."""
    ergebnisse = []
    for metric in metrics:
        ergebnisse.append(poll_once(ledger_inst, metric, land, **kwargs))
    return ergebnisse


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
        "ablauf_ts_utc": abruf_ts, "abruf_ohne_key": True,
        "zeitfenster_stunden": FENSTER_STUNDEN,
        "honesty_limits": HONESTY_LIMITS,
    }


def _append(ledger_inst: Any, record: dict[str, Any]) -> Any:
    """Ledger-Append: bei INVALID-Kette fail-closed (Exception)."""
    return ledger_inst.append(record, timestamp=_utc_now_iso())


def self_check() -> dict[str, Any]:
    """Mechanismus-Pruefung OHNE Netz und OHNE Ledger."""
    return {
        "schema": "v91.energy_charts.selfcheck.v1",
        "metriken": sorted(METRIC_SPECS),
        "fenster_stunden": FENSTER_STUNDEN,
        "beispiel_url": build_url("de", datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)),
        "netz_im_selbstcheck": False,
        "betrieb": "NICHT_GEPRUEFT",
    }


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="energy_charts_adapter",
        description="Oeffentliche Fraunhofer-ISE-Netzdaten -> EIN Ledger-Record je Abruf (KEIN Daemon)",
    )
    parser.add_argument("--self-check", action="store_true",
                        help="Mechanismus pruefen, kein Netz, kein Ledger")
    parser.add_argument("--poll", default=None, metavar="METRIK",
                        help="EINEN Abruf ausfuehren (METRIK aus METRIC_SPECS)")
    parser.add_argument("--land", default="de",
                        help="2-Buchstaben-Laendercode (Default de)")
    parser.add_argument("--ledger", default=None,
                        help="Pfad zur HashChainLedger-JSONL (nur mit --poll)")
    args = parser.parse_args(argv)

    if args.self_check:
        print(json.dumps(self_check(), sort_keys=True))
        return 0
    if args.poll is None:
        print("keine Aktion (--self-check oder --poll METRIK)", file=sys.stderr)
        return 1
    if not args.ledger:
        print("--ledger Pfad fehlt (fail-closed)", file=sys.stderr)
        return 1
    try:
        ledger_inst = ledger.HashChainLedger(args.ledger)
        record = poll_once(ledger_inst, args.poll, args.land)
    except ValueError as exc:
        print("Eingabefehler: %s" % exc, file=sys.stderr)
        return 1
    except Exception as exc:
        print("Betriebsfehler: %s" % exc, file=sys.stderr)
        return 3
    print(json.dumps(record, sort_keys=True))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
