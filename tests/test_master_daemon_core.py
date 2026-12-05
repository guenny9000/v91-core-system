"""Tests fuer den V91 Master-Daemon-Kern (MECHANISMUS, kein Daemon-Prozess).

Alle Daten sind SYNTHETIC_TEST_DATA in tempfile-Verzeichnissen; kein
Netzwerk, keine fremden Pfade, keine Runner-Annahmen.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from controller import master_daemon_core as mdc
from controller import ledger as ledger_modul
from controller.evidence_report import load_report, verify_report
from controller.ledger import GENESIS, compute_hash

# Sonden gegen den KERNQUELLETEXT; Konkatenation, damit die Sonde
# sich nicht selbst trifft (Muster wie controller/fiction_scan.py).
_ENDOOSLOOP_SONDE = "while" + " True"
_TOKEN_SONDEN = tuple([
    "PERMA" + "NENT", "ETER" + "NAL", "IMMUTA" + "BLE", "UNBREAK" + "ABLE"
])

KERN_QUELLE = Path(mdc.__file__).read_text(encoding="utf-8")
DOC_PATH = Path(__file__).resolve().parents[1] / "docs" / "V91-MASTER-DAEMON-KERN-20261205.md"


def schreibe_ledger(verzeichnis, name="ledger.jsonl", eintraege=2, manipuliert=False):
    """Gueltige (oder gezielt manipulierte) Testkette; REUSE compute_hash."""
    pfad = Path(verzeichnis) / name
    prev = GENESIS
    zeilen = []
    for seq in range(eintraege):
        ts = f"2026-12-05T00:0{seq}:00+00:00"
        payload = {"modul": "test", "seq": seq, "hinweis": "SYNTHETIC_TEST_DATA"}
        hash_ = compute_hash(prev, seq, ts, payload)
        zeilen.append(json.dumps(
            {"seq": seq, "timestamp": ts, "prev_hash": prev,
             "hash": hash_, "payload": payload}, ensure_ascii=False))
        prev = hash_
    if manipuliert and zeilen:
        rec = json.loads(zeilen[0])
        rec["payload"]["seq"] = 99  # Payload ohne Neuberechnung der Kette
        zeilen[0] = json.dumps(rec, ensure_ascii=False)
    pfad.write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    return str(pfad)


class ZyklusTests(unittest.TestCase):
    def test_gueltige_kette_verifiziert(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = schreibe_ledger(tmp)
            ergebnis = mdc.run_cycle([pfad])
        zyklus = ergebnis["zyklus"]
        self.assertEqual(zyklus["zyklus_status"], "VERIFIZIERT")
        self.assertEqual(zyklus["messungen"][0]["befund"], "VERIFIZIERT")
        self.assertEqual(zyklus["messungen"][0]["status"], "BELEGT")
        self.assertEqual(zyklus["messungen"][0]["records"], 2)

    def test_manipulierte_kette_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = schreibe_ledger(tmp, manipuliert=True)
            ergebnis = mdc.run_cycle([pfad])
        zyklus = ergebnis["zyklus"]
        self.assertEqual(zyklus["zyklus_status"], "MANIPULIERT")
        self.assertEqual(zyklus["messungen"][0]["befund"], "MANIPULIERT")
        self.assertIn("HASH_MISMATCH", zyklus["messungen"][0]["details"])

    def test_fehlende_ledger_unknown_nie_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            ergebnis = mdc.run_cycle([str(Path(tmp) / "gibt-es-nicht.jsonl")])
        zyklus = ergebnis["zyklus"]
        self.assertEqual(zyklus["zyklus_status"], "UNKNOWN")
        self.assertEqual(zyklus["messungen"][0]["befund"], "FEHLT")
        self.assertEqual(zyklus["messungen"][0]["status"], "UNKNOWN")

    def test_leere_ledger_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = str(Path(tmp) / "leer.jsonl")
            Path(pfad).write_text("", encoding="utf-8")
            ergebnis = mdc.run_cycle([pfad])
        zyklus = ergebnis["zyklus"]
        self.assertEqual(zyklus["zyklus_status"], "UNKNOWN")
        self.assertEqual(zyklus["messungen"][0]["befund"], "LEER")

    def test_verzeichnis_als_pfad_unlesbar_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Ein Verzeichnis ist keine Datei: UNLESBAR, nie VERIFIZIERT.
            ergebnis = mdc.run_cycle([tmp])
        zyklus = ergebnis["zyklus"]
        self.assertEqual(zyklus["zyklus_status"], "UNKNOWN")
        self.assertEqual(zyklus["messungen"][0]["befund"], "UNLESBAR")

    def test_lesefehler_unknown(self):
        # OSError aus der Kettenpruefung (z. B. Dateirechte) -> UNKNOWN.
        with tempfile.TemporaryDirectory() as tmp:
            pfad = schreibe_ledger(tmp)
            with mock.patch.object(
                mdc, "verify_chain", side_effect=OSError("Lesefehler im Test")
            ):
                ergebnis = mdc.run_cycle([pfad])
        zyklus = ergebnis["zyklus"]
        self.assertEqual(zyklus["zyklus_status"], "UNKNOWN")
        self.assertEqual(zyklus["messungen"][0]["befund"], "UNLESBAR")

    def test_mischung_manipuliert_uebersteuert(self):
        with tempfile.TemporaryDirectory() as tmp:
            gut = schreibe_ledger(tmp, name="gut.jsonl")
            boese = schreibe_ledger(tmp, name="boese.jsonl", manipuliert=True)
            ergebnis = mdc.run_cycle([gut, boese])
        self.assertEqual(ergebnis["zyklus"]["zyklus_status"], "MANIPULIERT")

    def test_zyklus_report_kanonisch(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = schreibe_ledger(tmp)
            ergebnis = mdc.run_cycle([pfad])
        report = ergebnis["evidence_report"]
        ok, reason = verify_report(report)
        self.assertTrue(ok, reason)
        self.assertEqual(report["producer"], "v91-master-daemon-kern")
        self.assertGreaterEqual(len(report["items"]), 4)
        self.assertEqual(report["checksum"], ergebnis["zyklus"]["evidence_report_checksum"])

    def test_run_cycle_ohne_pfade_fail_closed(self):
        with self.assertRaises(mdc.MasterDaemonKernError):
            mdc.run_cycle([])
        with self.assertRaises(mdc.MasterDaemonKernError):
            mdc.run_cycle("keine-liste")  # type: ignore[arg-type]


class EhrlichkeitsPins(unittest.TestCase):
    def test_kein_endlosloop_im_kernquelletext(self):
        self.assertNotIn(_ENDOOSLOOP_SONDE, KERN_QUELLE)

    def test_keine_festlegungs_tokens_im_kernquelletext(self):
        for sonde in _TOKEN_SONDEN:
            self.assertNotIn(sonde, KERN_QUELLE,
                             "Festlegungs-Token im Kernquelletext: " + sonde)

    def test_reuse_pin_verify_chain_nicht_dupliziert(self):
        # Die Kettenpruefung MUSS die alleinverbindliche Implementierung
        # aus controller/ledger.py sein (Identitaet, keine Kopie, kein
        # eigenes Hashing im Kern).
        self.assertIs(mdc.verify_chain, ledger_modul.verify_chain)
        self.assertNotIn("def compute_hash", KERN_QUELLE)
        self.assertNotIn("hashlib", KERN_QUELLE)

    def test_wiederholung_ist_os_timer(self):
        self.assertEqual(mdc.WIEDERHOLUNG, "OS_TIMER_NICHT_PROZESSLOOP")
        self.assertIn(mdc.WIEDERHOLUNG, KERN_QUELLE)

    def test_kernprinzipien_vollstaendig_mit_kanon(self):
        self.assertEqual(len(mdc.KERNPRINZIPIEN), 7)
        for name, kanon in mdc.KERNPRINZIPIEN:
            self.assertTrue(name.strip())
            self.assertTrue(kanon.strip())
        namen = [n for n, _ in mdc.KERNPRINZIPIEN]
        self.assertEqual(namen, [
            "WAHRHEIT_VOR_GESCHWINDIGKEIT", "LEBEN_VOR_EFFIZIENZ",
            "SCHOEPFUNG_BEWAHREN", "FRIEDEN_STIFTEN", "FREIHEIT_WAHREN",
            "GERECHTIGKEIT_SICHERN", "KREISLAUFFAEHIG",
        ])

    def test_betreiber_bezeichnung_ehrlich(self):
        self.assertIn("NICHT Teil der V91-Markensequenz", mdc.BETREIBER_BEZEICHNUNG)


class CliTests(unittest.TestCase):
    def test_self_check_exit_0(self):
        self.assertEqual(mdc.main(["self-check"]), 0)

    def test_cycle_gueltig_exit_0(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = schreibe_ledger(tmp)
            self.assertEqual(mdc.main(["cycle", "--ledger", pfad]), 0)

    def test_cycle_manipuliert_exit_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = schreibe_ledger(tmp, manipuliert=True)
            self.assertEqual(mdc.main(["cycle", "--ledger", pfad]), 1)

    def test_cycle_fehlend_exit_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = str(Path(tmp) / "gibt-es-nicht.jsonl")
            self.assertEqual(mdc.main(["cycle", "--ledger", pfad]), 1)

    def test_cycle_schreibt_kanonischen_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = schreibe_ledger(tmp)
            aus = str(Path(tmp) / "zyklus-report.json")
            self.assertEqual(mdc.main(["cycle", "--ledger", pfad, "--out", aus]), 0)
            report = load_report(aus)
            ok, reason = verify_report(report)
            self.assertTrue(ok, reason)


@unittest.skipUnless(DOC_PATH.exists(), "vollstaendiger Baum (docs/ vorhanden)")
class DokuPins(unittest.TestCase):
    def test_doku_ascii_pure(self):
        text = DOC_PATH.read_text(encoding="utf-8")
        for i, zeile in enumerate(text.splitlines(), 1):
            for zeichen in zeile:
                self.assertLessEqual(ord(zeichen), 127,
                                     f"Nicht-ASCII in Zeile {i}: {zeichen!r}")

    def test_doku_pinnt_die_ehrliche_bauform(self):
        text = DOC_PATH.read_text(encoding="utf-8")
        for phrase in ("OS_TIMER_NICHT_PROZESSLOOP", "KEINE_GARANTIE",
                       "verify_chain", "evidence_report", "REUSE"):
            self.assertIn(phrase, text)

    def test_doku_weist_festlegungen_als_nicht_gebaut_aus(self):
        text = DOC_PATH.read_text(encoding="utf-8")
        # Die Token des Entwurfs duermen in der Doku nur als benannte,
        # zurueckgewiesene NICHT-BAU-Entscheidung vorkommen.
        self.assertIn("NICHT GEBAUT", text)
        self.assertIn("Endlos-Loop", text)


if __name__ == "__main__":
    unittest.main()
