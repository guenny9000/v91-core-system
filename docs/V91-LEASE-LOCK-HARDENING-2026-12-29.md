# V91 Lease-Lock-Hardening 2026-12-29

Status: IMPLEMENTED im vorhandenen Einzelprozess-Modul, scoped durch lokale Tests. Verteiltes Lock, Deployment und reale Wirkung: NICHT_GEPRUEFT.

## 1. Auftrag und Entscheidung

Drei Fremd-Entwuerfe (V94, V96, V97) sollten PID/LEASE-Failover mit Heartbeat-Thread, Alarmierung oder In-Memory-Monitoring liefern. Der Auftrag lautete MAX-BEST: wirksame Verbesserung ohne Zerstoerung bestehender Systeme.

Entscheid nach LOOKUP_VOR_BAU und REUSE_BEFORE_BUILD: kein neues V94/V96/V97-Modul und kein PID-basiertes zweites Lock-System. Vorhandener Code wird gehaertet:

- controller/lease_lock.py: LeaseLockManager mit monoton steigenden Fencing-Tokens.
- controller/signed_heartbeat.py: signierte Herkunftsnachweise, keine Autorisierung.
- controller/heartbeat_intake.py: Uebergabe gepruefter Heartbeats an das Cooperation-Register.
- controller/ratatoskr.py: separater Epochen-Fencing-Gate fuer geschuetzte Daten.
- scripts/v91_watchdog.py: Einmal-Runner fuer Claim-Ledger scan/expire, kein Daemon.

PID oder os.kill(pid, 0) ist kein Fencing-Token und kein verteilter Identitaetsnachweis. PID-Wiederverwendung, Zombies und fehlende Prozessgrenzen bleiben Probleme. Ein Linux-starttime-Wert kann spaeter als Diagnosemerkmal dienen, ersetzt aber weder Holder-Identitaet noch Fencing-Token oder Signatur.

## 2. Befunde an den Fremd-Entwuerfen

### V94

- `_name_ == '_main_'` statt `if __name__ == '__main__'`: der normale CLI-Einstieg laeuft nicht.
- `status: PASS` und `stale_lease_denied: True` sind hart kodiert; die gesammelten Denied/Allowed-Zaehler werden nicht als Assertions ausgewertet.
- Der Heartbeat-Thread wird nicht kontrolliert gestoppt.
- Nicht-endliche expires_at-Werte werden nicht abgelehnt.
- Lease-Datei und Audit-JSONL werden nicht atomar beziehungsweise nicht unter einem gemeinsamen Protokoll geschrieben.
- Der volle /proc/stat-Vergleich enthaelt veraenderliche Felder; eine stabile Prozessidentitaet wird nicht sauber von Zustandsfeldern getrennt.

Der isolierte Kindprozess ist eine brauchbare Testidee, aber der Entwurf beweist kein sicheres Failover.

### V96

- Agent C und Monitor laufen im selben Prozess. Ein Prozessabsturz beendet auch den Monitor; das ist kein unabhaengiger Failover-Nachweis.
- Die Alarmlogik ist invertiert: ALLOWED erzeugt einen Alarm "obwohl Agent C nicht gueltig ist", DENIED wird als blockiert ausgegeben.
- os.kill(pid, 0) beweist keine Prozessidentitaet und kann bei Zombies oder PID-Wiederverwendung irrefuehren.
- epoch wird beim Start gesetzt, aber in decision nicht geprueft.
- Lease-Schreibzugriffe sind nicht atomar; die Endlosschleife verletzt die V91-Regel gegen Daemon-Endlosloops im Code.
- Der normale CLI-Einstieg ist ebenfalls durch `_name_ == '_main_'` blockiert.

### V97

- `_init_` statt `__init__` und `_name_ == '_main_'` statt des normalen Entry-Guards machen den Entwurf nicht wie behauptet ausfuehrbar.
- os wird erst unter dem blockierten Entry-Guard importiert; process_identity und alive koennen daher NameError ausloesen.
- Ein prozesslokaler In-Memory-Lease wird von anderen Prozessen nicht geteilt. Das ist kein Drei-Prozess-Failover.
- Fencing-Tokens fehlen; Selbstmonitor und invertierte Alarmlogik bleiben wie in V96.

## 3. Tatsaechlich geaenderter Bestand

