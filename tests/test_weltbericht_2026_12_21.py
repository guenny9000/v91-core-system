"""Pinnende Tests fuer den geprueften Weltbericht 21.12.2026 (MAX-BEST 2.0).

Der Bericht ordnet Meldungen des Betreiber-Lageberichts ein (drei
Gewinntypen, Fuenf-Stufen-Bewertung). Diese Tests pinnen die Regeln:
Primaerquelle je gepruefter Meldung, ehrliche Grenzen, UNKNOWN != PASS,
KEINE_IMPUTATION, ASCII-pure."""

import unittest
from pathlib import Path

DOKU = Path(__file__).resolve().parent.parent / "docs" / "V91-WELTBERICHT-2026-12-21.md"


class Weltbericht20261221Tests(unittest.TestCase):
    """Pinnt den geprueften Weltbericht gegen Regeldriften."""

    def test_doku_vorhanden_ascii_pure(self):
        text = DOKU.read_text(encoding="utf-8")
        self.assertTrue(all(ord(z) < 128 for z in text),
                        "Doku muss ASCII-pure sein")
        self.assertTrue(text.endswith("\n"), "Doku endet mit Newline")

    def test_basis_lagebericht_genannt(self):
        text = DOKU.read_text(encoding="utf-8")
        self.assertIn("21.12.2026, 09:24 Uhr", text)
        self.assertIn("Pruefregel", text)
        self.assertIn("Fortschritt.", text)

    def test_sechs_meldungen_alle_eingeordnet(self):
        text = DOKU.read_text(encoding="utf-8")
        for stichwort in ("Waffenruhen", "Hormus", "EEG-Reform",
                          "Bundesbank", "UNEP", "Alsfeld"):
            self.assertIn(stichwort, text)

    def test_drei_gewinntypen_verwendet(self):
        text = DOKU.read_text(encoding="utf-8")
        for gewinntyp in ("Naturgewinn", "Ressourcengewinn", "Menschheitsgewinn"):
            self.assertIn(gewinntyp, text)

    def test_fuenf_stufen_alle_vorhanden(self):
        text = DOKU.read_text(encoding="utf-8")
        for stufe in ("GRUEN", "GELB", "NEUTRAL", "ROT"):
            self.assertIn(stufe, text)

    def test_gepruefte_meldungen_mit_primaerquelle(self):
        text = DOKU.read_text(encoding="utf-8")
        self.assertIn("https://www.unep.org/", text)
        self.assertIn("https://www.bundesbank.de/", text)
        self.assertIn("https://www.bundestag.de/", text)
        self.assertIn("https://www.ukrinform.net/", text)

    def test_hormuz_als_rot_eingeordnet(self):
        text = DOKU.read_text(encoding="utf-8")
        self.assertIn("Stufe: ROT", text)

    def test_unverifizierte_meldungen_markiert(self):
        text = DOKU.read_text(encoding="utf-8")
        self.assertIn("nicht separat geprueft", text)
        self.assertIn("NICHT_GEPRUEFT", text)

    def test_grenzen_unknown_nicht_pass(self):
        text = DOKU.read_text(encoding="utf-8")
        self.assertIn("GARTEN_EDENDORF_ISTWERT = UNKNOWN", text)
        self.assertIn("UNKNOWN != PASS", text)
        self.assertIn("KEINE_IMPUTATION", text)
        self.assertIn("WIRKUNG_AUSSEN != BERICHT_INNEN", text)

    def test_verknuepfung_autarky_kpi(self):
        text = DOKU.read_text(encoding="utf-8")
        self.assertIn("AUTARKY-KPI V1.0", text)
        self.assertIn("#748", text)
        self.assertIn("ernaehrungsautarkie", text)
        self.assertIn("trinkwasserreserve", text)


if __name__ == "__main__":
    unittest.main()
