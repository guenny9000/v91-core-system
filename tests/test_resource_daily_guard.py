#!/usr/bin/env python3
"""Tests fuer controller/resource_daily_guard.py (Betreiber-Regel 4).

NUR tempfile und eigene Erzeugung: kein Netz, kein fremdes Ledger,
kein Schreiben des Guards selbst (NUR_LESER wird mitgeprueft).
"""

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from controller import ledger
from controller import resource_daily_guard as guard


def _valid_payload(metrik="netzlast_mw", region="de", wert=52870.2,
                   quelle_ts="2026-12-07T00:30:00+00:00"):
    return {
        "sensor_id": "energy-charts:de", "quelle": "energy-charts",
        "metrik": metrik, "region": region, "wert": wert,
        "status": "VALID", "einheit": "MW", "quelle_ts": quelle_ts,
        "ablauf_ts_utc": "2026-12-07T02:00:00+00:00",
        "abruf_ohne_key": True, "zeitfenster_stunden": 24,
    }


def _unknown_payload(metrik="erneuerbar_anteil_erzeugung", region="de"):
    return {
        "sensor_id": "energy-charts:de", "quelle": "energy-charts",
        "metrik": metrik, "region": region, "wert": None,
        "status": "NICHT_GEPRUEFT", "fehler_status": "QUARANTINE",
        "grund": "test", "quelle_ts": None,
        "ablauf_ts_utc": "2026-12-07T02:00:00+00:00",
        "abruf_ohne_key": True, "zeitfenster_stunden": 24,
    }


