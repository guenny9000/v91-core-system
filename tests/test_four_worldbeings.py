"""Tests fuer das V91-Modul V91-FOUR-WORLDBEINGS-MAXBEST-2.0.

Pinnen: Vier-Wesen-Struktur, Eichhoernchen als Vorbild von AGATHON
(NICHT als fuenftes Wesen), drei getrennte Ebenen (Historie, Deutung,
Wirklichkeit), Pruefstatus-Menge, Schutzrahmen, Ausgabeformat-
Reihenfolge, Quellenabschnitt und Bestandsabgleich (REUSE: kein
zweiter Monitor, kein Daemon, KEIN Betriebsclaim).
EIN DOKUMENT != EIN BETRIEB.
"""
from __future__ import annotations

import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

DOC = ROOT / "docs" / "V91-FOUR-WORLDBEINGS-MAXBEST-2.0.md"
MONITOR = ROOT / "controller" / "welt_friedens_monitor.py"


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


class FourWorldbeingsStrukturTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = DOC.read_text(encoding="utf-8")
        cls.flat = flat(cls.text)

    def test_doc_exists(self):
        self.assertTrue(DOC.exists(), "Moduldokument fehlt")

    def test_ascii_pure(self):
        for zeichen in self.text:
            self.assertTrue(ord(zeichen) < 128,
                            "Nicht-ASCII-Zeichen: " + repr(zeichen))

    def test_modulkennung(self):
        self.assertIn("V91-FOUR-WORLDBEINGS-MAXBEST-2.0", self.flat)
        self.assertIn("Version: 2.0.0", self.flat)
        self.assertIn("13. Dezember 2026", self.flat)

    def test_vier_wesen(self):
        for wesen in ("JOERMUNGANDR", "NIDHOEGGR", "HEIMDALLR", "AGATHON"):
            self.assertIn(wesen, self.flat, "Fehlt: " + wesen)

    def test_eichhoernchen_ist_kein_fuenftes_wesen(self):
        self.assertIn("kein fuenftes Wesen", self.flat)
        self.assertIn("DAS ROTE EICHHOERNCHEN", self.flat)

    def test_drei_getrennte_ebenen(self):
        for ebene in ("Historische UEberlieferung",
                      "V91-Deutung",
                      "Nachweisbare Wirklichkeit"):
            self.assertIn(ebene, self.flat, "Fehlt: " + ebene)

    def test_pruefstatus_menge(self):
        for status in ("BELEGT", "TEILWEISE BELEGT", "NICHT_GEPRUEFT",
                       "NICHT_VERFUEGBAR", "WIDERLEGT"):
            self.assertIn(status, self.flat, "Fehlt: " + status)

    def test_kernunglehren(self):
        for regel in ("UNKNOWN ist niemals PASS",
                      "CLAIM ist nicht EVIDENCE",
                      "REUSE BEFORE BUILD",
                      "REAL RESULTS > DOCUMENTATION"):
            self.assertIn(regel, self.flat, "Fehlt: " + regel)

    def test_ausgabeformat_reihenfolge(self):
        f = self.flat
        reihenfolge = ("JOERMUNGANDR - DIE WELTENSCHLANGE",
                       "NIDHOEGGR - DER WURZELDRACHE",
                       "HEIMDALLR - DER WAECHTER",
                       "AGATHON - DAS GUTE",
                       "ABSCHLUSSBILANZ")
        positionen = [f.find(x) for x in reihenfolge]
        for x in positionen:
            self.assertGreater(x, -1, "Ausgabeformat-Abschnitt fehlt")
        self.assertEqual(positionen, sorted(positionen),
                         "Ausgabeformat-Reihenfolge verletzt")

    def test_schutzrahmen(self):
        for satz in ("Keine vorsaetzliche Schaedigung von Menschen",
                     "Keine Toetungsauftraege und keine Gewaltfoerderung",
                     "Keine unberechtigten Eingriffe in fremde Systeme"):
            self.assertIn(satz, self.flat, "Fehlt: " + satz)

    def test_quellen(self):
        self.assertIn("https://www.gutenberg.org/ebooks/18947", self.flat)
        self.assertIn("https://myndir.uvic.ca/NdHgR01.html", self.flat)
        self.assertIn("Historische Einschraenkungen", self.flat)

    def test_kein_betriebsclaim(self):
        self.assertIn("behauptet nicht", self.flat)
        self.assertIn("gesonderte Arbeitsschritte", self.flat)
        self.assertIn("KEIN zweiter Monitor", self.flat)


class FourWorldbeingsReuseTest(unittest.TestCase):
    def test_bestandsmonitor_existiert(self):
        self.assertTrue(MONITOR.exists(),
                        "controller/welt_friedens_monitor.py fehlt (REUSE-Anker)")

    def test_doc_verweist_auf_bestandsmonitor(self):
        text = flat(DOC.read_text(encoding="utf-8"))
        self.assertIn("welt_friedens_monitor.py", text)


if __name__ == "__main__":
    unittest.main()
