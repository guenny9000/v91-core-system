"""Pins fuer controller/garten_kompetenzregister.py (Block 23a)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from controller.garten_kompetenzregister import (  # noqa: E402
    KompetenzRegister,
    berufsfeld_katalog,
    lies_ereignisse,
    pseudonym,
    self_check,
)
from controller.ledger import verify_chain  # noqa: E402


class KompetenzRegisterTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.pfad = str(Path(self._tmp.name) / "register.jsonl")
        self.register = KompetenzRegister(self.pfad)

    def anmelden(self, modul_id: str = "M1") -> None:
        self.register.modul_anmelden(
            modul_id=modul_id,
            titel="Wiese und Futter",
            bereich="Lebensgrundlagen",
            zielgroesse="Heu- und Futterreserve dokumentiert",
            pruefintervall_monate=24,
        )

    def test_anmeldung_bleibt_ziel(self) -> None:
        self.anmelden()
        self.assertEqual(self.register.status("M1")["status"], "ZIEL")

    def test_teilnahme_hebt_status_nicht(self) -> None:
        self.anmelden()
        self.register.nachweis_eintragen(
            modul_id="M1", art="TEILNAHME", quelle="Anwesenheitsliste", datum="2026-12-16"
        )
        self.assertEqual(self.register.status("M1")["status"], "ZIEL")

    def test_praxis_und_vier_augen_ergeben_belegt(self) -> None:
        self.anmelden()
        self.register.nachweis_eintragen(
            modul_id="M1", art="PRAXIS", quelle="Uebungsprotokoll", datum="2026-12-16"
        )
        self.assertEqual(self.register.status("M1")["status"], "IN_PRUEFUNG")
        ergebnis = self.register.vier_augen_freigabe(
            modul_id="M1", pruefer_a="Anna", pruefer_b="Bernd"
        )
        self.assertTrue(ergebnis["freigegeben"])
        self.assertEqual(self.register.status("M1", stichtag="2026-12-16")["status"], "BELEGT")

    def test_gleiche_pruefperson_gibt_keine_freigabe(self) -> None:
        self.anmelden()
        self.register.nachweis_eintragen(
            modul_id="M1", art="PRAXIS", quelle="Uebungsprotokoll", datum="2026-12-16"
        )
        ergebnis = self.register.vier_augen_freigabe(
            modul_id="M1", pruefer_a="Anna", pruefer_b=" anna "
        )
        self.assertFalse(ergebnis["freigegeben"])
        self.assertEqual(ergebnis["grund"], "NUR_EINE_PERSON")
        self.assertEqual(self.register.status("M1")["status"], "IN_PRUEFUNG")


    def test_ueberfaelliger_nachweis_erfordert_erneute_pruefung(self) -> None:
        self.anmelden()
        self.register.nachweis_eintragen(
            modul_id="M1", art="PRAXIS", quelle="Uebungsprotokoll", datum="2023-01-31"
        )
        self.register.vier_augen_freigabe(
            modul_id="M1", pruefer_a="Anna", pruefer_b="Bernd"
        )
        stand = self.register.status("M1", stichtag="2026-12-16")
        self.assertEqual(stand["status"], "ERNEUTE_PRUEFUNG")
        self.assertEqual(stand["pruefgueltigkeit"], "ABGELAUFEN")

    def test_fehlender_pruefrhythmus_ist_unknown_und_keine_freigabe(self) -> None:
        self.register.modul_anmelden(
            modul_id="ALT", titel="Altes Modul", bereich="Lebensgrundlagen",
            zielgroesse="Nachweis", 
        )
        self.register.nachweis_eintragen(
            modul_id="ALT", art="PRAXIS", quelle="Uebungsprotokoll", datum="2026-12-16"
        )
        self.register.vier_augen_freigabe(
            modul_id="ALT", pruefer_a="Anna", pruefer_b="Bernd"
        )
        stand = self.register.status("ALT", stichtag="2026-12-16")
        self.assertEqual(stand["status"], "IN_PRUEFUNG")
        self.assertEqual(stand["pruefgueltigkeit"], "UNKNOWN")

    def test_monatsende_wird_kalendergerecht_begrenzt(self) -> None:
        self.anmelden()
        self.register.nachweis_eintragen(
            modul_id="M1", art="PRAXIS", quelle="Uebungsprotokoll", datum="2024-01-31"
        )
        self.register.vier_augen_freigabe(
            modul_id="M1", pruefer_a="Anna", pruefer_b="Bernd"
        )
        stand = self.register.status("M1", stichtag="2026-01-31")
        self.assertEqual(stand["gueltig_bis"], "2026-01-31")
        self.assertEqual(stand["status"], "BELEGT")


    def test_neuer_nachweis_entwertet_alte_freigabe(self) -> None:
        self.anmelden()
        self.register.nachweis_eintragen(
            modul_id="M1", art="PRAXIS", quelle="Erste Uebung", datum="2026-01-01"
        )
        self.register.vier_augen_freigabe(
            modul_id="M1", pruefer_a="Anna", pruefer_b="Bernd"
        )
        self.register.nachweis_eintragen(
            modul_id="M1", art="PRAXIS", quelle="Neue Uebung", datum="2026-02-01"
        )
        stand = self.register.status("M1", stichtag="2026-02-01")
        self.assertEqual(stand["status"], "IN_PRUEFUNG")
        self.assertFalse(stand["vier_augen"])

    def test_unbekanntes_modul_ist_unknown(self) -> None:
        self.assertEqual(self.register.status("gibt-es-nicht")["status"], "UNKNOWN")

    def test_schutzgrenze_lehnt_katalogvorschlag_ab(self) -> None:
        ergebnis = self.register.berufsfeld_vorschlagen(
            name="Munitionsbau fuer Anfaenger",
            kategorie="Handwerk",
            region="Vogelsberg",
        )
        self.assertFalse(ergebnis["aufgenommen"])
        self.assertEqual(ergebnis["grund"], "SCHUTZGRENZE")
        ereignisse = lies_ereignisse(self.pfad)
        self.assertEqual(ereignisse[-1]["ereignis"], "BERUFSFELD_ABGELEHNT")
        uebersicht = self.register.uebersicht()
        self.assertEqual(uebersicht["berufsfelder_im_katalog"], 0)

    def test_zulaessiges_berufsfeld_kommt_in_den_katalog(self) -> None:
        ergebnis = self.register.berufsfeld_vorschlagen(
            name="Trockensteinmauerbau und Obstbaumschnitt",
            kategorie="Handwerk und Tradition",
            region="Vogelsberg",
        )
        self.assertTrue(ergebnis["aufgenommen"])
        uebersicht = self.register.uebersicht()
        self.assertEqual(uebersicht["berufsfelder_im_katalog"], 1)

    def test_meldung_speichert_keinen_klartext(self) -> None:
        ergebnis = self.register.meldung_erfassen(
            thema="UEBERLASTUNG", kurzfassung="Anna ist seit drei Wochen allein im Dienst"
        )
        inhalt = Path(self.pfad).read_text(encoding="utf-8")
        self.assertNotIn("Anna", inhalt)
        self.assertNotIn("drei Wochen", inhalt)
        self.assertEqual(len(ergebnis["fassung_digest"]), 64)

    def test_status_ueberlebt_neustart(self) -> None:
        self.anmelden()
        self.register.nachweis_eintragen(
            modul_id="M1", art="PRAXIS", quelle="Uebungsprotokoll", datum="2026-12-16"
        )
        neu = KompetenzRegister(self.pfad)
        self.assertEqual(neu.status("M1")["status"], "IN_PRUEFUNG")

    def test_kette_bleibt_gueltig_und_erkennt_manipulation(self) -> None:
        self.anmelden()
        self.assertTrue(self.register.integritaet()["chain_valid"])
        zeilen = Path(self.pfad).read_text(encoding="utf-8").splitlines()
        datensatz = json.loads(zeilen[0])
        datensatz["payload"]["titel"] = "manipuliert"
        Path(self.pfad).write_text(
            json.dumps(datensatz, sort_keys=True, ensure_ascii=False) + chr(10),
            encoding="utf-8",
        )
        self.assertFalse(verify_chain(self.pfad)["chain_valid"])
        with self.assertRaises(ValueError):
            KompetenzRegister(self.pfad)

    def test_pruefername_ist_nur_als_digest_gespeichert(self) -> None:
        self.register.vier_augen_freigabe(
            modul_id="M1", pruefer_a="Anna", pruefer_b="Bernd"
        )
        inhalt = Path(self.pfad).read_text(encoding="utf-8")
        self.assertNotIn("Anna", inhalt)
        self.assertIn(pseudonym("Anna"), inhalt)

    def test_self_check_laeuft_im_tempfile(self) -> None:
        ergebnis = self_check()
        self.assertEqual(ergebnis["self_check"], "PASS")
        self.assertEqual(ergebnis["wirkung"], "NICHT_GEPRUEFT")


class BerufsfeldBindungTests(unittest.TestCase):
    """Befund A aus PR #831: Modul -> Berufsfeld-ID-Bindung fail-closed erzwingen."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.pfad = str(Path(self._tmp.name) / "register.jsonl")
        self.register = KompetenzRegister(self.pfad)

    def test_katalog_ist_lesbar_und_hat_ids(self) -> None:
        katalog = berufsfeld_katalog()
        self.assertIn("wiese-heu", katalog)
        self.assertIn("tiergesundheit", katalog)
        self.assertEqual(katalog["tiergesundheit"]["stufe"], 3)
        self.assertEqual(katalog["tiergesundheit"]["pruefintervall_monate"], 12)

    def test_binding_wird_gespeichert_und_intervall_abgeleitet(self) -> None:
        erfasst = self.register.modul_anmelden(
            modul_id="M-TG",
            titel="Tiergesundheit beobachten",
            bereich="Lebensgrundlagen",
            zielgroesse="Beobachtung und Uebergabe dokumentiert",
            berufsfeld_id="tiergesundheit",
        )
        self.assertEqual(erfasst["payload"]["berufsfeld_id"], "tiergesundheit")
        self.assertEqual(erfasst["payload"]["berufsfeld_stufe"], 3)
        self.assertEqual(erfasst["payload"]["pruefintervall_monate"], 12)
        stand = self.register.status("M-TG")
        self.assertEqual(stand["berufsfeld_id"], "tiergesundheit")
        self.assertEqual(stand["berufsfeld_stufe"], 3)

    def test_unbekannte_berufsfeld_id_fail_closed(self) -> None:
        with self.assertRaises(ValueError):
            self.register.modul_anmelden(
                modul_id="M-X",
                titel="Unbekanntes Feld",
                bereich="Lebensgrundlagen",
                zielgroesse="Nachweis",
                berufsfeld_id="gibt-es-nicht",
            )
        self.assertEqual(lies_ereignisse(self.pfad), [])

    def test_explizites_intervall_hat_vorrang_vor_katalog(self) -> None:
        erfasst = self.register.modul_anmelden(
            modul_id="M-6",
            titel="Tiergesundheit mit lokalem Rhythmus",
            bereich="Lebensgrundlagen",
            zielgroesse="Beobachtung dokumentiert",
            berufsfeld_id="tiergesundheit",
            pruefintervall_monate=6,
        )
        self.assertEqual(erfasst["payload"]["pruefintervall_monate"], 6)
        self.assertEqual(erfasst["payload"]["berufsfeld_id"], "tiergesundheit")

    def test_stufe1_berufsfeld_leitet_kein_intervall_ab(self) -> None:
        erfasst = self.register.modul_anmelden(
            modul_id="M-WH",
            titel="Wiese und Futter",
            bereich="Lebensgrundlagen",
            zielgroesse="Heu- und Futterreserve dokumentiert",
            berufsfeld_id="wiese-heu",
        )
        self.assertIsNone(erfasst["payload"]["pruefintervall_monate"])
        self.assertEqual(erfasst["payload"]["berufsfeld_stufe"], 1)
        self.assertEqual(self.register.status("M-WH")["status"], "ZIEL")

    def test_ohne_binding_rueckwaertskompatibel(self) -> None:
        erfasst = self.register.modul_anmelden(
            modul_id="M1",
            titel="Wiese und Futter",
            bereich="Lebensgrundlagen",
            zielgroesse="Heu- und Futterreserve dokumentiert",
            pruefintervall_monate=24,
        )
        self.assertIsNone(erfasst["payload"]["berufsfeld_id"])
        self.assertIsNone(erfasst["payload"]["berufsfeld_stufe"])
        stand = self.register.status("M1")
        self.assertIsNone(stand["berufsfeld_id"])
        self.assertEqual(stand["status"], "ZIEL")

    def test_leere_berufsfeld_id_fail_closed(self) -> None:
        with self.assertRaises(ValueError):
            self.register.modul_anmelden(
                modul_id="M-L",
                titel="Leere ID",
                bereich="Lebensgrundlagen",
                zielgroesse="Nachweis",
                berufsfeld_id="   ",
            )

    def test_self_check_deckt_binding_ab(self) -> None:
        ergebnis = self_check()
        self.assertEqual(ergebnis["self_check"], "PASS")


if __name__ == "__main__":
    unittest.main()
