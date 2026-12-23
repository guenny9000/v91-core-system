#!/usr/bin/env python3
# -*- coding: ascii -*-
# Tests fuer controller/einfluss_transparenz_gate.py (Issue #276 Faehigkeit 4).
# AGATHON-Pflichtzeile: Es gilt das MAX-BEST-Geloebnis (PR #126): Mit Demut lernen.
# Mit Verantwortung handeln. Mit Dankbarkeit bewahren. Mit Wahrhaftigkeit pruefen.
# Mit Sorgfalt verbessern. Mehr Nutzen. Weniger Schaden. Nachweis vor Behauptung.

import json
import os
import subprocess
import sys
import tempfile
import unittest

MODULPFAD = os.path.join(os.path.dirname(__file__), "..", "controller", "einfluss_transparenz_gate.py")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "controller")))

import einfluss_transparenz_gate as gate  # noqa: E402


def basis_record():
    return {
        "schema_version": "v91.influence-record.v1",
        "record_id": "test-001",
        "recorded_at_utc": "2026-12-23T06:00:00Z",
        "jurisdiction": "DE",
        "subject": {"entity_type": "company", "name": "Beispiel AG"},
        "activity": {
            "category": "public_procurement",
            "description": "Vergabe dokumentiert",
            "activity_date_start": "2026-11-01",
            "activity_date_end": "2026-11-30",
            "amount": 1000.0,
            "amount_currency": "EUR",
        },
        "decision_context": {
            "process_name": "Vergabe X",
            "relationship_to_decision": "documented_contract",
        },
        "evidence": [
            {
                "publisher": "Landesvergabeportal", "title": "Bekanntmachung",
                "source_class": "primary", "source_type": "procurement_record",
                "url": "https://example.org/vergabe",
                "published_at": "2026-11-05T00:00:00Z",
                "retrieved_at": "2026-11-06T00:00:00Z",
                "evidence_role": "supports_description",
            }
        ],
        "assessment": {
            "status": "DOCUMENTED",
            "summary": "Vergabe im Portal dokumentiert",
            "limitations": ["KEIN_WIRKUNGS_NACHWEIS"],
        },
    }


