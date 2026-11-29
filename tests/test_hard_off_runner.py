"""Tests fuer controller/hard_off_runner.py (HARD_OFF-Entscheidungslauf).

Kette: MESSUNG -> ENTSCHEIDUNG (Regelkreis) -> AUTORISIERUNG
(Verbund-Vertrag, nur fuer SCHALT-Aktionen) -> BEFEHL-VERBUCHUNG
(HashChainLedger). ENTSCHEIDUNG != VOLLZUG: ausfuehrung bleibt
NICHT_GEPRUEFT_KEIN_ADAPTER, unlesbare Messpunkte werden als
GESPERRT-Record verbucht, NIEMALS uebersprungen.
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from controller.hard_off_controller import (  # noqa: E402
    AKTION_GESPERRT,
    AKTION_SCHALT_AN,
    AKTION_SCHALT_AUS,
    HardOffConfigError,
    SystemConfig,
)
from controller.hard_off_runner import (  # noqa: E402
    AKTION_ZU_VERTRAG,
    AUSFUEHRUNG_STATUS,
    DEFAULT_PEER_ID,
    SERIES_SCHEMA,
    SeriesFehler,
    default_autorisierer,
    laufe_reihe,
    parse_series_zeile,
)
from controller.ledger import HashChainLedger, verify_chain  # noqa: E402


def _punkt(minute, surplus, meter=True, wake=True, core=False,
           stamp=None):
    return {
        "schema": SERIES_SCHEMA,
        "timestamp": stamp or f"2026-11-29T12:{minute % 60:02d}:00+00:00",
        "minute": minute,
        "surplus_w": surplus,
        "meter_verified": meter,
        "wake_path_verified": wake,
        "is_core_load": core,
    }


def _registry(freigabe=True, capabilities=("ABSCHALTEN", "NEUSTARTEN"),
              policy="p1", gueltig_bis=9999999999.0, peer=DEFAULT_PEER_ID):
    return {
        "policy_version": policy,
        "peers": {
            peer: {
                "capabilities": list(capabilities),
                "freigabe_betreiber": freigabe,
                "gueltig_bis": gueltig_bis,
                "widerrufen": False,
            }
        },
    }


def _records(ledger_pfad):
    out = []
    for zeile in Path(ledger_pfad).read_text(encoding="utf-8").splitlines():
        if zeile.strip():
            out.append(json.loads(zeile))
    return out


class ParseSeriesTest(unittest.TestCase):
    def test_gueltiger_punkt(self):
        p = parse_series_zeile(_punkt(0, 650.0), 1)
        self.assertEqual(p["minute"], 0)
        self.assertEqual(p["schema"], SERIES_SCHEMA)

    def test_falsches_schema_fail_closed(self):
        with self.assertRaises(SeriesFehler):
            parse_series_zeile({"schema": "andere.v1"}, 1)

    def test_fehlende_und_falsche_felder_fail_closed(self):
        basis = _punkt(0, 650.0)
        for fehler in (
            {k: v for k, v in basis.items() if k != "minute"},
            {**basis, "minute": 1.5},
            {**basis, "minute": True},
            {**basis, "meter_verified": 1},
            {**basis, "surplus_w": "650"},
            {**basis, "surplus_w": None},
            {**basis, "unbekanntes_feld": 1},
            {**basis, "timestamp": 123},
        ):
            with self.assertRaises(SeriesFehler):
                parse_series_zeile(fehler, 1)

    def test_kein_objekt_fail_closed(self):
        with self.assertRaises(SeriesFehler):
            parse_series_zeile([1, 2, 3], 1)


class EntscheidungslaufTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ledger_pfad = str(Path(self.tmp.name) / "entscheidungen.jsonl")

    def test_referenzlauf_kette_komplett(self):
        ledger = HashChainLedger(self.ledger_pfad)
        punkte = [_punkt(0, 650.0), _punkt(10, 450.0), _punkt(20, 180.0),
                  _punkt(45, 620.0), _punkt(60, 620.0)]
        summary = laufe_reihe(
            punkte, ledger,
            autorisierer=default_autorisierer(_registry(), DEFAULT_PEER_ID, 0.0))
        self.assertEqual(summary["punkte"], 5)
        self.assertEqual(summary["schalt_entscheidungen"], 2)
        self.assertEqual(summary["befehle_verbucht"], 2)
        self.assertEqual(summary["befehle_gesperrt"], 0)
        report = verify_chain(self.ledger_pfad)
        self.assertTrue(report["chain_valid"])
        self.assertEqual(report["records_checked"], 5)
        recs = _records(self.ledger_pfad)
        zustaende = [r["payload"]["zustand"] for r in recs]
        self.assertEqual(zustaende, ["ON", "ON", "HARD_OFF",
                                     "HARD_OFF", "ON"])
        befehle = [r["payload"]["befehl"] for r in recs]
        self.assertEqual(befehle, ["KEINE", "KEINE", "VERBUCHT",
                                   "KEINE", "VERBUCHT"])

    def test_schalt_aus_fordert_betreiber_freigabe(self):
        """SCHALT_AUS -> ABSCHALTEN ohne Freigabe = Befehl GESPERRT."""
        ledger = HashChainLedger(self.ledger_pfad)
        summary = laufe_reihe(
            [_punkt(0, 650.0), _punkt(20, 180.0)], ledger,
            autorisierer=default_autorisierer(
                _registry(freigabe=False), DEFAULT_PEER_ID, 0.0))
        self.assertEqual(summary["schalt_entscheidungen"], 1)
        self.assertEqual(summary["befehle_gesperrt"], 1)
        recs = _records(self.ledger_pfad)
        self.assertEqual(recs[1]["payload"]["zustand"], "HARD_OFF")
        self.assertEqual(recs[1]["payload"]["befehl"], "GESPERRT")
        self.assertIn("Betreiber-Freigabe fehlt",
                      recs[1]["payload"]["autorisierung"]["grund"])

    def test_unbekannter_peer_wird_abgelehnt(self):
        ledger = HashChainLedger(self.ledger_pfad)
        summary = laufe_reihe(
            [_punkt(20, 180.0)], ledger,
            autorisierer=default_autorisierer(_registry(), "fremd-01", 0.0))
        self.assertEqual(summary["befehle_gesperrt"], 1)
        recs = _records(self.ledger_pfad)
        self.assertIn("Peer nicht registriert",
                      recs[0]["payload"]["autorisierung"]["grund"])

    def test_fehlende_capability_wird_abgelehnt(self):
        ledger = HashChainLedger(self.ledger_pfad)
        laufe_reihe(
            [_punkt(20, 180.0)], ledger,
            autorisierer=default_autorisierer(
                _registry(capabilities=("NEUSTARTEN",)), DEFAULT_PEER_ID, 0.0))
        recs = _records(self.ledger_pfad)
        self.assertIn("Capability nicht gewaehrt",
                      recs[0]["payload"]["autorisierung"]["grund"])
        self.assertEqual(recs[0]["payload"]["befehl"], "GESPERRT")

    def test_policy_mismatch_wird_abgelehnt(self):
        """Lauf erwartet p1, Registry traegt alt => GESPERRT."""
        ledger = HashChainLedger(self.ledger_pfad)
        laufe_reihe(
            [_punkt(20, 180.0)], ledger,
            autorisierer=default_autorisierer(
                _registry(policy="alt"), DEFAULT_PEER_ID, 0.0,
                policy_version="p1"))
        recs = _records(self.ledger_pfad)
        self.assertIn("Policy-Version",
                      recs[0]["payload"]["autorisierung"]["grund"])

    def test_abgelaufene_identitaet_wird_abgelehnt(self):
        ledger = HashChainLedger(self.ledger_pfad)
        laufe_reihe(
            [_punkt(20, 180.0)], ledger,
            autorisierer=default_autorisierer(
                _registry(gueltig_bis=-1.0), DEFAULT_PEER_ID, 0.0))
        recs = _records(self.ledger_pfad)
        self.assertIn("abgelaufen", recs[0]["payload"]["autorisierung"]["grund"])

    def test_keine_aktion_kein_registry_kontakt(self):
        """KEINE/GESPERRT-Entscheidungen fragen KEINE Autorisierung an."""
        ledger = HashChainLedger(self.ledger_pfad)
        calls = []

        def spy(aktion_vertrag, ausloeser):
            calls.append(aktion_vertrag)
            return {"erlaubt": True, "grund": "AUTORISIERT", "audit": "x"}

        laufe_reihe([_punkt(0, 650.0), _punkt(10, 450.0)], ledger,
                    autorisierer=spy)
        self.assertEqual(calls, [])

    def test_schalt_an_mappt_auf_neustarten(self):
        ledger = HashChainLedger(self.ledger_pfad)
        calls = []

        def spy(aktion_vertrag, ausloeser):
            calls.append(aktion_vertrag)
            return {"erlaubt": True, "grund": "AUTORISIERT", "audit": "x"}

        # Echter Weckfall: HARD_OFF bei Min 20, Auszeit 40 Min, ON bei Min 60.
        ledger_pfad = str(Path(self.tmp.name) / "l2.jsonl")
        ledger2 = HashChainLedger(ledger_pfad)
        punkte2 = [_punkt(0, 650.0), _punkt(20, 180.0), _punkt(60, 620.0)]
        laufe_reihe(punkte2, ledger2, autorisierer=spy)
        self.assertEqual(calls.count("ABSCHALTEN"), 1)
        self.assertEqual(calls.count("NEUSTARTEN"), 1)
        self.assertEqual(AKTION_ZU_VERTRAG[AKTION_SCHALT_AUS], "ABSCHALTEN")
        self.assertEqual(AKTION_ZU_VERTRAG[AKTION_SCHALT_AN], "NEUSTARTEN")

    def test_unlesbarer_messpunkt_wird_verbucht_nicht_uebersprungen(self):
        ledger = HashChainLedger(self.ledger_pfad)
        summary = laufe_reihe(
            [_punkt(0, 650.0), {"fehler": "Zeile 2: schema != "
                             + SERIES_SCHEMA}, _punkt(10, 450.0)],
            ledger, autorisierer=lambda a, b: {"erlaubt": True})
        self.assertEqual(summary["punkte"], 3)
        self.assertEqual(summary["messpunkte_unlesbar"], 1)
        recs = _records(self.ledger_pfad)
        self.assertEqual(len(recs), 3)
        self.assertEqual(recs[1]["payload"]["aktion"], AKTION_GESPERRT)
        self.assertIn("unlesbar", recs[1]["payload"]["grund"])
        self.assertEqual(recs[1]["payload"]["timestamp"], "UNKNOWN")
        self.assertTrue(verify_chain(self.ledger_pfad)["chain_valid"])

    def test_zaehler_unverifiziert_gesperrt_ohne_autorisierung(self):
        ledger = HashChainLedger(self.ledger_pfad)
        calls = []

        def spy(aktion_vertrag, ausloeser):
            calls.append(aktion_vertrag)
            return {"erlaubt": True, "grund": "AUTORISIERT", "audit": "x"}

        laufe_reihe([_punkt(30, 800.0, meter=False)], ledger, autorisierer=spy)
        recs = _records(self.ledger_pfad)
        self.assertEqual(recs[0]["payload"]["aktion"], AKTION_GESPERRT)
        self.assertEqual(recs[0]["payload"]["befehl"], "GESPERRT")
        self.assertIsNone(recs[0]["payload"]["autorisierung"])
        self.assertEqual(calls, [])

    def test_manipuliertes_ledger_verweigert_start(self):
        ledger = HashChainLedger(self.ledger_pfad)
        laufe_reihe([_punkt(0, 650.0)], ledger,
                    autorisierer=lambda a, b: {"erlaubt": True})
        pfad = Path(self.ledger_pfad)
        text = pfad.read_text(encoding="utf-8")
        text = text.replace('"surplus_w": 650.0', '"surplus_w": 9999.0')
        pfad.write_text(text, encoding="utf-8")
        with self.assertRaises(ValueError):
            HashChainLedger(self.ledger_pfad)

    def test_ausfuehrung_bleibt_nicht_geprueft(self):
        """ENTSCHEIDUNG != VOLLZUG: jeder Record bekennt den Restzustand."""
        ledger = HashChainLedger(self.ledger_pfad)
        laufe_reihe([_punkt(0, 650.0), _punkt(20, 180.0), _punkt(60, 620.0)],
                    ledger,
                    autorisierer=default_autorisierer(_registry(),
                                                       DEFAULT_PEER_ID, 0.0))
        for rec in _records(self.ledger_pfad):
            self.assertEqual(rec["payload"]["ausfuehrung"],
                             AUSFUEHRUNG_STATUS)

    def test_determinismus_zwei_laeufe_identisch(self):
        pfade = []
        for i in range(2):
            p = str(Path(self.tmp.name) / f"det{i}.jsonl")
            pfade.append(p)
            laufe_reihe([_punkt(0, 650.0), _punkt(20, 180.0)],
                        HashChainLedger(p),
                        autorisierer=default_autorisierer(
                            _registry(), DEFAULT_PEER_ID, 0.0))
        self.assertEqual(Path(pfade[0]).read_bytes(),
                         Path(pfade[1]).read_bytes())

    def test_config_aendert_nettoentscheidung(self):
        """Hohe Aufweckkosten => kein HARD_OFF => keine Schaltaktion."""
        ledger = HashChainLedger(self.ledger_pfad)
        cfg = SystemConfig(wakeup_cost_wh=999.0)
        summary = laufe_reihe([_punkt(0, 650.0), _punkt(20, 180.0)], ledger,
                              config=cfg,
                              autorisierer=lambda a, b: {"erlaubt": True})
        self.assertEqual(summary["schalt_entscheidungen"], 0)
        recs = _records(self.ledger_pfad)
        self.assertIn("Keine Netto-Einsparung", recs[1]["payload"]["grund"])

    def test_zeitregression_wird_verbucht(self):
        """Regression relativ zum letzten SCHALT-Zeitpunkt (Kern-Semantik)."""
        ledger = HashChainLedger(self.ledger_pfad)
        laufe_reihe([_punkt(0, 650.0), _punkt(20, 180.0), _punkt(15, 650.0)],
                    ledger,
                    autorisierer=lambda a, b: {"erlaubt": True})
        recs = _records(self.ledger_pfad)
        self.assertEqual(recs[2]["payload"]["aktion"], AKTION_GESPERRT)
        self.assertIn("Zeitregression", recs[2]["payload"]["grund"])

    def test_leere_reihe_ohne_records(self):
        ledger = HashChainLedger(self.ledger_pfad)
        summary = laufe_reihe([], ledger,
                              autorisierer=lambda a, b: {"erlaubt": True})
        self.assertEqual(summary["punkte"], 0)
        self.assertTrue(verify_chain(self.ledger_pfad)["chain_valid"])

    def test_selbstpruefung_exit_0(self):
        from controller.hard_off_runner import main
        self.assertEqual(main(["--self-check"]), 0)


class QuelltextDisziplinTest(unittest.TestCase):
    def test_ascii_pure_ausser_axiom_zeile(self):
        pfad = (Path(__file__).resolve().parents[1]
                / "controller" / "hard_off_runner.py")
        zeilen = pfad.read_text(encoding="utf-8").splitlines()
        nicht_ascii = [z for z in zeilen
                       if any(ord(c) > 127 for c in z)
                       and "Schöpfung" not in z]
        self.assertEqual(nicht_ascii, [])
        self.assertTrue(any("Schöpfung" in z for z in zeilen[:15]))

    def test_kein_netz_im_kern(self):
        pfad = (Path(__file__).resolve().parents[1]
                / "controller" / "hard_off_runner.py")
        quelle = pfad.read_text(encoding="utf-8")
        for verbot in ("import socket", "import urllib", "import requests",
                       "import subprocess"):
            self.assertNotIn(verbot, quelle)


if __name__ == "__main__":
    unittest.main()
