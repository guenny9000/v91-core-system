#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
WHO-GHO-Bruecke: verbindet controller/who_stats_adapter.py mit der
ECHTEN oeffentlichen WHO-GHO-API (ghoapi.azureedge.net). Der Adapter
definiert den Vertrag (poll_once: EIN Abruf -> EIN Ledger-Record,
VALID oder UNKNOWN, nie still verworfen); ihm fehlte der reale
Abrufweg (url_builder + Antwortformat-Mapping), der laut Adapter-
Doku Betreiber-Aufgabe war. Diese Bruecke liefert genau diesen Weg
als geprueften Code (SCRIPTED != RUNNING, kein Daemon).

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/who_stats_adapter.py bleibt ALLEINVERBINDLICH fuer
  Validierung (measurement_ingest), Record-Form und Ledger-Append;
  diese Bruecke liefert NUR url_builder + GHO-Antwort-Transformation
  und delegiert an poll_once (KEINE zweite Prueflogik, KEIN
  zweiter Sensor-Spec, KEIN eigenes Ledger).
- who_stats_adapter.real_fetch bleibt der echte Netz-Abruf; die
  Bruecke injiziert ihn (Tests: Stub, KEIN Netz im Kern).

Transformationsregeln (BEWEISGRENZEN, deterministisch):
- Je Metrik genau EIN GHO-Indikator (GHO_INDICATORS, geschlossen).
- Gewaehlt wird die juengste Jahrgang-Reihe (max TimeDim) mit
  Dim1 == SEX_BTSX (beide Geschlechter); andere Dim1-Werte werden
  NICHT gemischt (KEINE_STUMME_KORREKTUR).
- NumericValue muss endliche Zahl sein; sonst bleibt der Wert
  weg -> der Adapter erzeugt ehrlich UNKNOWN (wert: null, NIE 0).
- Als quelle_ts gilt TimeDimensionEnd des gewaehlten Satzes
  (Jahresend-Stempel des Katalogwerts, NICHT Abrufzeit).
- Mehrere unterschiedliche SpatialDim in EINER Antwort = mehrdeutig
  -> leere values (fail-closed, kein Raten).

Ehrliche Grenzen (bindend):
- KATALOG != SENSOR, JAHRWERT != LIVE: GHO-Werte sind gerundete,
  laengst veroeffentlichte Katalogwerte; ABRUF == MOMENTAUFNAHME.
- SEX_BTSX-Auswahl ist BEIDE-GESCHLECHTER-Konvention, keine
  Messauswahl; geschlechts- oder jahrgangsfeinere Auswertung
  bleibt bewusst draussen (ein Ziel pro Werk).
- Die Bruecke startet NICHT von selbst: kein Daemon, kein
  Scheduler (Betriebstab = Betreiber/Host).
- OFFENER_ABRUF: GHO ist oeffentlich; ein Abruf ohne Key wird im
  Record ausgewiesen (abruf_ohne_key, Vertragsfeld des Adapters).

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
from typing import Any, Callable, Optional

_SCRIPT_DIR = str(pathlib.Path(__file__).resolve().parent)
while _SCRIPT_DIR in sys.path:
    sys.path.remove(_SCRIPT_DIR)
_ROOT = str(pathlib.Path(__file__).resolve().parents[1])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from controller import ledger  # REUSE: HashChainLedger
from controller import who_stats_adapter  # REUSE: Vertrag + poll_once

EXIT_OK = 0
EXIT_USAGE = 1
EXIT_IO = 3

# Geschlossene Metrik->Indikator-Zuordnung (BEWEISGRENZE, keine
# freie Namenswahl; neue Metriken brauchen einen eigenen PR).
GHO_INDICATORS = {
    "lebenserwartung_jahre": "WHOSIS_000001",
}

GHO_BASE_URL = "https://ghoapi.azureedge.net/api/"
SEX_BEIDE = "SEX_BTSX"


def url_builder(metric: str, region: str) -> str:
    """Baut die GHO-URL: EIN Indikator, EIN Land, OData-Filter."""
    if metric not in GHO_INDICATORS:
        raise ValueError("kein GHO-Indikator fuer Metrik: %r" % metric)
    region = (region or "").strip()
    if len(region) != 3 or not region.isalpha() or not region.isascii():
        raise ValueError("region muss ISO-3166-1-Alpha-3 sein: %r" % region)
    region = region.upper()
    # OData-Filter MUSS percent-encoded sein: urllib lehnt URLs mit
    # Leerzeichen ab (echter Betriebsbefund 30.11.2026), curl kaschiert
    # das durch implizite Kodierung. encoding: Leerzeichen %20,
    # Hochkommata %27 (gegen Azure-GHO per Echtabruf verifiziert).
    filter_ausdruck = "SpatialDim eq '" + region + "'"
    return (GHO_BASE_URL + GHO_INDICATORS[metric]
            + "?$filter=" + urllib.parse.quote(filter_ausdruck, safe=""))


