#!/usr/bin/env python3
"""Tests - Autarkie-Kennzahlen-Register AUTARKY-KPI V1.0 (nur definierend/pruefend).

Fixtures sind reine Testwerte in KEINEM Systemmessgerat (FIXTURE != MESSUNG).
REUSE wird getestet, nicht nachgebaut: Statusmodell und Klassifikation kommen
aus controller/impact_area_registry.py (assess_indicator). Fehlende Daten
bleiben NICHT_GEPRUEFT, NIEMALS null-behauptet (UNKNOWN != PASS).
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from controller.autarkie_kennzahlen import (  # noqa: E402
    KENNZAHL_REGISTRY,
    MESSFELDER,
    PILOT_PRIORITAETEN,
    AutarkyKennzahlError,
    bewerte_kennzahl,
    kenne,
    spezifikation,
    validiere_messung,
    verbesserung_verifizieren,
)
from controller.impact_area_registry import IndicatorStatus  # noqa: E402

HASH = "ab" * 32


def _messung(metric_id="kritische_versorgungssicherheit", wert=99.5,
             unsicherheit=0.5, grenze="fixture: beispiel-grenze",
             start="2026-12-01T00:00:00+00:00", ende="2026-12-31T00:00:00+00:00",
             **ueberschreibungen):
    eintrag = {
        "metric_id": metric_id,
        "unit": kenne(metric_id).einheit,
        "systemgrenze": grenze,
        "period_start": start,
        "period_end": ende,
        "quelle": "fixture quelle",
        "messwert": wert,
        "messunsicherheit": unsicherheit,
        "kalibrierungs_status": "KALIBRIERT",
        "evidenz_hash": HASH,
    }
    eintrag.update(ueberschreibungen)
    return eintrag


class AutarkieKennzahlenTests(unittest.TestCase):

    def test_registry_vollstaendig_14(self):
        self.assertEqual(len(KENNZAHL_REGISTRY), 14)
        self.assertEqual(len(set(KENNZAHL_REGISTRY)), 14)
        bereiche = {d.bereich for d in KENNZAHL_REGISTRY.values()}
        self.assertEqual(
            bereiche,
            {"Strom", "Waerme", "Wasser", "Nahrung", "IT", "Reparatur",
             "Ressourcen", "Versorgung", "Kooperation"},
        )
        for metric_id, definition in KENNZAHL_REGISTRY.items():
            self.assertTrue(definition.formel, metric_id)
            self.assertTrue(definition.einheit, metric_id)
            self.assertIn(definition.richtung, ("HOEHER_BESSER", "NIEDRIGER_BESSER"))

    def test_pilotprioritaeten_5_mit_planzzielen(self):
        self.assertEqual(sorted(PILOT_PRIORITAETEN), [1, 2, 3, 4, 5])
        self.assertEqual(PILOT_PRIORITAETEN[1], "kritische_versorgungssicherheit")
        self.assertEqual(PILOT_PRIORITAETEN[2], "notstromautonomie")
        self.assertEqual(PILOT_PRIORITAETEN[3], "trinkwasserreserve")
        self.assertEqual(PILOT_PRIORITAETEN[4], "offlinefaehigkeit")
        self.assertEqual(PILOT_PRIORITAETEN[5], "elektrischer_autarkiegrad")
        for prioritaet, metric_id in PILOT_PRIORITAETEN.items():
            self.assertIn("PLANZIEL", KENNZAHL_REGISTRY[metric_id].pilotziel or "")

    def test_kenne_fail_closed(self):
        with self.assertRaises(AutarkyKennzahlError):
            kenne("gibts_nicht")
        with self.assertRaises(AutarkyKennzahlError):
            kenne("")
        with self.assertRaises(AutarkyKennzahlError):
            kenne(None)

    def test_messvertrag_gueltig(self):
        self.assertEqual(validiere_messung(_messung()), [])

    def test_messvertrag_alle_pfllichtfelder(self):
        for feld in MESSFELDER:
            messung = _messung()
            del messung[feld]
            probleme = validiere_messung(messung)
            self.assertTrue(any(f"PFLICHTFELD_FEHLT: {feld}" in p for p in probleme),
                            feld)

    def test_messvertrag_fail_closed_sonderfaelle(self):
        unbekannt = _messung()
        unbekannt["metric_id"] = "unbekannt"
        faelle = [
            (_messung(unit="kWh"), "EINHEIT_FALSCH"),
            (unbekannt, "METRIC_UNBEKANNT"),
            (_messung(systemgrenze="   "), "SYSTEMGRENZE_FEHLT"),
            (_messung(start="2026-12-31T00:00:00+00:00",
                      ende="2026-12-01T00:00:00+00:00"), "ZEITRAUM_UNGUELTIG"),
            (_messung(start="2026-12-01T00:00:00"), "ZEITRAUM_UNGUELTIG"),
            (_messung(start="2026-12-01T00:00:00+00:00",
                      ende="2026-12-01T00:00:00+00:00"), "ZEITRAUM_LEER"),
            (_messung(quelle=""), "QUELLE_FEHLT"),
            (_messung(wert=-1.0), "MESSWERT_UNGUELTIG"),
            (_messung(wert=True), "MESSWERT_NICHT_NUMERISCH"),
            (_messung(wert=float("inf")), "MESSWERT_UNGUELTIG"),
            (_messung(unsicherheit=-0.1), "MESSUNSICHERHEIT_UNGUELTIG"),
            (_messung(kalibrierungs_status="RATEN"), "KALIBRIERUNGS_STATUS_UNGUELTIG"),
            (_messung(evidenz_hash="ff"), "EVIDENZ_HASH_UNGUELTIG"),
            (_messung(evidenz_hash="zz" * 32), "EVIDENZ_HASH_KEIN_HEX"),
        ]
        for messung, erwartet in faelle:
            probleme = validiere_messung(messung)
            self.assertTrue(any(p.startswith(erwartet) for p in probleme),
                            f"{erwartet} nicht in {probleme}")

    def test_bewerte_reuse_assess_indicator_belegt(self):
        ergebnis = bewerte_kennzahl("kritische_versorgungssicherheit",
                                    messung=_messung())
        self.assertEqual(ergebnis["status"], IndicatorStatus.BELEGT.value)
        self.assertEqual(ergebnis["value"], 99.5)
        self.assertEqual(ergebnis["metric_id"], "kritische_versorgungssicherheit")
        self.assertEqual(ergebnis["unit"], "%")
        self.assertEqual(ergebnis["kalibrierungs_status"], "KALIBRIERT")
        self.assertEqual(ergebnis["evidenz_hash"], HASH)

    def test_bewerte_ungueltig_bleibt_nicht_geprueft(self):
        ergebnis = bewerte_kennzahl("kritische_versorgungssicherheit",
                                    messung=_messung(evidenz_hash="kurz"))
        self.assertEqual(ergebnis["status"], IndicatorStatus.NICHT_GEPRUEFT.value)
        self.assertTrue(any("EVIDENZ_HASH" in p for p in ergebnis["probleme"]))
        self.assertIsNone(ergebnis.get("messwert"))

    def test_bewerte_ohne_daten_unknown_nie_null(self):
        ergebnis = bewerte_kennzahl("trinkwasserreserve")
        self.assertEqual(ergebnis["status"], IndicatorStatus.NICHT_GEPRUEFT.value)
        ergebnis_fehlend = bewerte_kennzahl(
            "wasserautarkie", fehlend="kein Sensor vor Ort"
        )
        self.assertEqual(ergebnis_fehlend["status"], "NICHT_VERFUEGBAR")
        self.assertEqual(ergebnis_fehlend["reason"], "kein Sensor vor Ort")

    def test_verbesserung_verifiziert_erfuellt_alle_tore(self):
        vorher = _messung(wert=70.0, unsicherheit=1.0)
        nachher = _messung(wert=80.0, unsicherheit=1.0)
        ergebnis = verbesserung_verifizieren(
            vorher, nachher,
            kritische_versorgung_erhalten=True,
            ressourcen_bedacht=True,
            abhaengigkeit_nicht_nur_verlagert=True,
        )
        self.assertEqual(ergebnis["status"], "VERIFIZIERT")
        self.assertEqual(ergebnis["delta"], 10.0)

    def test_verbesserung_in_unsicherheit_nicht_verifiziert(self):
        ergebnis = verbesserung_verifizieren(
            _messung(wert=70.0, unsicherheit=2.0),
            _messung(wert=71.0, unsicherheit=2.0),
            kritische_versorgung_erhalten=True,
            ressourcen_bedacht=True,
            abhaengigkeit_nicht_nur_verlagert=True,
        )
        self.assertEqual(ergebnis["status"], "NICHT_VERIFIZIERT")
        self.assertTrue(any("MESSUNSICHERHEIT" in t for t in ergebnis["tore"]))

    def test_verbesserung_tore_fail_closed(self):
        basis = dict(kritische_versorgung_erhalten=True,
                     ressourcen_bedacht=True,
                     abhaengigkeit_nicht_nur_verlagert=True)
        # Kritische Versorgung verloren
        r1 = verbesserung_verifizieren(_messung(wert=70.0), _messung(wert=80.0),
                                        **{**basis, "kritische_versorgung_erhalten": False})
        self.assertEqual(r1["status"], "NICHT_VERIFIZIERT")
        self.assertTrue(any("KRITISCHE_VERSORGUNG" in t for t in r1["tore"]))
        # Systemgrenze verschieden
        r2 = verbesserung_verifizieren(_messung(wert=70.0, grenze="A"),
                                       _messung(wert=80.0, grenze="B"), **basis)
        self.assertTrue(any("SYSTEMGRENZE" in t for t in r2["tore"]))
        # Zeitraum nicht vergleichbar
        r3 = verbesserung_verifizieren(
            _messung(wert=70.0, start="2026-12-01T00:00:00+00:00",
                     ende="2026-12-11T00:00:00+00:00"),
            _messung(wert=80.0), **basis)
        self.assertTrue(any("MESSZEITRAUM" in t for t in r3["tore"]))
        # Verschaerfung ohne Attestierung
        r4 = verbesserung_verifizieren(_messung(wert=70.0), _messung(wert=80.0),
                                       **{**basis, "abhaengigkeit_nicht_nur_verlagert": False})
        self.assertTrue(any("VERLAGERT" in t for t in r4["tore"]))
        # Ressourcen nicht bedacht
        r5 = verbesserung_verifizieren(_messung(wert=70.0), _messung(wert=80.0),
                                       **{**basis, "ressourcen_bedacht": False})
        self.assertTrue(any("RESSOURCENFOLGEN" in t for t in r5["tore"]))

    def test_verbesserung_richtung_niedrig_besser(self):
        vorher = _messung(metric_id="wiederherstellungszeit", wert=120.0,
                          unsicherheit=5.0)
        nachher = _messung(metric_id="wiederherstellungszeit", wert=60.0,
                           unsicherheit=5.0)
        ergebnis = verbesserung_verifizieren(vorher, nachher,
                                             kritische_versorgung_erhalten=True,
                                             ressourcen_bedacht=True,
                                             abhaengigkeit_nicht_nur_verlagert=True)
        self.assertEqual(ergebnis["status"], "VERIFIZIERT")
        self.assertEqual(ergebnis["delta"], 60.0)
        verschlechterung = verbesserung_verifizieren(nachher, vorher,
                                                     kritische_versorgung_erhalten=True,
                                                     ressourcen_bedacht=True,
                                                     abhaengigkeit_nicht_nur_verlagert=True)
        self.assertEqual(verschlechterung["status"], "NICHT_VERIFIZIERT")

    def test_spezifikation_leer_unknown(self):
        spec = spezifikation()
        self.assertEqual(spec["module"], "AUTARKY-KPI")
        self.assertEqual(spec["version"], "1.0")
        self.assertEqual(spec["status"], "SPECIFIED")
        self.assertEqual(spec["n_kennzahlen_definiert"], 14)
        self.assertEqual(spec["n_pilotprioritaeten"], 5)
        self.assertEqual(spec["measurement_status"], "UNKNOWN")
        self.assertTrue(all(wert is None for wert in spec["metrics"].values()))
        self.assertFalse(spec["verified_real_world_improvement"])

    def test_spezifikation_mit_messungen_teilweise(self):
        spec = spezifikation({
            "kritische_versorgungssicherheit": _messung(),
            "trinkwasserreserve": _messung(metric_id="trinkwasserreserve",
                                           wert=2.0, unit="%"),
        })
        self.assertEqual(spec["measurement_status"], "TEILWEISE_GEMESSEN")
        self.assertEqual(spec["metrics"]["kritische_versorgungssicherheit"], 99.5)
        self.assertIsNone(spec["metrics"]["trinkwasserreserve"])
        self.assertEqual(spec["messprobleme_gezaehlt"], 1)

    def test_spezifikation_unbekannte_metric_fail_closed(self):
        with self.assertRaises(AutarkyKennzahlError):
            spezifikation({"gibts_nicht": _messung()})
        with self.assertRaises(AutarkyKennzahlError):
            spezifikation([])

    def test_cli_self_check_exit_0(self):
        lauf = subprocess.run(
            [sys.executable, "-m", "controller.autarkie_kennzahlen", "--self-check"],
            capture_output=True, text=True,
            cwd=os.path.join(os.path.dirname(__file__), ".."),
        )
        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        ergebnis = json.loads(lauf.stdout)
        self.assertEqual(ergebnis["self_check"], "PASS")
        self.assertEqual(ergebnis["echter_bestand"], "NICHT_GEPRUEFT")

    def test_cli_spezifikation_und_messdatei(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = os.path.join(tmp, "messungen.json")
            with open(pfad, "w", encoding="utf-8") as handle:
                json.dump({"notstromautonomie": _messung(
                    metric_id="notstromautonomie", wert=30.0, unit="h")}, handle)
            lauf = subprocess.run(
                [sys.executable, "-m", "controller.autarkie_kennzahlen",
                 "--spezifikation", "--messung-datei", pfad],
                capture_output=True, text=True,
                cwd=os.path.join(os.path.dirname(__file__), ".."),
            )
            self.assertEqual(lauf.returncode, 0, lauf.stderr)
            spec = json.loads(lauf.stdout)
            self.assertEqual(spec["measurement_status"], "TEILWEISE_GEMESSEN")
            self.assertEqual(spec["metrics"]["notstromautonomie"], 30.0)
            kaputt = os.path.join(tmp, "kaputt.json")
            with open(kaputt, "w", encoding="utf-8") as handle:
                handle.write("{kein json")
            lauf_rot = subprocess.run(
                [sys.executable, "-m", "controller.autarkie_kennzahlen",
                 "--messung-datei", kaputt],
                capture_output=True, text=True,
                cwd=os.path.join(os.path.dirname(__file__), ".."),
            )
            self.assertEqual(lauf_rot.returncode, 2)
            self.assertIn("MESSDATEI_UNGUELTIG", lauf_rot.stderr)

    def test_doku_ascii_pure(self):
        doku = os.path.join(os.path.dirname(__file__), "..", "docs",
                            "V91-AUTARKIE-KENNZAHLEN-2026-12-20.md")
        with open(doku, "rb") as handle:
            inhalt = handle.read()
        self.assertTrue(inhalt.decode("ascii", errors="strict"),
                        "Doku muss ASCII-pure sein")


if __name__ == "__main__":
    unittest.main()
