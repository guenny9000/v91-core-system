"""
Tests fuer controller/energie_bedarf (MAX-BEST ENERGIE_BEDARF_V1).
Verriegelt: UNKNOWN propagiert (niemals 0, niemals geraten), Domain
fail-closed (KEIN Clampen), Gleichzeitigkeitslast ist ein ANSATZ
(LASTPROFIL != MITTELWERT), Ueberbrueckung mit Nenner 0 bleibt
NICHT_GEPRUEFT. Alle Zahlen sind HANDRECHNUNGEN bzw. Fixtures, kein
V91-Messwert (ANNAHME != MESSUNG).
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from controller import energie_bedarf as eb


FIXTUR = {
    "personen": 4,
    "lastkategorien_kwh_person_tag": {"warmwasser": 3.0, "kuehlung": 1.5, "kommunikation": 0.2, "licht": 0.3},
    "gemeinsame_lasten_kwh_tag": 5.0,
    "gleichzeitigkeit": 0.8,
    "speicher_kwh_nutzbar": 10.0,
}


class DomainTest(unittest.TestCase):
    def test_schema_pin(self):
        self.assertEqual(eb.SCHEMA, "v91.energie_bedarf.v1")

    def test_domain_fail_closed(self):
        with self.assertRaises(eb.EnergieBedarfError):
            eb.bedarf_kwh_tag({}, 0, 0.0)
        with self.assertRaises(eb.EnergieBedarfError):
            eb.bedarf_kwh_tag({}, True, 0.0)
        with self.assertRaises(eb.EnergieBedarfError):
            eb.bedarf_kwh_tag({}, 4.5, 0.0)
        with self.assertRaises(eb.EnergieBedarfError):
            eb.bedarf_kwh_tag({"warmwasser": -1.0}, 4, 0.0)
        with self.assertRaises(eb.EnergieBedarfError):
            eb.bedarf_kwh_tag("kein-dict", 4, 0.0)
        with self.assertRaises(eb.EnergieBedarfError):
            eb.gleichzeitige_last_kw(10.0, 0.0)
        with self.assertRaises(eb.EnergieBedarfError):
            eb.gleichzeitige_last_kw(10.0, 1.2)
        with self.assertRaises(eb.EnergieBedarfError):
            eb.speicher_ueberbrueckung_h(-5.0, 1.0)
        with self.assertRaises(eb.EnergieBedarfError):
            eb.bewerte_energie_bedarf("kein-dict")
        with self.assertRaises(eb.EnergieBedarfError):
            eb.bedarf_kwh_tag({"warmwasser": float("inf")}, 4, 0.0)

    def test_unbekannt_nicht_null(self):
        # Fehlende Eingaben: NICHT_GEPRUEFT, niemals 0-Ersatz.
        erg = eb.bewerte_energie_bedarf({})
        self.assertIsNone(erg["bedarf_kwh_tag"]["wert"])
        self.assertEqual(erg["bedarf_kwh_tag"]["status"], "NICHT_GEPRUEFT")
        self.assertIsNone(erg["gleichzeitige_last_kw"]["wert"])
        self.assertIsNone(erg["speicher_ueberbrueckung_h"]["wert"])

    def test_nenner_null_bleibt_nicht_geprueft(self):
        # Bedarf 0 (alle Kategorien 0, gemeinsame Last 0): Last 0 kW,
        # Ueberbrueckung NICHT_GEPRUEFT (nicht inf, nicht 0).
        erg = eb.bewerte_energie_bedarf({
            "personen": 4,
            "lastkategorien_kwh_person_tag": {"warmwasser": 0.0},
            "gemeinsame_lasten_kwh_tag": 0.0,
            "gleichzeitigkeit": 0.8,
            "speicher_kwh_nutzbar": 10.0,
        })
        self.assertEqual(erg["bedarf_kwh_tag"]["wert"], 0.0)
        self.assertEqual(erg["gleichzeitige_last_kw"]["wert"], 0.0)
        self.assertIsNone(erg["speicher_ueberbrueckung_h"]["wert"])
        self.assertEqual(erg["speicher_ueberbrueckung_h"]["status"], "NICHT_GEPRUEFT")


class HandrechnungTest(unittest.TestCase):
    def test_fixtur_vollstaendig(self):
        # 4 Personen * (3.0 + 1.5 + 0.2 + 0.3) kWh/Person*Tag + 5.0 = 25.0 kWh/Tag.
        erg = eb.bewerte_energie_bedarf(FIXTUR)
        self.assertEqual(erg["bedarf_kwh_tag"]["status"], "VALID")
        self.assertAlmostEqual(erg["bedarf_kwh_tag"]["wert"], 25.0)
        self.assertAlmostEqual(erg["spezifisch_kwh_person_tag"]["wert"], 5.0)
        # Gleichzeitige Last: 25/24 * 0.8 = 0.8333... kW (ANSATZ).
        self.assertAlmostEqual(erg["gleichzeitige_last_kw"]["wert"], 25.0 / 24.0 * 0.8)
        self.assertEqual(erg["gleichzeitige_last_kw"]["methode"], "ANSATZ_FLACHMITTEL_G_FAKTOR")
        # Ueberbrueckung: 10 kWh / 0.8333 kW = 12.0 h.
        self.assertAlmostEqual(erg["speicher_ueberbrueckung_h"]["wert"], 12.0)

    def test_ohne_speicher_bleibt_unbekannt(self):
        erg = eb.bewerte_energie_bedarf({k: v for k, v in FIXTUR.items() if k != "speicher_kwh_nutzbar"})
        self.assertEqual(erg["bedarf_kwh_tag"]["status"], "VALID")
        self.assertIsNone(erg["speicher_ueberbrueckung_h"]["wert"])

    def test_ohne_gleichzeitigkeit_bleibt_unbekannt(self):
        erg = eb.bewerte_energie_bedarf({k: v for k, v in FIXTUR.items() if k != "gleichzeitigkeit"})
        self.assertIsNone(erg["gleichzeitige_last_kw"]["wert"])
        self.assertIsNone(erg["speicher_ueberbrueckung_h"]["wert"])

    def test_grenzen_verriegelt(self):
        erg = eb.bewerte_energie_bedarf(FIXTUR)
        joined = " ".join(erg["grenzen"])
        self.assertIn("ANGABE != MESSUNG", joined)
        self.assertIn("LASTPROFIL != MITTELWERT", joined)
        self.assertIn("RECHNEN != ENTSCHEIDEN", joined)


class CliTest(unittest.TestCase):
    def _run(self, args):
        return subprocess.run(
            [sys.executable, str(pathlib.Path(eb.__file__))] + args,
            capture_output=True, text=True,
        )

    def test_self_check_exit_null(self):
        r = self._run(["--self-check"])
        self.assertEqual(r.returncode, 0)
        self.assertIn("NICHT_GEPRUEFT", r.stdout)

    def test_eingabe_datei_exit_null(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "eingabe.json"
            p.write_text(json.dumps(FIXTUR), encoding="utf-8")
            r = self._run(["--eingabe", str(p)])
        self.assertEqual(r.returncode, 0)
        self.assertIn("VALID", r.stdout)

    def test_eingabe_fehlend_exit_zwei(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "leer.json"
            p.write_text("{}", encoding="utf-8")
            r = self._run(["--eingabe", str(p)])
        self.assertEqual(r.returncode, 2)

    def test_domainfehler_exit_eins(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "ungueltig.json"
            p.write_text(json.dumps({"personen": 0}), encoding="utf-8")
            r = self._run(["--eingabe", str(p)])
        self.assertEqual(r.returncode, 1)
        self.assertIn("DOMAIN_FEHLER", r.stderr)


if __name__ == "__main__":
    unittest.main()
