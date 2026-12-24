"""Tests fuer das Technologie-Inventar (Issue #873).

Self-contained: keine Netz-, keine Datei-Ressourcen ausserhalb
tempfile/eigener Erzeugung. Alle Messwerte sind synthetische
Selbstpruefungswerte, keine reale Messung.
"""
import json
import pathlib
import tempfile
import unittest

from controller.technologie_inventar import (
    TechnologieInventarFehler,
    _self_check,
    main,
    technologie_register,
)


def _messung(**extra):
    basis = {
        "metrik": "ENERGIE_PRO_AUFGABE",
        "wert": 10.0,
        "einheit": "J",
        "kontext": "FELD",
        "quelle": "SYNTHETISCHE_SELBSTPRUEFUNG",
        "datum": "2026-12-24",
    }
    basis.update(extra)
    return basis


def _eintrag(id="mechanisch", klasse="MECHANISCH", **extra):
    basis = {
        "id": id,
        "domaene": "RECHNEN_KI",
        "technologie_klasse": klasse,
        "aufgabe": "REGELUNG",
        "evidenz_status": "BELEGT",
        "reifegrad": "SERIE",
        "standortbedingungen": ["TROCKEN"],
        "offline_faehig": True,
        "manueller_notbetrieb": True,
        "reparierbarkeit": 5,
        "erforderliche_qualifikation": ["ELEKTROTECHNIK"],
        "ersatzteile": True,
        "offene_standards": True,
        "austauschoptionen": ["DIGITAL"],
        "wissenspaket": {
            "uri": "lokal/selbstpruefung",
            "format": "JSON",
            "lizenz": "CC-BY-4.0",
            "offline_lesbar": True,
        },
        "quellen": ["SYNTHETISCHE_SELBSTPRUEFUNG"],
        "zuletzt_geprueft": "2026-12-24",
        "messungen": [_messung()],
    }
    basis.update(extra)
    return basis


class TestValidierung(unittest.TestCase):
    def test_keine_liste_fail_closed(self):
        with self.assertRaises(TechnologieInventarFehler):
            technologie_register({"id": "x"})

    def test_leere_liste_fail_closed(self):
        with self.assertRaises(TechnologieInventarFehler):
            technologie_register([])

    def test_pflichtfeld_fehlt(self):
        eintrag = _eintrag()
        del eintrag["aufgabe"]
        with self.assertRaises(TechnologieInventarFehler):
            technologie_register([eintrag])

    def test_unbekannte_domaene(self):
        with self.assertRaises(TechnologieInventarFehler):
            technologie_register([_eintrag(domaene="ZAUBERKRAFT")])

    def test_unbekannte_klasse(self):
        with self.assertRaises(TechnologieInventarFehler):
            technologie_register([_eintrag(klasse="QUANTENWOLKE")])

    def test_doppelte_id(self):
        with self.assertRaises(TechnologieInventarFehler):
            technologie_register([_eintrag(), _eintrag()])

    def test_unbekanntes_feld(self):
        with self.assertRaises(TechnologieInventarFehler):
            technologie_register([_eintrag(garantie="EWIG")])

    def test_reparierbarkeit_bereich(self):
        with self.assertRaises(TechnologieInventarFehler):
            technologie_register([_eintrag(reparierbarkeit=6)])

    def test_bool_typing(self):
        with self.assertRaises(TechnologieInventarFehler):
            technologie_register([_eintrag(offline_faehig="JA")])

    def test_messwert_nicht_endlich(self):
        with self.assertRaises(TechnologieInventarFehler):
            technologie_register(
                [_eintrag(messungen=[_messung(wert=float("inf"))])]
            )

    def test_messung_unbekannter_kontext(self):
        with self.assertRaises(TechnologieInventarFehler):
            technologie_register(
                [_eintrag(messungen=[_messung(kontext="GERUECHT")])]
            )

    def test_wissenspaket_unbekanntes_feld(self):
        with self.assertRaises(TechnologieInventarFehler):
            technologie_register(
                [
                    _eintrag(
                        wissenspaket={
                            "uri": "lokal/x",
                            "format": "PDF",
                            "lizenz": "CC-BY-4.0",
                            "offline_lesbar": True,
                            "geheim": True,
                        }
                    )
                ]
            )


