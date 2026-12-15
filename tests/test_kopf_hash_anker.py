#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Tests fuer controller/kopf_hash_anker.py (Issue #815, Mitwirk-Punkt
"Externer Anker fuer das Register": veroeffentlichter Kopf-Hash je
Register-Version, schluessellos, fail-closed).

Ehrliche Grenzen:
- ANKER != BEWEIS: geprueft wird nur, ob kopf_hash + seq zur Pruefzeit
  zur gueltigen Kette passen. Autorenschaft bleibt offen
  (TAMPER-EVIDENT != AUTHENTISCH).
- Fixtures im Tempdir: KEINE realen Registerdaten, reale_messreihe bleibt
  NICHT_GEPRUEFT.
"""
from __future__ import annotations

import contextlib
import io
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from controller.kopf_hash_anker import (
    ANKER_FELDER,
    BESTAETIGT,
    NICHT_BESTAETIGT,
    SCHEMA,
    AnkerFehler,
    anker_erstellen,
    anker_pruefen,
    main,
    normalisiere_anker,
)
from controller.oeffentliche_vermerke import NICHT_GEPRUEFT, OeffentlicheVermerke

DATUM = "2026-12-15T18:00:00+00:00"


def _register_mit_zwei_vermerken(pfad: str) -> None:
    register = OeffentlicheVermerke(pfad)
    register.anlegen(
        {
            "kennung": "test-belegt",
            "datum": "2026-12-15T12:00:00+00:00",
            "behauptung": "Fixture: BELEGT braucht Quelle und Pruefung",
            "status": "BELEGT",
            "quelle": "fixture://test",
            "pruefung": "fixture-Pruefung, KEINE reale Messung",
        }
    )
    register.anlegen(
        {
            "kennung": "test-offen",
            "datum": "2026-12-15T12:01:00+00:00",
            "behauptung": "Fixture: offener Punkt bleibt NICHT_GEPRUEFT",
            "status": NICHT_GEPRUEFT,
        }
    )


class AnkerTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.pfad = str(pathlib.Path(self._tmp.name) / "vermerke.jsonl")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_anker_erstellen_und_pruefen_bestaetigt(self) -> None:
        _register_mit_zwei_vermerken(self.pfad)
        anker = anker_erstellen(self.pfad, "register-test", DATUM)
        self.assertEqual(anker["schema"], SCHEMA)
        self.assertEqual(anker["seq"], 2)
        self.assertEqual(len(anker["kopf_hash"]), 64)
        bericht = anker_pruefen(anker, self.pfad)
        self.assertEqual(bericht["status"], BESTAETIGT)
        self.assertEqual(bericht["kopf_jetzt"], anker["kopf_hash"])

    def test_anker_ist_deterministisch(self) -> None:
        _register_mit_zwei_vermerken(self.pfad)
        a = anker_erstellen(self.pfad, "register-test", DATUM)
        b = anker_erstellen(self.pfad, "register-test", DATUM)
        self.assertEqual(a, b)

    def test_append_veraendert_kopf_anker_nicht_mehr_bestaetigt(self) -> None:
        _register_mit_zwei_vermerken(self.pfad)
        anker = anker_erstellen(self.pfad, "register-test", DATUM)
        OeffentlicheVermerke(self.pfad).anlegen(
            {
                "kennung": "test-dritter",
                "datum": "2026-12-15T12:02:00+00:00",
                "behauptung": "Fixture: dritter Vermerk",
                "status": NICHT_GEPRUEFT,
            }
        )
        bericht = anker_pruefen(anker, self.pfad)
        self.assertEqual(bericht["status"], NICHT_BESTAETIGT)
        self.assertIn("KOPF_HASH_ABWEICHEND", bericht["grund"])
        self.assertIn("SEQ_ABWEICHEND", bericht["grund"])

    def test_falscher_kopf_hash_nicht_bestaetigt(self) -> None:
        _register_mit_zwei_vermerken(self.pfad)
        anker = anker_erstellen(self.pfad, "register-test", DATUM)
        anker["kopf_hash"] = "0" * 64
        bericht = anker_pruefen(anker, self.pfad)
        self.assertEqual(bericht["status"], NICHT_BESTAETIGT)
        self.assertIn("KOPF_HASH_ABWEICHEND", bericht["grund"])

    def test_manipuliertes_register_nicht_bestaetigt(self) -> None:
        _register_mit_zwei_vermerken(self.pfad)
        anker = anker_erstellen(self.pfad, "register-test", DATUM)
        with open(self.pfad, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"seq": 99, "tamper": True}) + "\n")
        bericht = anker_pruefen(anker, self.pfad)
        self.assertEqual(bericht["status"], NICHT_BESTAETIGT)

    def test_leeres_register_anker_moeglich(self) -> None:
        anker = anker_erstellen(self.pfad, "register-leer", DATUM)
        self.assertEqual(anker["seq"], 0)
        self.assertEqual(anker["kopf_hash"], "0" * 64)
        bericht = anker_pruefen(anker, self.pfad)
        self.assertEqual(bericht["status"], BESTAETIGT)

    def test_naives_datum_verweigert(self) -> None:
        _register_mit_zwei_vermerken(self.pfad)
        with self.assertRaises(AnkerFehler):
            anker_erstellen(self.pfad, "register-test", "2026-12-15T18:00:00")

    def test_unbekanntes_feld_verweigert(self) -> None:
        _register_mit_zwei_vermerken(self.pfad)
        anker = anker_erstellen(self.pfad, "register-test", DATUM)
        anker["hintertuer"] = "x"
        with self.assertRaises(AnkerFehler):
            normalisiere_anker(anker)

    def test_falsches_schema_verweigert(self) -> None:
        _register_mit_zwei_vermerken(self.pfad)
        anker = anker_erstellen(self.pfad, "register-test", DATUM)
        anker["schema"] = "v91.kopf_hash_anker.v2"
        with self.assertRaises(AnkerFehler):
            normalisiere_anker(anker)

    def test_secret_in_extern_ref_verweigert(self) -> None:
        _register_mit_zwei_vermerken(self.pfad)
        with self.assertRaises(AnkerFehler):
            anker_erstellen(self.pfad, "register-test", DATUM, extern_ref="token ghp_" + "A" * 36)

    def test_ungueltige_register_id_verweigert(self) -> None:
        _register_mit_zwei_vermerken(self.pfad)
        with self.assertRaises(AnkerFehler):
            anker_erstellen(self.pfad, "bad id!", DATUM)

    def test_ungueltiges_register_wird_nicht_anchored(self) -> None:
        # BELEGT ohne Quelle landet nicht im Register; direkter Schreibzugriff
        # simuliert ein semantisch ungueltiges Register (fail-closed).
        from controller.ledger import HashChainLedger

        ledger = HashChainLedger(self.pfad)
        ledger.append(
            {"kennung": "kaputt", "datum": DATUM, "behauptung": "x", "status": "BELEGT"},
            DATUM,
        )
        with self.assertRaises(AnkerFehler):
            anker_erstellen(self.pfad, "register-test", DATUM)

    def test_extern_ref_wird_uebernommen(self) -> None:
        _register_mit_zwei_vermerken(self.pfad)
        anker = anker_erstellen(self.pfad, "register-test", DATUM, extern_ref="https://example.org/anker/2026-12-15")
        self.assertEqual(anker["extern_ref"], "https://example.org/anker/2026-12-15")
        self.assertIn("extern_ref", ANKER_FELDER)

    def test_self_check_exit_0(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main(["--self-check"])
        self.assertEqual(code, 0)
        self.assertIn('"PASS"', buf.getvalue())

    def test_cli_anker_und_pruefen(self) -> None:
        _register_mit_zwei_vermerken(self.pfad)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main(["anker", self.pfad, "--register-id", "register-test", "--datum", DATUM])
        self.assertEqual(code, 0)
        anker = json.loads(buf.getvalue())
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main(["pruefen", self.pfad, "--anker-json", json.dumps(anker)])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(buf.getvalue())["status"], BESTAETIGT)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = main(["pruefen", self.pfad, "--anker-json", json.dumps({"schema": "falsch"})])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
