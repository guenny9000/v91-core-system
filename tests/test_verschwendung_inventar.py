"""
Tests fuer controller/verschwendung_inventar.py
(Issue #276, Faehigkeit 5: Waste reduction). Self-contained, kein Netz,
kein Dateisystem; Fail-closed und Schutzregeln werden verriegelt.
"""
import os
import sys
import unittest

sys.path.insert(
    0,
    os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "controller")
    ),
)

import verschwendung_inventar as vi  # noqa: E402


def _vollstaendiger_eintrag(**overrides):
    eintrag = {
        "id": "test-1",
        "kategorie": "ABO",
        "evidenz_status": "BELEGT",
        "nutzung_letzte_90_tage_belegt": True,
        "nutzung_letzte_90_tage": 0,
        "lebenszyklus_kosten_belegt": True,
        "dienstauswirkung_belegt": True,
        "ersatz_oder_konsolidierung_verfuegbar": True,
        "rollback_verfuegbar": True,
        "notfall_oder_gesundheit": False,
    }
    eintrag.update(overrides)
    return eintrag


class TestValidierung(unittest.TestCase):
    def test_keine_liste_fail_closed(self):
        with self.assertRaises(vi.InventarFehler):
            vi.bewerte_inventar({"id": "x"})

    def test_leere_liste_fail_closed(self):
        with self.assertRaises(vi.InventarFehler):
            vi.bewerte_inventar([])

    def test_eintrag_kein_objekt_fail_closed(self):
        with self.assertRaises(vi.InventarFehler):
            vi.bewerte_inventar(["kein-objekt"])

    def test_pflichtfelder_fehlen(self):
        with self.assertRaises(vi.InventarFehler) as ctx:
            vi.bewerte_inventar([{"id": "x"}])
        self.assertIn("PFLICHTFELDER_FEHLEN", str(ctx.exception))

    def test_unbekannte_kategorie(self):
        with self.assertRaises(vi.InventarFehler) as ctx:
            vi.bewerte_inventar(
                [
                    {
                        "id": "x",
                        "kategorie": "RUESTUNG",
                        "evidenz_status": "BELEGT",
                    }
                ]
            )
        self.assertIn("KATEGORIE_UNBEKANNT", str(ctx.exception))

    def test_unbekanntes_feld_fail_closed(self):
        with self.assertRaises(vi.InventarFehler) as ctx:
            vi.bewerte_inventar(
                [_vollstaendiger_eintrag(fiktives_feld="wert")]
            )
        self.assertIn("UNBEKANNTES_FELD", str(ctx.exception))

    def test_alle_sechs_kategorien_erlaubt(self):
        for kategorie in sorted(vi.KATEGORIEN):
            ergebnis = vi.bewerte_inventar(
                [_vollstaendiger_eintrag(kategorie=kategorie)]
            )
            self.assertEqual(ergebnis["n_eintraege"], 1, kategorie)


