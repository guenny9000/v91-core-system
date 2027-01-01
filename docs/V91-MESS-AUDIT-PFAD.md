# V91 Mess-Audit-Pfad (schema v91.measure-audit.0.1)

Durchgaengiger, schreibgeschuetzter Nachweisweg je Messung: Sensor/Quelle ->
Validierung -> Kalibrierungs-Gate -> Provenance & Audit. Verbindet die
Bestandsmodule NUR-LESEND (REUSE_BEFORE_BUILD, NO_DUPLICATE_SYSTEMS), baut
kein zweites Register und keine zweite Validierungslogik.

- `controller/measurement_ingest.py` (Bestand): stateless Validierung, VALID/QUARANTINE/REJECTED, repariert nie.
- `controller/calibration_ingest_gate.py` (PR #920): Kalibrierungs-Gate je Messung aus Registry + Ingest.
- `controller/measurement_audit_path.py` (NEU, dieser Pfad): baut den Audit-Record, entscheidet fail-closed, verifiziert die Integritaet.
- `controller/ledger.py` (Bestand): HashChainLedger (SHA-256-Kette, Interprozess-Lock via ledger_lock.py) fuer den expliziten Append.

## Pipeline-Vertrag

| Stufe | Modul | Gate | Ergebnis |
|---|---|---|---|
| 1. Quelle | measurement_ingest.RawMeasurement | Zeitstempel-Plausibilitaet, Einheiten-Mapping | Rohmessung |
| 2. Validierung | validate_measurement | Bereich, NaN/Sentinel, Duplikate, Monotonie | VALID / QUARANTINE / REJECTED |
| 3. Kalibrierungs-Gate | assess_calibration_gate | Registry-Zustand, Gueltigkeitsfenster | CALIBRATION_OK / STALE / UNKNOWN / UNPROVEN |
| 4. Provenance & Audit | build_audit_record | payload_sha256 + prev_hash, Herkunft, Revocation | decision PASS / UNKNOWN / QUARANTINE / VETO |

## Kernfelder des Records

schema_version, record_id, timestamp_utc, claimed_timestamp, source
(adapter_id, sensor_id, origin_mode in OFFICIAL_PUBLIC | LOCAL_CALIBRATED |
SYNTHETIC | UNKNOWN), measurement (metric, value, unit, status,
normalized_value), calibration (cert_id, registry_state, valid_until_utc,
status VALID|EXPIRED|UNKNOWN|REVOKED), gate (decision, error_codes,
promotion_allowed), audit (payload_sha256, prev_hash, expected_prev_hash,
verified_by_independent_check, chain_ok).

## Fehler- und Statuscodes

| Code | decision | Bedeutung | Pflichtaktion |
|---|---|---|---|
| CAL_EXPIRED | UNKNOWN | valid_until vor now (Grenze: now == valid_until ist NICHT abgelaufen) | nicht als belegt freigeben; Nachkalibrierung anfordern |
| CAL_UNKNOWN | UNKNOWN | Sensor nicht registriert oder REVIEW_REQUIRED | Status UNKNOWN halten; kein Re-Run-Upgrade |
| CAL_REVOKED | VETO | Registry-Eintrag mit revoked: true | Quarantaene; Serie markieren |
| TS_NON_MONOTONIC | QUARANTINE | Zeitstempel rueckwaerts gegen previous/last_timestamp | nur Audit-Log, kein Nutz-Register |
| TS_INVALID | QUARANTINE | Zeitstempel fehlt/unparsebar/tz-naiv | Quarantaene |
| UNIT_MISMATCH | QUARANTINE | Einheit passt nicht zur SensorSpec | keine stille Umrechnung |
| ORIGIN_MISSING | UNKNOWN | origin_mode UNKNOWN oder adapter_id leer | promotion_allowed = false erzwingen |
| HASH_CHAIN_BROKEN | VETO | payload_sha256 oder prev_hash stimmt nicht | Fail-Closed-Stopp; Integritaetsvorfall protokollieren |
| ACTUATOR_FIELD_PRESENT | VETO | Steuerfeld im Record gefunden | Record zurueckweisen; eigener signierter Freigabevertrag noetig |
| MEASUREMENT_NOT_VALID | QUARANTINE | Ingest QUARANTINE/REJECTED | Rohdaten unveraendert aufbewahren |

## Harte Invarianten (durch Tests verriegelt)

1. Kein Re-Run-Upgrade: UNKNOWN/QUARANTINE/VETO werden durch erneutes Auswerten
   NIEMALS zu PASS. build_audit_record ist eine reine Funktion; jede Messung
   erzeugt einen neuen record_id-Eintrag.
2. promotion_allowed nur bei decision=PASS UND origin_mode=LOCAL_CALIBRATED
   UND verified_by_independent_check=true. Selbstauskunft allein genuegt nie.
3. Kein actuator_command-Feld im Schema; Steuerpfade (Robotik/Relais, z. B. PR
   #858) brauchen einen eigenen signierten Freigabevertrag. GATE !=
   AUTORISIERUNG, DETECTION != AUTHORIZATION.
4. VETO dominiert: CAL_REVOKED oder HASH_CHAIN_BROKEN schlagen UNIT_MISMATCH
   und CAL_EXPIRED (Reihenfolge im Test gepinnt).
5. Read-Only-Fallback: ohne uebergebenen Ledger schreibt der Pfad nichts;
   append_audit_record verweigert bei VETO fail-closed.

## Nutzung

- Bauen/Pruefen: `build_audit_record(...)` bzw. `verify_audit_record(record, expected_prev_hash)`.
- Anhaengen: `append_audit_record(HashChainLedger(path), record)` (einziger Schreibzugriff, unter Interprozess-Lock).
- Demo: `python controller/measurement_audit_path.py --self-check` (SYNTHETIC_TEST_DATA, exit 0).
- Tests: `tests/test_measurement_audit_path.py` (28 Tests, pytest-kompatibel und ohne pytest lauffaehig).

## Ehrliche Grenzen

- Kein Sensor-Zugriff, kein Daemon, kein Netzwerk, keine Zustandsaenderung.
  SCRIPTED != RUNNING; AUDIT_RECORD != PRODUKTIONSFREIGABE; CI_PASS != PRODUCTION.
- CALIBRATED != ACCURATE: die Registry prueft Struktur, nicht Messgenauigkeit;
  physische Kalibrierung bleibt Betreiber-Arbeit vor Ort (Issue #101).
- Reale Energie-/Wassereinsparung, Garten Edendorf: UNKNOWN (keine neuen Messwerte).
- WIRKUNG AUSSEN bleibt UNKNOWN (WIRKUNG AUSSEN != REGISTRIEREN INNEN).
