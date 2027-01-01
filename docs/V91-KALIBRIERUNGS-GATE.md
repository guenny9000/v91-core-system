# V91 Kalibrierungs-Gate am Ingest-Pfad (Issue #419-Rest)

**Status: IMPLEMENTIERT ALS READ-ONLY BEWERTUNGSMODUL. Kein Daemon, kein
Betrieb, keine Wirkung auf Sensoren.** CI- und Testnachweis siehe PR.

## Zweck

Issue #419 (Audit 23.11.2026) forderte die Abbildung des Kalibrierungsstatus
pro Sensor im Messpfad (Protokoll #417, Abschnitt 3/4). Es existieren zwei
getrennte Bestandsteile:

- `controller/measurement_ingest.py`: validiert EINE Messung fail-closed und
  trägt `calibration_ref` / `calibration_status` (z. B.
  `REFERENCE_PRESENT_NOT_VERIFIED`, `MISSING_REFERENCE`).
- `controller/calibration_status.py`: Registry je Sensor mit den Zuständen
  `CALIBRATED`, `EXPIRED`, `REVIEW_REQUIRED`, `UNKNOWN`.

Diese blieben unverbunden: eine VALID-Messung konnte nicht zwischen
kalibrierten und unkalibrierten Sensoren unterscheiden. Das Gate schließt
diese Lücke NUR-LESEND (REUSE_BEFORE_BUILD, NO_DUPLICATE_SYSTEMS): kein
zweites Register, keine zweite Validierungslogik, keine neuen Zustände
jenseits der Kombination beider Bestandsteile.

## Funktion

`controller/calibration_ingest_gate.py`:

    assess_calibration_gate(measurement, validation_result, registry_entries, now)

Ergebnis je Messung (dict):

| Gate-Zustand | Bedeutung |
|---|---|
| `CALIBRATION_OK` | Registry `CALIBRATED` UND Messung `VALID` UND Ingest-Referenz strukturell gültig |
| `CALIBRATION_UNKNOWN` | Sensor nicht in der Registry (UNKNOWN != PASS) |
| `CALIBRATION_STALE` | Kalibrierungsfenster abgelaufen (`EXPIRED`) |
| `CALIBRATION_UNPROVEN` | `REVIEW_REQUIRED` oder Ingest-Referenz fehlt/ungültig |
| `MEASUREMENT_NOT_VALID` | Messung `QUARANTINE`/`REJECTED`; Messgate dominiert |

`gate_admissible_as_calibrated` ist NUR bei `CALIBRATION_OK` wahr.

Fail-closed: falsche Typen raise (`TypeError`), ein ValidationResult, das
nicht zur Messung gehört, raise (`CalibrationGateError`), ungültige
Registry-Eingaben werden unverändert an das Bestandsmodul durchgereicht
(`CalibrationStatusError`), nichts wird repariert oder still ersetzt.

Selbstprüfung: `python3 controller/calibration_ingest_gate.py --self-check`
(läuft mit `SYNTHETIC_TEST_DATA`, Exit 0).

## Ehrliche Grenzen

- GATE != AUTORISIERUNG: das Gate bewertet nur; es schaltet, schreibt oder
  entscheidet nichts (DETECTION != AUTHORIZATION).
- CALIBRATED != ACCURATE: die Registry prüft Struktur, keine Messgenauigkeit.
- SCRIPTED != RUNNING: kein Daemon, kein Netzwerkzugriff, kein Zustand.
- Die physische Kalibrierung gegen Referenzgeräte bleibt Betreiber-Arbeit
  vor Ort (REGISTRY != KALIBRIERUNG).

## Tests

`tests/test_calibration_ingest_gate.py` (17 Tests, SYNTHETIC_TEST_DATA):
je Zustand ein Positiv-/Negativtest, Dominanz des Messgates, fail-closed
Sonden (Typen, fremdes ValidationResult, ungültige/duplizierte Registry,
leere sensor_id), JSON-Serialisierbarkeit, CLI-Selbstprüfung.