def transform_gho_response(text: str, metric: str) -> dict[str, Any]:
    """GHO-Rohantwort -> Adapter-Vertragsformat {'values': {...}}.

    Fail-closed: unlesbar/leer/mehrdeutig -> {'values': {}}; der
    Adapter schreibt dann einen ehrlichen UNKNOWN-Record (KEIN
    Raten, KEINE 0-Ersetzung).
    """
    if metric not in GHO_INDICATORS:
        raise ValueError("kein GHO-Indikator fuer Metrik: %r" % metric)
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return {"values": {}}
    if not isinstance(data, dict) or not isinstance(data.get("value"), list):
        return {"values": {}}
    saetze = [s for s in data["value"] if isinstance(s, dict)]
    regionen = {s.get("SpatialDim") for s in saetze if s.get("SpatialDim")}
    if len(regionen) > 1:
        return {"values": {}}
    kandidaten = [
        s for s in saetze
        if s.get("Dim1") == SEX_BEIDE
        and isinstance(s.get("TimeDim"), int)
        and isinstance(s.get("NumericValue"), (int, float))
        and math.isfinite(s["NumericValue"])
    ]
    if not kandidaten:
        return {"values": {}}
    juengster = max(kandidaten, key=lambda s: s["TimeDim"])
    as_of = juengster.get("TimeDimensionEnd")
    # Adapter-Vertrag: parse_who_payload liefert NUR das values-dict,
    # 'as_of' liegt deshalb INNERHALB von values (Vertrag des Adapters).
    werte: dict[str, Any] = {metric: juengster["NumericValue"]}
    if isinstance(as_of, str):
        werte["as_of"] = as_of
    return {"values": werte}


def poll_gho(ledger_inst: Any, metric: str, region: str,
             fetch: Optional[Callable[..., str]] = None) -> dict[str, Any]:
    """EIN ECHTER GHO-Abruf -> EIN Ledger-Record via poll_once.

    fetch=None nutzt den realen Netz-Abruf des Adapters (nur fuer
    den Betrieb; Tests injizieren einen Stub, KEIN_NETZ_IM_KERN).
    """
    real = fetch if fetch is not None else who_stats_adapter.real_fetch

    def _bridge_fetch(url: str, *args: Any, **kwargs: Any) -> str:
        rohtext = real(url, *args, **kwargs) if args or kwargs else real(url)
        return json.dumps(transform_gho_response(rohtext, metric))

    return who_stats_adapter.poll_once(
        ledger_inst, metric, region,
        fetch=_bridge_fetch,
        url_builder=url_builder,
        require_api_key=False,
    )


def self_check() -> dict[str, Any]:
    """Mechanismus-Pruefung OHNE Netz: Zuordnung + URL-Form."""
    return {
        "schema": "v91.who_gho_bridge.selfcheck.v1",
        "metriken": sorted(GHO_INDICATORS),
        "beispiel_url": url_builder("lebenserwartung_jahre", "DEU"),
        "sex_auswahl": SEX_BEIDE,
        "netz_im_selbstcheck": False,
        "betrieb": "NICHT_GEPRUEFT",
    }


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="who_gho_bridge",
        description="Echte WHO-GHO-Bruecke fuer who_stats_adapter (KEIN Daemon)",
    )
    parser.add_argument("--self-check", action="store_true",
                        help="Zuordnung/URL pruefen, kein Netz, kein Ledger")
    parser.add_argument("--poll", default=None, metavar="METRIK",
                        help="EIN echten Abruf ausfuehren (METRIK aus GHO_INDICATORS)")
    parser.add_argument("--region", default="DEU",
                        help="ISO-3166-1-Alpha-3-Laendercode (Default DEU)")
    parser.add_argument("--ledger", default=None,
                        help="Pfad zur HashChainLedger-JSONL (nur mit --poll)")
    args = parser.parse_args(argv)

    if args.self_check:
        print(json.dumps(self_check(), sort_keys=True))
        return EXIT_OK
    if args.poll is None:
        print("keine Aktion (--self-check oder --poll METRIK)", file=sys.stderr)
        return EXIT_USAGE
    if not args.ledger:
        print("--ledger Pfad fehlt (fail-closed)", file=sys.stderr)
        return EXIT_USAGE
    try:
        ledger_inst = ledger.HashChainLedger(args.ledger)
        record = poll_gho(ledger_inst, args.poll, args.region)
    except ValueError as exc:
        print("Eingabefehler: %s" % exc, file=sys.stderr)
        return EXIT_USAGE
    except Exception as exc:  # Ledger/Kette/IO: fail-closed sichtbar
        print("Betriebsfehler: %s" % exc, file=sys.stderr)
        return EXIT_IO
    print(json.dumps(record, sort_keys=True))
    return EXIT_OK


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
