# V91 Dienst-Inventar je Node (Issue #276, Faehigkeit 1, zweiter Baustein)

Status dieses Dokuments: [IMPLEMENTIERT als Werkzeug] - Code und Tests
vorhanden, CI am exakten Head gefordert. KEINE reale Erhebung, kein
Betriebslauf und keine Massnahme wird behauptet (Werkzeug != Betrieb,
Befund != Zugriffsbeleg, SNAPSHOT != UEBERWACHUNG).

## Luecke im Bestand

- controller/legacy_inventar.py (PR #684) inventarisiert DATEI-Artefakte.
- controller/dependency_audit.py (Issue #591) misst deklarierte Python-
  Abhaengigkeiten gegen echte Imports.
- FEHLT (Issue #276 Faehigkeit 1): Bestandsaufnahme EXPOSIERTER
  DIENSTE und ihrer Bindungsart je Node.

## Kern: controller/dienst_inventar.py

`inventarisieren(text, protokoll)` parst EINEN vom Aufrufer gelieferten
ss-Snapshot im Format `ss -H -ltnup` (injiziert; kein Subprocess, kein
Netz, kein Socket-Aufruf im Modulkern, stdlib-only). Bericht-Schema
v91.dienst_inventar.v1.

Befunde (fail-closed, kein stilles PASS):

- DIENST_EXTERN_BINDUNG: 0.0.0.0, :: oder Nicht-Loopback-Adresse.
- DIENST_LOOPBACK_BINDUNG: 127.0.0.0/8 oder ::1 (konsistent mit den
  Compose-Loopback-Haertungen, Aurelia-Prisma #258-Muster; REUSE des
  Prinzips, KEINE zweite Policy-Engine).
- PROZESS_UNKNOWN: fehlende Prozessangabe bleibt UNKNOWN; NIEMALS ein
  erfundener Daemon oder Port (Fremdberichte mit Phantom-Diensten
  werden nicht uebernommen, sondern am Bestand nachgemessen).
- UNGUELTIGE_ZEILE: unparsebare Zeilen sind gezaehlte Messfehler.
- PROTOKOLL_NICHT_BEWERTET: UNIX-Socket-Zeilen werden ehrlich als
  nicht bewertet ausgewiesen, nicht als sicher markiert.
- NICHT_ERHOBEN: ohne gueltige Eingabe gibt es KEIN PASS
  (UNKNOWN != PASS).
- HINWEIS_PRIVILEGIERTER_PORT_UNTER_1024: Hinweis, keine Bewertung.

CLI: --input (Datei) oder stdin, --protokoll (tcp/udp/unix/UNKNOWN,
Angabe des Aufrufers, nichts wird erraten), --json, --self-check.
Exitcodes: 0 = Erhebung durchgefuehrt, 1 = NICHT_ERHOBEN, 2 = Eingabe-/
Messfehler. Kein Daemon, kein Timer im Modul (Dauerbetrieb = OS-Timer,
Betreiber).

## Einordnung und Grenzen (NORM != IST)

- EXTERN != FREIGEGEBEN: eine extern gebundene Adresse ist ein Befund,
  keine Erlaubnis (DETECTION != AUTHORIZATION). Jede Eingriffe-
  Begrenzung bleibt Betreiber-autorisiert je Aktion.
- PARSED != ALLE_DIENSTE: Dienste ausserhalb des Snapshots (andere
  Netznamespaces, Docker-Weiterleitungen, andere Zeitfenster) bleiben
  UNKNOWN; das Modul schliesst sie nicht aus.
- BEFUND != BEWEIS_FUER_ZUGRIFF: Bindung ist kein Nutzungsbeleg.
- Messvorgang NUR_BETREIBER: echtes Erheben auf einem Host (z.B.
  SOLAR-DESKTOP-01 per Taskplaner) ist Inbetriebnahme durch den
  Betreiber, SCRIPTED != INSTALLED.
- Testdaten sind SYNTHETIC_TEST_DATA: kein Test-Port ist ein realer
  Dienst (SYNTHETISCH != MESSUNG).

## Tests

tests/test_dienst_inventar.py: 17 Tests (Parser v4/v6/Klammer/Zone,
Loopback-vs-EXTERN, Prozess-Extraktion und -UNKNOWN, ungueltige
Zeilen, UNIX ehrlich, leere Eingabe NICHT_ERHOBEN, fail-closed
Sonden, CLI-Exitcodes, Negativsonde gegen Netz-/Subprocess-Import im
Modul). pytest-kompatibel und ohne pytest lauffaehig.

## Betrieb (NUR_BETREIBER, Rezept)

1. Auf dem Zielknoten: `ss -H -ltnup > snapshot.txt` (Windows: gleich-
   wertiges netstat-Aequivalent, Angabe bleibt ehrlich UNKNOWN, wenn
   nicht ss-Format).
2. `python3 controller/dienst_inventar.py --input snapshot.txt
   --protokoll tcp --json`
3. Befunde bewerten und ggf. als Massnahme-Vorschlag dokumentieren;
   Aenderungen an Diensten bleiben Betreiber-Entscheidungen
   (ISOLATE_NOT_DESTROY, REVERSIBLE BEVORZUGT).
