"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Tests fuer die Evidenz-Aufloesung der Modulvertraege (Issue #526,
Abendlauf 08.12.2026): pruefe_evidenz loest ledger::-Referenzen
NUR LESSEND gegen echte Ledger-Dateien auf (REUSE
controller/ledger.py verify_chain) und meldet BELEGT_VERIFIZIERT,
BELEG_LUECKE, NICHT_GEPRUEFT oder UNBERUEHRT fail-closed.

Alle synthetischen Vertraege und Ledger sind deterministische Fakes
(SYNTHETIC_TEST_DATA). Kein Netz, keine Provider-Dienste, keine
Credentials; Dateien nur im eigenen tempfile-Erzeugnis.

Ehrliche Grenzen:
- REFERENZ_VERIFIZIERT != CLAIM_WAHR: eine aufgeloeste Referenz beweist
  die Existenz des Records in einer verifizierten Kette, NICHT die
  inhaltliche Wahrheit des Claims.
- URL-/Pfad-Referenzen bleiben durch diesen Baustein NICHT_GEPRUEFT
  (KEIN_NETZ_IM_MODULKERN, kein zweiter Pfad-Kanon).
- Der Integrationstest liest das ECHTE Register und das ECHTE
  Energy-Charts-Ledger im Repo (kein tempfile): er pinnt den
  Bestand, erfindet keine Messwerte (LAGEBILD != MESSUNG).
