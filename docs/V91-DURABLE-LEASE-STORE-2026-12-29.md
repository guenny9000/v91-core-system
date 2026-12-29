# V91 Durable Lease Store 2026-12-29

Status: IMPLEMENTIERT im vorhandenen controller/lease_lock.py, lokal scoped verifiziert. Netzwerkdateisysteme, Clock-Skew, Partitionen, Holder-Authentizitaet, Deployment und reale Failover-Wirkung: NICHT_GEPRUEFT.

## 1. Auftrag und Entscheidung

Die nachgereichten V94-Teile schlagen Linux-Prozessidentitaet aus boot_id/starttime, ein Fencing-promote(), durable JSON-/Ledger-Schreibzugriffe und einen Heartbeat-Thread mit join() vor. Die Nachricht enthaelt Erklaerungen und Ausgabeplaceholder, aber keinen vollstaendigen lauffaehigen Entwurf und keine echten Testausgaben.

Entscheid nach LOOKUP_VOR_BAU und REUSE_BEFORE_BUILD: kein zweites PID-/Lease-System und keine neue V94-/V96-/V97-Codebasis. Der offene Stage-6-Schritt wird als Erweiterung des vorhandenen Lease-Moduls umgesetzt:

- LeaseLockManager bleibt die Einzelprozess-Implementierung.
- DurableLeaseStore ergaenzt einen gemeinsamen JSON-Datei-Store mit strikten Fencing-Tokens.
- Der vorhandene exclusive_ledger_lock aus controller/ledger_lock.py serialisiert den gesamten Reload/Check/Write-Uebergang. Das ist Wiederverwendung, kein zweites Lock-Protokoll.
- holder_id bleibt eine Angabe, keine bewiesene Identitaet. boot_id/starttime koennen spaeter als Diagnosemerkmale dienen, ersetzen aber weder Fencing-Token noch Signatur oder Scope.

Ein promote() ohne gemeinsamen atomaren Zustand wuerde genau das verteilte Problem offen lassen. Ein Heartbeat mit join() ist eine brauchbare Testidee, aber kein Beleg fuer unabhaengige Ueberwachung oder Produktionsfaehigkeit. Daher werden begrenzte Prozesse und echte Dateiuebergaenge getestet, kein Endlos-Daemon.

## 2. Rote Baseline vor der Aenderung

Reproduziert gegen main b101d0e735d22b29ae0ffbe43f3679a6f6d0e42d:

1. Zwei getrennte LeaseLockManager vergaben fuer denselben lock_id beide Token 1; beide validate_action-Aufrufe lieferten True. Das ist bei der dokumentierten Einzelprozess-Grenze kein verteilter Store.
2. True wurde als Fencing-Token 1 akzeptiert: validate_action=True und is_fenced=False, weil bool in Python ein int ist.
3. Ein zukuenftiger Token 2 lieferte is_fenced=False. Das ist fail-open fuer unbekannte Tokens.

Diese Befunde werden nicht als fertiges Zwei-Knoten-Failover umgedeutet. Sie begruenden strikt fail-closed Token-Pruefung und einen gemeinsamen persistenten Store.

## 3. Tatsaechlich geaenderter Bestand

### Strikte Tokens auch im Bestand

- Nur echte int-Werte von 1 bis 2**63-1 sind Fencing-Tokens. Bool, Float, String, negative Werte, Null und zu grosse Werte werden abgelehnt.
- validate_action liefert bei ungueltigem Token False; is_fenced liefert True.
- Zukuenftige und unbekannte Tokens gelten als fenced, nicht nur kleinere historische Tokens.
- renew und release weisen ungueltige Tokens ab, ohne den Bestand zu mutieren.
- Token-Erschoepfung wird vor einer neuen Lease abgelehnt.

### DurableLeaseStore

- Gleiche oeffentliche Lease-API: acquire, current, renew, release, validate_action und is_fenced.
- JSON-Schema v91.durable_lease_store.v1; Standard-Clock ist time.time, damit persistierte Ablaufzeiten einen Neustart ueberstehen. Tests injizieren eine deterministische Clock.
- Jede Operation acquiert zuerst den vorhandenen Begleit-Lock und laedt danach den neuesten Stand. Acquire, Renew und Release sind dadurch Read/Check/Write-Transaktionen fuer kooperierende Aufrufer.
- Schreibzugriff ueber eindeutige Temp-Datei, Datei-fsync, atomares os.replace und auf POSIX zusaetzlich Directory-fsync.
- Der Token-Floor bleibt nach Release und Neuerzeugung des Stores erhalten. Ein alter Holder kann nach Takeover nicht mehr validieren oder renewen.
- Striktes JSON: doppelte Schluessel, NaN/Infinity, unbekannte Felder, falsches Schema und inkonsistente Token-/Lease-Werte werden abgelehnt.
- Grenzen im Format: 1 MiB Datei, 1024 Lock-IDs, 256 Zeichen je ID und keine Steuerzeichen.
- Symlinks an Lease- und Lock-Pfad werden abgelehnt. validate_action fail-closed bei Eingabe-, Clock-, Lock-, I/O- oder Schema-Fehlern; is_fenced ebenso mit True.
- Ein Fehler nach erfolgreichem replace, aber vor oder beim Directory-fsync meldet ausdruecklich "re-read state before retry". Ein Test belegt, dass der neue Stand trotz Fehlermeldung bereits sichtbar sein kann.

