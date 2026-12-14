"""Tests fuer das narrative Wissensdokument V91-AGATHON-THING-IM-ZWIELICHT-EXTENDED.

Pinnen: Dokument existent und ASCII-pure, Verweis auf Leitmodul und Bestand
(Monitor, Feed-Adapter), drei getrennte Ebenen, fuenf Zeichen als Merkhilfe
(KEINE neue Status-Taxonomie), unveraenderter Pruefstatus-Kanon und
Vier-Wesen-Struktur im Leitmodul, KEIN Betriebsclaim.
EIN DOKUMENT != EIN BETRIEB.
"""
from __future__ import annotations

import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

DOC = ROOT / "docs" / "V91-AGATHON-THING-IM-ZWIELICHT-EXTENDED.md"
BASE = ROOT / "docs" / "V91-FOUR-WORLDBEINGS-MAXBEST-2.0.md"
MONITOR = ROOT / "controller" / "welt_friedens_monitor.py"
FEED = ROOT / "controller" / "feed_reader_readonly.py"


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


class ExtendedDocTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = DOC.read_text(encoding="utf-8")
        cls.flat = flat(cls.text)

    def test_doc_exists(self):
        self.assertTrue(DOC.exists(), "Extended-Dokument fehlt")

    def test_ascii_pure(self):
        for zeichen in self.text:
            self.assertTrue(ord(zeichen) < 128, "Nicht-ASCII: " + repr(zeichen))

    def test_modulkennung(self):
        self.assertIn("V91-AGATHON-THING-IM-ZWIELICHT-EXTENDED", self.flat)
        self.assertIn("Version: 1.0.0", self.flat)
        self.assertIn("14. Dezember 2026", self.flat)

    def test_erzaehlung_ist_kein_betrieb(self):
        self.assertIn("ERZAEHLUNG != VERTRAG", self.flat)
        self.assertIn("EIN DOKUMENT != EIN BETRIEB", self.flat)

    def test_bestandsabgleich_reuse(self):
        for ziel in ("V91-FOUR-WORLDBEINGS-MAXBEST-2.0.md",
                     "welt_friedens_monitor.py",
                     "feed_reader_readonly.py",
                     "PR #813",
                     "NO_DUPLICATE_SYSTEMS",
                     "REUSE BEFORE BUILD"):
            self.assertIn(ziel, self.flat, "Fehlt: " + ziel)

    def test_gestalten(self):
        for gestalt in ("RATATOSKR", "HEIMDALLR", "NIDHOEGGR",
                        "JOERMUNGANDR", "AGATHON", "DAS THING"):
            self.assertIn(gestalt, self.flat, "Fehlt: " + gestalt)

    def test_drei_getrennte_ebenen(self):
        for ebene in ("Historische UEberlieferung",
                      "V91-Deutung",
                      "Nachweisbare Wirklichkeit"):
            self.assertIn(ebene, self.flat, "Fehlt: " + ebene)

    def test_wissenshinweise(self):
        self.assertIn("keine nordische Gottheit", self.flat)
        self.assertIn("moderne V91-Deutung", self.flat)
        self.assertIn("moderne Uebertragung", self.flat)
        self.assertIn("dichterisches Bild", self.flat)

    def test_fuenf_zeichen_als_merkhilfe(self):
        for z in ("Korn", "Blatt", "Eis", "Stein", "Glut"):
            self.assertIn(z, self.flat, "Fehlt Zeichen: " + z)
        self.assertIn("Merkhilfe", self.flat)
        self.assertIn("keine neue technische Status-Taxonomie", self.flat)

    def test_pruefstatus_kanon_genannt(self):
        for s in ("BELEGT", "TEILWEISE BELEGT", "NICHT_GEPRUEFT",
                  "NICHT_VERFUEGBAR", "WIDERLEGT"):
            self.assertIn(s, self.flat, "Fehlt Pruefstatus: " + s)

    def test_kein_betriebsclaim(self):
        for satz in ("KEIN Live-Feed", "KEIN Daemon", "WIRKUNG AUSSEN UNKNOWN"):
            self.assertIn(satz, self.flat, "Fehlt: " + satz)
        self.assertIn("KEINE automatische", self.flat)

    def test_feed_adapter_bleibt_readonly(self):
        self.assertTrue(FEED.exists(), "feed_reader_readonly.py fehlt")
        feed_text = FEED.read_text(encoding="utf-8")
        self.assertIn("UNREVIEWED CANDIDATES", feed_text)
        self.assertIn("Lesezugriff", self.flat)

    def test_quellen(self):
        self.assertIn("https://www.gutenberg.org/ebooks/18947", self.flat)


class LeitmodulUnveraendertTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.flat = flat(BASE.read_text(encoding="utf-8"))

    def test_vier_wesen_und_eichhoernchen(self):
        for wesen in ("JOERMUNGANDR", "NIDHOEGGR", "HEIMDALLR", "AGATHON"):
            self.assertIn(wesen, self.flat, "Fehlt Wesen: " + wesen)
        self.assertIn("kein fuenftes Wesen", self.flat)

    def test_pruefstatus_menge_unveraendert(self):
        for s in ("BELEGT", "TEILWEISE BELEGT", "NICHT_GEPRUEFT",
                  "NICHT_VERFUEGBAR", "WIDERLEGT"):
            self.assertIn(s, self.flat, "Fehlt Pruefstatus: " + s)

    def test_kein_zweiter_monitor(self):
        self.assertIn("KEIN zweiter Monitor", self.flat)

    def test_verweis_auf_extended_edition(self):
        self.assertIn("V91-AGATHON-THING-IM-ZWIELICHT-EXTENDED.md", self.flat)

    def test_monitor_existiert(self):
        self.assertTrue(MONITOR.exists(), "welt_friedens_monitor.py fehlt")


if __name__ == "__main__":
    unittest.main()
