# V91 FOEDERATION: ZWEI-KNOTEN-TESTPLAN (VORBEREITUNG, NICHT DURCHGEFUEHRT)

Datum: 2026-12-05 | PR #760 | Status: VORBEREITET != DURCHGEFUEHRT

## 1. Zweck und Grenzen (zuerst die Grenzen)

Dieser Plan bereitet den bisher fehlenden Beweis vor: zuverlaessiger
Nachrichtenaustausch zwischen ZWEI REAL GETRENNTEN Rechnern (Issue #103,
Multi-Node-Nachweis). Er ist ein RUNBOOK, kein Ergebnis.

- GEPLANT != GEMESSEN. Bis zum echten Lauf bleibt der Zwei-Knoten-Betrieb
  NICHT_GEPRUEFT.
- Kein Daemon, kein Autostart, kein offener Listener ohne Betreiber.
- Reale Eingriffe bleiben allowlist-pflichtig je Aktion (FREIGABE !=
  BERECHTIGUNG).
- Alle beteiligten Bausteine existieren auf main: receiver (#111),
  transport (#113), sender (#117), Peer-Verzeichnis (#118), Szenario-Demo
  (#479). REUSE_BEFORE_BUILD: dieser Plan bindet NUR bestehende Module,
  es wird KEIN neuer Foederationscode entwickelt.

## 2. Vorbedingung: Haertungen aus PR #760 (jetzt auf main)

Vor jedem Zwei-Knoten-Lauf MUSS der Receiver die Konkurrenz-Haertung
enthalten (gemessene Befunde vor dem Fix, siehe Testdatei):

1. Replay-Race UPDATE-Pfad: 8/8 Prozesse akzeptierten vor dem Fix DIESELBE
   Sequence -> Replay-Schutz wirkungslos unter gleichzeitigen Schreibern.
   Fix: SELECT+UPDATE in EINER BEGIN IMMEDIATE Transaktion, Verlierer
   bekommen ein sauberes REJECTED (fail-closed), kein Crash.
2. Replay-Race INSERT-Pfad: Verlierer crashten mit unhandled
   IntegrityError statt Receipt. Fix: abgefangen -> REJECTED.
3. Quarantaene-Append: zwei Prozesse konnten die Hash-Kette gabeln
   (in-memory prev ohne Dateiabgleich). Fix: Append unter
   exclusive_ledger_lock (REUSE PR #529) mit Ketten-Rescan unter Lock.
4. Torn-Write in der Quarantaene-Kette: jetzt explizit FederationError,
   Appends werden verweigert (fail-closed).
5. cryptography-Import ist fail-closed lazy: ohne Ed25519-Backend
   verweigert der Receiver den Betrieb (kein blindes Acceptieren).

## 3. Rollen

- KNOTEN A (Sender): Rechner 1, z.B. SOLAR-DESKTOP-01.
- KNOTEN B (Empfaenger): Rechner 2 (die noch fehlende 2. Hardware,
  Issue #103). Beide Rechner gehoeren dem Betreiber oder stehen unter
  dessen ausdruecklicher Autorisierung (AUTORISIERUNG != LEGALITAET,
  keine fremden Rechner).
- BETREIBER (Sebastian): erzeugt Schluessel, verteilt sie, startet beide
  Seiten, liest die Ergebnisse. Modelle NIEMALS autonom auf Netz zugreifen.

## 4. Ablauf (jeder Schritt manuell, nacheinander)

Schritt 1 - Schluessel: Betreiber erzeugt auf KNOTEN B ein
Ed25519-Schluesselpaar pro Peer. Privater Schluessel NUR auf KNOTEN A
(bzw. beim sendenden Peer), oeffentlicher Schluessel + Ablaufzeit in das
Peer-Verzeichnis von KNOTEN B. KEINE Schluessel im Repo, KEINE Uebergabe
an Modelle.

Schritt 2 - Empfang vorbereiten (KNOTEN B): replay.db (SQLite) und
quarantine.jsonl in einem exklusiven Datenverzeichnis anlegen lassen;
Receiver-Instanz mit Peer-Verzeichnis starten (wie in der Demo #479, aber
mit ECHTEN Schluesseln und ECHTEM Transport statt Simulation).

Schritt 3 - Senden (KNOTEN A): Sender (#117) mit echtem privatem
Schluessel, Transport (#113) mit der von Sebastian autorisierten
Adresse/Verbindung von KNOTEN B. Erst EIN Envelope, Sequenz 1.

Schritt 4 - Messung: auf KNOTEN B status ACCEPTED dokumentieren
(Zeitpunkt, Sequence, Hash). Danach auf KNOTEN A denselben Envelope
ERNEUT senden: erwartetes Ergebnis REJECTED (duplicate sequence) ->
Replay-Schutz ECHT nachgewiesen, nicht simuliert.

Schritt 5 - Negativtest: manipulierten Envelope (geaendertes Payload-
Byte) senden -> REJECTED (signature verification failed), Eintrag in
der Quarantaene-Kette, Kette nachpruefen.

Schritt 6 - Dauerprobe (optional, erst nach Einzelnachweis): z.B.
50 Nachrichten ueber mehrere Minuten, dann Neustart von KNOTEN B und
erneuter Versand der LETZTEN Nachricht -> muss REJECTED bleiben
(dauerhafter Replay-Schutz ueber Neustart; nachgewiesen auf
Baustein-Ebene in tests/test_federation_haertung.py).

## 5. Beweisfuehrung (was gilt und was nicht)

- GILT: Messprotokoll beider Knoten mit Zeitstempeln, Hashes, Exit-
  Status; diff zwischen gesendetem und empfangenem Raw-Bytes (identisch);
  Quarantaene-Kette verifizierbar; Replay-REJECTED nach Neustart.
- GILT NICHT: "Foederation funktioniert" aus CI allein (CI != PRODUCTION),
  aus Simulation (SCRIPTED != INSTALLED) oder aus Behauptung
  (CLAIM != EVIDENCE).
- Nach bestandenem Lauf: Ergebnisbericht auf Issue #103 verlinken mit
  beiden Rechner-Namen, Zeitraum, Nachrichtenzahl, Fehlerversuchen.

## 6. Offene Betreiber-Entscheidungen (blockieren den echten Lauf)

1. 2. Hardware: welcher Rechner wird KNOTEN B? (Issue #103)
2. Verbindungsart zwischen den Rechnern (LAN/VPN/sonstiges) und dessen
   Autorisierung.
3. Schluessel-Erzeugung und -Aufbewahrung (nur Sebastian vor Ort).
4. Zeitpunkt des Durchgangs.

Bis diese vier Punkte entschieden sind, bleibt der Zwei-Knoten-Betrieb
NICHT_GEPRUEFT, und dieser Plan ist VORBEREITUNG, kein Nachweis.