Keine neue Abhaengigkeit und keine Aenderung an fremden Modulen. Interne Hilfsdateien und Stressrunner werden nicht committed.

## 4. Lokale Evidenz

Umgebung: Python 3.12.14 aus der vorbereiteten data-analysis-Umgebung. pytest und ruff sind lokal nicht verfuegbar; nichts wurde installiert.

- python -m unittest -v tests.test_durable_lease_store tests.test_lease_lock_hardening: 27/27 OK in 1.026 s. Davon 19 neue Durable/Strict-Token-Tests und 8 bisherige Hardening-Tests.
- Darin enthalten: sechs gleichzeitig startende frische Python-Subprozesse mit genau einem Acquire-Gewinner; vier parallele Renew-Prozesse ohne verlorene Updates, Endstand expires_at=114.0.
- Wiederholter Multiprozess-Stress: 20/20 Testlaeufe OK in 6.617 s, insgesamt 10 Runden, 60 Acquire-Prozesse und 40 Renew-Prozesse, 0 Failures, 0 Errors.
- Zusaetzlich unittest discover mit Top-level-Import wie unter pytest: 19/19 OK in 0.818 s.
- Bestehende tests/test_lease_lock.py: 14/14 Testfunktionen GRUEN ueber den lokalen Runner. Das ist ausdruecklich keine pytest-Paritaet.
- py_compile fuer Modul, neue Tests und Hardening-Tests: GRUEN.
- Nach den strikten Token-Pruefungen: Bool-Token validate_action=False/is_fenced=True; Zukunfts-Token is_fenced=True; zwei DurableLeaseStore-Instanzen teilen denselben Zustand und der zweite aktive Acquire liefert None.

Der erste Stressstarter war intern fehlerhaft, weil ihm der __main__-Guard fuer spawn fehlte und er sich rekursiv neu startete. Das wurde am Starter korrigiert, nicht als Produktfehler versteckt. Nur der oben genannte wiederholte Endlauf zaehlt als Evidenz.

Der erste Remote-CI-Lauf am Head 39d051c5b477a61521364ff26e265090c55c72cd scheiterte in beiden multiprocessing.spawn-Tests mit Kind-Exitcode 1; die oeffentlichen Annotations enthielten keinen Kind-Traceback. Die Ursachenzuordnung zum pytest-Konsolenstarter ist deshalb nicht bewiesen. Der Teststarter wurde ohne Aenderung am Produktcode durch frische Python-Subprozesse mit Startgate sowie erfasstem stdout/stderr ersetzt. Die Acquire- und Renew-Assertions bleiben gleich, kein Test wird uebersprungen. Die CI dieses neuen Starters bleibt abzuwarten.

CI, vollstaendige pytest-Suite und das vorhandene Zwei-Knoten-Szenario muessen am exakten finalen PR-Head remote bewiesen werden. Lokale Tests sind kein CI-Ersatz.

## 5. Grenzen und offene Stufe-6-Arbeit

- Atomaritaet gilt nur fuer kooperierende Aufrufer mit derselben Datei und demselben Begleit-Lock in einem operator-kontrollierten Verzeichnis. Writer, die den Lock umgehen, sind nicht ausgeschlossen.
- Der OS-Lock hat kein eigenes Wartezeit-Timeout. Ein haengender Lock-Wartevorgang ist daher ein offenes Betriebsrisiko.
- Netzwerkdateisysteme und deren flock-/Rename-/fsync-Semantik sind nicht verifiziert.
- Wall-Clock-Anpassungen und Clock-Skew zwischen Knoten koennen Leases verlaengern oder verkuerzen. Partitionstoleranz ist nicht bewiesen.
- Holder-Authentizitaet, signierte und scoped Leases, Prozessidentitaet und Autorisierung bleiben eigene spaetere Stufen.
- Manuelles Loeschen oder Ersetzen der Datei, Recovery und Backup-/Restore-Prozesse sind nicht geloest.
- Echte Prozesse auf EINEM Rechner beweisen noch kein Zwei-Knoten-Failover. OS-Timer-Schedulung, unabhaengiger Security-/Privacy-Review und eine ausdrueckliche Betreiber-Produktionsfreigabe bleiben offen.

## 6. NON-REGRESSION & COOPERATION GATE

1. Bestehende API und 14 Bestands-Testfunktionen bleiben erhalten; zusaetzlich 8 Hardening-Tests.
2. REUSE: vorhandenes Lease-Modul und vorhandenes ledger_lock, kein Duplikat.
3. Keine neuen Abhaengigkeiten, kein Netz, keine Secrets, keine personenbezogenen Daten, keine fremden Systeme.
4. Kein fremder PR und keine reale Anlagen- oder Produktionsaktion werden veraendert.
5. Rueckweg: reversibler Patch ohne Migration oder Datenloeschung; vorhandene JSON-Dateien dieses neuen Schemas werden nicht automatisch migriert.
6. Messbarkeit: rote Sonden, negative Tests, echte Subprozesse und Stresswiederholungen pruefen den Code, nicht die Aussenwirkung.
7. UNKNOWN != PASS: verteilte Wirkung, Produktion und naturlicher/Ressourcen-Nutzen werden nicht behauptet.
8. Eine Zielrichtung, keine Endlosschleife, keine Daemons; Testprozesse sind begrenzt, gejoint und werden bei Timeout beendet.

MAX-BEST-Einordnung: nachweisbare technische Haertung am Bestand. GEMERGT != WIRKUNG, CI_PASS != PRODUCTION, SCRIPTED != INSTALLED.
