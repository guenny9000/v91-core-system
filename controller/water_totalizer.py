#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Wasser-Totalizer-Adapter (Issue #526; Luecke laut Bestandsabgleich
vom 01.12.2026: kein belastbarer Wasser-Volumenpfad im Bestand).

Ein duenner Adapter fuer kumulative Wasser-Zaehlerstaende auf den
bestehenden Messpfad. KEINE zweite Pipeline, KEIN zweites Ledger,
KEINE zweite Validierung (NO_DUPLICATE_SYSTEMS): Rohablesung geht
unveraendert durch RawMeasurement + SensorSpec + MeasurementPipeline
aus controller/measurement_ingest.py und
controller/measurement_pipeline.py.

Vertrag (fail-closed):
- Alle Zaehler-Angaben sind BETREIBER_ANGABEN: meter_id, messpunkt
  (Systemgrenze), einheit (L oder m3), aufloesung (kleinste
  Zaehlerstufe), minimum/maximum, quelle. Nichts davon wird geraten
  (ADAPTER != MESSTECHNIK, ANGABE != KALIBRIERUNG).
- Eine Rohablesung -> GENAU EIN Ledger-Record (VALID oder
  QUARANTINE/REJECTED mit unberuehrtem Rohpayload). Keine Imputation,
  keine Reparatur, kein stilles Verwerfen.
- Verbrauch NUR aus zwei gueltigen, zeitlich geordneten Ablesungen
  desselben Zaehlers und derselben Einheit; Zeitraum, Rohbelege,
  Aufloesung und Unsicherheit werden mitgefuehrt.
- Ruecklaufender Stand (Reset, Zaehlerwechsel, Ueberlauf) ist ein
  EREIGNIS, niemals eine negative oder positive Ersparnis: ohne
  explizites Betreiber-Ereignis bleibt der Verbrauch NICHT_GEPRUEFT;
  mit Ereignis wird KEINE Differenz ueber die Ereignisgrenze gerechnet.
- Unsicherheit einer Differenz: zwei Ablesungen tragen je bis zu
  eine Aufloesung Quantisierungsfehler -> 2 * aufloesung.
- Vor der ersten realen Ablesung bleibt Wasser UNKNOWN
  (REALRUN_UNKNOWN != REALRUN_PASS); eine einzelne Ablesung ist ein
  ZUSTAND, kein Verbrauch.

Ehrliche Grenzen (bewusst, keine Luecken):
- SCRIPTED != INSTALLIERT: dieser Adapter verbindet keinen Zaehler,
  liest kein Register und beweist keine reale Messung.
- Eine strukturiert gueltige Kalibrierreferenz ist keine Messgenauigkeit
  (REFERENCE_PRESENT != KALIBRIERT, VALID != UNABHAENGIG_VERIFIZIERT).
- Kein Daemon, kein Netz, kein Subprocess; geschrieben wird nur durch
  die vom Aufrufer uebergebene Pipeline in deren Store.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from typing import Any

from controller.measurement_ingest import (
    PreviousMeasurement,
    RawMeasurement,
    SensorSpec,
)
from controller.measurement_pipeline import MeasurementPipeline

ALLOWED_UNITS = ("L", "m3")
METRIC = "water_totalizer"
EREIGNISSE = ("ZAHLERWECHSEL", "UEBERLAUF", "RESET")

STATUS_BERECHNET = "BERECHNET"
STATUS_NICHT_GEPRUEFT = "NICHT_GEPRUEFT"
STATUS_EREIGNIS_GRENZE = "EREIGNIS_GRENZE"
STATUS_ZUSTAND_ERFASST = "ZUSTAND_ERFASST"
STATUS_VERBRAUCH_BERECHENBAR = "VERBRAUCH_BERECHENBAR"


class WaterTotalizerError(Exception):
    """Fail-closed Adapter-Fehler (Struktur-/Typverstoss)."""


