#!/usr/bin/env python3
"""Tests fuer controller/water_totalizer.py (Issue #526, Luecke laut
Bestandsabgleich 01.12.2026: kein belastbarer Wasser-Volumenpfad).

Alle Werte sind SYNTHETIC_TEST_DATA; KEINE reale Messung, KEINE
Datenfiktion. Dateien nur in tempfile (Dauerregel: Tests duerfen
NIEMALS Dateien ausserhalb tempfile/eigene Erzeugung nutzen).
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from controller.measurement_ingest import (
    MeasurementStatus,
    PreviousMeasurement,
    RawMeasurement,
)
from controller.measurement_pipeline import MeasurementPipeline
from controller.measurement_store import MeasurementStore
from controller.water_totalizer import (
    Ablesung,
    EREIGNISSE,
    STATUS_BERECHNET,
    STATUS_EREIGNIS_GRENZE,
    STATUS_NICHT_GEPRUEFT,
    STATUS_VERBRAUCH_BERECHENBAR,
    STATUS_ZUSTAND_ERFASST,
    WaterMeterConfig,
    WaterTotalizerError,
    ablesung_einreichen,
    main,
    sensor_spec,
    verbrauch_differenz,
    wasser_status,
)

KEY = b"0123456789abcdef0123456789abcdef"  # 32 Bytes, NUR Test-Schluessel


def config() -> WaterMeterConfig:
    return WaterMeterConfig(
        meter_id="SYNTHETIC_TEST_DATA-meter-1",
        messpunkt="SYNTHETIC_TEST_DATA-zisterne-alsfeld",
        einheit="L",
        aufloesung=0.5,
        minimum=0.0,
        maximum=1_000_000.0,
        quelle="SYNTHETIC_TEST_DATA-betreiberangabe",
    )


def ablesung(wert: float, ts: str, meter: str | None = None, einheit: str = "L") -> Ablesung:
    return Ablesung(
        meter_id=meter or "SYNTHETIC_TEST_DATA-meter-1",
        wert=wert,
        einheit=einheit,
        zeitstempel_utc=ts,
        rohbeleg_ref=f"SYNTHETIC_TEST_DATA-beleg-{wert}",
    )


class AdapterTestBase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "store.jsonl"
        self.store = MeasurementStore(self.path, key=KEY)
        self.pipeline = MeasurementPipeline(self.store)
        self.config = config()

    def entries(self) -> list[dict]:
        return [
            json.loads(line)
            for line in self.path.read_text(encoding="utf-8").splitlines()
            if line
        ]


class AblesungPipelineTest(AdapterTestBase):
    def test_gueltige_ablesung_valid_und_genau_ein_ledger_record(self):
        result = ablesung_einreichen(
            self.config, self.pipeline, 1234.5, "2026-12-02T10:00:00Z"
        )
        self.assertIs(result.status, MeasurementStatus.VALID)
        entries = self.entries()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["record_type"], "MEASUREMENT_VALID")
        self.assertEqual(entries[0]["normalized_value"], 1234.5)
        self.assertEqual(entries[0]["sensor_id"], self.config.meter_id)
        self.assertTrue(self.pipeline.verify_ledger())

    def test_einheitenfehler_quarantine_ueber_reuse_pipeline(self):
        # Falsche Einheit direkt durch die wiederverwendete Pipeline:
        # SensorSpec-Unit-Check schlaegt an, Rohpayload bleibt erhalten.
        measurement = RawMeasurement(
            sensor_id=self.config.meter_id,
            metric="water_totalizer",
            value=100.0,
            unit="m3",
            timestamp="2026-12-02T10:00:00Z",
            source="SYNTHETIC_TEST_DATA",
        )
        result = self.pipeline.process(
            measurement, {"water_totalizer": sensor_spec(self.config)}
        )
        self.assertIs(result.status, MeasurementStatus.QUARANTINE)
        entries = self.entries()
        self.assertEqual(entries[0]["record_type"], "MEASUREMENT_QUARANTINE")
        self.assertIn("unit mismatch", entries[0]["reason"])

    def test_bool_wird_rejected(self):
        result = ablesung_einreichen(
            self.config, self.pipeline, True, "2026-12-02T10:00:00Z"
        )
        self.assertIs(result.status, MeasurementStatus.REJECTED)
        self.assertEqual(self.entries()[0]["record_type"], "MEASUREMENT_QUARANTINE")

    def test_nan_wird_quarantine(self):
        result = ablesung_einreichen(
            self.config, self.pipeline, float("nan"), "2026-12-02T10:00:00Z"
        )
        self.assertIs(result.status, MeasurementStatus.QUARANTINE)

    def test_inf_wird_quarantine(self):
        result = ablesung_einreichen(
            self.config, self.pipeline, float("inf"), "2026-12-02T10:00:00Z"
        )
        self.assertIs(result.status, MeasurementStatus.QUARANTINE)

    def test_ausserhalb_grenzen_quarantine(self):
        result = ablesung_einreichen(
            self.config, self.pipeline, 2_000_000.0, "2026-12-02T10:00:00Z"
        )
        self.assertIs(result.status, MeasurementStatus.QUARANTINE)

    def test_zeitruecklauf_gegen_vorablesung_quarantine(self):
        first = ablesung_einreichen(
            self.config, self.pipeline, 1000.0, "2026-12-02T10:00:00Z"
        )
        self.assertIs(first.status, MeasurementStatus.VALID)
        previous = PreviousMeasurement(value=1000.0, timestamp="2026-12-02T10:00:00Z")
        second = ablesung_einreichen(
            self.config,
            self.pipeline,
            1100.0,
            "2026-12-02T09:00:00Z",
            previous=previous,
        )
        self.assertIs(second.status, MeasurementStatus.QUARANTINE)
        self.assertTrue(any("not later" in e for e in second.errors))

    def test_fehlende_kalibrierreferenz_valid_mit_warning(self):
        result = ablesung_einreichen(
            self.config, self.pipeline, 1000.0, "2026-12-02T10:00:00Z"
        )
        self.assertIs(result.status, MeasurementStatus.VALID)
        self.assertEqual(result.calibration_status, "MISSING_REFERENCE")
        self.assertTrue(any("calibration" in w for w in result.warnings))

    def test_kalibrierreferenz_vorhanden_struktur_nicht_guete(self):
        result = ablesung_einreichen(
            self.config,
            self.pipeline,
            1000.0,
            "2026-12-02T10:00:00Z",
            calibration_ref="SYNTHETIC_TEST_DATA-kalibrierbeleg",
        )
        self.assertIs(result.status, MeasurementStatus.VALID)
        self.assertEqual(result.calibration_status, "REFERENCE_PRESENT_NOT_VERIFIED")

    def test_quarantine_wiederaufnahme_append_only(self):
        # 1) ungueltige Ablesung -> QUARANTINE-Record bleibt liegen
        bad = ablesung_einreichen(
            self.config, self.pipeline, -5.0, "2026-12-02T10:00:00Z"
        )
        self.assertIs(bad.status, MeasurementStatus.QUARANTINE)
        # 2) korrigierte Ablesung -> VALID; Quarantine NICHT geloescht
        good = ablesung_einreichen(
            self.config, self.pipeline, 500.0, "2026-12-02T10:05:00Z"
        )
        self.assertIs(good.status, MeasurementStatus.VALID)
        entries = self.entries()
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0]["record_type"], "MEASUREMENT_QUARANTINE")
        self.assertEqual(entries[1]["record_type"], "MEASUREMENT_VALID")
        self.assertTrue(self.pipeline.verify_ledger())

    def test_ablesung_einreichen_typfehler(self):
        with self.assertRaises(WaterTotalizerError):
            ablesung_einreichen("keine-config", self.pipeline, 1.0, "2026-12-02T10:00:00Z")
        with self.assertRaises(WaterTotalizerError):
            ablesung_einreichen(self.config, "keine-pipeline", 1.0, "2026-12-02T10:00:00Z")


class VerbrauchDifferenzTest(AdapterTestBase):
    def test_verbrauch_berechnet_mit_unsicherheit(self):
        frueher = ablesung(100.0, "2026-12-02T10:00:00Z")
        spaeter = ablesung(130.0, "2026-12-02T22:00:00Z")
        r = verbrauch_differenz(self.config, frueher, spaeter)
        self.assertEqual(r["status"], STATUS_BERECHNET)
        self.assertEqual(r["verbrauch"], 30.0)
        self.assertEqual(r["unsicherheit_absolut"], 1.0)  # 2 * aufloesung 0.5
        self.assertEqual(r["zeitraum"]["von"], "2026-12-02T10:00:00Z")
        self.assertEqual(r["zeitraum"]["bis"], "2026-12-02T22:00:00Z")
        self.assertEqual(r["rohbelege"]["frueher"]["rohbeleg_ref"], frueher.rohbeleg_ref)

    def test_null_verbrauch_ist_messergebnis(self):
        frueher = ablesung(100.0, "2026-12-02T10:00:00Z")
        spaeter = ablesung(100.0, "2026-12-02T22:00:00Z")
        r = verbrauch_differenz(self.config, frueher, spaeter)
        self.assertEqual(r["status"], STATUS_BERECHNET)
        self.assertEqual(r["verbrauch"], 0.0)

    def test_falscher_zaehler_nicht_geprueft(self):
        frueher = ablesung(100.0, "2026-12-02T10:00:00Z", meter="SYNTHETIC_TEST_DATA-andrer")
        spaeter = ablesung(130.0, "2026-12-02T22:00:00Z")
        r = verbrauch_differenz(self.config, frueher, spaeter)
        self.assertEqual(r["status"], STATUS_NICHT_GEPRUEFT)
        self.assertIn("FALSCHER_ZAEHLER", r["flags"])
        self.assertNotIn("verbrauch", r)

    def test_einheitsabweichung_nicht_geprueft(self):
        frueher = ablesung(100.0, "2026-12-02T10:00:00Z", einheit="m3")
        spaeter = ablesung(130.0, "2026-12-02T22:00:00Z")
        r = verbrauch_differenz(self.config, frueher, spaeter)
        self.assertEqual(r["status"], STATUS_NICHT_GEPRUEFT)
        self.assertIn("EINHEITS_ABWEICHUNG", r["flags"])
        self.assertNotIn("verbrauch", r)

    def test_zeitordnung_verletzt_nicht_geprueft(self):
        frueher = ablesung(100.0, "2026-12-02T22:00:00Z")
        spaeter = ablesung(130.0, "2026-12-02T10:00:00Z")
        r = verbrauch_differenz(self.config, frueher, spaeter)
        self.assertEqual(r["status"], STATUS_NICHT_GEPRUEFT)
        self.assertIn("ZEITORDNUNG_VERLETZT", r["flags"])

    def test_gleicher_zeitpunkt_nicht_geprueft(self):
        frueher = ablesung(100.0, "2026-12-02T10:00:00Z")
        spaeter = ablesung(130.0, "2026-12-02T10:00:00Z")
        r = verbrauch_differenz(self.config, frueher, spaeter)
        self.assertEqual(r["status"], STATUS_NICHT_GEPRUEFT)
        self.assertIn("ZEITORDNUNG_VERLETZT", r["flags"])

    def test_ruecklauf_ohne_ereignis_keine_negative_ersparnis(self):
        frueher = ablesung(130.0, "2026-12-02T10:00:00Z")
        spaeter = ablesung(95.0, "2026-12-02T22:00:00Z")
        r = verbrauch_differenz(self.config, frueher, spaeter)
        self.assertEqual(r["status"], STATUS_NICHT_GEPRUEFT)
        self.assertIn("ZAEHLERSTAND_RUECKLAUFIG", r["flags"])
        self.assertNotIn("verbrauch", r)

    def test_ruecklauf_mit_ereignis_grenze_ohne_differenz(self):
        frueher = ablesung(130.0, "2026-12-02T10:00:00Z")
        spaeter = ablesung(95.0, "2026-12-02T22:00:00Z")
        for ereignis in EREIGNISSE:
            r = verbrauch_differenz(self.config, frueher, spaeter, ereignis=ereignis)
            self.assertEqual(r["status"], STATUS_EREIGNIS_GRENZE)
            self.assertEqual(r["ereignis"], ereignis)
            self.assertNotIn("verbrauch", r)

    def test_ereignis_auch_bei_steigendem_stand_grenze(self):
        # Ein dokumentiertes Ereignis zwischen zwei Ablesungen blockt die
        # Differenz IMMER, auch wenn der Stand gestiegen ist.
        frueher = ablesung(100.0, "2026-12-02T10:00:00Z")
        spaeter = ablesung(130.0, "2026-12-02T22:00:00Z")
        r = verbrauch_differenz(self.config, frueher, spaeter, ereignis="ZAHLERWECHSEL")
        self.assertEqual(r["status"], STATUS_EREIGNIS_GRENZE)
        self.assertNotIn("verbrauch", r)

    def test_unbekanntes_ereignis_fail_closed(self):
        frueher = ablesung(100.0, "2026-12-02T10:00:00Z")
        spaeter = ablesung(130.0, "2026-12-02T22:00:00Z")
        with self.assertRaises(WaterTotalizerError):
            verbrauch_differenz(self.config, frueher, spaeter, ereignis="PHANTOM")


class WasserStatusTest(AdapterTestBase):
    def test_keine_ablesung_unknown(self):
        r = wasser_status([])
        self.assertEqual(r["status"], STATUS_NICHT_GEPRUEFT)
        self.assertEqual(r["grund"], "KEINE_REALE_ABLESUNG")
        self.assertEqual(r["wasser"], "UNKNOWN")

    def test_eine_ablesung_zustand_nicht_verbrauch(self):
        r = wasser_status([ablesung(1000.0, "2026-12-02T10:00:00Z")])
        self.assertEqual(r["status"], STATUS_ZUSTAND_ERFASST)
        self.assertNotIn("verbrauch", r)

    def test_zwei_ablesungen_berechenbar(self):
        r = wasser_status(
            [
                ablesung(1000.0, "2026-12-02T10:00:00Z"),
                ablesung(1100.0, "2026-12-02T22:00:00Z"),
            ]
        )
        self.assertEqual(r["status"], STATUS_VERBRAUCH_BERECHENBAR)

    def test_falscher_typ_fail_closed(self):
        with self.assertRaises(WaterTotalizerError):
            wasser_status(["keine-ablesung"])


class ConfigUndAblesungValidierungTest(unittest.TestCase):
    def test_config_fehler_fail_closed(self):
        basis = dict(
            meter_id="m1",
            messpunkt="zisterne",
            einheit="L",
            aufloesung=0.5,
            minimum=0.0,
            maximum=100.0,
            quelle="betreiber",
        )
        with self.assertRaises(ValueError):
            WaterMeterConfig(**{**basis, "meter_id": "  "})
        with self.assertRaises(ValueError):
            WaterMeterConfig(**{**basis, "einheit": "gallons"})
        with self.assertRaises(ValueError):
            WaterMeterConfig(**{**basis, "aufloesung": 0.0})
        with self.assertRaises(ValueError):
            WaterMeterConfig(**{**basis, "aufloesung": float("nan")})
        with self.assertRaises(ValueError):
            WaterMeterConfig(**{**basis, "minimum": -1.0})
        with self.assertRaises(ValueError):
            WaterMeterConfig(**{**basis, "minimum": 200.0})
        with self.assertRaises(ValueError):
            WaterMeterConfig(**{**basis, "quelle": ""})
        with self.assertRaises(ValueError):
            WaterMeterConfig(**{**basis, "aufloesung": True})

    def test_ablesung_fehler_fail_closed(self):
        with self.assertRaises(ValueError):
            Ablesung(meter_id="", wert=1.0, einheit="L",
                     zeitstempel_utc="2026-12-02T10:00:00Z", rohbeleg_ref="r")
        with self.assertRaises(ValueError):
            Ablesung(meter_id="m", wert=-1.0, einheit="L",
                     zeitstempel_utc="2026-12-02T10:00:00Z", rohbeleg_ref="r")
        with self.assertRaises(ValueError):
            Ablesung(meter_id="m", wert=float("inf"), einheit="L",
                     zeitstempel_utc="2026-12-02T10:00:00Z", rohbeleg_ref="r")
        with self.assertRaises(ValueError):
            Ablesung(meter_id="m", wert=1.0, einheit="L",
                     zeitstempel_utc="2026-12-02T10:00:00", rohbeleg_ref="r")
        with self.assertRaises(ValueError):
            Ablesung(meter_id="m", wert=1.0, einheit="L",
                     zeitstempel_utc="2026-12-02T10:00:00Z", rohbeleg_ref="")

    def test_m3_einheit_erlaubt(self):
        cfg = WaterMeterConfig(
            meter_id="m2", messpunkt="brunnen", einheit="m3",
            aufloesung=0.001, minimum=0.0, maximum=10000.0, quelle="betreiber",
        )
        frueher = ablesung(10.0, "2026-12-02T10:00:00Z", meter="m2", einheit="m3")
        spaeter = ablesung(10.5, "2026-12-02T22:00:00Z", meter="m2", einheit="m3")
        r = verbrauch_differenz(cfg, frueher, spaeter)
        self.assertEqual(r["status"], STATUS_BERECHNET)
        self.assertEqual(r["verbrauch"], 0.5)
        self.assertEqual(r["unsicherheit_absolut"], 0.002)


class SelbstcheckTest(unittest.TestCase):
    def test_self_check_exit_0(self):
        self.assertEqual(main(["--self-check"]), 0)

    def test_ohne_argument_exit_2(self):
        self.assertEqual(main([]), 2)


if __name__ == "__main__":
    unittest.main()
