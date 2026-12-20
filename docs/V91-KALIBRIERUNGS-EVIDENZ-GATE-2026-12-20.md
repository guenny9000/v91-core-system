# V91 Kalibrierungs-Evidenz-Gate (Issue #857)

Read-only Gate, das entscheidet, ob ein gemeldeter Impact-Claim als
`VERIFIED_IMPACT` gelten darf. Implementiert als
`controller/kalibrierungs_evidenz_gate.py`, Schema
`v91.kalibrierungs_evidenz_gate.v1`.

## Verdicts

- `VERIFIED_IMPACT` - ALLE Gates bestanden: Sensor zum ZEITPUNKT der
  Messung `KALIBRIERT` (Kalibrierungs-Referenz + gueltiges Fenster),
  Messwert gueltig (REUSE `measurement_ingest.validate_measurement`),
  Provenienz angegeben, Unsicherheit explizit endlich >= 0,
  optionaler Workload-Nenner endlich > 0, kritischer Dienst nur mit
  `CONTINUITY_BELEGT`.
- `NICHT_VERIFIZIERT` - ein Gate aktiv nicht bestanden (z. B.
  abgelaufene Kalibrierung, REF_MISMATCH, Messwert nicht VALID,
  Workload-Nenner ungueltig, kritische Versorgung ohne Continuity).
- `UNKNOWN` - Daten fehlen (keine Kalibrierungs-Referenz, kein
  Registereintrag, keine Provenienz, keine Unsicherheit).
  **UNKNOWN != PASS; fehlende Unsicherheit wird NIEMALS als 0 behandelt.**

## REUSE (NO_DUPLICATE_SYSTEMS)

- `kalibrierungs_bruecke.bewerte_kalibrierung` /
  `calibration_status.evaluate_sensor` (Kalibrierungs-Register)
- `measurement_ingest.validate_measurement` (Messwert-Validierung)
- `critical_service_gate.evaluate_continuity` (Sicherheits-Gate)

Kein eigener Daemon, kein zweites Register, keine Netzwerk-Calls,
keine Sensoraenderung. ANNOTATION != DEGRADATION: der Ingest-Status
einer Messung wird nie veraendert.

## CLI

- `--self-check` - synthetische Fixture, Exit 0 bei PASS (keine realen Daten)
- `input` JSON: `{"claims": [...], "entries": [...], "specs": {...}}`
  Exit 0 nur wenn ALLE Claims `VERIFIED_IMPACT`, sonst 1; Fehler 2.

## Ehrliche Grenzen

- `VERIFIED_IMPACT != WIRKUNG_AUSSEN`: strukturelles Gate, keine
  Realwirkung. WIRKUNG AUSSEN bleibt UNKNOWN bis echte Baselines.
- `GATE != KALIBRIERUNG`: der physische Abgleich gegen Referenzgeraete
  bleibt Betreiber-Arbeit vor Ort (Issue #101/#103).
- `SCRIPTED != RUNNING`: Modul ist read-only, kein Betrieb.

## Naechster pruefbarer Operator-Schritt

EINE dokumentierte Kalibrierung vor Ort (Referenzgeraet, Datum,
Gueltigkeitsfenster, Unsicherheit) als Registereintrag - NUR Sebastian
vor Ort (Alsfeld, #101). Alternativ: Zisternenstand-Basisablesung
Alsfeld bzw. Wasser-Totalizer #714.