class ResourceDailyGuardTests(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ledger_pfad = os.path.join(self._tmp.name, "pilot.jsonl")

    def tearDown(self):
        self._tmp.cleanup()

    def _anhaengen(self, payload):
        inst = ledger.HashChainLedger(self.ledger_pfad)
        return inst.append(payload, timestamp=datetime.now(timezone.utc).isoformat())

    def test_unveraendert_wird_duplikat(self):
        """wert UND quelle_ts identisch -> UNVERAENDERT (kein Record noetig)."""
        self._anhaengen(_valid_payload())
        kandidat = _valid_payload()  # exakt gleicher wert + quelle_ts
        ergebnisse = guard.entscheide(self.ledger_pfad, [kandidat])
        self.assertEqual(ergebnisse[0]["aktion"], "UNVERAENDERT")

    def test_geaenderter_wert_wird_angefuegt(self):
        """Anderer wert -> ANHAENGEN (Betreiber-Regel 4 nur bei UNVERAENDERT)."""
        self._anhaengen(_valid_payload())
        kandidat = _valid_payload(wert=53123.7)
        ergebnisse = guard.entscheide(self.ledger_pfad, [kandidat])
        self.assertEqual(ergebnisse[0]["aktion"], "ANHAENGEN")

    def test_geaenderte_quelle_ts_wird_angefuegt(self):
        """Gleicher wert, neuer quelle_ts -> ANHAENGEN (neuer Slot)."""
        self._anhaengen(_valid_payload())
        kandidat = _valid_payload(quelle_ts="2026-12-08T00:30:00+00:00")
        ergebnisse = guard.entscheide(self.ledger_pfad, [kandidat])
        self.assertEqual(ergebnisse[0]["aktion"], "ANHAENGEN")

    def test_kein_vorrecord_wird_angefuegt(self):
        """Leeres Ledger -> jeder Kandidat ist neu (fail-offen, kein Raten)."""
        kandidat = _valid_payload()
        ergebnisse = guard.entscheide(self.ledger_pfad, [kandidat])
        self.assertEqual(ergebnisse[0]["aktion"], "ANHAENGEN")

    def test_unknown_wird_nie_duplikat(self):
        """UNKNOWN (wert null) ist KEIN Duplikat-Beweis (UNKNOWN != PASS):
        auch ein zweiter UNKNOWN-Kandidat bleibt ANHAENGEN, jeder Abruf
        bleibt dokumentiert."""
        self._anhaengen(_unknown_payload())
        ergebnisse = guard.entscheide(
            self.ledger_pfad, [_unknown_payload(), _valid_payload()])
        self.assertEqual(ergebnisse[0]["aktion"], "ANHAENGEN")
        self.assertEqual(ergebnisse[1]["aktion"], "ANHAENGEN")

    def test_unknown_vorrecord_blockiert_nicht(self):
        """Nach einem UNKNOWN-Vorrecord ist ein VALID-Kandidat neu, auch bei
        zufaellig gleichem wert-Feld."""
        self._anhaengen(_unknown_payload())
        kandidat = _valid_payload(metrik="erneuerbar_anteil_erzeugung")
        kandidat["quelle_ts"] = None
        ergebnisse = guard.entscheide(self.ledger_pfad, [kandidat])
        self.assertEqual(ergebnisse[0]["aktion"], "ANHAENGEN")

    def test_region_trennt_records(self):
        """(metrik, region) ist der Schluessel: andere Region ist neu."""
        self._anhaengen(_valid_payload(region="de"))
        kandidat = _valid_payload(region="at")
        ergebnisse = guard.entscheide(self.ledger_pfad, [kandidat])
        self.assertEqual(ergebnisse[0]["aktion"], "ANHAENGEN")

    def test_exakter_vergleich_ohne_toleranz(self):
        """52870.2 != 52870.200001 (EXAKT, KEINE Toleranz, keine Rundung)."""
        self._anhaengen(_valid_payload())
        kandidat = _valid_payload(wert=52870.200001)
        ergebnisse = guard.entscheide(self.ledger_pfad, [kandidat])
        self.assertEqual(ergebnisse[0]["aktion"], "ANHAENGEN")

    def test_invalid_kette_fail_closed(self):
        """INVALID-Kette -> Exception, KEINE Entscheidung (fail-closed)."""
        self._anhaengen(_valid_payload())
        with open(self.ledger_pfad, encoding="utf-8") as fh:
            zeilen = fh.readlines()
        manipuliert = json.loads(zeilen[0])
        manipuliert["payload"]["wert"] = 1.0
        zeilen[0] = json.dumps(manipuliert, sort_keys=True) + "\n"
        with open(self.ledger_pfad, "w", encoding="utf-8") as fh:
            fh.writelines(zeilen)
        with self.assertRaises(ValueError):
            guard.entscheide(self.ledger_pfad, [_valid_payload()])

    def test_fehlende_pflichtfelder_fail_closed(self):
        with self.assertRaises(ValueError):
            guard.entscheide(self.ledger_pfad, [{"metrik": "netzlast_mw"}])
        with self.assertRaises(ValueError):
            guard.entscheide(self.ledger_pfad, ["kein objekt"])

    def test_guard_schreibt_nie(self):
        """NUR_LESER: entscheide veraendert die Ledger-Datei nicht."""
        self._anhaengen(_valid_payload())
        vor = os.path.getsize(self.ledger_pfad)
        guard.entscheide(self.ledger_pfad, [_valid_payload()])
        self.assertEqual(os.path.getsize(self.ledger_pfad), vor)

    def test_mehrere_metriken_und_kandidaten(self):
        """Mischung wie im echten Lauf: eine unveraendert, eine neu."""
        self._anhaengen(_valid_payload())  # netzlast seq 0
        self._anhaengen(_valid_payload(
            metrik="erneuerbar_anteil_erzeugung", wert=0.41,
            quelle_ts="2026-12-07T00:30:00+00:00"))
        ergebnisse = guard.entscheide(self.ledger_pfad, [
            _valid_payload(),  # unveraendert
            _valid_payload(metrik="erneuerbar_anteil_erzeugung", wert=0.43),
        ])
        aktionen = [e["aktion"] for e in ergebnisse]
        self.assertEqual(aktionen, ["UNVERAENDERT", "ANHAENGEN"])

    # -- In-Batch-Sequenz (Haertung 07.12.2026) --------------------------

    def test_in_batch_duplikat_wird_unveraendert(self):
        """Regel 4 gilt VOR JEDEM Append: Zwei EXAKT identische
        VALID-Kandidaten im SELBEN Batch -> [ANHAENGEN, UNVERAENDERT]
        (vor der Haertung: beide ANHAENGEN = gemessene Luecke)."""
        ergebnisse = guard.entscheide(
            self.ledger_pfad, [_valid_payload(), _valid_payload()])
        aktionen = [e["aktion"] for e in ergebnisse]
        self.assertEqual(aktionen, ["ANHAENGEN", "UNVERAENDERT"])

    def test_in_batch_dreifach_nur_ein_anhaengen(self):
        """Drei EXAKT identische Kandidaten -> genau EIN ANHAENGEN."""
        ergebnisse = guard.entscheide(
            self.ledger_pfad,
            [_valid_payload(), _valid_payload(), _valid_payload()])
        aktionen = [e["aktion"] for e in ergebnisse]
        self.assertEqual(aktionen,
                         ["ANHAENGEN", "UNVERAENDERT", "UNVERAENDERT"])

    def test_in_batch_wertwechsel_dann_gleich(self):
        """Aenderung zwischendurch: [w1, w2, w2] ->
        [ANHAENGEN, ANHAENGEN, UNVERAENDERT] (Sequenz zaehlt)."""
        ergebnisse = guard.entscheide(self.ledger_pfad, [
            _valid_payload(wert=50000.1),
            _valid_payload(wert=50100.2),
            _valid_payload(wert=50100.2),
        ])
        aktionen = [e["aktion"] for e in ergebnisse]
        self.assertEqual(aktionen,
                         ["ANHAENGEN", "ANHAENGEN", "UNVERAENDERT"])

    def test_in_batch_unknown_bleibt_angefuegt(self):
        """UNKNOWN-Kandidaten werden auch im selben Batch NICHT
        unterdrueckt: jeder Abruf bleibt dokumentiert (UNCHANGED)."""
        ergebnisse = guard.entscheide(
            self.ledger_pfad, [_unknown_payload(), _unknown_payload()])
        aktionen = [e["aktion"] for e in ergebnisse]
        self.assertEqual(aktionen, ["ANHAENGEN", "ANHAENGEN"])

    def test_in_batch_sequenz_schreibt_nie(self):
        """NUR_LESER trotz Sequenzpflege: Ledger-Datei unveraendert,
        auch wenn interne Mappe weitergefuehrt wird."""
        self._anhaengen(_valid_payload(wert=50000.1))
        vor = os.path.getsize(self.ledger_pfad)
        guard.entscheide(self.ledger_pfad, [
            _valid_payload(wert=50100.2),
            _valid_payload(wert=50100.2),
        ])
        self.assertEqual(os.path.getsize(self.ledger_pfad), vor)

    def test_self_check_meldet_in_batch_sequenz(self):
        """self_check dokumentiert die Batch-Sequenz ehrlich."""
        antwort = guard.self_check()
        self.assertTrue(antwort["in_batch_sequenz"])
        self.assertIn("je Append", antwort["regel"])

    def test_cli_self_check(self):
        """CLI --self-check: kein Ledger, kein Netz, exit 0."""
        import subprocess
        modul_pfad = os.path.join(_REPO_ROOT, "controller",
                                  "resource_daily_guard.py")
        proc = subprocess.run(
            [sys.executable, modul_pfad, "--self-check"],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0)
        antwort = json.loads(proc.stdout)
        self.assertFalse(antwort["schreibt"])

    def test_cli_check_unveraendert(self):
        """CLI --check am echten Ledger-Typ: UNVERAENDERT, exit 0."""
        self._anhaengen(_valid_payload())
        import subprocess
        modul_pfad = os.path.join(_REPO_ROOT, "controller",
                                  "resource_daily_guard.py")
        kandidat = json.dumps([_valid_payload()], ensure_ascii=False)
        proc = subprocess.run(
            [sys.executable, modul_pfad, "--ledger", self.ledger_pfad,
             "--check", kandidat],
            capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0)
        antwort = json.loads(proc.stdout)
        self.assertEqual(antwort[0]["aktion"], "UNVERAENDERT")


if __name__ == "__main__":
    unittest.main()
