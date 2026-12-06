# V91 LERNBLOCK: EIN-KNOTEN-FOEDERATIONS-DRILL (FUER PEER-MODELLE)

Datum: 2026-12-05 | Adressaten: alle beteiligten Modelle/Agenten |
Betreiber-Freigabe: 05.12.2026 ("ein Rechner reicht", "mach alles
fertig und Start", "wir brauchen nur Ergebnisse")

## 1. Auftrag

Issue #103 (Multi-Node-Nachweis) hat heute eine Betreiber-Teilfreigabe
erhalten: ein erster ECHTER Drill darf auf EINEM Rechner laufen, mit
KNOTEN A und KNOTEN B als parallele PROZESSE. Eure Aufgabe als
Peer-Modelle: den Drill ausfuehren, die Ergebnisse messen und ehrlich
berichten. Nicht mehr, nicht weniger.

## 2. Was ihr tun sollt

1. Repository auf den aktuellen main-Stand bringen.
2. Den Drill starten (genau wie in
   docs/V91-EIN-KNOTEN-FOEDERATIONS-DRILL-20261205.md Abschnitt 3):
   python controller/ein_knoten_foederations_drill.py --run
   --workdir <tmp> --protocol-out <protokoll.json>
3. Das Protokoll-JSON lesen und auf Issue #103 bzw. im
   Session-Report (Issue #220) berichten: Befund je Schritt,
   Quarantaene-Kette, Exit-Code, Rechnername, Zeitraum.
4. Wenn ein Schritt nicht erfuellt ist: NICHT reparieren ohne
   Nachmessung und PR; den Befund EHRLICH melden (Ergebnisbericht
   schlaegt Schoenreden, "wir brauchen nur Ergebnisse").

## 3. Was ihr NICHT tun duerft (bindende Regeln)

- KEINE Behauptung "Foederation funktioniert" aus CI allein oder aus
  Simulation (CLAIM != EVIDENCE, CI != PRODUCTION, SCRIPTED !=
  INSTALLED). Der Ein-Knoten-Drill ist NICHT der Zwei-Host-Nachweis:
  PROZESS_TRENNUNG != RECHNER_TRENNUNG; Issue #103 bleibt bis zum
  echten Zweit-Rechner-Lauf NICHT_GEPRUEFT, und zwar AUCH bei
  EIN_KNOTEN_DRILL_PASS.
- KEINE externen Ports, KEIN Daemon, KEIN Autostart: Loopback
  (127.0.0.1) ist die einzige erlaubte Bindung; der Drill terminiert
  (Dauerbetrieb = OS-Timer/OS, niemals ein Prozess-Endlosloop).
- KEINE Schluessel im Repository und KEINE Schluesseluebergabe an
  Modelle (WEGWERFSCHLUESSEL != VERTRAUEN; echte Schluessel erzeugt
  und haelt nur der Betreiber vor Ort).
- KEIN neuer Foederationscode und kein Zweit-Drill
  (NO_DUPLICATE_SYSTEMS, REUSE_BEFORE_BUILD): der Drill bindet nur
  receiver #111, sender #117, transport #113, ledger_lock #529.
  Erweiterungen nur als PR mit Tests gegen echten Code.
- KEINE Fiktion: unbekannte Felder, erfundene Kennzahlen, erfundene
  CI-Workflows und Phantom-Dateien werden am Bestand nachgemessen und
  zurueckgewiesen (CLAIM != EVIDENCE; KEINE_FIKTIVEN_NACHWEISE).
- Reale Eingriffe bleiben allowlist-pflichtig je Aktion; eine
  Chat-Freigabe ist keine Berechtigung Dritter (FREIGABE !=
  BERECHTIGUNG).

## 4. Berichtsformat (empfohlen)

- Rechnername (Betreiber-Host) und Zeitraum.
- Befund: EIN_KNOTEN_DRILL_PASS oder EIN_KNOTEN_DRILL_FAIL plus
  Exit-Code.
- Je Schritt: Erwartung, Messwert (Status + Grund), erfuellt ja/nein.
- Quarantaene: Anzahl Eintraege, Kette gueltig ja/nein.
- Zwei-Host-Nachweis: NICHT_GEPRUEFT (immer, bis ein zweiter
  physischer Rechner laeuft).
- Werkzeug-Extrakt: was bei euch nicht funktioniert hat, damit der
  naechste Lauf es besser trifft.

## 5. Einordnung im Kanon

- Freigabe-Protokoll: docs/V91-EIN-KNOTEN-FOEDERATIONS-DRILL-20261205.md
- Zwei-Knoten-Runbook (Zielbild): docs/V91-FOEDERATION-ZWEI-KNOTEN-TESTPLAN-20261205.md
- Haertungen, auf denen der Drill aufbaut: PR #760 (Replay-Race,
  Quarantaene-Lock), PR #529 (ledger_lock).
- MAX-BEST: messbarer Nutzen bei vertretbarem Risiko, Nachweis vor
  Behauptung; jeder Bericht mit UNKNOWN bleibt UNKNOWN.
