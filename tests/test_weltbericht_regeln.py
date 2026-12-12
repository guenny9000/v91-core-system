"""
Tests fuer docs/V91-WELTBERICHT-REGELN.md (pinnend).
Verriegelt: drei Gewinntypen, Fuenf-Stufen-Bewertung mit
Zuordnung zum MAX-BEST-2.0-Pruefstatus, SZENARIO != ERREICHT,
KEIN_FIKTIVER_NACHWEIS, kleine Loesungen, Fortschrittsgrundsatz,
NO_DUPLICATE (Anzeige, kein zweites Bewertungssystem),
ASCII-pure, < 8 KiB.
"""
from __future__ import annotations

import pathlib
import re
import unittest

DOC = pathlib.Path(__file__).resolve().parents[1] / "docs" / "V91-WELTBERICHT-REGELN.md"


def _flat(text):
    return re.sub(r"\s+", " ", text)


class WeltberichtRegelnTest(unittest.TestCase):
    def setUp(self):
        self.text = DOC.read_text(encoding="utf-8")
        self.flat = _flat(self.text)

    def test_datei_und_schema(self):
        self.assertIn("V91-WELTBERICHT.v1", self.text)
        for kopf in ("## 1.", "## 2.", "## 3.", "## 4.", "## 5.", "## 6.", "## 7."):
            self.assertIn(kopf, self.text)

    def test_ascii_pure_und_groesse(self):
        self.assertEqual(self.text, self.text.encode("ascii", "strict").decode("ascii"))
        self.assertLess(len(self.text.encode("utf-8")), 8192)

    def test_drei_gewinntypen(self):
        for gewinn in ("NATURGEWINN", "RESSOURCENGEWINN", "MENSCHHEITSGEWINN"):
            self.assertIn(gewinn, self.flat)

    def test_fuenf_stufen_vollstaendig(self):
        for stufe in ("GRUEN", "GELB", "BLAU", "NEUTRAL", "ROT"):
            self.assertIn(stufe, self.text)

    def test_stufen_zuordnung_pruefstatus(self):
        self.assertIn("GRUEN | Nachgewiesener Fortschritt | BELEGT", self.flat)
        self.assertIn("GELB", self.flat)
        self.assertIn("NICHT_GEPRUEFT", self.flat)
        self.assertIn("FORSCHUNG / IN ENTWICKLUNG", self.flat)
        self.assertIn("ROT | Rueckschritt oder Gefahr fuer Mensch und Natur", self.flat)

    def test_emoji_nur_anzeige(self):
        self.assertIn("Emoji-Darstellung ist nur Anzeige, niemals", self.flat)

    def test_szenario_ist_nie_gruen(self):
        self.assertIn("SZENARIO != ERREICHT", self.flat)
        self.assertIn("nie GRUEN", self.flat)

    def test_keine_zahlen_ohne_primaerquelle(self):
        self.assertIn("KEIN_FIKTIVER_NACHWEIS", self.flat)
        self.assertIn("NICHT uebernommen", self.flat)
        self.assertIn("CLAIM != EVIDENCE", self.flat)

    def test_kleine_loesungen(self):
        for thema in (
            "Gemeinschaftsgaerten",
            "Trinkwassergewinnung",
            "dezentrale erneuerbare Energie",
            "Saatgutbanken",
            "Reparaturwerkstaetten",
            "autarke Dorfgemeinschaften",
        ):
            self.assertIn(thema, self.flat)

    def test_fortschrittsgrundsatz(self):
        self.assertIn("wie viel Lebensqualitaet entsteht", self.flat)
        self.assertIn("wie viel Natur erhalten bleibt", self.flat)
        self.assertIn("Zusammenarbeit an einer Welt", self.flat)

    def test_no_duplicate_kanon(self):
        self.assertIn("KEIN zweites Bewertungssystem", self.flat)
        self.assertIn("NO_DUPLICATE_SYSTEMS", self.flat)
        self.assertIn("Tagesbericht-Standards", self.flat)

    def test_kein_pflichtbetrieb(self):
        self.assertIn("KEIN DAEMON", self.flat)
        self.assertIn("nicht zur taeglichen Abgabe verpflichtet", self.flat)


if __name__ == "__main__":
    unittest.main()
