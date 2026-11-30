# V91 Workload-Nenner (Issue #419, letzter offener Design-Rest)

Datum: 2026-11-30 | Status: IMPLEMENTED + TESTED (CI) | Protokoll: V91-RESOURCE-SAVINGS-VERIFICATION-PROTOCOL.md, Abschnitt 4

## Ziel

Einsparwerte waren bisher nur `saved_per_sample` (pro Sample). Das Protokoll
(Abschnitt 4) verlangt eine Normalisierung auf einen echten Workload-Nenner:
Produktion, Belegung oder Service-Level. `controller/workload_nenner.py`
macht diesen Nenner explizit, messpflichtig und fail-closed.

## Vertrag (v91.workload_nenner.v1)

- `normalize_saving(saving_value, workload_value, einheit)`:
  - NORMALIZED mit echter Division, wenn Wert und Nenner endlich sind,
    Nenner > 0 ist und die Einheit in ALLOWED_UNITS liegt.
  - SONST NICHT_GEPRUEFT mit Grund. Es gibt KEINEN 0-Ersatz.
  - Erlaubte Einheiten (verriegelt per Test): produktion, belegung,
    service_level.
- `pruefe_fenster(...)`: Der Workload-Zeitraum muss den Savings-Zeitraum
  VOLL ueberdecken. Teilueberdeckung wird NICHT normalisiert. Zeitstempel
  muessen timezone-aware sein; naive Werte werden verworfen.
- `evaluate(saving, workload)`: Kombiniert beides zu einem Record mit
  status, grund, review_status WORKLOAD_REVIEW_ONLY.
- CLI: `--self-check` (Exit 0/1), sonst Usage (Exit 2). KEIN Daemon.

## Ehrliche Grenzen

- NENNER != MESSUNG: Diese Schicht rechnet, sie misst nicht. Der
  Nennerwert muss vom Aufrufer aus einer echten Quelle kommen
  (ANNAHME != MESSUNG).
- NORMALIZED != INDEPENDENTLY_VERIFIED (Protokoll Abschnitt 6).
- KEIN zweites Savings-Modul: Einsparwerte kommen aus impact.py /
  net_saving.py (REUSE, NO_DUPLICATE_SYSTEMS). Kalibrierungsstatus des
  Quell-Sensors bleibt Sache von calibration_status.py.
- Reale Workload-Daten (Stueckzahlen, Belegung, Service-Level) fehlen bis
  zur Betreiber-Messung (#101/#100/#103): reale Wirkung bleibt
  NICHT_GEPRUEFT. SCRIPTED != INSTALLED.

## Tests

`tests/test_workload_nenner.py`: 20 Tests, alle offline, keine Dateien
ausserhalb eigener Erzeugung. Verriegelt die Fenster-Pflicht, die
0/NaN/inf/bool-fail-closed-Pfade und die Einheiten-Verriegelung.

## Beitrag zu Issue #419

Parameterisierbare Schwellen: geschlossen (PR #436).
Kalibrierungs-Registry: geschlossen (calibration_status.py, #450).
Workload-Nenner: mit diesem Baustein als Mechanismus geschlossen; die
Einspeisung echter Nennerwerte bleibt an Betreiber-Messdaten gebunden.
