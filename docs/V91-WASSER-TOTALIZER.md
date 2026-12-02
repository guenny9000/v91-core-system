# V91 Wasser-Totalizer-Adapter (Issue #526)

Status: IMPLEMENTIERT ALS WERKZEUG (SCRIPTED != INSTALLIERT). Dieser
Adapter verbindet keinen Zaehler, liest kein Register und beweist keine
reale Messung. Die Luecke wurde im Bestandsabgleich vom 01.12.2026
identifiziert: kein belastbarer Wasser-Volumenpfad im Bestand.

## Zweck

Kumulative Wasser-Zaehlerstaende (Zisterne, Brunnen, Hauptzaehler)
ehrlich in den bestehenden Messpfad zu bringen: validiert, genau ein
Ledger-Record je Ablesung, Verbrauch nur aus zwei gueltigen, zeitlich
geordneten Ablesungen desselben Zaehlers und derselben Einheit.

## REUSE statt Neubau (NO_DUPLICATE_SYSTEMS)

- Validierung: `controller/measurement_ingest.py`
  (RawMeasurement, SensorSpec, validate_measurement)
- Persistenz: `controller/measurement_pipeline.py`
  (GENAU EIN Ledger-Record je Ablesung, QUARANTINE/REJECTED behalten
  den unberuehrten Rohpayload)
- Store: `controller/measurement_store.py` (HMAC-Kette, Schluessel nur
  aus V91_MEASUREMENT_STORE_KEY)
- KEINE zweite Pipeline, KEIN zweites Ledger, KEINE zweite
  Validierungslogik in diesem Adapter.

## Vertrag (fail-closed)

1. Alle Zaehler-Angaben sind BETREIBER_ANGABEN: meter_id, messpunkt
   (Systemgrenze), einheit (L oder m3), aufloesung (kleinste
   Zaehlerstufe), minimum/maximum, quelle. Nichts wird geraten.
2. Eine Rohablesung -> GENAU EIN Ledger-Record. Fehlende, boolsche,
   nicht-endliche, rucklaufende (Zeit), sentinel- oder
   grenzverletzende Werte bleiben QUARANTINE/REJECTED mit Rohpayload;
   es wird nichts imputiert oder repariert.
3. Verbrauch nur aus zwei gueltigen Ablesungen desselben Zaehlers und
   derselben Einheit; Zeitraum, Rohbelege, Aufloesung und
   Unsicherheit (2 * aufloesung, Quantisierung ueber zwei Ablesungen)
   werden mitgefuehrt.
4. Ruecklaufender Stand (Reset, Zaehlerwechsel, Ueberlauf) ist ein
   EREIGNIS, niemals eine negative oder positive Ersparnis:
   - ohne dokumentiertes Ereignis: NICHT_GEPRUEFT
     (ZAEHLERSTAND_RUECKLAUFIG)
   - mit Ereignis (ZAHLERWECHSEL, UEBERLAUF, RESET): EREIGNIS_GRENZE,
     es wird KEINE Differenz ueber die Ereignisgrenze gerechnet.
5. Kalibrierreferenz: Struktur wird getrennt ausgewiesen
   (MISSING_REFERENCE / REFERENCE_PRESENT_NOT_VERIFIED);
   REFERENZ_VORHANDEN != KALIBRIERT, VALID != UNABHAENGIG_VERIFIZIERT.
6. Vor der ersten realen Ablesung bleibt Wasser UNKNOWN
   (REALRUN_UNKNOWN != REALRUN_PASS); eine einzelne Ablesung ist ein
   ZUSTAND, kein Verbrauch (wasser_status).

## Betriebsrezept (Betreiber)

1. Zaehler konfigurieren (alle Angaben vom Betreiber, z. B. Alsfeld
   Zisterne): meter_id, messpunkt, einheit, aufloesung, Grenzen,
   Quelle. Die Aufloesung steht meist auf dem Zaehlerblatt.
2. Ablesungen transkribieren (manuelle Ablesung) oder aus einem
   zaehlerspezifischen Leseskript uebergeben; jede Ablesung einzeln
   ueber ablesung_einreichen in die Pipeline geben. Vorablesung
   mitgeben, damit Zeit- und Plausibilitaetspruefung greift.
3. Kalibrierbelegreferenz je Ablesung mitfuehren, wenn vorhanden.
4. Verbrauch nur zwischen zwei VALID-Ablesungen berechnen
   (verbrauch_differenz); Ereignisse (Wechsel/Ueberlauf/Reset)
   dokumentieren, statt Differenzen zu deuten.
5. Erste Baseline erst nach realer Ablesung; vorher bleibt Teil D
   UNKNOWN. Eine Baseline ist ein Messwert mit Datum, keine Behauptung.

## Grenzen

- ADAPTER != MESSTECHNIK: die physische Messgenauigkeit des Zaehlers
  bleibt unbelegt, bis eine Kalibrierung vor Ort nachgewiesen ist.
- SCRIPTED != INSTALLIERT: kein Daemon, kein Netz, kein Subprocess;
  der Betrieb (Timer, Host, Ablesung) bleibt Betreiber-Arbeit.
- KEINE Wirkung nach aussen belegt: dieser Adapter zaehlt nicht als
  REALRUN-Wirkung; Wirkung braucht reale Ablesungen und Baselines
  (WIRKUNG AUSSEN != REGISTRIEREN INNEN).
