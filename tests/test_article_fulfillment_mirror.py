r"""Tests fuer den Artikel-Erfuellungsspiegel (V91_ARTICLE_FULFILLMENT_MIRROR).

Selbst enthalten: keine Dateien ausserhalb tempfile/eigener Erzeugung,
ausser der repo-relativen Existenzpruefung, die nur laeuft, wenn die
Repository-Struktur wirklich vorhanden ist.
"""

import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "controller"))

import article_fulfillment_mirror as afm  # noqa: E402


def _norm(text):
    return re.sub(r"\s+", " ", text)


def _repo_root():
    kandidat = Path(__file__).resolve().parents[1]
    if (kandidat / "controller" / "max_best_rechner.py").is_file():
        return kandidat
    return None


class TestNormabbildung(unittest.TestCase):
    def test_normen_ids_eindeutig(self):
        ids = [n["id"] for n in afm.NORMEN]
        self.assertEqual(len(ids), len(set(ids)))

    def test_spalten_vollstaendig(self):
        for n in afm.NORMEN:
            for feld in afm.SPALTEN:
                self.assertTrue(
                    n[feld].strip(), n["id"] + " leeres Feld " + feld
                )

    def test_status_wertebereich(self):
        for n in afm.NORMEN:
            self.assertIn(n["status"], afm.ZULAESSIGE_STATUS)

    def test_wirkung_bleibt_unknown(self):
        for n in afm.NORMEN:
            self.assertEqual(
                n["wirkung"], "NICHT_GEPRUEFT", n["id"] + " behauptet Wirkung"
            )

    def test_fuenf_abschnitte_plus_zwei_grenzen(self):
        a = [n for n in afm.NORMEN if re.match(r"V163\.0\.0-A\d", n["id"])]
        g = [n for n in afm.NORMEN if n["id"].startswith("V163.0.0-G-")]
        self.assertEqual(len(a), 5)
        self.assertEqual(len(g), 2)

    def test_13_artikel_nicht_kanonisch(self):
        self.assertIn("NICHT KANONISCH", afm.NICHT_KANON_13_ARTIKEL)
        self.assertNotIn("ARTIKEL-6", " ".join(n["id"] for n in afm.NORMEN))
        self.assertNotIn("ARTIKEL-13", afm.KANON_VERSION)

    def test_kanon_verweis(self):
        self.assertEqual(
            afm.KANON_VERFASSUNG,
            "docs/V91-VERFASSUNG-RESSOURCENSCHUTZ.md",
        )

    def test_kein_zweit_rechner(self):
        quelle = Path(afm.__file__).read_text(encoding="utf-8")
        self.assertIn("SPIEGEL != RECHNER", quelle)
        erlaubt = {
            "id", "titel", "status", "soll", "ist", "nachweis",
            "module", "luecke", "verbesserung", "wirkung",
            "rueckfallpruefung",
        }
        for n in afm.NORMEN:
            self.assertTrue(set(n) <= erlaubt, n["id"] + ": Fremdfeld")

    def test_kein_zweite_verfassung(self):
        quelle = Path(afm.__file__).read_text(encoding="utf-8")
        self.assertIn("KEINE_DOPPELVERFASSUNG", quelle)
        self.assertNotIn("neue Verfassung", quelle)

    def test_check_mapping_clean(self):
        self.assertEqual(afm.check_mapping(), [])

    def test_fehlender_nachweis_bleibt_offen(self):
        echt = afm.NORMEN
        try:
            afm.NORMEN = echt[:1]
            norm = dict(echt[0])
            norm["status"] = afm.STATUS_ERFUELLT
            norm["nachweis"] = ""
            afm.NORMEN = (norm,)
            fehler = afm.check_mapping()
        finally:
            afm.NORMEN = echt
        self.assertTrue(any("Nachweis" in f for f in fehler), fehler)

    def test_behauptete_wirkung_wird_abgelehnt(self):
        echt = afm.NORMEN
        try:
            norm = dict(echt[0])
            norm["wirkung"] = "PASS"
            afm.NORMEN = (norm,)
            fehler = afm.check_mapping()
        finally:
            afm.NORMEN = echt
        self.assertTrue(any("NICHT_GEPRUEFT" in f for f in fehler), fehler)

    def test_fehlende_referenz_wird_gemeldet(self):
        echt = afm.NORMEN
        try:
            norm = dict(echt[0])
            norm["module"] = ("controller/phantom_modul.py",)
            afm.NORMEN = (norm,)
            with tempfile.TemporaryDirectory() as tmp:
                fehler = afm.check_mapping(tmp)
        finally:
            afm.NORMEN = echt
        self.assertTrue(any("fehlende Referenz" in f for f in fehler), fehler)

    def test_referenzen_existieren_im_repo(self):
        wurzel = _repo_root()
        if wurzel is None:
            self.skipTest("keine Repository-Struktur vorhanden")
        fehler = afm.check_mapping(str(wurzel))
        self.assertEqual(fehler, [])

    def test_report_enthaelt_alle_normen(self):
        bericht = afm.build_report()
        for n in afm.NORMEN:
            self.assertIn(n["id"], bericht)
        self.assertIn(afm.KANON_VERSION, bericht)
        self.assertIn(
            "WIRKUNG AUSSEN != REGISTRIEREN INNEN", _norm(bericht)
        )

    def test_cli_exitcodes(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(afm.main(["--check"]), 0)
            self.assertEqual(afm.main(["--self-check"]), 0)
            self.assertEqual(
                afm.main(["--check", os.path.join(tmp, "gibtsnicht")]), 1
            )
        self.assertEqual(afm.main(["--falsch"]), 2)

    def test_kanonischer_header(self):
        quelle = Path(afm.__file__).read_text(encoding="utf-8")
        self.assertIn("AGATHON-SEALED", quelle)
        self.assertIn("CLAIM != EVIDENCE", quelle)


class TestSpiegeldokument(unittest.TestCase):
    def _doc(self):
        kandidat = Path(__file__).resolve().parents[1]
        pfad = kandidat / "docs" / "V91-ARTIKEL-ERFUELLUNGSSPIEGEL.md"
        if not pfad.is_file():
            return None
        return _norm(pfad.read_text(encoding="utf-8"))

    def test_doc_pinnt_kanon_und_13_artikel(self):
        doc = self._doc()
        if doc is None:
            self.skipTest("Doku nicht vorhanden")
        self.assertIn("V163.0.0", doc)
        self.assertIn("NICHT_KANONISCH", doc)
        self.assertIn("KEINE_DOPPELVERFASSUNG", doc)

    def test_doc_pinnt_abnahmekriterien(self):
        doc = self._doc()
        if doc is None:
            self.skipTest("Doku nicht vorhanden")
        for phrase in (
            "SPIEGEL != RECHNER",
            "UNKNOWN bleibt UNKNOWN",
            "allowlist-pflichtig",
            "kein Daemon",
        ):
            self.assertIn(phrase, doc)

    def test_doc_keine_wirkungsbehauptung(self):
        doc = self._doc()
        if doc is None:
            self.skipTest("Doku nicht vorhanden")
        self.assertNotIn("Wirkung bewiesen", doc)
        self.assertIn("NICHT_GEPRUEFT", doc)


if __name__ == "__main__":
    unittest.main()
