"""Tests fuer controller/tausch_vertrag.py (Tausch-Vertrag, Dorf-Handel).

Alle Daten sind SYNTHETIC_TEST_DATA; KEIN Netz, KEIN Fremdsystem,
KEINE Dateien ausserhalb tempfile (Dauerregel). Lauffaehlig als
unittest und unter pytest (CI)."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

_REPO_WURZEL = str(pathlib.Path(__file__).resolve().parent.parent)
if _REPO_WURZEL not in sys.path:
    sys.path.insert(0, _REPO_WURZEL)

from controller.ledger import verify_chain  # noqa: E402
from controller.tausch_vertrag import (  # noqa: E402
    ART_GELD,
    ART_TAUSCH,
    GRENZEN,
    SCHEMA_VERSION,
    STATUS_ERFUELLT,
    STATUS_OFFEN,
    STATUS_STORNIERT,
    STATUS_UNBEKANNT,
    EREIGNIS_ANGELEGT,
    EREIGNIS_ERFUELLT,
    EREIGNIS_STORNIERT,
    VertragsFehler,
    VertragsJournal,
    main as cli_main,
)

_JETZT = "2026-12-10T14:00:00Z"
_SPAETER = "2026-12-10T15:00:00Z"


class _JournalTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.pfad = str(pathlib.Path(self._tmp.name) / "vertrag_journal.jsonl")

    def journal(self) -> VertragsJournal:
        return VertragsJournal(self.pfad)

    def tausch_anlegen(self, journal: VertragsJournal, now_iso: str = _JETZT) -> dict:
        return journal.vertrag_anlegen(
            verkaeufer="Dorf_A",
            kaeufer="Dorf_B",
            ware="Saatgut (Dinkel)",
            menge=50.0,
            vertragsart=ART_TAUSCH,
            preis_eur=0.0,
            gegenleistung="50 kg Getreide",
            now_iso=now_iso,
        )


class AnlegenTests(_JournalTest):
    def test_tausch_gueltig_offen(self):
        j = self.journal()
        v = self.tausch_anlegen(j)
        stand = j.vertrags_stand(v["vertrags_id"])
        self.assertEqual(stand["status"], STATUS_OFFEN)
        self.assertEqual(len(stand["ereignisse"]), 1)
        self.assertEqual(stand["ereignisse"][0]["ereignis"], EREIGNIS_ANGELEGT)

    def test_id_deterministisch(self):
        # Haertung 11.12.2026: das Zweit-Journal bekommt einen EIGENEN Pfad.
        # Pin bleibt: gleicher Inhalt -> gleiche ID, unabhaengig vom Journal.
        # (Vorher zeigten beide Journal-Objekte auf dieselbe Datei; das war
        # ein Setup-Artefakt und verankerte versehentlich den Doppel-Anlege-
        # Pfad, den die Lebenszyklus-Haertung fail-closed schliesst.)
        j1 = self.journal()
        pfad2 = str(pathlib.Path(self._tmp.name) / "vertrag_journal_2.jsonl")
        j2 = VertragsJournal(pfad2)
        a = self.tausch_anlegen(j1)["vertrags_id"]
        b = self.tausch_anlegen(j2)["vertrags_id"]
        self.assertEqual(a, b)
        self.assertEqual(len(a), 16)

    def test_tausch_ohne_gegenleistung_verweigert(self):
        j = self.journal()
        with self.assertRaises(VertragsFehler):
            j.vertrag_anlegen(
                verkaeufer="Dorf_A", kaeufer="Dorf_B", ware="Getreide",
                menge=10.0, vertragsart=ART_TAUSCH, preis_eur=0.0,
                gegenleistung=None, now_iso=_JETZT,
            )

    def test_tausch_mit_preis_verweigert(self):
        j = self.journal()
        with self.assertRaises(VertragsFehler):
            j.vertrag_anlegen(
                verkaeufer="Dorf_A", kaeufer="Dorf_B", ware="Getreide",
                menge=10.0, vertragsart=ART_TAUSCH, preis_eur=2.5,
                gegenleistung="Holz", now_iso=_JETZT,
            )

    def test_geld_mit_gegenleistung_verweigert(self):
        j = self.journal()
        with self.assertRaises(VertragsFehler):
            j.vertrag_anlegen(
                verkaeufer="Dorf_A", kaeufer="Dorf_B", ware="Getreide",
                menge=10.0, vertragsart=ART_GELD, preis_eur=2.5,
                gegenleistung="Holz", now_iso=_JETZT,
            )

    def test_geld_preis_null_verweigert(self):
        j = self.journal()
        with self.assertRaises(VertragsFehler):
            j.vertrag_anlegen(
                verkaeufer="Dorf_A", kaeufer="Dorf_B", ware="Getreide",
                menge=10.0, vertragsart=ART_GELD, preis_eur=0.0,
                now_iso=_JETZT,
            )

    def test_selbsthandel_verweigert(self):
        j = self.journal()
        with self.assertRaises(VertragsFehler):
            j.vertrag_anlegen(
                verkaeufer="Dorf_A", kaeufer="Dorf_A", ware="Getreide",
                menge=10.0, vertragsart=ART_GELD, preis_eur=2.5,
                now_iso=_JETZT,
            )

    def test_leere_felder_verweigert(self):
        j = self.journal()
        for kwargs in (
            {"verkaeufer": "  "}, {"kaeufer": ""}, {"ware": ""},
            {"menge": 0.0}, {"menge": -1.0}, {"menge": "50"},
            {"now_iso": ""}, {"vertragsart": "BARTER"},
        ):
            base = dict(
                verkaeufer="Dorf_A", kaeufer="Dorf_B", ware="Getreide",
                menge=10.0, vertragsart=ART_GELD, preis_eur=2.5,
                now_iso=_JETZT,
            )
            base.update(kwargs)
            with self.assertRaises(VertragsFehler, msg=str(kwargs)):
                j.vertrag_anlegen(**base)

    def test_nicht_endliche_menge_verweigert(self):
        j = self.journal()
        for wert in (float("nan"), float("inf"), float("-inf")):
            with self.assertRaises(VertragsFehler):
                j.vertrag_anlegen(
                    verkaeufer="Dorf_A", kaeufer="Dorf_B", ware="Getreide",
                    menge=wert, vertragsart=ART_GELD, preis_eur=2.5,
                    now_iso=_JETZT,
                )


class ErfuellenTests(_JournalTest):
    def test_erfuellung_belegt(self):
        j = self.journal()
        v = self.tausch_anlegen(j)
        j.vertrag_erfuellen(v["vertrags_id"], beleg="Lieferschein-2026-12-10", now_iso=_SPAETER)
        stand = j.vertrags_stand(v["vertrags_id"])
        self.assertEqual(stand["status"], STATUS_ERFUELLT)
        self.assertEqual(len(stand["ereignisse"]), 2)
        self.assertEqual(stand["ereignisse"][-1]["ereignis"], EREIGNIS_ERFUELLT)
        self.assertEqual(stand["ereignisse"][-1]["beleg"], "Lieferschein-2026-12-10")

    def test_doppelte_erfuellung_verweigert(self):
        j = self.journal()
        v = self.tausch_anlegen(j)
        j.vertrag_erfuellen(v["vertrags_id"], beleg="Lieferschein-1", now_iso=_SPAETER)
        with self.assertRaises(VertragsFehler):
            j.vertrag_erfuellen(v["vertrags_id"], beleg="Lieferschein-2", now_iso=_SPAETER)

    def test_erfuellung_nach_storno_verweigert(self):
        j = self.journal()
        v = self.tausch_anlegen(j)
        j.vertrag_stornieren(v["vertrags_id"], grund="Ware doch behalten", now_iso=_SPAETER)
        with self.assertRaises(VertragsFehler):
            j.vertrag_erfuellen(v["vertrags_id"], beleg="Lieferschein-1", now_iso=_SPAETER)

    def test_erfuellung_unbekannter_id_verweigert(self):
        j = self.journal()
        with self.assertRaises(VertragsFehler):
            j.vertrag_erfuellen("0000000000000000", beleg="Lieferschein", now_iso=_SPAETER)

    def test_leerer_beleg_verweigert(self):
        j = self.journal()
        v = self.tausch_anlegen(j)
        with self.assertRaises(VertragsFehler):
            j.vertrag_erfuellen(v["vertrags_id"], beleg="  ", now_iso=_SPAETER)


class StornoTests(_JournalTest):
    def test_storno_belegt(self):
        j = self.journal()
        v = self.tausch_anlegen(j)
        j.vertrag_stornieren(v["vertrags_id"], grund="kein Bedarf", now_iso=_SPAETER)
        self.assertEqual(j.vertrags_stand(v["vertrags_id"])["status"], STATUS_STORNIERT)

    def test_doppel_storno_verweigert(self):
        j = self.journal()
        v = self.tausch_anlegen(j)
        j.vertrag_stornieren(v["vertrags_id"], grund="kein Bedarf", now_iso=_SPAETER)
        with self.assertRaises(VertragsFehler):
            j.vertrag_stornieren(v["vertrags_id"], grund="nochmal", now_iso=_SPAETER)

    def test_storno_unbekannter_id_verweigert(self):
        j = self.journal()
        with self.assertRaises(VertragsFehler):
            j.vertrag_stornieren("ffffffffffffffff", grund="kein Bedarf", now_iso=_SPAETER)


class JournalIntegritaetTests(_JournalTest):
    def test_ereignisse_werden_nie_veraendert(self):
        j = self.journal()
        v = self.tausch_anlegen(j)
        j.vertrag_erfuellen(v["vertrags_id"], beleg="Lieferschein-1", now_iso=_SPAETER)
        zeilen = [json.loads(z) for z in open(self.pfad, encoding="utf-8") if z.strip()]
        self.assertEqual([z["seq"] for z in zeilen], [0, 1])
        self.assertEqual(zeilen[0]["payload"]["ereignis"], EREIGNIS_ANGELEGT)
        # angelegtes Ereignis unangetastet: kein status-Rewrite im Payload
        self.assertNotIn("status", zeilen[0]["payload"])
        self.assertNotIn("status", zeilen[1]["payload"])

    def test_kette_valid_nach_rundlauf(self):
        j = self.journal()
        v = self.tausch_anlegen(j)
        j.vertrag_erfuellen(v["vertrags_id"], beleg="Lieferschein-1", now_iso=_SPAETER)
        j.vertrag_anlegen(
            verkaeufer="Dorf_B", kaeufer="Dorf_C", ware="Holz",
            menge=3.0, vertragsart=ART_GELD, preis_eur=12.0, now_iso=_SPAETER,
        )
        bericht = verify_chain(self.pfad)
        self.assertTrue(bericht["chain_valid"], bericht)
        self.assertEqual(bericht["records_checked"], 3)

    def test_manipulation_verweigert_oeffnen(self):
        j = self.journal()
        v = self.tausch_anlegen(j)
        j.vertrag_erfuellen(v["vertrags_id"], beleg="Lieferschein-1", now_iso=_SPAETER)
        zeilen = open(self.pfad, encoding="utf-8").readlines()
        satz = json.loads(zeilen[0])
        satz["payload"]["menge"] = 500.0  # Faelschung OHNE Neuverknuepfung
        zeilen[0] = json.dumps(satz, sort_keys=True, ensure_ascii=False) + "\n"
        with open(self.pfad, "w", encoding="utf-8") as fh:
            fh.writelines(zeilen)
        with self.assertRaises(ValueError):
            self.journal()  # MANIPULIERT != STARTFAEHIG

    def test_fremdes_journal_mit_tausch_fremden_eintraegen(self):
        j = self.journal()
        self.tausch_anlegen(j)
        stand = j.vertrags_stand("0" * 16)
        self.assertEqual(stand["status"], STATUS_UNBEKANNT)
        self.assertEqual(stand["ereignisse"], [])

    def test_schema_version_pinned(self):
        self.assertEqual(SCHEMA_VERSION, "V91_TAUSCH_VERTRAG.v1")

    def test_grenzen_dokumentiert(self):
        for grenze in (
            "LEDGER != BLOCKCHAIN",
            "VERTRAG != LIEFERUNG",
            "BELEG != WARE",
            "KEIN_GELDSYSTEM",
            "KEIN_NETZ",
            "FREIWILLIG",
            "SCRIPTED != INSTALLED",
        ):
            self.assertIn(grenze, GRENZEN)


class CliTests(_JournalTest):
    def test_self_check_exit_0(self):
        self.assertEqual(cli_main(["--self-check"]), 0)

    def test_falsche_cli_kombination_exit_2(self):
        self.assertEqual(cli_main(["--journal", self.pfad]), 2)

    def test_stand_abfragen(self):
        j = self.journal()
        v = self.tausch_anlegen(j)
        self.assertEqual(cli_main(["--journal", self.pfad, "--stand", v["vertrags_id"]]), 0)


class LebenszyklusHaertungTests(_JournalTest):
    """Haertung 11.12.2026: DOPPELANLEGEN != NEUER_VERTRAG,
    ZEITREISE != CHRONOLOGIE, TEXT != ZEIT (SONDE-nachgemessen am Bestand)."""

    def test_doppelanlege_verweigert(self):
        j = self.journal()
        self.tausch_anlegen(j)
        with self.assertRaises(VertragsFehler):
            self.tausch_anlegen(j)  # identische Params + identischer Zeitpunkt
        zeilen = [z for z in open(self.pfad, encoding="utf-8") if z.strip()]
        self.assertEqual(len(zeilen), 1)  # KEIN heimliches Duplikat

    def test_doppelanlege_nach_erfuellung_verweigert(self):
        # SONDE 1 vom 11.12.2026: Re-Anlege flippte ERFUELLT -> OFFEN
        j = self.journal()
        v = self.tausch_anlegen(j)
        j.vertrag_erfuellen(v["vertrags_id"], beleg="L-1", now_iso=_SPAETER)
        with self.assertRaises(VertragsFehler):
            self.tausch_anlegen(j)  # Retry desselben Aufrufs
        stand = j.vertrags_stand(v["vertrags_id"])
        self.assertEqual(stand["status"], STATUS_ERFUELLT)
        with self.assertRaises(VertragsFehler):
            j.vertrag_erfuellen(v["vertrags_id"], beleg="L-2", now_iso=_SPAETER)
        self.assertEqual(
            [e["ereignis"] for e in stand["ereignisse"]],
            [EREIGNIS_ANGELEGT, EREIGNIS_ERFUELLT],
        )

    def test_gleiche_params_anderer_zeitpunkt_neuer_vertrag(self):
        j = self.journal()
        a = self.tausch_anlegen(j, now_iso=_JETZT)
        b = self.tausch_anlegen(j, now_iso=_SPAETER)
        self.assertNotEqual(a["vertrags_id"], b["vertrags_id"])
        self.assertEqual(j.vertrags_stand(a["vertrags_id"])["status"], STATUS_OFFEN)
        self.assertEqual(j.vertrags_stand(b["vertrags_id"])["status"], STATUS_OFFEN)

    def test_zeitreise_erfuellung_verweigert(self):
        # SONDE 2 vom 11.12.2026: Erfuellung 9 Tage VOR Anlage war akzeptiert
        j = self.journal()
        v = self.tausch_anlegen(j)
        with self.assertRaises(VertragsFehler):
            j.vertrag_erfuellen(
                v["vertrags_id"], beleg="L-1", now_iso="2026-12-01T00:00:00Z"
            )
        self.assertEqual(j.vertrags_stand(v["vertrags_id"])["status"], STATUS_OFFEN)

    def test_zeitreise_storno_verweigert(self):
        j = self.journal()
        v = self.tausch_anlegen(j)
        with self.assertRaises(VertragsFehler):
            j.vertrag_stornieren(
                v["vertrags_id"], grund="Zeitreise", now_iso="2026-12-01T00:00:00Z"
            )
        self.assertEqual(j.vertrags_stand(v["vertrags_id"])["status"], STATUS_OFFEN)

    def test_gleiche_zeit_erfuellung_erlaubt(self):
        j = self.journal()
        v = self.tausch_anlegen(j)
        j.vertrag_erfuellen(v["vertrags_id"], beleg="L-1", now_iso=_JETZT)
        self.assertEqual(j.vertrags_stand(v["vertrags_id"])["status"], STATUS_ERFUELLT)

    def test_ungueltiges_datum_anlegen_verweigert(self):
        # SONDE 3 vom 11.12.2026: now_iso="quatsch-kein-datum" war akzeptiert
        j = self.journal()
        with self.assertRaises(VertragsFehler):
            j.vertrag_anlegen(
                verkaeufer="Dorf_A", kaeufer="Dorf_B", ware="Getreide",
                menge=10.0, vertragsart=ART_GELD, preis_eur=2.5,
                now_iso="quatsch-kein-datum",
            )
        self.assertFalse(pathlib.Path(self.pfad).exists())

    def test_ungueltiges_datum_erfuellung_verweigert(self):
        j = self.journal()
        v = self.tausch_anlegen(j)
        with self.assertRaises(VertragsFehler):
            j.vertrag_erfuellen(v["vertrags_id"], beleg="L-1", now_iso="morgen")

    def test_naive_zeitangabe_gilt_als_utc(self):
        # ANNAHME != MESSUNG: naive Angabe = UTC, hier gepinnt
        j = self.journal()
        v = j.vertrag_anlegen(
            verkaeufer="Dorf_A", kaeufer="Dorf_B", ware="Holz",
            menge=3.0, vertragsart=ART_GELD, preis_eur=5.0,
            now_iso="2026-12-10T14:00:00",
        )
        j.vertrag_erfuellen(
            v["vertrags_id"], beleg="L-1", now_iso="2026-12-10T15:00:00Z"
        )
        self.assertEqual(j.vertrags_stand(v["vertrags_id"])["status"], STATUS_ERFUELLT)

    def test_altlast_ungueltiger_angelegt_stempel_fail_closed(self):
        # Legacy-Journal (vor Haertung) mit ungueltigem ANGELEGT-Zeitstempel:
        # Erfuellung wird fail-closed verweigert (KEINE_STUMME_KORREKTUR)
        from controller.ledger import HashChainLedger
        j = self.journal()
        legacy = HashChainLedger(self.pfad)
        payload = {
            "schema": SCHEMA_VERSION,
            "ereignis": EREIGNIS_ANGELEGT,
            "vertrags_id": "abcd1234abcd1234",
            "zeitstempel": "kein-datum",
        }
        legacy.append(payload, timestamp="kein-datum")
        with self.assertRaises(VertragsFehler):
            j.vertrag_erfuellen("abcd1234abcd1234", beleg="L-1", now_iso=_SPAETER)

    def test_neue_grenzen_dokumentiert(self):
        for grenze in ("DOPPELANLEGEN != NEUER_VERTRAG", "ZEITREISE != CHRONOLOGIE"):
            self.assertIn(grenze, GRENZEN)


if __name__ == "__main__":
    unittest.main()