"""
from __future__ import annotations

import copy
import hashlib
import json
import pathlib
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from controller.ledger import compute_hash  # noqa: E402
from controller.modulvertrag import (  # noqa: E402
    EV_BELEG_LUECKE,
    EV_BELEGT_VERIFIZIERT,
    EV_NICHT_GEPRUEFT,
    EV_UNBERUEHRT,
    SCHEMA_VERSION,
    _cli,
    pruefe_evidenz,
)

REGISTER_DIR = REPO_ROOT / "modulvertraege"
LEDGER_DIR = REPO_ROOT / "docs" / "ledgers"
ECHTES_LEDGER = LEDGER_DIR / "energy-charts-pilot-2026-11-29.jsonl"

GENESIS = "0" * 64


def basis_vertrag() -> dict:
    """Gueltiger Minimalvertrag (SYNTHETIC_TEST_DATA)."""
    return {
        "schema_version": SCHEMA_VERSION,
        "vertrag_id": "modul-energie-evidenz-test-1",
        "modul": "ENERGIE",
        "ziel": "Versorgungssicherheit und Wirkungsgrad",
        "messgroessen": [
            {
                "name": "e_nutz_kwh",
                "einheit": "kWh",
                "quelle": "NICHT_VERFUEGBAR",
                "status": "NICHT_GEPRUEFT",
                "messgrenze": "zaehler-vorort #101",
            }
        ],
        "kennzahl": {
            "name": "eta",
            "formel": "E_nutz / E_gesamt",
            "vergleichsregel": "nur bei gleicher Systemgrenze und Zeit-/Lastfenster",
        },
        "aktionen": "BETREIBER_AUTORISIERT",
        "uas_record": {
            "schema_version": "113.0.0",
            "action_ref": "uas://energie/evidenz-test-1",
        },
        "items": [
            {
                "claim": "Kein Sensor angebunden, keine Messwerte vorhanden",
                "status": "NICHT GEPRÜFT",
                "evidence": [],
                "note": "UNKNOWN != PASS",
            }
        ],
    }


def vertrag_mit_evidenz(referenzen: list) -> dict:
    """Vertrag mit EINEM BELEGT-Item und den gegebenen Referenzen."""
    vertrag = basis_vertrag()
    vertrag["items"] = [
        {
            "claim": "Synthetischer Claim fuer die Referenz-Aufloesung",
            "status": "BELEGT",
            "evidence": referenzen,
            "note": "SYNTHETIC_TEST_DATA, REFERENZ_VERIFIZIERT != CLAIM_WAHR",
        }
    ]
    return vertrag


def baue_ledger(verzeichnis: pathlib.Path, name: str, anzahl: int = 3) -> pathlib.Path:
    """Baut ein syntaktisch echtes, gueltiges Ketten-Ledger (SYNTHETIC_TEST_DATA).

    REUSE: die Hashes entstehen mit controller.ledger.compute_hash,
    derselben Funktion, gegen die verify_chain prueft.
    """
    verzeichnis.mkdir(parents=True, exist_ok=True)
    pfad = verzeichnis / (name + "-pilot-test.jsonl")
    prev = GENESIS
    zeilen = []
    for seq in range(anzahl):
        timestamp = "2026-12-08T00:00:0" + str(seq) + "+00:00"
        payload = {
            "metrik": "synth_messwert",
            "quelle": "synth",
            "region": "test",
            "sensor_id": "synth:test",
            "status": "VALID",
            "wert": float(seq),
            "zeitfenster_stunden": 24,
        }
        digest = compute_hash(prev, seq, timestamp, payload)
        record = {
            "seq": seq,
            "timestamp": timestamp,
            "prev_hash": prev,
            "payload": payload,
            "hash": digest,
        }
        zeilen.append(json.dumps(record, sort_keys=True, ensure_ascii=True))
        prev = digest
    pfad.write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    return pfad


def datei_sha(pfad: pathlib.Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


class PruefeEvidenzTests(unittest.TestCase):
    """Aufloesung ledger::-Referenzen gegen echte Ketten (tempfile-only)."""

    def setUp(self) -> None:
        self.basis = pathlib.Path(tempfile.mkdtemp(prefix="v91-ev-"))
        self.ledger_verz = self.basis / "ledgers"
        self.ledger = baue_ledger(self.ledger_verz, "synth")

    def test_belegt_ledger_referenz_verifiziert(self) -> None:
        vertrag = vertrag_mit_evidenz(["ledger::synth-seq-1"])
        ok, fehler, bericht = pruefe_evidenz(vertrag, self.ledger_verz)
        self.assertTrue(ok, fehler)
        self.assertEqual(bericht[EV_BELEGT_VERIFIZIERT], 1)
        item = bericht["items"][0]
        self.assertEqual(item["ergebnis"], EV_BELEGT_VERIFIZIERT)
        detail = item["referenzen"][0]["detail"]
        self.assertEqual(detail["seq"], 1)
        self.assertEqual(detail["metrik"], "synth_messwert")

    def test_seq_fehlt_wird_luecke(self) -> None:
        vertrag = vertrag_mit_evidenz(["ledger::synth-seq-99"])
        ok, fehler, bericht = pruefe_evidenz(vertrag, self.ledger_verz)
        self.assertFalse(ok)
        self.assertEqual(bericht[EV_BELEG_LUECKE], 1)
        self.assertEqual(bericht["items"][0]["grund"], "SEQ_FEHLT")

    def test_datei_fehlt_wird_luecke(self) -> None:
        vertrag = vertrag_mit_evidenz(["ledger::unbekannt-seq-0"])
        ok, fehler, bericht = pruefe_evidenz(vertrag, self.ledger_verz)
        self.assertFalse(ok)
        self.assertEqual(bericht["items"][0]["grund"], "DATEI_FEHLT")

    def test_verzeichnis_fehlt_wird_luecke(self) -> None:
        vertrag = vertrag_mit_evidenz(["ledger::synth-seq-0"])
        ok, fehler, bericht = pruefe_evidenz(vertrag, self.basis / "gibt-es-nicht")
        self.assertFalse(ok)
        self.assertEqual(bericht["items"][0]["grund"], "VERZEICHNIS_FEHLT")

    def test_mehrdeutige_dateizuordnung_wird_luecke(self) -> None:
        baue_ledger(self.ledger_verz, "synth-extra", 2)  # zweite 'synth*.jsonl'
        vertrag = vertrag_mit_evidenz(["ledger::synth-seq-0"])
        ok, fehler, bericht = pruefe_evidenz(vertrag, self.ledger_verz)
        self.assertFalse(ok)
        self.assertEqual(bericht["items"][0]["grund"], "MEHRDEUTIG")

    def test_kaputte_kette_wird_luecke_nie_pass(self) -> None:
        # Payload in Zeile 1 veraendern OHNE Neuverhashung -> Kette bricht.
        zeilen = self.ledger.read_text(encoding="utf-8").splitlines()
        rec = json.loads(zeilen[1])
        rec["payload"]["wert"] = 999.0
        zeilen[1] = json.dumps(rec, sort_keys=True, ensure_ascii=True)
        self.ledger.write_text("\n".join(zeilen) + "\n", encoding="utf-8")
        vertrag = vertrag_mit_evidenz(["ledger::synth-seq-1"])
        ok, fehler, bericht = pruefe_evidenz(vertrag, self.ledger_verz)
        self.assertFalse(ok)
        self.assertEqual(bericht["items"][0]["grund"], "KETTE_INVALID")

    def test_url_referenz_bleibt_nicht_geprueft(self) -> None:
        vertrag = vertrag_mit_evidenz(["https://example.org/evidenz"])
        ok, fehler, bericht = pruefe_evidenz(vertrag, self.ledger_verz)
        self.assertTrue(ok, fehler)  # keine Luecke, aber auch kein Nachweis
        self.assertEqual(bericht[EV_NICHT_GEPRUEFT], 1)
        self.assertEqual(bericht[EV_BELEGT_VERIFIZIERT], 0)

    def test_pfad_referenz_bleibt_nicht_geprueft(self) -> None:
        vertrag = vertrag_mit_evidenz(["/docs/structure-reviews/beispiel.json"])
        ok, fehler, bericht = pruefe_evidenz(vertrag, self.ledger_verz)
        self.assertTrue(ok, fehler)
        self.assertEqual(bericht[EV_NICHT_GEPRUEFT], 1)

    def test_gemischte_referenzen_verifiziert_wenn_ledger_stimmt(self) -> None:
        vertrag = vertrag_mit_evidenz(
            ["https://example.org/evidenz", "ledger::synth-seq-2"]
        )
        ok, fehler, bericht = pruefe_evidenz(vertrag, self.ledger_verz)
        self.assertTrue(ok, fehler)
        self.assertEqual(bericht[EV_BELEGT_VERIFIZIERT], 1)

    def test_gemischte_referenzen_luecke_dominiert(self) -> None:
        vertrag = vertrag_mit_evidenz(
            ["https://example.org/evidenz", "ledger::synth-seq-99"]
        )
        ok, fehler, bericht = pruefe_evidenz(vertrag, self.ledger_verz)
        self.assertFalse(ok)
        self.assertEqual(bericht[EV_BELEG_LUECKE], 1)

    def test_referenzmuster_grenzen(self) -> None:
        # Grossbuchstaben, fuehrende Null und leere Namen sind KEINE
        # ledger-Referenz im Kanonformat: NICHT_GEPRUEFT, kein Crash.
        for referenz in [
            "ledger::Synth-seq-1",
            "ledger::synth-seq-01",
            "ledger::-seq-1",
            "ledger::synth-seq-1x",
        ]:
            vertrag = vertrag_mit_evidenz([referenz])
            ok, fehler, bericht = pruefe_evidenz(vertrag, self.ledger_verz)
            self.assertTrue(ok, referenz)
            self.assertEqual(bericht[EV_NICHT_GEPRUEFT], 1, referenz)

    def test_nicht_belegte_items_bleiben_unberuehrt(self) -> None:
        vertrag = basis_vertrag()  # Item-Status 'NICHT GEPRUEFT'
        ok, fehler, bericht = pruefe_evidenz(vertrag, self.ledger_verz)
        self.assertTrue(ok, fehler)
        self.assertEqual(bericht[EV_UNBERUEHRT], 1)
        self.assertEqual(bericht["items"][0]["ergebnis"], EV_UNBERUEHRT)

    def test_ungueltiger_vertrag_fail_closed(self) -> None:
        kaputt = basis_vertrag()
        kaputt.pop("uas_record")
        ok, fehler, bericht = pruefe_evidenz(kaputt, self.ledger_verz)
        self.assertFalse(ok)
        self.assertTrue(any("uas_record" in e for e in fehler))
        self.assertEqual(bericht["items"], [])

    def test_nur_lesend_ledger_unveraendert(self) -> None:
        vorher = datei_sha(self.ledger)
        vertrag = vertrag_mit_evidenz(["ledger::synth-seq-0"])
        pruefe_evidenz(vertrag, self.ledger_verz)
        self.assertEqual(datei_sha(self.ledger), vorher)


class CliEvidenzTests(unittest.TestCase):
    def setUp(self) -> None:
        self.basis = pathlib.Path(tempfile.mkdtemp(prefix="v91-evcli-"))
        self.ledger_verz = self.basis / "ledgers"
        baue_ledger(self.ledger_verz, "synth")
        self.vertrag_pfad = self.basis / "vertrag.json"
        self.vertrag_pfad.write_text(
            json.dumps(vertrag_mit_evidenz(["ledger::synth-seq-0"]), ensure_ascii=True),
            encoding="utf-8",
        )

    def test_cli_gueltig_exit_0(self) -> None:
        self.assertEqual(_cli(["--evidenz", str(self.vertrag_pfad), str(self.ledger_verz)]), 0)

    def test_cli_luecke_exit_1(self) -> None:
        vertrag = vertrag_mit_evidenz(["ledger::synth-seq-99"])
        pfad = self.basis / "luecke.json"
        pfad.write_text(json.dumps(vertrag, ensure_ascii=True), encoding="utf-8")
        self.assertEqual(_cli(["--evidenz", str(pfad), str(self.ledger_verz)]), 1)

    def test_cli_falscher_aufruf_exit_2(self) -> None:
        self.assertEqual(_cli(["--evidenz"]), 2)
        self.assertEqual(_cli(["--evidenz", str(self.vertrag_pfad), "a", "b"]), 2)

    def test_cli_unlesbare_datei_exit_1(self) -> None:
        kaputt = self.basis / "kaputt.json"
        kaputt.write_text("{kein json", encoding="utf-8")
        self.assertEqual(_cli(["--evidenz", str(kaputt), str(self.ledger_verz)]), 1)

    def test_cli_bestehende_check_pins_unveraendert(self) -> None:
        # Bestandsschutz: --check-Pins duerfen durch die CLI-Erweiterung
        # nicht brechen (Exit 2 bei falschem Aufruf bleibt).
        self.assertEqual(_cli(["--check"]), 2)
        self.assertEqual(_cli([]), 2)


class EchtesRegisterIntegrationTests(unittest.TestCase):
    """ECHTES Register im Repo gegen das ECHTE Ledger (kein tempfile).

    Pins den Bestand: die BELEGT-Referenz in modulvertraege/energie.json
    muss im verifizierten Energy-Charts-Ledger aufloesbar sein.
    BELEGT_VERIFIZIERT == REFERENZ_VERIFIZIERT != CLAIM_WAHR.
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls.vertraege = {
            datei.name: json.loads(datei.read_text(encoding="utf-8"))
            for datei in sorted(REGISTER_DIR.glob("*.json"))
        }

    def test_alle_vertraege_ohne_beleg_luecke(self) -> None:
        self.assertTrue(ECHTES_LEDGER.is_file(), msg="Energy-Charts-Ledger fehlt")
        for name, vertrag in self.vertraege.items():
            ok, fehler, bericht = pruefe_evidenz(vertrag, LEDGER_DIR)
            self.assertTrue(ok, msg=name + " " + str(fehler))
            self.assertEqual(bericht[EV_BELEG_LUECKE], 0, msg=name)

    def test_energie_ledger_referenz_wirklich_aufgeloest(self) -> None:
        vertrag = self.vertraege["energie.json"]
        ok, fehler, bericht = pruefe_evidenz(vertrag, LEDGER_DIR)
        self.assertTrue(ok, fehler)
        self.assertEqual(bericht[EV_BELEGT_VERIFIZIERT], 1)
        self.assertEqual(bericht[EV_UNBERUEHRT], 1)
        ref = bericht["items"][0]["referenzen"][0]
        self.assertTrue(ref["aufgeloest"])
        self.assertEqual(ref["detail"]["seq"], 12)
        self.assertEqual(ref["detail"]["metrik"], "erneuerbar_anteil_erzeugung")

    def test_digital_und_kreislauf_bleiben_nicht_geprueft(self) -> None:
        # URL-/Pfad-Referenzen sind durch diesen Baustein NICHT aufloesbar
        # (KEIN_NETZ_IM_MODULKERN): ehrlich NICHT_GEPRUEFT, keine Luecke.
        for name in ("digital.json", "kreislauf.json"):
            vertrag = self.vertraege[name]
            ok, fehler, bericht = pruefe_evidenz(vertrag, LEDGER_DIR)
            self.assertTrue(ok, msg=name + " " + str(fehler))
            self.assertEqual(bericht[EV_BELEGT_VERIFIZIERT], 0, msg=name)
            self.assertEqual(bericht[EV_NICHT_GEPRUEFT], 1, msg=name)

    def test_echtes_ledger_nur_lesend(self) -> None:
        vorher = datei_sha(ECHTES_LEDGER)
        for vertrag in self.vertraege.values():
            pruefe_evidenz(vertrag, LEDGER_DIR)
        self.assertEqual(datei_sha(ECHTES_LEDGER), vorher)


if __name__ == "__main__":
    unittest.main()
