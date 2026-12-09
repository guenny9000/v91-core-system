"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Tests fuer die Register-Evidenz-Gesamtpruefung der Modulvertraege
(Issue #526, Abendlauf 09.12.2026): pruefe_register_evidenz prueft
ein GESAMTES Register in einem NUR-LESENDEN Lauf - zuerst Struktur
und vertrag_id-Eindeutigkeit (pruefe_register), dann je Vertrag die
Evidenz-Aufloesung (pruefe_evidenz, REUSE verify_chain).
Fail-closed: ein ungueltiges Register wird nie halb ausgewertet,
jede BELEG_LUECKE macht den Gesamtaufruf False.

Alle synthetischen Vertraege und Ledger sind deterministische Fakes
(SYNTHETIC_TEST_DATA). Kein Netz, keine Provider-Dienste, keine
Credentials; Dateien nur im eigenen tempfile-Erzeugnis.

Ehrliche Grenzen:
- REFERENZ_VERIFIZIERT != CLAIM_WAHR: eine aufgeloeste Referenz
  beweist die Existenz des Records in einer verifizierten Kette,
  NICHT die inhaltliche Wahrheit des Claims.
- GESAMTLAUF != ENTSCHEIDUNG: der Bericht zaehlt und prueft, er
  bewertet nicht und greift nie ein (KLASSIFIKATION != EINGRIFF).
- Der Integrationstest liest das ECHTE Register und das ECHTE
  Energy-Charts-Ledger im Repo (kein tempfile): er pinnt den
  Bestand, erfindet keine Messwerte (LAGEBILD != MESSUNG).
"""
from __future__ import annotations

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
    pruefe_register_evidenz,
)

REGISTER_DIR = REPO_ROOT / "modulvertraege"
LEDGER_DIR = REPO_ROOT / "docs" / "ledgers"
ECHTES_LEDGER = LEDGER_DIR / "energy-charts-pilot-2026-11-29.jsonl"

GENESIS = "0" * 64


def basis_vertrag(vertrag_id: str, modul: str) -> dict:
    """Gueltiger Minimalvertrag (SYNTHETIC_TEST_DATA)."""
    return {
        "schema_version": SCHEMA_VERSION,
        "vertrag_id": vertrag_id,
        "modul": modul,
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
            "action_ref": "uas://energie/register-evidenz-test",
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


def vertrag_mit_evidenz(vertrag_id: str, modul: str, referenzen: list) -> dict:
    """Vertrag mit EINEM BELEGT-Item und den gegebenen Referenzen."""
    vertrag = basis_vertrag(vertrag_id, modul)
    vertrag["items"] = [
        {
            "claim": "Synthetischer Claim fuer die Register-Gesamtpruefung",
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
        timestamp = "2026-12-09T00:00:0" + str(seq) + "+00:00"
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


def schreibe_register(verzeichnis: pathlib.Path, vertraege: dict) -> pathlib.Path:
    """Schreibt Vertraege als JSON-Dateien ins Register-Verzeichnis."""
    verzeichnis.mkdir(parents=True, exist_ok=True)
    for name, vertrag in vertraege.items():
        (verzeichnis / name).write_text(
            json.dumps(vertrag, ensure_ascii=True, indent=2), encoding="utf-8"
        )
    return verzeichnis


def datei_sha(pfad: pathlib.Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


class RegisterEvidenzTests(unittest.TestCase):
    """Gesamtpruefung Struktur + Evidenz (tempfile-only)."""

    def setUp(self) -> None:
        self.basis = pathlib.Path(tempfile.mkdtemp(prefix="v91-regev-"))
        self.ledger_verz = self.basis / "ledgers"
        self.ledger = baue_ledger(self.ledger_verz, "synth")

    def test_gueltiges_register_mit_summen(self) -> None:
        register = schreibe_register(
            self.basis / "register",
            {
                "energie.json": vertrag_mit_evidenz(
                    "modul-energie-regev-1", "ENERGIE", ["ledger::synth-seq-1"]
                ),
                "digital.json": vertrag_mit_evidenz(
                    "modul-digital-regev-1", "DIGITAL", ["https://example.org/evidenz"]
                ),
            },
        )
        ok, fehler, bericht = pruefe_register_evidenz(register, self.ledger_verz)
        self.assertTrue(ok, fehler)
        self.assertEqual(len(bericht["dateien"]), 2)
        self.assertEqual(bericht["summen"][EV_BELEGT_VERIFIZIERT], 1)
        self.assertEqual(bericht["summen"][EV_NICHT_GEPRUEFT], 1)
        self.assertEqual(bericht["summen"][EV_BELEG_LUECKE], 0)
        self.assertEqual(
            bericht["dateien"]["energie.json"][EV_BELEGT_VERIFIZIERT], 1
        )

    def test_beleg_luecke_macht_gesamtlauf_false(self) -> None:
        register = schreibe_register(
            self.basis / "register",
            {
                "energie.json": vertrag_mit_evidenz(
                    "modul-energie-regev-2", "ENERGIE", ["ledger::synth-seq-99"]
                )
            },
        )
        ok, fehler, bericht = pruefe_register_evidenz(register, self.ledger_verz)
        self.assertFalse(ok)
        self.assertEqual(bericht["summen"][EV_BELEG_LUECKE], 1)
        self.assertTrue(any("energie.json" in f for f in fehler))

    def test_ungueltiges_register_keine_halbe_auswertung(self) -> None:
        # Doppelte vertrag_id: das Register ist ungueltig, die Evidenz
        # wird NICHT halb ausgewertet (fail-closed, UNKNOWN != PASS).
        register = schreibe_register(
            self.basis / "register",
            {
                "a.json": vertrag_mit_evidenz(
                    "modul-duplikat", "ENERGIE", ["ledger::synth-seq-0"]
                ),
                "b.json": vertrag_mit_evidenz(
                    "modul-duplikat", "DIGITAL", ["ledger::synth-seq-1"]
                ),
            },
        )
        ok, fehler, bericht = pruefe_register_evidenz(register, self.ledger_verz)
        self.assertFalse(ok)
        self.assertEqual(bericht["dateien"], {})
        self.assertTrue(any("vertrag_id-Duplikat" in f for f in fehler))

    def test_kaputte_vertragsdatei_fail_closed(self) -> None:
        register = self.basis / "register"
        register.mkdir(parents=True)
        (register / "kaputt.json").write_text("{kein json", encoding="utf-8")
        ok, fehler, bericht = pruefe_register_evidenz(register, self.ledger_verz)
        self.assertFalse(ok)
        self.assertEqual(bericht["dateien"], {})

    def test_leeres_verzeichnis_fail_closed(self) -> None:
        register = self.basis / "leer"
        register.mkdir()
        ok, fehler, _ = pruefe_register_evidenz(register, self.ledger_verz)
        self.assertFalse(ok)
        self.assertTrue(any("keine Vertragsdateien" in f for f in fehler))

    def test_kein_verzeichnis_fail_closed(self) -> None:
        ok, fehler, bericht = pruefe_register_evidenz(
            self.basis / "gibt-es-nicht", self.ledger_verz
        )
        self.assertFalse(ok)
        self.assertEqual(bericht["dateien"], {})
        self.assertTrue(any("kein Verzeichnis" in f for f in fehler))

    def test_module_abdeckung_ehrlich(self) -> None:
        register = schreibe_register(
            self.basis / "register",
            {
                "energie.json": basis_vertrag("modul-energie-regev-3", "ENERGIE")
            },
        )
        ok, fehler, bericht = pruefe_register_evidenz(register, self.ledger_verz)
        self.assertTrue(ok, fehler)  # fehlende Module sind KEIN Fehler
        abdeckung = bericht["register"]
        self.assertEqual(abdeckung["module_gefunden"], ["ENERGIE"])
        self.assertEqual(abdeckung["module_fehlend"], ["DIGITAL", "KREISLAUF"])

    def test_summen_konsistent_mit_einzelergebnissen(self) -> None:
        register = schreibe_register(
            self.basis / "register",
            {
                "a.json": vertrag_mit_evidenz(
                    "modul-a-regev", "ENERGIE", ["ledger::synth-seq-0"]
                ),
                "b.json": vertrag_mit_evidenz(
                    "modul-b-regev", "DIGITAL", ["ledger::synth-seq-1"]
                ),
                "c.json": basis_vertrag("modul-c-regev", "KREISLAUF"),
            },
        )
        ok, fehler, bericht = pruefe_register_evidenz(register, self.ledger_verz)
        self.assertTrue(ok, fehler)
        self.assertEqual(len(bericht["dateien"]), 3)
        for key in bericht["summen"]:
            ueber_dateien = sum(e[key] for e in bericht["dateien"].values())
            self.assertEqual(ueber_dateien, bericht["summen"][key], msg=key)
        self.assertEqual(bericht["summen"][EV_BELEGT_VERIFIZIERT], 2)
        self.assertEqual(bericht["summen"][EV_UNBERUEHRT], 1)

    def test_nur_lesend_register_und_ledger_unveraendert(self) -> None:
        register = schreibe_register(
            self.basis / "register",
            {
                "energie.json": vertrag_mit_evidenz(
                    "modul-energie-regev-4", "ENERGIE", ["ledger::synth-seq-2"]
                )
            },
        )
        vorher = {p.name: datei_sha(p) for p in sorted(register.glob("*.json"))}
        ledger_vorher = datei_sha(self.ledger)
        pruefe_register_evidenz(register, self.ledger_verz)
        for pfad in sorted(register.glob("*.json")):
            self.assertEqual(datei_sha(pfad), vorher[pfad.name])
        self.assertEqual(datei_sha(self.ledger), ledger_vorher)


class CliRegisterEvidenzTests(unittest.TestCase):
    def setUp(self) -> None:
        self.basis = pathlib.Path(tempfile.mkdtemp(prefix="v91-regevcli-"))
        self.ledger_verz = self.basis / "ledgers"
        baue_ledger(self.ledger_verz, "synth")
        self.register = schreibe_register(
            self.basis / "register",
            {
                "energie.json": vertrag_mit_evidenz(
                    "modul-energie-regev-cli", "ENERGIE", ["ledger::synth-seq-0"]
                )
            },
        )

    def test_cli_gueltig_exit_0(self) -> None:
        self.assertEqual(
            _cli(["--evidenz-register", str(self.register), str(self.ledger_verz)]), 0
        )

    def test_cli_luecke_exit_1(self) -> None:
        register = schreibe_register(
            self.basis / "register-luecke",
            {
                "energie.json": vertrag_mit_evidenz(
                    "modul-energie-regev-cli2", "ENERGIE", ["ledger::synth-seq-99"]
                )
            },
        )
        self.assertEqual(
            _cli(["--evidenz-register", str(register), str(self.ledger_verz)]), 1
        )

    def test_cli_falscher_aufruf_exit_2(self) -> None:
        self.assertEqual(_cli(["--evidenz-register"]), 2)
        self.assertEqual(_cli(["--evidenz-register", "a", "b", "c"]), 2)

    def test_cli_bestehende_pins_unveraendert(self) -> None:
        # Bestandsschutz: --check-Pins bleiben intakt.
        self.assertEqual(_cli(["--check"]), 2)
        self.assertEqual(_cli([]), 2)


class EchtesRegisterIntegrationTests(unittest.TestCase):
    """ECHTES Register im Repo gegen das ECHTE Ledger (kein tempfile)."""

    def test_echtes_register_gesamt_gueltig(self) -> None:
        self.assertTrue(ECHTES_LEDGER.is_file(), msg="Energy-Charts-Ledger fehlt")
        ok, fehler, bericht = pruefe_register_evidenz(REGISTER_DIR, LEDGER_DIR)
        self.assertTrue(ok, fehler)
        self.assertEqual(bericht["summen"][EV_BELEG_LUECKE], 0)
        self.assertEqual(len(bericht["dateien"]), 3)
        abdeckung = bericht["register"]
        self.assertEqual(
            abdeckung["module_gefunden"], ["DIGITAL", "ENERGIE", "KREISLAUF"]
        )
        self.assertEqual(abdeckung["module_fehlend"], [])

    def test_echtes_register_energie_aufgeloest(self) -> None:
        _, _, bericht = pruefe_register_evidenz(REGISTER_DIR, LEDGER_DIR)
        eintrag = bericht["dateien"]["energie.json"]
        self.assertEqual(eintrag[EV_BELEGT_VERIFIZIERT], 1)
        self.assertTrue(eintrag["ok"])
        # digital/kreislauf bleiben ehrlich NICHT_GEPRUEFT (KEIN_NETZ).
        self.assertEqual(
            bericht["dateien"]["digital.json"][EV_NICHT_GEPRUEFT], 1
        )
        self.assertEqual(
            bericht["dateien"]["kreislauf.json"][EV_NICHT_GEPRUEFT], 1
        )

    def test_echtes_ledger_nur_lesend(self) -> None:
        vorher = datei_sha(ECHTES_LEDGER)
        pruefe_register_evidenz(REGISTER_DIR, LEDGER_DIR)
        self.assertEqual(datei_sha(ECHTES_LEDGER), vorher)


if __name__ == "__main__":
    unittest.main()
