"""Tests fuer controller/evidenz_integritaet_record.py
(Issue #276 Faehigkeit 3: Evidence and integrity).
Alle Tests self-contained (nur stdlib, keine Runner-Dateien)."""
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from controller.evidenz_integritaet_record import (  # noqa: E402
    EvidenzFehler,
    SCHEMA,
    STATUS_BEHAUPTET,
    STATUS_BEOBACHTET,
    STATUS_STRITTIG,
    STATUS_UNBEKANNT,
    STATUS_VERIFIZIERT,
    STUFEN,
    gate_pass,
    klassifiziere,
    klassifiziere_mit_disput,
    main,
)

BASIS = {
    "quelle": "quelle-a",
    "zeitstempel": "2026-12-22T06:00:00+00:00",
    "umfang": "eine Messung",
    "konfidenz": 0.9,
    "reproduzierbare_evidenz": {"methode": "nachmessen",
                                "locator": "ledger://seq/48"},
    "pruefer": "pruefer-b",
    "entscheidung": "aufnahme",
    "ergebnis": "0.404",
}


class TestKlassifizierung(unittest.TestCase):
    def test_verifiziert_bei_vollstaendigem_unabhaengigem_eintrag(self):
        ergebnis = klassifiziere(dict(BASIS))
        self.assertEqual(ergebnis["status"], STATUS_VERIFIZIERT)
        self.assertEqual(ergebnis["schema"], SCHEMA)

    def test_fehlendes_pflichtfeld_ist_unknown_nie_default(self):
        for feld in ("quelle", "zeitstempel", "umfang", "konfidenz",
                     "reproduzierbare_evidenz", "pruefer", "entscheidung",
                     "ergebnis"):
            eintrag = dict(BASIS)
            del eintrag[feld]
            ergebnis = klassifiziere(eintrag)
            self.assertEqual(ergebnis["status"], STATUS_UNBEKANNT, feld)
            self.assertIn(feld, ergebnis["grund"])

    def test_naiver_zeitstempel_ist_unknown(self):
        eintrag = dict(BASIS)
        eintrag["zeitstempel"] = "2026-12-22T06:00:00"
        self.assertEqual(klassifiziere(eintrag)["status"], STATUS_UNBEKANNT)

    def test_konfidenz_ausserhalb_oder_nan_ist_unknown(self):
        for schlecht in (-0.1, 1.1, float("nan"), float("inf"), "hoch", True):
            eintrag = dict(BASIS)
            eintrag["konfidenz"] = schlecht
            self.assertEqual(klassifiziere(eintrag)["status"],
                             STATUS_UNBEKANNT, schlecht)

    def test_ohne_reproduzierbare_evidenz_nur_behauptet(self):
        eintrag = dict(BASIS)
        eintrag["reproduzierbare_evidenz"] = {"locator": "nur-locator"}
        self.assertEqual(klassifiziere(eintrag)["status"], STATUS_BEHAUPTET)

    def test_pruefer_gleich_quelle_nur_beobachtet(self):
        eintrag = dict(BASIS)
        eintrag["pruefer"] = "quelle-a"
        self.assertEqual(klassifiziere(eintrag)["status"], STATUS_BEOBACHTET)

    def test_statusfeld_in_eingabe_wird_abgelehnt(self):
        eintrag = dict(BASIS)
        eintrag["status"] = STATUS_VERIFIZIERT
        with self.assertRaises(EvidenzFehler):
            klassifiziere(eintrag)


class TestDisput(unittest.TestCase):
    def test_widerstreitende_ergebnisse_werden_strittig(self):
        a = dict(BASIS)
        b = dict(BASIS)
        b["ergebnis"] = "0.500"
        ergebnisse = klassifiziere_mit_disput([a, b])
        self.assertTrue(all(e["status"] == STATUS_STRITTIG
                            for e in ergebnisse))
        self.assertIn("menschliche Klaerung", ergebnisse[0]["grund"])

    def test_gleiche_ergebnisse_bleiben_verifiziert(self):
        ergebnisse = klassifiziere_mit_disput([dict(BASIS), dict(BASIS)])
        self.assertTrue(all(e["status"] == STATUS_VERIFIZIERT
                            for e in ergebnisse))


class TestGate(unittest.TestCase):
    def test_nur_verifiziert_pass(self):
        for status in (STATUS_BEHAUPTET, STATUS_BEOBACHTET, STATUS_UNBEKANNT,
                       STATUS_STRITTIG):
            self.assertFalse(gate_pass({"status": status}), status)
        self.assertTrue(gate_pass({"status": STATUS_VERIFIZIERT}))

    def test_gate_fail_closed_bein_unbekanntem_status(self):
        self.assertFalse(gate_pass({}))
        self.assertFalse(gate_pass(None))


class TestSelbstpruefung(unittest.TestCase):
    def test_self_check_pass_ohne_datenfiktion(self):
        import contextlib
        import io
        puffer = io.StringIO()
        with contextlib.redirect_stdout(puffer):
            code = main(["--self-check"])
        self.assertEqual(code, 0)
        daten = json.loads(puffer.getvalue())
        self.assertEqual(daten["self_check"], "PASS")
        self.assertEqual(daten["reale_wirkung"], "NICHT_GEPRUEFT")
        self.assertEqual(daten["schema"], SCHEMA)
        self.assertEqual(sorted(daten["stufen"]), sorted(STUFEN))

    def test_cli_record_exitcodes(self):
        import contextlib
        import io
        puffer = io.StringIO()
        with contextlib.redirect_stdout(puffer):
            code = main(["--record", json.dumps(dict(BASIS))])
        self.assertEqual(code, 0)
        puffer = io.StringIO()
        with contextlib.redirect_stdout(puffer):
            code = main(["--record",
                         json.dumps({**BASIS, "pruefer": "quelle-a"})])
        self.assertEqual(code, 3)


class TestModuleDokumentation(unittest.TestCase):
    def setUp(self):
        pfad = pathlib.Path(__file__).resolve().parents[1] / (
            "controller/evidenz_integritaet_record.py")
        self.text = pfad.read_text(encoding="utf-8")

    def _normalisiert(self):
        import re
        return re.sub(r"\s+", " ", self.text)

    def test_reuse_abgrenzung_gespiegelt(self):
        text = self._normalisiert()
        for name in ("evidenz_collector", "evidence_report",
                     "oeffentliche_vermerke", "kalibrierungs_evidenz_gate"):
            self.assertIn(name, text, name)
        self.assertIn("NO_DUPLICATE_SYSTEMS", text)

    def test_unknown_nie_pass_gespiegelt(self):
        text = self._normalisiert()
        self.assertIn("UNKNOWN != PASS", text)
        self.assertIn("KEIN handgesetztes PASS", text)

    def test_stufen_gespiegelt(self):
        text = self._normalisiert()
        for stufe in STUFEN:
            self.assertIn(stufe, text, stufe)


if __name__ == "__main__":
    unittest.main()
