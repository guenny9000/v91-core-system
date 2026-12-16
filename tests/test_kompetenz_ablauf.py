#!/usr/bin/env python3
"""Tests fuer controller/kompetenz_ablauf.py (PR #831 Befund B, Block 23a).

Ehrliche Testgrenzen:
- Gebaut wird auf ECHTEN Hash-Ketten (controller/ledger.HashChainLedger);
  keine Mock-Ledger, keine zweite Kettenlogik.
- Kein Datum in der Zukunft, keine erfundenen Personen; Pruefer bleiben
  Pseudonym-Stubs ('pruefer-a'/'pruefer-b', DIGEST != PERSON).
- Reine stdlib; Tests erzeugen ihre Dateien ausschliesslich unter tempfile.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)

from controller.ledger import HashChainLedger  # noqa: E402
from controller import kompetenz_ablauf as ka  # noqa: E402

JEZT = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)
STUFE2 = 24
STUFE3 = 12


def baue_ledger(ereignisse: list[tuple[str, dict]]) -> str:
    """Echte Kette: (timestamp, payload)-Paare in frischer JSONL-Datei."""
    griff = tempfile.NamedTemporaryFile(
        mode="w", suffix=".jsonl", delete=False, encoding="utf-8"
    )
    griff.close()
    os.unlink(griff.name)
    ledger = HashChainLedger(griff.name)
    for timestamp, payload in ereignisse:
        ledger.append(payload, timestamp)
    return griff.name


def nachweis(art: str, datum: str, modul: str = "modul-x") -> tuple[str, dict]:
    return (datum.replace(" ", "T"), {
        "ereignis": "NACHWEIS", "modul_id": modul, "art": art,
        "quelle": "testbeleg", "datum": datum,
    })


def freigabe(modul: str = "modul-x", timestamp: str = "2026-06-01T00:00:00Z") -> tuple[str, dict]:
    return (timestamp, {
        "ereignis": "VIER_AUGEN", "modul_id": modul,
        "pruefer_digest": ["a", "b"], "freigegeben": True,
    })


class TestAblaufbewertung(unittest.TestCase):
    def test_gueltig_innerhalb_frist(self):
        pfad = baue_ledger([nachweis("PRAXIS", "2026-06-01T00:00:00+00:00"), freigabe()])
        out = ka.bewerte_register(pfad, modul_id="modul-x", stufe=2, jetzt=JEZT)
        self.assertEqual(out["status"], "BELEGT_GUELTIG")
        self.assertEqual(out["intervall_monate"], STUFE2)
        self.assertEqual(out["gueltig_bis"], "2028-06-01T00:00:00+00:00")
        os.unlink(pfad)

    def test_abgelaufen_stufe3(self):
        pfad = baue_ledger([nachweis("PRAXIS", "2025-06-01T00:00:00+00:00"), freigabe(timestamp="2025-06-01T00:00:00Z")])
        out = ka.bewerte_register(pfad, modul_id="modul-x", stufe=3, jetzt=JEZT)
        self.assertEqual(out["status"], "ABGELAUFEN")
        self.assertEqual(out["grund"], "PRUEFFRIST_UEBERSCHRITTEN")
        os.unlink(pfad)

    def test_stufe1_unbefristet(self):
        pfad = baue_ledger([nachweis("EXTERNE_QUALIFIKATION", "2020-01-01T00:00:00+00:00"), freigabe()])
        out = ka.bewerte_register(pfad, modul_id="modul-x", stufe=1, jetzt=JEZT)
        self.assertEqual(out["status"], "BELEGT_UNBEFRISTET")
        self.assertIn("UNBEFRISTET != EWIG", out["hinweis"])
        os.unlink(pfad)

    def test_nicht_belegt_ohne_praxis(self):
        pfad = baue_ledger([nachweis("TEILNAHME", "2026-06-01T00:00:00+00:00"), freigabe()])
        out = ka.bewerte_register(pfad, modul_id="modul-x", stufe=2, jetzt=JEZT)
        self.assertEqual(out["status"], "NICHT_BELEGT")
        self.assertEqual(out["registerstatus"], "IN_PRUEFUNG")
        os.unlink(pfad)

    def test_fremdmodule_verdraengt(self):
        pfad = baue_ledger([
            nachweis("PRAXIS", "2010-01-01T00:00:00+00:00", modul="anderes"),
            freigabe(modul="anderes"),
            nachweis("PRAXIS", "2026-06-01T00:00:00+00:00", modul="modul-x"),
            freigabe(modul="modul-x"),
        ])
        out = ka.bewerte_register(pfad, modul_id="modul-x", stufe=2, jetzt=JEZT)
        self.assertEqual(out["status"], "BELEGT_GUELTIG")
        os.unlink(pfad)

    def test_naives_nachweisdatum_fail_closed(self):
        pfad = baue_ledger([nachweis("PRAXIS", "2026-06-01"), freigabe()])
        out = ka.bewerte_register(pfad, modul_id="modul-x", stufe=2, jetzt=JEZT)
        self.assertEqual(out["status"], "UNKNOWN")
        self.assertEqual(out["grund"], "ZEITSTEMPEL_UNGUELTIG")
        os.unlink(pfad)

    def test_manipulierte_kette_fail_closed(self):
        pfad = baue_ledger([nachweis("PRAXIS", "2026-06-01T00:00:00+00:00"), freigabe()])
        with open(pfad, "a", encoding="utf-8") as griff:
            griff.write(json.dumps({"seq": 99, "gefaelscht": True}) + "\n")
        out = ka.bewerte_register(pfad, modul_id="modul-x", stufe=2, jetzt=JEZT)
        self.assertEqual(out["status"], "UNKNOWN")
        self.assertEqual(out["grund"], "KETTE_UNGUELTIG")
        os.unlink(pfad)

    def test_unbekannte_stufe_fail_closed(self):
        out = ka.bewerte_register("gibtsnicht.jsonl", modul_id="modul-x", stufe=7, jetzt=JEZT)
        self.assertEqual(out["status"], "UNKNOWN")
        self.assertEqual(out["grund"], "STUFE_UNBEKANNT")

    def test_naives_jetzt_fail_closed(self):
        pfad = baue_ledger([nachweis("PRAXIS", "2026-06-01T00:00:00+00:00"), freigabe()])
        out = ka.bewerte_register(pfad, modul_id="modul-x", stufe=2, jetzt=datetime(2026, 12, 16))
        self.assertEqual(out["status"], "UNKNOWN")
        os.unlink(pfad)

    def test_ungueltiges_intervall_fail_closed(self):
        pfad = baue_ledger([nachweis("PRAXIS", "2026-06-01T00:00:00+00:00"), freigabe()])
        ereignisse = ka.lies_ereignisse_mit_zeit(pfad)
        with self.assertRaises(ValueError):
            ka.bewerte_ablauf(ereignisse, intervall_monate=-1, jetzt=JEZT)
        with self.assertRaises(ValueError):
            ka.bewerte_ablauf(ereignisse, intervall_monate="24", jetzt=JEZT)
        os.unlink(pfad)

    def test_monatsende_clamp(self):
        basis = datetime(2024, 1, 31, tzinfo=timezone.utc)
        stich = ka._plus_monate(basis, 1)
        self.assertEqual((stich.year, stich.month, stich.day), (2024, 2, 29))
        stich2 = ka._plus_monate(basis, 13)
        self.assertEqual((stich2.year, stich2.month, stich2.day), (2025, 2, 28))

    def test_nachweis_vor_freigabe_basis_folio(self):
        # Freigabe ist juenger und bestimmt die Gueltigkeitsbasis.
        pfad = baue_ledger([
            nachweis("PRAXIS", "2024-01-01T00:00:00+00:00"),
            freigabe(timestamp="2026-12-01T00:00:00Z"),
        ])
        out = ka.bewerte_register(pfad, modul_id="modul-x", stufe=2, jetzt=JEZT)
        self.assertEqual(out["status"], "BELEGT_GUELTIG")
        self.assertEqual(out["gueltigkeitsbasis"], "2026-12-01T00:00:00+00:00")
        os.unlink(pfad)


class TestStatuskatalog(unittest.TestCase):
    def test_ausgabe_status_kennt_abgelaufen(self):
        self.assertIn("ABGELAUFEN", ka.AUSGABE_STATUS)
        self.assertIn("BELEGT_GUELTIG", ka.AUSGABE_STATUS)
        self.assertIn("UNKNOWN", ka.AUSGABE_STATUS)

    def test_massgebliche_arten_ohne_teilnahme(self):
        self.assertEqual(ka.NACHWEIS_ARTEN_MASSGEBLICH, ("PRAXIS", "EXTERNE_QUALIFIKATION"))


class TestCLI(unittest.TestCase):
    def test_self_check_exit_0(self):
        prozess = subprocess.run(
            [sys.executable, os.path.join(REPO, "controller", "kompetenz_ablauf.py"), "--self-check"],
            capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(prozess.returncode, 0, prozess.stderr)
        bericht = json.loads(prozess.stdout)
        self.assertTrue(bericht["getestet"])
        self.assertEqual(bericht["reale_registerdaten"], "NICHT_GEPRUEFT")

    def test_cli_abgelaufen_exit_1(self):
        pfad = baue_ledger([nachweis("PRAXIS", "2024-01-01T00:00:00+00:00"), freigabe(timestamp="2024-01-02T00:00:00Z")])
        prozess = subprocess.run(
            [sys.executable, os.path.join(REPO, "controller", "kompetenz_ablauf.py"),
             "--ledger", pfad, "--modul", "modul-x", "--stufe", "2",
             "--jetzt", "2026-12-16T12:00:00+00:00"],
            capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(prozess.returncode, 1, prozess.stderr + prozess.stdout)
        self.assertEqual(json.loads(prozess.stdout)["status"], "ABGELAUFEN")
        os.unlink(pfad)

    def test_cli_pflichtfelder_exit_2(self):
        prozess = subprocess.run(
            [sys.executable, os.path.join(REPO, "controller", "kompetenz_ablauf.py")],
            capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(prozess.returncode, 2)


if __name__ == "__main__":
    unittest.main()
