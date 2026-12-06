# V91 EIN-KNOTEN-FOEDERATIONS-DRILL (BETREIBER-FREIGABE 05.12.2026)

Datum: 2026-12-05 | Issue #103 | Status: VORBEREITET UND CI-STARTBEREIT

## 1. Betreiber-Freigabe (wortgetreu protokolliert)

Sebastian Guenter hat am 05.12.2026 (Abend) die in
docs/V91-FOEDERATION-ZWEI-KNOTEN-TESTPLAN-20261205.md genannten vier
blockierenden Betreiber-Entscheidungen fuer einen ERSTEN echten
Durchgang wie folgt entschieden:

- "ich hab nur im Moment einen Rechner die Freigabe kannst du machen
  mit einem Rechner" -> EIN Rechner reicht fuer den ersten Durchgang.
- "Foederation geht ja auch ueber andere Modelle ... vielleicht parallel
  auf dem Rechner laufen" -> KNOTEN A und KNOTEN B laufen als
  PROZESSE parallel auf EINEM Rechner.
- "einen neuen reicht auch Freigabe erteilt ... mach alles fertig und
  Start" -> Aufbau und Start sind freigegeben; wir brauchen Ergebnisse
  (Messprotokoll), keine Behauptungen.
- "dann noch ein Lernblock fuer die andern" -> Lernblock fuer die
  Peer-Modelle liegt als
  docs/V91-LERNBLOCK-EIN-KNOTEN-FOEDERATION-20261205.md.

FREIGABE != BERECHTIGUNG bleibt unberuehrt: Die Freigabe gilt fuer
den Drill auf EINEM vom Betreiber autorisierten Rechner, NUR auf
Loopback (127.0.0.1), ohne Daemon, ohne Autostart, ohne externe
Ports, ohne Schluessel im Repo.

## 2. Was der Drill ist (und was nicht)

controller/ein_knoten_foederations_drill.py orchestriert NUR
bestehende, CI-verifizierte Bausteine (REUSE_BEFORE_BUILD, kein neuer
Foederationscode):

- KNOTEN B: ECHTER Kindprozess (python controller/
  ein_knoten_foederations_drill.py --child-node ...) mit EIGENEM
  Replay-Store (SQLite), EIGENER Quarantaene-Hash-Kette und
  UdpEnvelopeListener auf 127.0.0.1, ephemeraler Port.
- KNOTEN A: Elternprozess mit EnvelopeSender (Ed25519,
  Dauersequenz), sendet echte Envelopes per Loopback-UDP.

Fuenf Schritte, jeder GEMESSEN (Erwartungswert wird mit dem
Receipt des Kindprozesses verglichen, nicht behauptet):

1. Sequenz 1 -> ACCEPTED.
2. Dieselben Bytes erneut -> REJECTED (Replay-Schutz).
3. Manipuliertes Payload-Byte bei unveraenderter Signatur ->
   REJECTED (Signaturpruefung), Eintrag in der Quarantaene-Kette.
4. KNOTEN-B-Prozess NEUGESTARTET mit DEMSELBEN Dauerzustand, Sequenz-1
   erneut gesendet -> REJECTED (Replay-Floor ueberlebt den Neustart).
5. Frische Sequenz 2 -> ACCEPTED (Knoten nach Neustart gesund).

Befund: EIN_KNOTEN_DRILL_PASS nur wenn ALLE fuenf Schritte erfuellt
UND die Quarantaene-Kette gueltig ist; sonst EIN_KNOTEN_DRILL_FAIL.

## 3. Start (Betreiber-Rezept, SOLAR-DESKTOP-01)

```bash
cd <repo-checkout>
python controller/ein_knoten_foederations_drill.py \
  --run --workdir "$TEMP/v91_drill_$(date +%Y%m%d_%H%M%S)" \
  --protocol-out "$TEMP/v91_drill_protokoll.json"
```

- Exit 0 = alle Schritte gemessen und erfuellt; das Protokoll-JSON
  ist der BELEG (Zeitstempel, Status je Schritt, Quarantaene-Hashes).
- Exit 1 = Messung lief, mindestens eine Erwartung nicht erfuellt.
- Exit 2 = fail-closed (Setup-/Backend-Fehler); NIEMALS als Erfolg
  deuten (UNKNOWN != PASS).
- CI laeuft denselben Drill (tests/test_ein_knoten_foederations_drill.py,
  bindend); CI != PRODUCTION: ein gruener CI-Lauf ist der
  Vertragsnachweis, KEIN Host-Nachweis auf SOLAR-DESKTOP-01.

## 4. Ehrliche Grenzen (dauerhaft)

- PROZESS_TRENNUNG != RECHNER_TRENNUNG: dieser Drill beweist den
  Mechanismus auf EINEM Host. Der ZWEI-HOST-NACHWEIS fuer Issue #103
  bleibt NICHT_GEPRUEFT, bis ein zweiter physischer Rechner nach dem
  Runbook (PR #760) laeuft. Das Protokoll schreibt dieses Feld selbst
  bei PASS ausdruecklich als NICHT_GEPRUEFT.
- WEGWERFSCHLUESSEL != VERTRAUEN: frische Ed25519-Schluessel je Lauf,
  nur der oeffentliche Halbteil wird an den Kindprozess uebergeben;
  kein Schluesselmaterial im Repository, keine Uebergabe an Modelle.
- LOOPBACK != NETZ: 127.0.0.1 ist die einzige erlaubte Bindung
  (UdpEnvelopeListener-Allowlist); externe Bindungen brauchen das
  Readiness-Gate und bleiben Betreiber-Auftrag je Aktion.
- START != DAEMON: der Drill terminiert; kein Endlos-Loop, kein
  Autostart, kein Hintergrunddienst (Dauerbetrieb = OS-Timer/OS).

## 5. Nachweisfuehrung

- GILT: das Messprotokoll (JSON) mit je Schritt Status, Grund,
  Zeitstempel; Quarantaene-Kette verifizierbar; Replay-REJECTED nach
  Prozess-Neustart; Ausfuehrungshinweise (Rechnername, Zeitraum)
  ergaenzt der Betreiber im Ergebnisbericht auf Issue #103.
- GILT NICHT: "Foederation funktioniert" aus CI allein, aus
  Simulation ohne echte Prozesse, oder aus Behauptung
  (CLAIM != EVIDENCE, SCRIPTED != INSTALLED, CI != PRODUCTION).