Nur controller/lease_lock.py wird verhaltensaisesti gehaertet:

1. Clock- und Duration-Werte muessen endliche Zahlen sein. Bool, NaN, +/-inf und nicht konvertierbare Riesenganzzahlen werden abgelehnt.
2. Ein Clock-Fehler fuehrt bei validate_action zu False; acquire und renew werfen LeaseLockError.
3. expiry_overflow und Float-Rundung ohne echte Zeitverlaengerung werden abgelehnt. Ein fehlgeschlagener acquire verbraucht keinen Fencing-Token.
4. Lease.is_expired behandelt ungueltige oder nicht-endliche Eingaben als abgelaufen.
5. Ein RLock serialisiert acquire, current, renew, release, validate_action und is_fenced fuer Heartbeat-Threads auf DERSELBEN Manager-Instanz.
6. Oeffentliche Methodensignaturen, Lease-Datenfelder und die bisherige Fencing-Semantik bleiben erhalten.

Keine neue Abhaengigkeit: nur math und threading aus der Standardbibliothek.

## 4. Lokale Evidenz

Vor der Aenderung, reproduzierbare Sonden gegen main 527321918b38f6fc631e25cdcfd97d0d54bb7745:

- NaN-Dauer: ACCEPTED, expires_at=nan, validate_action=True.
- +inf-Dauer: ACCEPTED, expires_at=inf, validate_action=True.
- NaN-Clock: ACCEPTED, expires_at=nan, validate_action=True.
- 100 Runden mit acht parallelen Renews: 1 Runde mit verlorenem Update. Ein Acquire-Race wurde in derselben Sonde nicht reproduziert (0 Runden); daraus wird kein Acquire-Bug behauptet.

Nach der Aenderung:

- Dieselben NaN/+inf/NaN-Clock-Sonden werden mit LeaseLockError abgelehnt.
- tests/test_lease_lock_hardening.py: 8/8 Tests GRUEN, inklusive 100 paralleler Renew-Runden und 50 paralleler Acquire-Runden.
- Bestehende tests/test_lease_lock.py: 14/14 Testfunktionen GRUEN ueber einen kleinen lokalen Runner, weil pytest in der Sandbox fehlt. Das ist kein pytest-Paritaetsnachweis.
- py_compile fuer Modul und neue Tests: GRUEN.
- cryptography und pytest sind lokal nicht verfuegbar. Der zwei-Knoten-Szenariotest und die echte pytest-Suite muessen daher durch CI am exakten PR-Head bewiesen werden.

## 5. NON-REGRESSION & COOPERATION GATE

1. Bestehende Funktionen: API und 14 Bestandstests bleiben erhalten.
2. Abhaengigkeiten: keine neuen, nur Standardbibliothek.
3. Keine Verschlechterung fuer Beteiligte: kein anderes Modul und kein fremder PR wird veraendert.
4. Datenschutz und Rechte: kein Netz, keine Secrets, keine personenbezogenen Daten, keine fremden Systeme.
5. Rueckweg: kleiner reversibler Patch, keine Migration und keine Datenloeschung.
6. Messbarkeit: Fehlersonden und parallele Tests pruefen den Code; reale Failover-Wirkung bleibt offen.
7. UNKNOWN: kein verteilter, produktiver oder messbarer Aussen-Effekt wird behauptet.
8. Struktur: ein Ziel, keine Dauerschleife und kein Daemon. Test-Threads sind begrenzt und werden gejoint.

## 6. Offene Stufe-6-Arbeit

- Durabler gemeinsamer Lease-Store mit atomarem Vergleich-und-Setzen ueber Prozesse hinweg.
- Signierte und scoped Leases nach docs/V91-CAPABILITY-AWARE-MODEL-AUTONOMY.md.
- Clock-Skew-, Partition- und Recovery-Tests mit echten getrennten Prozessen und spaeter zwei Knoten.
- Kontrollierte Heartbeat-Schedulung ueber OS-Timer statt Endlosloop; Deployment bleibt Betreiber-Aufgabe.
- Unabhaengiger Security-/Privacy-Review vor jeder Produktionsaussage.

MAX-BEST-Einordnung: technische Verbesserung am Bestand, aber kein belegter Naturgewinn, Ressourcengewinn oder Produktionsnutzen. GEMERGT != WIRKUNG, CI_PASS != PRODUCTION.
