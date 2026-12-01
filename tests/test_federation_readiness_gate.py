#!/usr/bin/env python3
"""Tests fuer controller/federation_readiness_gate.py (Issue #103 / Agathon #24).

Alle Berichte sind SYNTHETIC_TEST_DATA: erzeugte Dienst-Inventar-Berichte
im Schema v91.dienst_inventar.v1, keine reale Erhebung, kein Socket, kein
Port wird als real betrieben behauptet (SYNTHETISCH != MESSUNG,
GATE_BEREIT != BETRIEB, DETECTION != AUTHORIZATION).
pytest-kompatibel und ohne pytest lauffaehig (Runner unten).
NUR eigene Erzeugung, keine Dateien ausserhalb tempfile (Dauerregel #525).
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "controller"))

from dienst_inventar import inventarisieren  # noqa: E402
from federation_readiness_gate import (  # noqa: E402
    FederationReadinessError,
    GATE_SCHEMA,
    bewerte_readiness,
    bewerte_preflight_readiness,
)


def _snapshot_extern(port, mit_prozess=True):
    if mit_prozess:
        prozess = ' users:(("fed",pid=42,fd=3))'
    else:
        prozess = ""
    return "UNCONN 0 0 0.0.0.0:%d 0.0.0.0:*%s\n" % (port, prozess)


def _snapshot_loopback(port=8080):
    return (
        "LISTEN 0 128 127.0.0.1:%d 0.0.0.0:* users:((\"svc\",pid=1,fd=3))\n"
        % port
    )


class FederationReadinessGateTest(unittest.TestCase):
    def test_bereit_nur_foederationsport_extern(self):
        text = _snapshot_loopback() + _snapshot_extern(9100)
        bericht = inventarisieren(text, protokoll="udp")
        ergebnis = bewerte_readiness(bericht, 9100)
        self.assertEqual(ergebnis["schema"], GATE_SCHEMA)
        self.assertEqual(ergebnis["status"], "BEREIT")
        self.assertEqual(ergebnis["blockierungen"], [])

    def test_blockiert_unerwartete_extern_bindung(self):
        text = _snapshot_extern(9100) + _snapshot_extern(22)
        bericht = inventarisieren(text, protokoll="udp")
        ergebnis = bewerte_readiness(bericht, 9100)
        self.assertEqual(ergebnis["status"], "NICHT_BEREIT")
        self.assertIn("UNERWARTETE_EXTERN_BINDUNG:22", ergebnis["blockierungen"])

    def test_blockiert_nicht_erhoben(self):
        bericht = inventarisieren("", protokoll="udp")
        ergebnis = bewerte_readiness(bericht, 9100)
        self.assertEqual(ergebnis["status"], "NICHT_BEREIT")
        self.assertIn("NICHT_ERHOBEN", ergebnis["blockierungen"])

    def test_blockiert_ungueltige_zeilen_fail_closed(self):
        text = _snapshot_extern(9100) + "KAPUTTE ZEILE OHNE SINN\n"
        bericht = inventarisieren(text, protokoll="udp")
        self.assertGreater(bericht["anzahl_ungueltige_zeilen"], 0)
        ergebnis = bewerte_readiness(bericht, 9100)
        self.assertEqual(ergebnis["status"], "NICHT_BEREIT")
        self.assertIn("UNGUELTIGE_ZEILE", ergebnis["blockierungen"])

    def test_blockiert_prozess_unknown_am_foederationsport(self):
        text = _snapshot_extern(9100, mit_prozess=False)
        bericht = inventarisieren(text, protokoll="udp")
        ergebnis = bewerte_readiness(bericht, 9100)
        self.assertEqual(ergebnis["status"], "NICHT_BEREIT")
        self.assertIn(
            "PROZESS_UNKNOWN_AM_FOEDERATIONSPORT", ergebnis["blockierungen"]
        )

    def test_blockiert_wenn_foederationsport_nur_loopback(self):
        text = _snapshot_loopback(9100)
        bericht = inventarisieren(text, protokoll="udp")
        ergebnis = bewerte_readiness(bericht, 9100)
        self.assertEqual(ergebnis["status"], "NICHT_BEREIT")
        self.assertIn(
            "FOEDERATIONSPORT_NICHT_EXTERN_GEBUNDEN",
            ergebnis["blockierungen"],
        )

    def test_weist_unix_protokoll_ehrlich_als_hinweis_aus(self):
        text = _snapshot_extern(9100) + "u_str LISTEN 0 0 /run/x.sock 0\n"
        bericht = inventarisieren(text, protokoll="udp")
        ergebnis = bewerte_readiness(bericht, 9100)
        # UNIX bleibt Hinweis, blockiert NICHT (PROTOKOLL_NICHT_BEWERTET)
        self.assertIn("PROTOKOLL_NICHT_BEWERTET", ergebnis["hinweise"])
        self.assertEqual(ergebnis["status"], "BEREIT")

    def test_schema_falsch_fail_closed(self):
        with self.assertRaises(FederationReadinessError):
            bewerte_readiness({"schema": "v91.andere.v1"}, 9100)

    def test_eingabe_kein_dict_fail_closed(self):
        with self.assertRaises(FederationReadinessError):
            bewerte_readiness("kein bericht", 9100)

    def test_port_ungueltig_fail_closed(self):
        bericht = inventarisieren(_snapshot_extern(9100), protokoll="udp")
        with self.assertRaises(FederationReadinessError):
            bewerte_readiness(bericht, 70000)
        with self.assertRaises(FederationReadinessError):
            bewerte_readiness(bericht, True)  # bool ist kein Port

    def test_cli_exitcodes(self):
        from federation_readiness_gate import _main

        text = _snapshot_extern(9100) + _snapshot_extern(22)
        bericht = inventarisieren(text, protokoll="udp")
        with tempfile.TemporaryDirectory() as tmp:
            pfad = os.path.join(tmp, "bericht.json")
            with open(pfad, "w", encoding="utf-8") as handle:
                json.dump(bericht, handle)
            self.assertEqual(_main(["--bericht-datei", pfad, "--foederations-port", "9100"]), 1)
        gut = inventarisieren(
            _snapshot_loopback() + _snapshot_extern(9100), protokoll="udp"
        )
        with tempfile.TemporaryDirectory() as tmp:
            pfad = os.path.join(tmp, "bericht_ok.json")
            with open(pfad, "w", encoding="utf-8") as handle:
                json.dump(gut, handle)
            self.assertEqual(_main(["--bericht-datei", pfad, "--foederations-port", "9100"]), 0)
        self.assertEqual(
            _main(["--bericht-datei", "/nicht_da.json", "--foederations-port", "9100"]), 2
        )




class FederationPreflightGateTest(unittest.TestCase):
    def test_target_port_may_be_absent_before_bind(self):
        # Preflight findet vor dem Listener-Bind statt: Loopback-only
        # Snapshot ist erhoben und hat keine unerwartete externe Bindung.
        bericht = inventarisieren(_snapshot_loopback(), protokoll="udp")
        ergebnis = bewerte_preflight_readiness(bericht, 9100)
        self.assertEqual(ergebnis["status"], "BEREIT")
        self.assertEqual(ergebnis["phase"], "PREFLIGHT_VOR_BIND")

    def test_unexpected_external_port_blocks_preflight(self):
        bericht = inventarisieren(
            _snapshot_loopback() + _snapshot_extern(22), protokoll="udp")
        ergebnis = bewerte_preflight_readiness(bericht, 9100)
        self.assertEqual(ergebnis["status"], "NICHT_BEREIT")
        self.assertIn("UNERWARTETE_EXTERN_BINDUNG:22", ergebnis["blockierungen"])

    def test_unknown_process_on_target_port_blocks_preflight(self):
        bericht = inventarisieren(
            _snapshot_extern(9100, mit_prozess=False), protokoll="udp")
        ergebnis = bewerte_preflight_readiness(bericht, 9100)
        self.assertEqual(ergebnis["status"], "NICHT_BEREIT")
        self.assertIn("PROZESS_UNKNOWN_AM_FOEDERATIONSPORT", ergebnis["blockierungen"])

    def test_missing_or_invalid_snapshot_blocks_preflight(self):
        bericht = inventarisieren("", protokoll="udp")
        self.assertEqual(
            bewerte_preflight_readiness(bericht, 9100)["status"], "NICHT_BEREIT")
        bericht = inventarisieren(
            _snapshot_extern(9100) + "KAPUTT\n", protokoll="udp")
        self.assertEqual(
            bewerte_preflight_readiness(bericht, 9100)["status"], "NICHT_BEREIT")

    def test_stale_snapshot_blocks_preflight(self):
        bericht = inventarisieren(_snapshot_loopback(), protokoll="udp")
        bericht["zeitstempel"] = "2000-01-01T00:00:00Z"
        ergebnis = bewerte_preflight_readiness(bericht, 9100)
        self.assertEqual(ergebnis["status"], "NICHT_BEREIT")
        self.assertIn("SNAPSHOT_VERALTET_ODER_UNGUELTIG", ergebnis["blockierungen"])

    def test_already_bound_target_port_blocks_preflight(self):
        bericht = inventarisieren(
            _snapshot_extern(9100, mit_prozess=True), protokoll="udp")
        ergebnis = bewerte_preflight_readiness(bericht, 9100)
        self.assertEqual(ergebnis["status"], "NICHT_BEREIT")
        self.assertIn("FOEDERATIONSPORT_BEREITS_BELEGT", ergebnis["blockierungen"])

    def test_external_port_must_be_fixed_nonzero_integer(self):
        bericht = inventarisieren(_snapshot_loopback(), protokoll="udp")
        for port in (0, -1, 65536, True, "9100"):
            with self.assertRaises(FederationReadinessError):
                bewerte_preflight_readiness(bericht, port)
if __name__ == "__main__":
    unittest.main()
