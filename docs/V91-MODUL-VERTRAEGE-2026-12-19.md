# V91 Modulvertraege Energie / Digital / Kreislauf (2026-12-19, Issue #526)

STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
Geltung: v91-core-system, PR-Nachweis im Aenderungslog (Regel #138).
Vollzug durch Morgen-Steward-Lauf 19.12.2026 (VIBE-Marke im Log).

## Zweck

Pruefbare Modulvertraege fuer die drei Betreiber-Module aus Issue #526
(ENERGIE, DIGITAL, KREISLAUF) als maschinenpruefbares Paket:
controller/modul_vertrag.py erzeugt je Modul

- einen UAS-Vertrag (V91CycleActionSchema 113.0.0, cycle_stage INPUT,
  vor jeder Autorisierung) und
- einen versionierten Evidenzbericht (controller/evidence_report.py)
  mit Pruefsumme.

REUSE, keine zweite Status-Schnittstelle (NO_DUPLICATE_SYSTEMS):
validate_record (uas_record.py) und build_report/verify_report
(evidence_report.py) bleiben alleinverbindlich; das Modul ruft nur auf.

## Messgroessen je Modul (Vorschlag, Betreiber kann erweitern)

- ENERGIE: e_nutz_kwh, e_gesamt_kwh; eta = E_nutz/E_gesamt wird
  abgeleitet, UNKNOWN bleibt UNKNOWN, Nenner 0 fail-closed, eta > 1
  wird verweigert (Systemgrenzen-Angabe).
- DIGITAL: verfuegbarkeit_anteil, fehlerquote (mit Nenner),
  wiederherstellzeit; Belege: Commit-/CI-SHAs, Restore-Drills.
- KREISLAUF: ruecklaufquote_anteil, material_kg, repaaraturen_zaehler.

Jeder Messwert traegt messgroesse, wert (Zahl >= 0 oder UNKNOWN),
einheit, quelle, kalibrierstatus, unsicherheit und optional evidenz.

## Regeln (verriegelt durch Tests)

- CLAIM != EVIDENCE: ohne Evidenz-Referenz bleibt der Item-Status
  NICHT GEPRUEFT; BELEGT ohne Evidenz wird verweigert.
- UNKNOWN != PASS: fehlende Werte bleiben 'UNKNOWN', kein 0-Ersatz,
  KEINE_IMPUTATION, negative Werte fail-closed.
- VERTRAG_GUELTIG_FORMAL != GEPRUEFT: Formgueltigkeit ist keine
  Messung; reale Sensordaten/Kalibrierung bleiben Betreiber-Pfade
  (#101/#103), die Praefix-Follow-up steht in jedem Vertrag.
- RECOVERY_FIRST: risk_level HIGH/CRITICAL verlangt rollback.
- FREIGABE != BERECHTIGUNG: cycle_stage bleibt INPUT; reale
  Eingriffe bleiben allowlist-pflichtig je Aktion.

## CLI

python3 -m controller.modul_vertrag --self-check
python3 -m controller.modul_vertrag --validate <vertrag.json>

Exit: 0 formal gueltig, 1 Lesefehler, 2 ungueltig (UNKNOWN sichtbar).

## Ehrliche Grenzen

- AUFRUFER_ANGABE != MESSUNG: Werte stammen vom Aufrufer, das Modul
  misst nichts und legt keine eigene Ledger-Schnittstelle an.
- Kein Netz, kein Daemon; keine Wirkung aussen (WIRKUNG AUSSEN !=
  REGISTRIEREN INNEN, REALRUN_UNKNOWN != REALRUN_PASS).
- Praefixbeispiele fuer DIGITAL/KREISLAUF sind Vorschlaege; die
  verbindlichen Feldnamen setzt der Betreiber je Messpfad.