class TestInvarianten(unittest.TestCase):

    def test_gueltiger_record_bestanden(self):
        e = gate.pruefe_record(basis_record())
        self.assertEqual(e["status"], "DOCUMENTED")
        self.assertEqual(e["invarianten"], ["I1", "I2", "I3", "I4", "I5"])

    def test_i4_person_subjekt_abgelehnt(self):
        r = basis_record()
        r["subject"]["entity_type"] = "person"
        with self.assertRaises(gate.GateFehler) as ctx:
            gate.pruefe_record(r)
        self.assertEqual(ctx.exception.code, gate.FEHLER_SUBJEKT)

    def test_i2_datum_ende_vor_start(self):
        r = basis_record()
        r["activity"]["activity_date_start"] = "2026-12-01"
        r["activity"]["activity_date_end"] = "2026-11-01"
        with self.assertRaises(gate.GateFehler) as ctx:
            gate.pruefe_record(r)
        self.assertEqual(ctx.exception.code, gate.FEHLER_DATUM_AKTIVITAET)

    def test_i2_retrieved_vor_published(self):
        r = basis_record()
        r["evidence"][0]["retrieved_at"] = "2026-11-01T00:00:00Z"
        with self.assertRaises(gate.GateFehler) as ctx:
            gate.pruefe_record(r)
        self.assertEqual(ctx.exception.code, gate.FEHLER_DATUM_BELEG)

    def test_i2_recorded_vor_published(self):
        r = basis_record()
        r["recorded_at_utc"] = "2026-10-01T00:00:00Z"
        with self.assertRaises(gate.GateFehler) as ctx:
            gate.pruefe_record(r)
        self.assertEqual(ctx.exception.code, gate.FEHLER_DATUM_AUFZEICHNUNG)

    def test_i1_disputed_ohne_gegenbeleg(self):
        r = basis_record()
        r["assessment"]["status"] = "DISPUTED"
        with self.assertRaises(gate.GateFehler) as ctx:
            gate.pruefe_record(r)
        self.assertEqual(ctx.exception.code, gate.FEHLER_DISPUTED_OHNE_GEGENBELEG)

    def test_i1_disputed_mit_gegenbeleg_bestanden(self):
        r = basis_record()
        r["assessment"]["status"] = "DISPUTED"
        r["assessment"]["counter_evidence_references"] = ["https://example.org/gegen"]
        e = gate.pruefe_record(r)
        self.assertEqual(e["status"], "DISPUTED")

    def test_i3_korruptionsschluss_status_documented(self):
        r = basis_record()
        r["assessment"]["summary"] = "Vorgang ist Korruption"
        with self.assertRaises(gate.GateFehler) as ctx:
            gate.pruefe_record(r)
        self.assertEqual(ctx.exception.code, gate.FEHLER_SCHLUSS_OHNE_BEWEISLAGE)

    def test_i3_korruptionsschluss_corroborated_aber_ohne_gericht(self):
        r = basis_record()
        r["assessment"]["status"] = "CORROBORATED"
        r["assessment"]["summary"] = "Vorgang ist Korruption"
        r["assessment"]["review_role"] = "Pruefer"
        r["assessment"]["reviewed_at"] = "2026-12-23T05:00:00Z"
        # 2 Belege, aber keiner aus court/regulator:
        r["evidence"].append(dict(r["evidence"][0], title="Zweitmeldung",
                                  source_class="secondary", source_type="journalism"))
        with self.assertRaises(gate.GateFehler) as ctx:
            gate.pruefe_record(r)
        self.assertEqual(ctx.exception.code, gate.FEHLER_SCHLUSS_OHNE_BEWEISLAGE)

    def test_i3_korruptionsschluss_voller_beweisstand_bestanden(self):
        r = basis_record()
        r["assessment"]["status"] = "CORROBORATED"
        r["assessment"]["summary"] = "Vorgang ist Korruption"
        r["assessment"]["review_role"] = "Pruefer"
        r["assessment"]["reviewed_at"] = "2026-12-23T05:00:00Z"
        r["evidence"].append({
            "publisher": "Gericht", "title": "Urteil",
            "source_class": "primary", "source_type": "court_record",
            "url": "https://example.org/urteil",
            "published_at": "2026-11-10T00:00:00Z",
            "retrieved_at": "2026-11-11T00:00:00Z",
            "evidence_role": "supports_description",
        })
        e = gate.pruefe_record(r)
        self.assertEqual(e["status"], "CORROBORATED")

    def test_i3_neutrale_sprache_dokumentiert_bestanden(self):
        r = basis_record()
        r["assessment"]["summary"] = "Kontakt im Lobbyregister dokumentiert"
        e = gate.pruefe_record(r)
        self.assertEqual(e["status"], "DOCUMENTED")

    def test_i5_kein_status_hochstufen(self):
        r = basis_record()
        e = gate.pruefe_record(r)
        self.assertEqual(e["status"], "DOCUMENTED")  # Gate aendert nichts.

    def test_schema_version_falsch(self):
        r = basis_record()
        r["schema_version"] = "v91.andere.v9"
        with self.assertRaises(gate.GateFehler) as ctx:
            gate.pruefe_record(r)
        self.assertEqual(ctx.exception.code, gate.FEHLER_SCHEMA_VERSION)

    def test_format_kein_objekt(self):
        with self.assertRaises(gate.GateFehler) as ctx:
            gate.pruefe_record([1, 2, 3])
        self.assertEqual(ctx.exception.code, gate.FEHLER_FORMAT)


class TestCLI(unittest.TestCase):

    def _cli(self, args):
        return subprocess.run(
            [sys.executable, MODULPFAD] + args,
            capture_output=True, text=True,
        )

    def test_self_check_exit_0(self):
        p = self._cli(["--self-check"])
        self.assertEqual(p.returncode, 0)
        self.assertIn("SELF_CHECK PASS", p.stdout)
        self.assertIn("NICHT_GEPRUEFT", p.stdout)

    def test_record_datei_exit_0(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                         encoding="utf-8") as f:
            json.dump(basis_record(), f)
            pfad = f.name
        try:
            p = self._cli(["--record-datei", pfad])
            self.assertEqual(p.returncode, 0)
            self.assertIn("BESTANDEN", p.stdout)
        finally:
            os.unlink(pfad)

    def test_record_datei_unlesbar_exit_2(self):
        p = self._cli(["--record-datei", "/nicht/vorhanden/x.json"])
        self.assertEqual(p.returncode, 2)

    def test_ohne_argumente_exit_2(self):
        p = self._cli([])
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()
