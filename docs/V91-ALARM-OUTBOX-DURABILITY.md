# V91 Alarm-Outbox Crash-Durability (fsync) und Multiprozess-Nachweis

**Status: LOKAL GETESTET UND PER PR CI-GEBUNDEN; KEIN STROMAUSFALLTEST,
KEIN NETZWERKBETRIEB, KEIN DAEMON.** (Fremd-Entwurf-Aufnahme 28.11.2026;
FREMDBEITRAG != V91-MESSUNG.)

## Anlass und ehrlicher Kern

Sebastian relayte am 28.11.2026 einen Fremd-Entwurf (Google-Modell) fuer
einen dauerhaften Schreibpfad einer Alarm-Outbox mit:

- append als JSON-Zeile mit `flush` + `os.fsync` (Crash-Durability),
- Verzeichnis-fsync bei Neuanlage der Datei (POSIX),
- Duplikatpruefung vor dem Anhaengen (idempotenter Wiederanlauf),
- Wiederherstellungstrennung von gueltigen und abgerissenen Zeilen,
- einem Mehrprozess-Test mit ECHTEN getrennten Prozessen (spawn).

Lookup-vor-Bau gegen den Bestand ergab: Lock-Rahmen
(controller/ledger_lock.py, PR #517), Dedup, begrenzte Retry-Backoffs,
fail-closed-Korruptionsbehandlung und der Restore-Drill existieren
bereits (controller/alarm_outbox.py, Issue #520; Restore-Drill
28.11.2026). NICHT vorhanden waren:

1. die fsync-Durability des Appends (Zeilen lagen bisher nur im
   Prozess-/OS-Puffer, ein Stromausfall konnte die letzten Zeilen
   verlieren) und
2. ein Nachweis mit ECHTEN getrennten Prozessen.

Genau dieser Kern wurde aufgenommen; er ist KEIN Duplikat und keine
zweite Outbox.

## Was jetzt gilt (Vertrag, REUSE statt Neubau)

- `_append_line` in controller/alarm_outbox.py sichert jede Zeile mit
  `flush` + `os.fsync`; bei Neuanlage zusaetzlich Verzeichnis-fsync
  (POSIX; Windows verzichtet ehrlich auf Verzeichnis-fsync).
- Der Append bleibt unter `exclusive_ledger_lock` (REUSE, KEIN zweiter
  Lock): kritischer Abschnitt bleibt LESEN + SCHREIBEN.
- Dedup bleibt die Idempotenz-Grundlage: schlaegt fsync fail-closed fehl,
  ist ein Wiederholungsversuch mit derselben event_id entweder
  BEREITS_BEKANNT (Zeile kam doch noch an) oder sauber ANGELEGT; ein
  Doppel-Ereignis ist ausgeschlossen.
- fsync-Fehler ist fail-closed (AlarmOutboxError); KEIN heimliches
  Weiterschreiben ohne Durability-Garantie.
- Der Multiprozess-Nachweis (tests/test_alarm_outbox_durability.py)
  startet 4 ECHTE getrennte Prozesse (spawn), je 25 Events plus
  Duplikat-Versuch: 100 gueltige Zeilen, 0 Duplikate, 0 zerrissene
  Zeilen, Versand in jeder Zeile DEAKTIVIERT.
- Crash-Tail: eine abgerissene Zeile laesst jede weitere Operation
  fail-closed verweigern; die Bytes bleiben byte-genau erhalten
  (ISOLATE_NOT_DESTROY, Korruption = Dokumentation, kein Loeschen).

## Korrekturen gegenueber dem Fremd-Entwurf (offengelegt)

- LOCK AB TAG 1, nicht "spaeter koppeln": der Entwurf schrieb ohne
  Lock und nannte das Einhaengen in den Lock-Rahmen als Folgeschritt.
  V91 haengt fsync direkt UNTER exclusive_ledger_lock ein; ein
  unge-lock-ter Multiprozess-Append waere ein torn-write-Risiko
  gewesen (belegt: PR #517 TOCTOU-Befund).
- FAIL-CLOSED statt WEITERSCHREIBEN: der Entwurf isolierte korrupte
  Zeilen und liess neue Appends zu. V91 bleibt beim Vertrag aus
  Issue #520: korrupte Historie = jede Operation verweigert; Isolierung
  und Wiederherstellung passieren NUR an Kopien im Restore-Drill.
- KEIN zweites Versand-Flag: `external_send_enabled: false` pro Zeile
  dupliziert das bestehende `delivery_stadium: DEAKTIVIERT`; REUSE, kein
  Parallel-Semantik-Feld. Versand bleibt standardmaessig deaktiviert
  und benoetigt die explizite Betreiber-Allowlist (REQUEST !=
  AUTHORIZATION).
- KEIN zweiter Parser: die Recovery-Funktion des Entwurfs haette eine
  zweite JSONL-Leselogik neben `_load_records_locked` aufgebaut.
  Wiederverwendet wird der bestehende Parser samt Fehler-Vertrag.
- KEIN Netz, KEIN Daemon, KEINE Fremdloeschung: die Begleit-Direktive,
  destruktives/negatives "vor allen Dingen extern" dauerhaft zu
  entfernen, gilt IM EIGENEN WIRKUNGSKREIS (Isolieren, fail-closed,
  ISOLATE_NOT_DESTROY). V91 loescht oder veraendert NICHTS in fremden
  Systemen (NETZWEIT NICHTS; FREIGABE != BERECHTIGUNG Dritter).

## Ehrliche Grenzen (bewusst, keine Luecken)

- FSYNC != STROMAUSFALLTEST: Der Mock-Zaehler beweist den AUFRUF von
  fsync, keinen echten Datenverlust-Fall. Ein Power-Loss-Test an
  Betreiber-Hardware ist NICHT_GEPRUEFT (Dokumentiert != Gemessen).
- MULTIPROZESS != NETZWEIT: 4 Prozesse auf EINEM Rechner; netzweite
  Sperren bleiben controller/lease_lock.py (Stage 6).
- SYNTHETISCH != MESSUNG: Alle Ereignisse sind synthetische fixtures;
  es werden keine realen Versorgungs- oder Alarmdaten erzeugt.
- SCRIPTED != INSTALLED: kein Daemon, kein Timer, kein Versand.
- DOKUMENTIERT != INSTALLIERT: Der Betrieb ausserhalb der CI- und
  Testlaeufe ist NICHT_GEPRUEFT.

## Verweise

- controller/alarm_outbox.py (Durability im `_append_line`-Vertrag)
- controller/ledger_lock.py (Lock-Rahmen, REUSE)
- controller/alarm_outbox_restore_drill.py (Restore an Kopien)
- tests/test_alarm_outbox_durability.py (Sync-, Crash-Tail- und
  Multiprozess-Nachweis; unittest, CI via pytest-Kollektor)
- docs/V91-EMERGENCY-SUPPLY-COMMUNICATION.md (Next-gates-Status)
- Aenderungslog (Regel #138) im selben PR
