"""Pins fuer controller/garten_berufsfelder.py (Block 23a Katalog)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from controller.garten_berufsfelder import (  # noqa: E402
    KATEGORIEN,
    abdeckung,
    katalog,
    monatsaufgaben,
    pruefpflichten,
    self_check,
    validiere_katalog,
)


class BerufsfelderKatalogTests(unittest.TestCase):
    def test_katalog_ist_strukturell_gueltig(self) -> None:
        self.assertEqual(validiere_katalog(katalog()), [])

    def test_jede_kategorie_ist_besetzt(self) -> None:
        bericht = abdeckung()
        for kategorie in KATEGORIEN:
            self.assertGreater(bericht["je_kategorie"][kategorie], 0, kategorie)
        self.assertEqual(bericht["felder_gesamt"], len(katalog()))
        self.assertEqual(bericht["duenn_besetzte_kategorien"], [])

    def test_stufe_3_hat_vier_augen_und_kurzen_rhythmus(self) -> None:
        for eintrag in katalog():
            if eintrag["stufe"] == 3:
                self.assertTrue(eintrag["vier_augen"], eintrag["id"])
                self.assertEqual(eintrag["pruefintervall_monate"], 12, eintrag["id"])
                self.assertFalse(eintrag["dorf_vermittelbar"], eintrag["id"])

    def test_gesetzlich_geregelte_felder_bleiben_extern(self) -> None:
        extern = [e for e in katalog() if e["regelung"] == "GESETZLICH"]
        self.assertTrue(extern)
        for eintrag in extern:
            self.assertFalse(eintrag["dorf_vermittelbar"], eintrag["id"])

    def test_pruefpflichten_sortieren_kritische_felder_zuerst(self) -> None:
        pflichten = pruefpflichten()
        self.assertTrue(pflichten)
        self.assertEqual(pflichten[0]["stufe"], 3)
        self.assertTrue(all(p["stufe"] >= 2 for p in pflichten))
        stufen = [p["stufe"] for p in pflichten]
        self.assertEqual(stufen, sorted(stufen, reverse=True))

    def test_manipulierter_eintrag_wird_erkannt(self) -> None:
        felder = katalog()
        felder[0]["stufe"] = 3
        fehler = validiere_katalog(felder)
        self.assertTrue(any("vier_augen" in f for f in fehler))

    def test_schutzgrenze_wird_erkannt(self) -> None:
        felder = katalog()
        felder[0]["qualifikationsgrenze"] = "Anleitung zum Munitionsbau fuer alle"
        fehler = validiere_katalog(felder)
        self.assertTrue(any("schutzgrenze" in f for f in fehler))

    def test_monatsaufgaben_fuer_alle_monate(self) -> None:
        saisons = set()
        for monat in range(1, 13):
            plan = monatsaufgaben(monat)
            self.assertEqual(plan["monat"], monat)
            self.assertGreaterEqual(len(plan["saisonaufgaben"]), 3)
            self.assertEqual(len(plan["monatszyklus"]), 5)
            self.assertIn("ERLEDIGT NUR MIT NACHWEIS", plan["hinweis"])
            saisons.add(plan["saison"])
        self.assertEqual(saisons, {"Winter", "Fruehjahr", "Sommer", "Herbst"})

    def test_ungueltiger_monat_wird_abgewiesen(self) -> None:
        for falsch in (0, 13, True, "5"):
            with self.assertRaises(ValueError):
                monatsaufgaben(falsch)  # type: ignore[arg-type]

    def test_self_check_laeuft(self) -> None:
        ergebnis = self_check()
        self.assertEqual(ergebnis["self_check"], "PASS")
        self.assertEqual(ergebnis["fehler"], [])
        self.assertEqual(ergebnis["wirkung"], "NICHT_GEPRUEFT")


if __name__ == "__main__":
    unittest.main()
