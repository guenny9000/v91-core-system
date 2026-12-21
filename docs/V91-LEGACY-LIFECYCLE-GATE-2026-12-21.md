# V91 Legacy-Lifecycle-Gate (Issue #276, Faehigkeit 2) - 21.12.2026

STATUS: IMPLEMENTIERT ALS PRUEF-GATE | KEIN EINGRIFF | KEIN SCAN
CLAIM != EVIDENCE: Dieses Gate fuehrt KEINE reale Aenderung aus.

## Was ist implementiert

controller/legacy_lifecycle_gate.py (nur-lesend, fail-closed) prueft
geplante Lifecycle-Aenderungen (REPLACE / ISOLATE / RETIRE) an
Bestandskomponenten gegen die Pflichtnachweise aus Issue #276
Faehigkeit 2:

- owner (Verantwortlicher)
- abhaengigkeits_karte (dependency map)
- risiko_bewertung (risk assessment)
- migrationsplan (migration plan)
- rollback_plan (rollback)
- continuity_check (continuity check)

Jeder Nachweis ist ein Objekt mit evidenz_status in
{BELEGT, UNBELEGT, NICHT_GEPRUEFT}. Nur BELEGT zaehlt. Fehlt EIN
Nachweis oder ist er nicht belegt, bleibt die Entscheidung
NICHT_GEPRUEFT mit benannter Liste fehlender_nachweise
(UNKNOWN != PASS, KEINE_IMPUTATION).

## Schutzregeln (verriegelt in tests/test_legacy_lifecycle_gate.py)

1. notfall_oder_gesundheit = True + aktion=RETIRE -> VERWEIGERT
   (Never blindly disable emergency, accessibility, healthcare,
   energy, transport, payment or other critical services.)
2. RETIRE nur bei BELEGT inaktiven Abhaengigkeiten
   (abhaengigkeiten_aktiv = False), sonst NICHT_GEPRUEFT.
3. Unbelegte Antrags-Evidenz blockiert jede Freigabe.
4. Unbekannte Felder, unbekannte Aktionen, keine-Liste,
   leere Liste: AntragFehler fail-closed (Exit 2).

## REUSE (NO_DUPLICATE_SYSTEMS)

- Klassifikation bleibt in controller/digitale_hygiene_inventar.py
  (Faehigkeit 1); das Gate ruft bewerte_inventar() auf und uebernimmt
  inventar_lebenszyklus nur als INFORMATION.
- Kein Zweitregister, kein Daemon, kein Netz-Zugriff, kein Scan.

## Grenzen (ehrlich)

- GENEHMIGUNGSFAEHIG != GENEHMIGT != DURCHGEFUEHRT: jede reale
  Aenderung bleibt Betreiber-autorisiert je Aktion (Allowlist).
- ANTRAG != GESCANNTE_REALITAET: ob eine Bestandsliste das echte
  System abbildet, ist NICHT_GEPRUEFT.
- Es gibt bisher KEINE reale Bestandsliste mit belegten Nachweisen;
  alle realen Werte sind UNKNOWN bis Betreiber-Messungen vorliegen
  (#101/#103).

## CLI

python3 -m legacy_lifecycle_gate --self-check
python3 -m legacy_lifecycle_gate --antraege antraege.json
Exitcodes: 0 = Ergebnis erzeugt, 1 = Nutzungsfehler,
2 = fail-closed Validierungsfehler.

Datum: 2026-12-21 | Lauf: Morgen-Steward | Marke: VIBE-CLXXXXXXXXXXXXXXXLXXII
