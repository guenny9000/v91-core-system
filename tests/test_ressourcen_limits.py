#!/usr/bin/env python3
"""Tests fuer controller/ressourcen_limits.py (Issue #8-Rest: Ressourcen-Limits).

Self-contained: nur stdlib + eigene Erzeugnisse (tempfile). KEIN Zugriff
auf Dateien ausserhalb der eigenen Erzeugung (Dauerregel aus PR #525).
"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from controller.ressourcen_limits import (  # noqa: E402
    RessourcenLimits,
    RessourcenLimitsError,
    SCHEMA,
)


class FakeUhr:
    """Injizierte monotone Uhr: kein echtes Schlafen in Tests."""

    def __init__(self) -> None:
        self.wert = 0.0

    def __call__(self) -> float:
        return self.wert

    def weiter(self, sekunden: float) -> None:
        self.wert += sekunden


def schreibe(pfad: Path, inhalt: str) -> Path:
    pfad.write_text(inhalt, encoding="utf-8")
    return pfad


class GrenzvalidierungTest(unittest.TestCase):
    def test_mindestens_eine_grenze_pflicht(self):
        with self.assertRaises(RessourcenLimitsError) as ctx:
            RessourcenLimits()
        self.assertEqual(ctx.exception.kennzeichen, "FEHLER_KEINE_GRENZE")

    def test_null_und_negativ_ungueltig(self):
        for wert in (0, -1):
            with self.assertRaises(RessourcenLimitsError):
                RessourcenLimits(max_bytes=wert)

    def test_bool_float_nan_inf_ungueltig(self):
        with self.assertRaises(RessourcenLimitsError):
            RessourcenLimits(max_bytes=True)
        with self.assertRaises(RessourcenLimitsError):
            RessourcenLimits(max_zeilen=3.5)
        with self.assertRaises(RessourcenLimitsError):
            RessourcenLimits(max_eintraege=float("nan"))
        with self.assertRaises(RessourcenLimitsError):
            RessourcenLimits(max_laufzeit_s=float("inf"))

    def test_gueltige_grenzen_alle_vier(self):
        limits = RessourcenLimits(
            max_bytes=10, max_zeilen=2, max_eintraege=3, max_laufzeit_s=5
        )
        self.assertEqual(limits.max_bytes, 10)
        self.assertEqual(limits.max_zeilen, 2)
        self.assertEqual(limits.max_eintraege, 3)
        self.assertEqual(limits.max_laufzeit_s, 5)

    def test_schema_dokumentiert(self):
        self.assertEqual(SCHEMA, "v91.ressourcen_limits.v1")


class EinzelpruefungenTest(unittest.TestCase):
    def test_bytes_grenze(self):
        limits = RessourcenLimits(max_bytes=100)
        limits.pruefe_bytes(100)
        with self.assertRaises(RessourcenLimitsError) as ctx:
            limits.pruefe_bytes(101)
        self.assertEqual(ctx.exception.kennzeichen, "LIMIT_UEBERSCHRITTEN")

    def test_zeilen_grenze(self):
        limits = RessourcenLimits(max_zeilen=5)
        limits.pruefe_zeilen(5)
        with self.assertRaises(RessourcenLimitsError):
            limits.pruefe_zeilen(6)

    def test_eintraege_grenze(self):
        limits = RessourcenLimits(max_eintraege=7)
        limits.pruefe_eintraege(7)
        with self.assertRaises(RessourcenLimitsError):
            limits.pruefe_eintraege(8)

    def test_unbegrenzte_dimension_ist_noop(self):
        limits = RessourcenLimits(max_bytes=1)
        # keine max_zeilen gesetzt: riesige Zeilenzahl bleibt ok
        limits.pruefe_zeilen(10**9)

    def test_laufzeitgrenze_mit_injizierter_uhr(self):
        uhr = FakeUhr()
        limits = RessourcenLimits(max_laufzeit_s=3, uhr=uhr)
        limits.pruefe_laufzeit()
        uhr.weiter(2.9)
        limits.pruefe_laufzeit()
        uhr.weiter(0.2)
        with self.assertRaises(RessourcenLimitsError) as ctx:
            limits.pruefe_laufzeit()
        self.assertEqual(ctx.exception.kennzeichen, "LIMIT_UEBERSCHRITTEN")

    def test_laufzeit_ohne_grenze_noop(self):
        uhr = FakeUhr()
        limits = RessourcenLimits(max_zeilen=1, uhr=uhr)
        uhr.weiter(10**6)
        limits.pruefe_laufzeit()  # keine Grenze gesetzt -> kein Fehler


class LiesBegrenztTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.datei = schreibe(self.dir / "daten.txt", "a\n" * 30)

    def test_lese_ok_mit_messung(self):
        limits = RessourcenLimits(max_bytes=100, max_zeilen=40)
        inhalt, messung = limits.lies_begrenzt(self.datei)
        self.assertEqual(messung["zeilen_gelesen"], 30)
        self.assertEqual(messung["bytes_gelesen"], 60)
        self.assertEqual(inhalt, "a\n" * 30)

    def test_byte_ueberschreitung_fail_closed_kein_stilles_kuerzen(self):
        limits = RessourcenLimits(max_bytes=50)
        with self.assertRaises(RessourcenLimitsError) as ctx:
            limits.lies_begrenzt(self.datei)
        self.assertEqual(ctx.exception.kennzeichen, "LIMIT_UEBERSCHRITTEN")

    def test_zeilen_ueberschreitung_fail_closed(self):
        limits = RessourcenLimits(max_zeilen=10)
        with self.assertRaises(RessourcenLimitsError):
            limits.lies_begrenzt(self.datei)

    def test_exakte_grenze_bestanden(self):
        limits = RessourcenLimits(max_bytes=60, max_zeilen=30)
        inhalt, messung = limits.lies_begrenzt(self.datei)
        self.assertEqual(messung["bytes_gelesen"], 60)

    def test_fehlende_datei_fail_closed(self):
        limits = RessourcenLimits(max_bytes=10)
        with self.assertRaises(RessourcenLimitsError) as ctx:
            limits.lies_begrenzt(self.dir / "gibt_es_nicht.txt")
        self.assertEqual(ctx.exception.kennzeichen, "DATEI_NICHT_LESBAR")

    def test_nicht_utf8_fail_closed(self):
        binaer = self.dir / "binaer.bin"
        binaer.write_bytes(b"\xff\xfe\x00\x01")
        limits = RessourcenLimits(max_bytes=100)
        with self.assertRaises(RessourcenLimitsError) as ctx:
            limits.lies_begrenzt(binaer)
        self.assertEqual(ctx.exception.kennzeichen, "DEKODIERFEHLER")

    def test_umlaut_bytes_zaehlen_als_utf8(self):
        datei = schreibe(self.dir / "umlaut.txt", "Schöpfung\n")  # 10 + 1 = 11 B
        limits = RessourcenLimits(max_bytes=11)
        inhalt, messung = limits.lies_begrenzt(datei)
        self.assertEqual(messung["bytes_gelesen"], 11)

    def test_umlaut_ueberschreitung(self):
        datei = schreibe(self.dir / "umlaut2.txt", "Schöpfung\n" * 5)
        limits = RessourcenLimits(max_bytes=15)
        with self.assertRaises(RessourcenLimitsError):
            limits.lies_begrenzt(datei)

    def test_laufzeit_im_lesezyklus(self):
        uhr = FakeUhr()
        limits = RessourcenLimits(max_bytes=1000, max_laufzeit_s=1, uhr=uhr)
        # jede Zeile laesst die Uhr 0.05 s weiterlaufen (simuliert Langsamkeit)
        original = limits.pruefe_laufzeit

        def langsam():
            uhr.weiter(0.05)
            original()

        limits.pruefe_laufzeit = langsam  # type: ignore[method-assign]
        with self.assertRaises(RessourcenLimitsError) as ctx:
            limits.lies_begrenzt(self.datei)
        self.assertEqual(ctx.exception.kennzeichen, "LIMIT_UEBERSCHRITTEN")

    def test_leere_datei_ok(self):
        leer = schreibe(self.dir / "leer.txt", "")
        limits = RessourcenLimits(max_bytes=1, max_zeilen=1)
        inhalt, messung = limits.lies_begrenzt(leer)
        self.assertEqual(inhalt, "")
        self.assertEqual(messung["zeilen_gelesen"], 0)


class SelbstcheckTest(unittest.TestCase):
    def test_selbstcheck_leer(self):
        self.assertEqual(RessourcenLimits.selbstcheck(), [])

    def test_cli_self_check_exit_0(self):
        from controller.ressourcen_limits import main

        self.assertEqual(main(["--self-check"]), 0)

    def test_cli_text_ohne_grenze_exit_2(self):
        from controller.ressourcen_limits import main

        self.assertEqual(main(["--text", "egal.txt"]), 2)


class BegrenzungTest(unittest.TestCase):
    """Abgrenzung gegen Nachbarmodule per Modul-Docstring (Pin)."""

    def test_reuse_abgrenzung_dokumentiert(self):
        import controller.ressourcen_limits as modul

        doc = modul.__doc__ or ""
        self.assertIn("bounded_retry", doc)
        self.assertIn("resource_admission", doc)
        self.assertIn("NO_DUPLICATE", doc)
        self.assertIn("NICHT_GEPRUEFT", doc)

    def test_header_zeilen(self):
        import controller.ressourcen_limits as modul

        doc = modul.__doc__ or ""
        self.assertIn("V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)", doc)
        self.assertIn(
            "AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.",
            doc,
        )


if __name__ == "__main__":
    unittest.main()