class TestKandidatenLogik(unittest.TestCase):
    def test_vollstaendiger_kandidat(self):
        ergebnis = vi.bewerte_inventar([_vollstaendiger_eintrag()])
        b = ergebnis["bewertungen"][0]
        self.assertEqual(b["verschwendung_kandidat"], "VOLLSTAENDIG")
        self.assertEqual(ergebnis["kandidaten_zaehler"]["VOLLSTAENDIG"], 1)

    def test_unbelegt_bleibt_nicht_geprueft(self):
        ergebnis = vi.bewerte_inventar(
            [_vollstaendiger_eintrag(evidenz_status="UNBELEGT")]
        )
        b = ergebnis["bewertungen"][0]
        self.assertEqual(b["verschwendung_kandidat"], "NICHT_GEPRUEFT")

    def test_fehlende_bewertungsfelder_bleiben_nicht_geprueft(self):
        ergebnis = vi.bewerte_inventar(
            [
                {
                    "id": "x",
                    "kategorie": "ABO",
                    "evidenz_status": "BELEGT",
                }
            ]
        )
        b = ergebnis["bewertungen"][0]
        self.assertEqual(b["verschwendung_kandidat"], "NICHT_GEPRUEFT")
        self.assertEqual(b["begruendung"], "UNVOLLSTAENDIGE_ANGABEN")

    def test_notfall_gesundheit_nie_kandidat(self):
        ergebnis = vi.bewerte_inventar(
            [_vollstaendiger_eintrag(notfall_oder_gesundheit=True)]
        )
        b = ergebnis["bewertungen"][0]
        self.assertEqual(b["verschwendung_kandidat"], "NICHT_GEPRUEFT")
        self.assertEqual(b["begruendung"], "NOTFALL_ODER_GESUNDHEIT_GESCHUETZT")

    def test_messung_vor_entfernung_erzwungen(self):
        ergebnis = vi.bewerte_inventar(
            [_vollstaendiger_eintrag(lebenszyklus_kosten_belegt=False)]
        )
        b = ergebnis["bewertungen"][0]
        self.assertEqual(b["verschwendung_kandidat"], "NICHT_GEPRUEFT")
        self.assertEqual(b["begruendung"], "MESSUNG_VOR_ENTFERNUNG_FEHLT")
        ergebnis2 = vi.bewerte_inventar(
            [_vollstaendiger_eintrag(dienstauswirkung_belegt=False)]
        )
        self.assertEqual(
            ergebnis2["bewertungen"][0]["begruendung"],
            "MESSUNG_VOR_ENTFERNUNG_FEHLT",
        )

    def test_nutzung_vorhanden_kein_kandidat(self):
        ergebnis = vi.bewerte_inventar(
            [_vollstaendiger_eintrag(nutzung_letzte_90_tage=5)]
        )
        b = ergebnis["bewertungen"][0]
        self.assertEqual(b["verschwendung_kandidat"], "NICHT_GEPRUEFT")
        self.assertEqual(b["begruendung"], "NUTZUNG_VORHANDEN_KEIN_KANDIDAT")

    def test_nutzung_ungueltig_fail_closed(self):
        ergebnis = vi.bewerte_inventar(
            [_vollstaendiger_eintrag(nutzung_letzte_90_tage=True)]
        )
        b = ergebnis["bewertungen"][0]
        self.assertEqual(b["verschwendung_kandidat"], "NICHT_GEPRUEFT")
        self.assertEqual(b["begruendung"], "NUTZUNGSMESSUNG_UNGUELTIG")
        ergebnis2 = vi.bewerte_inventar(
            [_vollstaendiger_eintrag(nutzung_letzte_90_tage=-1)]
        )
        self.assertEqual(
            ergebnis2["bewertungen"][0]["begruendung"],
            "NUTZUNGSMESSUNG_UNGUELTIG",
        )

    def test_kein_ersatz_oder_rollback_kein_kandidat(self):
        ergebnis = vi.bewerte_inventar(
            [_vollstaendiger_eintrag(rollback_verfuegbar=False)]
        )
        b = ergebnis["bewertungen"][0]
        self.assertEqual(b["verschwendung_kandidat"], "NICHT_GEPRUEFT")
        self.assertEqual(b["begruendung"], "KEIN_ERSATZ_ODER_ROLLBACK")

    def test_zaehler_und_schema(self):
        ergebnis = vi.bewerte_inventar(
            [_vollstaendiger_eintrag(), _vollstaendiger_eintrag(id="test-2")]
        )
        self.assertEqual(ergebnis["schema"], "v91.verschwendung_inventar.v1")
        self.assertEqual(ergebnis["n_eintraege"], 2)
        self.assertEqual(ergebnis["kandidaten_zaehler"]["VOLLSTAENDIG"], 2)


class TestSelbstschutz(unittest.TestCase):
    def test_self_check_mechanismus_getestet(self):
        ergebnis = vi._self_check()
        self.assertEqual(ergebnis["mechanismus"], "getestet")
        self.assertEqual(ergebnis["reale_bestandsliste"], "NICHT_GEPRUEFT")

    def test_grenzen_dokumentiert(self):
        ergebnis = vi.bewerte_inventar([_vollstaendiger_eintrag()])
        joined = " ".join(ergebnis["grenzen"])
        self.assertIn("KANDIDAT != ENTFERNUNG", joined)
        self.assertIn("MESSUNG_VOR_ENTFERNUNG", joined)
        self.assertIn("AUFRUFER_ANGABEN != EIGENE_MESSUNG", joined)

    def test_agathon_header_pflichtzeilen(self):
        with open(
            os.path.join(
                os.path.dirname(__file__), "..", "controller",
                "verschwendung_inventar.py",
            ),
            "r",
            encoding="utf-8",
        ) as f:
            quelle = f.read()
        self.assertIn(
            "AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.",
            quelle,
        )
        self.assertIn("V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)", quelle)
        self.assertIn("STATUS: ACTIVE | VERIFICATION: REQUIRED", quelle)

    def test_kein_pass_status_in_kandidaten(self):
        self.assertNotIn("PASS", vi.KANDIDAT_STATUSSE)


if __name__ == "__main__":
    unittest.main()