def _finite(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        result = float(value)
    except (OverflowError, TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


@dataclass(frozen=True)
class WaterMeterConfig:
    """Zaehler-Angaben, alle vom Betreiber (nichts wird geraten)."""

    meter_id: str
    messpunkt: str
    einheit: str
    aufloesung: float
    minimum: float
    maximum: float
    quelle: str

    def __post_init__(self) -> None:
        for name in ("meter_id", "messpunkt", "quelle"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string (Betreiberangabe)")
        if self.einheit not in ALLOWED_UNITS:
            raise ValueError(f"einheit must be one of {ALLOWED_UNITS}")
        for name in ("aufloesung", "minimum", "maximum"):
            if _finite(getattr(self, name)) is None:
                raise ValueError(f"{name} must be a finite number (Betreiberangabe)")
        if float(self.aufloesung) <= 0:
            raise ValueError("aufloesung must be > 0 (kleinste Zaehlerstufe)")
        if float(self.minimum) < 0:
            raise ValueError("minimum must be >= 0 (kumulativer Zaehlerstand)")
        if float(self.minimum) > float(self.maximum):
            raise ValueError("minimum must not exceed maximum")


def sensor_spec(config: WaterMeterConfig) -> SensorSpec:
    """SensorSpec REUSE aus measurement_ingest (keine zweite Validierung)."""
    if not isinstance(config, WaterMeterConfig):
        raise WaterTotalizerError("config must be a WaterMeterConfig")
    return SensorSpec(
        metric=METRIC,
        unit=config.einheit,
        minimum=float(config.minimum),
        maximum=float(config.maximum),
    )


def ablesung_einreichen(
    config: WaterMeterConfig,
    pipeline: MeasurementPipeline,
    value: object,
    timestamp: str,
    calibration_ref: str | None = None,
    previous: PreviousMeasurement | None = None,
    source: str = "manual_reading",
) -> object:
    """Eine Rohablesung -> Validierung -> GENAU EIN Ledger-Record.

    Der Rueckgabewert ist das ValidationResult der wiederverwendeten
    Pipeline (VALID / QUARANTINE / REJECTED); die Persistenz passiert
    dort, nicht hier (REUSE statt Neubau).
    """
    if not isinstance(config, WaterMeterConfig):
        raise WaterTotalizerError("config must be a WaterMeterConfig")
    if not isinstance(pipeline, MeasurementPipeline):
        raise WaterTotalizerError("pipeline must be a MeasurementPipeline (REUSE)")
    measurement = RawMeasurement(
        sensor_id=config.meter_id,
        metric=METRIC,
        value=value,
        unit=config.einheit,
        timestamp=timestamp,
        source=source,
        calibration_ref=calibration_ref,
    )
    return pipeline.process(measurement, {METRIC: sensor_spec(config)}, previous)


@dataclass(frozen=True)
class Ablesung:
    """Eine bereits als VALID gemessene Ablesung (Evidenz, kein Claim)."""

    meter_id: str
    wert: float
    einheit: str
    zeitstempel_utc: str
    rohbeleg_ref: str

    def __post_init__(self) -> None:
        for name in ("meter_id", "einheit", "zeitstempel_utc", "rohbeleg_ref"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        numeric = _finite(self.wert)
        if numeric is None:
            raise ValueError("wert must be a finite number")
        if numeric < 0:
            raise ValueError("wert must be >= 0 (kumulativer Zaehlerstand)")
        if not self.zeitstempel_utc.endswith("Z"):
            raise ValueError("zeitstempel_utc must be a UTC ISO-8601 string ending in Z")


def _parse_utc(value: str) -> float:
    from datetime import datetime

    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    except ValueError as exc:
        raise WaterTotalizerError(f"zeitstempel unparsebar: {value!r}") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise WaterTotalizerError(f"zeitstempel nicht zeitzonen-bewusst: {value!r}")
    return parsed.timestamp()


def verbrauch_differenz(
    config: WaterMeterConfig,
    frueher: Ablesung,
    spaeter: Ablesung,
    ereignis: str | None = None,
) -> dict[str, Any]:
    """Verbrauch aus zwei gueltigen Ablesungen, fail-closed.

    Ruecklauf ist ein Ereignis, niemals eine Ersparnis. Mit
    dokumentiertem Ereignis wird KEINE Differenz ueber die Grenze
    gerechnet (kein positiver und kein negativer Verbrauch).
    """
    if not isinstance(config, WaterMeterConfig):
        raise WaterTotalizerError("config must be a WaterMeterConfig")
    if not isinstance(frueher, Ablesung) or not isinstance(spaeter, Ablesung):
        raise WaterTotalizerError("beide Ablesungen muessen Ablesung-Instanzen sein")
    if ereignis is not None and ereignis not in EREIGNISSE:
        raise WaterTotalizerError(f"unbekanntes Ereignis {ereignis!r}; erlaubt: {EREIGNISSE}")

    basis: dict[str, Any] = {
        "meter_id": config.meter_id,
        "messpunkt": config.messpunkt,
        "einheit": config.einheit,
        "quelle": config.quelle,
        "aufloesung": float(config.aufloesung),
    }
    rohbelege = {
        "frueher": {
            "wert": float(frueher.wert),
            "zeitstempel_utc": frueher.zeitstempel_utc,
            "rohbeleg_ref": frueher.rohbeleg_ref,
        },
        "spaeter": {
            "wert": float(spaeter.wert),
            "zeitstempel_utc": spaeter.zeitstempel_utc,
            "rohbeleg_ref": spaeter.rohbeleg_ref,
        },
    }

    if frueher.meter_id != config.meter_id or spaeter.meter_id != config.meter_id:
        return {
            **basis,
            "status": STATUS_NICHT_GEPRUEFT,
            "flags": ["FALSCHER_ZAEHLER"],
            "grund": "Ablesungen muessen vom selben Zaehler stammen",
            "rohbelege": rohbelege,
        }
    if frueher.einheit != config.einheit or spaeter.einheit != config.einheit:
        return {
            **basis,
            "status": STATUS_NICHT_GEPRUEFT,
            "flags": ["EINHEITS_ABWEICHUNG"],
            "grund": "Ablesungseinheit weicht von der Zaehlerkonfiguration ab",
            "rohbelege": rohbelege,
        }
    if _parse_utc(spaeter.zeitstempel_utc) <= _parse_utc(frueher.zeitstempel_utc):
        return {
            **basis,
            "status": STATUS_NICHT_GEPRUEFT,
            "flags": ["ZEITORDNUNG_VERLETZT"],
            "grund": "spaeter.zeitstempel_utc muss echt nach frueher.zeitstempel_utc liegen",
            "rohbelege": rohbelege,
        }

    if ereignis is not None:
        return {
            **basis,
            "status": STATUS_EREIGNIS_GRENZE,
            "ereignis": ereignis,
            "flags": [],
            "grund": (
                "Ereignisgrenze dokumentiert; keine Differenz ueber die "
                "Ereignisgrenze gerechnet (weder positiv noch negativ)"
            ),
            "rohbelege": rohbelege,
        }

    diff = float(spaeter.wert) - float(frueher.wert)
    if diff < 0:
        return {
            **basis,
            "status": STATUS_NICHT_GEPRUEFT,
            "flags": ["ZAEHLERSTAND_RUECKLAUFIG"],
            "grund": (
                "Ruecklaufender Stand ohne dokumentiertes Ereignis; "
                "KEINE negative Ersparnis, Ereignis (Wechsel/Ueberlauf/Reset) "
                "vom Betreiber dokumentieren"
            ),
            "rohbelege": rohbelege,
        }
    return {
        **basis,
        "status": STATUS_BERECHNET,
        "flags": [],
        "verbrauch": round(diff, 6),
        "zeitraum": {"von": frueher.zeitstempel_utc, "bis": spaeter.zeitstempel_utc},
        "unsicherheit_absolut": round(2.0 * float(config.aufloesung), 6),
        "rohbelege": rohbelege,
    }


def wasser_status(ablesungen: list[Ablesung]) -> dict[str, Any]:
    """Ehrlicher Wasser-Status (Andockpunkt fuer Teil D / daily_report).

    Vor der ersten realen Ablesung bleibt Wasser UNKNOWN; eine einzelne
    Ablesung ist ein ZUSTAND, kein Verbrauch (REALRUN_UNKNOWN != REALRUN_PASS).
    """
    if not isinstance(ablesungen, list):
        raise WaterTotalizerError("ablesungen must be a list of Ablesung")
    for ablesung in ablesungen:
        if not isinstance(ablesung, Ablesung):
            raise WaterTotalizerError("ablesungen must only contain Ablesung instances")
    if not ablesungen:
        return {
            "status": STATUS_NICHT_GEPRUEFT,
            "grund": "KEINE_REALE_ABLESUNG",
            "wasser": "UNKNOWN",
        }
    if len(ablesungen) == 1:
        return {
            "status": STATUS_ZUSTAND_ERFASST,
            "grund": "EINE_ABLESUNG_IST_ZUSTAND_KEIN_VERBRAUCH",
            "zaehlerstand": float(ablesungen[0].wert),
            "einheit": ablesungen[0].einheit,
        }
    return {
        "status": STATUS_VERBRAUCH_BERECHENBAR,
        "grund": "ZWEI_ODER_MEHR_ABLESUNGEN_VERFUEGBAR",
        "hinweis": "verbrauch_differenz(config, frueher, spaeter) aufrufen",
    }


def _selbstcheck() -> int:
    """CLI-Selbstcheck NUR mit SYNTHETIC_TEST_DATA (keine Dateien, kein Netz)."""
    config = WaterMeterConfig(
        meter_id="SYNTHETIC_TEST_DATA-meter",
        messpunkt="SYNTHETIC_TEST_DATA-messpunkt",
        einheit="L",
        aufloesung=0.5,
        minimum=0.0,
        maximum=1_000_000.0,
        quelle="SYNTHETIC_TEST_DATA",
    )
    frueher = Ablesung(
        meter_id=config.meter_id,
        wert=100.0,
        einheit="L",
        zeitstempel_utc="2026-12-02T10:00:00Z",
        rohbeleg_ref="SYNTHETIC_TEST_DATA-1",
    )
    spaeter = Ablesung(
        meter_id=config.meter_id,
        wert=130.0,
        einheit="L",
        zeitstempel_utc="2026-12-02T22:00:00Z",
        rohbeleg_ref="SYNTHETIC_TEST_DATA-2",
    )
    ergebnis = verbrauch_differenz(config, frueher, spaeter)
    assert ergebnis["status"] == STATUS_BERECHNET, ergebnis
    assert ergebnis["verbrauch"] == 30.0, ergebnis
    assert ergebnis["unsicherheit_absolut"] == 1.0, ergebnis
    rueck = verbrauch_differenz(config, spaeter, frueher)
    assert rueck["status"] == STATUS_NICHT_GEPRUEFT, rueck
    assert "ZEITORDNUNG_VERLETZT" in rueck["flags"], rueck
    zurueck = Ablesung(
        meter_id=config.meter_id,
        wert=95.0,
        einheit="L",
        zeitstempel_utc="2026-12-03T10:00:00Z",
        rohbeleg_ref="SYNTHETIC_TEST_DATA-3",
    )
    ruecklauf = verbrauch_differenz(config, spaeter, zurueck)
    assert ruecklauf["status"] == STATUS_NICHT_GEPRUEFT, ruecklauf
    assert "ZAEHLERSTAND_RUECKLAUFIG" in ruecklauf["flags"], ruecklauf
    assert "verbrauch" not in ruecklauf, ruecklauf
    ereignis_fall = verbrauch_differenz(config, spaeter, zurueck, ereignis="ZAHLERWECHSEL")
    assert ereignis_fall["status"] == STATUS_EREIGNIS_GRENZE, ereignis_fall
    assert "verbrauch" not in ereignis_fall, ereignis_fall
    print(
        json.dumps(
            {
                "mechanism": "getestet",
                "reale_messreihe": "NICHT_GEPRUEFT",
                "synthetic": "SYNTHETIC_TEST_DATA",
                "befund": "SELFCHECK_OK",
            },
            sort_keys=True,
        )
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Wasser-Totalizer-Adapter (Issue #526). Ablesungen laufen ueber "
            "die wiederverwendete MeasurementPipeline; dieser CLI bietet nur "
            "den Selbstcheck, keine Erfassung."
        )
    )
    parser.add_argument(
        "--self-check",
        action="store_true",
        help="Selbstcheck mit SYNTHETIC_TEST_DATA (kein Netz, keine Dateien).",
    )
    args = parser.parse_args(argv)
    if args.self_check:
        try:
            return _selbstcheck()
        except (AssertionError, WaterTotalizerError, ValueError):
            return 1
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
