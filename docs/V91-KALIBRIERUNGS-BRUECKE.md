# V91 Kalibrierungs-Bruecke (Issue #419-Rest)

Verbindet `controller/measurement_ingest.py` (calibration_ref-Praesenz pro
Messung) mit `controller/calibration_status.py` (Sensor-Register) zu EINEM
pruefbaren Verdict pro Messung. REUSE beider Module, KEIN zweites Register
(NO_DUPLICATE_SYSTEMS).

## Modul

`controller/kalibrierungs_bruecke.py`

- `bewerte_kalibrierung(sensor_id, calibration_ref, entries, now)` -> Verdict
  - `KALIBRIERT`: Eintrag CALIBRATED zum Pruefzeitpunkt UND calibration_ref
    stimmt mit der Evidenz-Referenz des Eintrags ueberein (struktureller
    String-Vergleich; dict-Evidenz wird auf ihr `value`-Feld reduziert).
  - `REF_MISMATCH`: Eintrag CALIBRATED, Referenz weicht ab.
  - `NICHT_KALIBRIERT`: Eintrag EXPIRED oder REVIEW_REQUIRED.
  - `UNKNOWN`: kein Registereintrag ODER fehlende Referenz (MISSING_REFERENCE).
  - fail-closed: naive Zeitstempel, Duplikate, ungueltige Typen -> Fehler.
- `ergaenze_validation(measurement, specs, entries, now)` -> fuehrt
  `validate_measurement` aus und annotiert das Ergebnis mit
  `kalibrierungs_verdict` / `kalibrierungs_reason`. Der Ingest-Status wird
  NIEMALS geaendert (ANNOTATION != DEGRADATION).
- CLI: `--self-check` (synthetische Fixture, exit 0/1) oder JSON-Input
  `{sensor_id, calibration_ref, entries, now}`; exit 0 nur bei KALIBRIERT,
  1 bei anderen Verdicts, 2 bei Eingabefehler.

## Ehrliche Grenzen

- KALIBRIERT != ACCURATE: struktureller Abgleich, keine Messgenauigkeit.
- BRIDGE != KALIBRIERUNG: physischer Abgleich gegen Referenzgeraete bleibt
  Betreiber-Arbeit vor Ort (REGISTRY != KALIBRIERUNG, Issue #101/#103).
- VALID bleibt VALID: Quarantine-Entscheidungen bleiben bei der Pipeline.
- SCRIPTED != RUNNING: kein Daemon, keine Netzwerk-Calls, keine
  Sensoraenderung. WIRKUNG AUSSEN NICHT_GEPRUEFT.

## Tests

`tests/test_kalibrierungs_bruecke.py` (22 Tests, stdlib-only, self-contained,
nur tempfile): Verdict-Matrix, fail-closed-Faelle, Ingest-Integration
(VALID bleibt VALID, QUARANTINE bleibt QUARANTINE), CLI exit 0/1/2,
--self-check.