class TestBewertung(unittest.TestCase):
    def test_fehlende_angaben_werden_nicht_pass(self):
        bericht = technologie_register(
            [
                {
                    "id": "luecke",
                    "domaene": "ENERGIEERZEUGUNG",
                    "technologie_klasse": "WIND",
                    "aufgabe": "STROM_GRUNDLAST",
                    "evidenz_status": "BELEGT",
                }
            ]
        )
        eintrag = bericht["eintraege"][0]
        self.assertEqual(eintrag["daten_status"], "NICHT_GEPRUEFT")
        self.assertEqual(eintrag["leistungs_status"], "NICHT_GEPRUEFT")
        self.assertIn("offline_faehig", eintrag["luecken"])
        self.assertIn("wissenspaket", eintrag["luecken"])
        self.assertIn("messungen", eintrag["luecken"])

    def test_unbelegte_evidenz_bleibt_unknown(self):
        bericht = technologie_register([_eintrag(evidenz_status="UNBELEGT")])
        eintrag = bericht["eintraege"][0]
        self.assertEqual(eintrag["daten_status"], "NICHT_GEPRUEFT")
        self.assertEqual(eintrag["leistungs_status"], "NICHT_GEPRUEFT")

    def test_labor_ist_kein_feld(self):
        bericht = technologie_register(
            [_eintrag(messungen=[_messung(kontext="LABOR")])]
        )
        self.assertEqual(
            bericht["eintraege"][0]["leistungs_status"], "LABOR_GEMESSEN"
        )
        self.assertEqual(bericht["vergleiche"], [])
        self.assertEqual(
            bericht["nicht_vergleichbar"][0]["grund"],
            "NUR_LABOR_MESSUNGEN",
        )

    def test_feldvergleich_ohne_rangliste(self):
        bericht = technologie_register(
            [
                _eintrag(),
                _eintrag(
                    id="digital",
                    klasse="DIGITAL_ELEKTRONISCH",
                    messungen=[_messung(wert=5.0)],
                ),
            ]
        )
        self.assertEqual(len(bericht["vergleiche"]), 1)
        vergleich = bericht["vergleiche"][0]
        self.assertEqual(vergleich["spanne"], {"min": 5.0, "max": 10.0})
        self.assertIsNone(vergleich["rangliste"])
        self.assertEqual(len(vergleich["werte"]), 2)

    def test_einheiten_nicht_kompatibel(self):
        bericht = technologie_register(
            [
                _eintrag(),
                _eintrag(
                    id="digital",
                    klasse="DIGITAL_ELEKTRONISCH",
                    messungen=[_messung(wert=5.0, einheit="kWh")],
                ),
            ]
        )
        self.assertEqual(bericht["vergleiche"], [])
        gruende = {eintrag["grund"] for eintrag in bericht["nicht_vergleichbar"]}
        self.assertIn("EINHEITEN_NICHT_KOMPATIBEL", gruende)

    def test_verschiedene_aufgaben_werden_nicht_verglichen(self):
        bericht = technologie_register(
            [
                _eintrag(),
                _eintrag(
                    id="digital",
                    klasse="DIGITAL_ELEKTRONISCH",
                    aufgabe="STROM_GRUNDLAST",
                    messungen=[_messung(wert=5.0)],
                ),
            ]
        )
        self.assertEqual(bericht["vergleiche"], [])
        self.assertEqual(len(bericht["nicht_vergleichbar"]), 2)

    def test_status_zaehler_summe(self):
        bericht = technologie_register(
            [
                _eintrag(),
                _eintrag(id="labor", messungen=[_messung(kontext="LABOR")]),
                _eintrag(id="unknown", evidenz_status="UNBELEGT"),
            ]
        )
        self.assertEqual(
            sum(bericht["status_zaehler"]["leistungs_status"].values()),
            bericht["n_eintraege"],
        )
        self.assertEqual(
            sum(bericht["status_zaehler"]["daten_status"].values()),
            bericht["n_eintraege"],
        )

    def test_grenzen_im_bericht(self):
        bericht = technologie_register([_eintrag()])
        text = " ".join(bericht["grenzen"])
        self.assertIn("INVENTAR != EINGRIFF", text)
        self.assertIn("LABOR != FELD", text)
        self.assertIn("UNKNOWN != PASS", text)


class TestCLI(unittest.TestCase):
    def test_self_check(self):
        ergebnis = _self_check()
        self.assertEqual(ergebnis["mechanismus"], "getestet")
        self.assertEqual(ergebnis["reale_bestandsliste"], "NICHT_GEPRUEFT")

    def test_cli_self_check_exit_0(self):
        self.assertEqual(main(["--self-check"]), 0)

    def test_cli_ohne_argumente_exit_1(self):
        self.assertEqual(main([]), 1)

    def test_cli_rundlauf(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = pathlib.Path(tmp) / "register.json"
            pfad.write_text(
                json.dumps([_eintrag(), _eintrag(id="digital", klasse="DIGITAL_ELEKTRONISCH")]),
                encoding="utf-8",
            )
            self.assertEqual(main(["--inventory", str(pfad)]), 0)
            schlecht = pathlib.Path(tmp) / "schlecht.json"
            schlecht.write_text(json.dumps([{"id": "x"}]), encoding="utf-8")
            self.assertEqual(main(["--inventory", str(schlecht)]), 2)


if __name__ == "__main__":
    unittest.main()
