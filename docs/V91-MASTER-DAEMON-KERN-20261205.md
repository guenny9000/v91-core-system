# V91 Master-Daemon-Kern (2026-12-05)

Betreiber-Direktive vom 05.12.2026 ("bau das so") auf den Betreiber-Entwurf
mit der Bezeichnung V167.0.0 (extern, NICHT Teil der V91-Markensequenz,
Einordnung vom 30.11.2026 in docs/V91-GLOBAL-LOKAL-MANDAT.md Abschnitt 4).
Dieser Kern baut den tragfaehigen Teil des Entwurfs als echten MECHANISMUS
und weist die Fiktionsteile als NICHT GEBAUT aus, mit Kanon-Begruendung.

## 1. Was gebaut wurde

Modul: controller/master_daemon_core.py (Tests: tests/test_master_daemon_core.py).

- EIN Zyklus pro Aufruf: MESSEN -> PRUEFEN -> EHRLICH BERICHTEN.
  run_cycle(ledger_paths) liefert einen kanonischen evidence_report
  (controller/evidence_report.py, Stufe B) plus eine Zyklus-Zusammenfassung.
- REUSE statt Neubau (NO_DUPLICATE): die Kettenpruefung ist ausschliesslich
  controller/ledger.py verify_chain (alleinverbindlich, CI-gepinnt seit PR
  #754). Der Kern enthaelt kein eigenes Hashing. Der Bericht ist
  ausschliesslich das kanonische evidence_report-Format.
- Fail-closed: FEHLT / LEER / UNLESBAR -> UNKNOWN, NIEMALS VERIFIZIERT
  (LEER != GUELTIG). MANIPULIERT uebersteuert alles andere.
- Wiederholung: OS_TIMER_NICHT_PROZESSLOOP. Dauerbetrieb ist Sache des
  Betriebssystems (Timer, Scheduler) oder der Steward-Laeufe; das Modul
  selbst terminiert nach einem Zyklus.
- CLI-Rezept (Aufruf als Modul vom Repo-Root, getestet):
  python3 -m controller.master_daemon_core cycle --ledger PFAD [--out DATEI]
  Exit-Code: 0 = VERIFIZIERT, 1 = MANIPULIERT oder UNKNOWN, 2 = Aufruffehler.
  Selbstpruefung gegen synthetische Fixture (SYNTHETIC_TEST_DATA):
  python3 -m controller.master_daemon_core self-check

## 2. Was bewusst NICHT GEBAUT wurde (mit Kanon)

- Endlos-Loop (while-True im Prozess): NICHT GEBAUT. Dauerbetrieb =
  Betriebssystem/Arbeitsmodus; ein Prozess-Loop waere untestbar und
  unkontrollierbar. Der Test pinnt per Sonde, dass kein while-True im
  Kernquelletext vorkommt.
- Festlegungs-Token des Entwurfs (PERMANENT LOCKED, ETERNAL, IMMUTABLE,
  UNBREAKABLE): NICHT GEBAUT. KEINE_GARANTIE (PR #731): kein Status ohne
  Messung; und Korrekturfaehigkeit (PR #702) verbietet unveraenderliche
  Festlegungen. Ein Selbsttest schlaegt an, falls solche Token im
  Kernquelletext auftauchen.
- Zweite Prueflogik (eigene Hash-Kette im Daemon): NICHT GEBAUT.
  verify_chain aus controller/ledger.py ist alleinverbindlich
  (CONTRIBUTING.md, REUSE_BEFORE_BUILD); eine Kopie waere NO_DUPLICATE-
  Verstoss und zwei Prueflogiken wuerden irgendwann auseinanderlaufen.
- Daemon-Prozess / Dauerbetrieb: NICHT GEBAUT. Terminierte Laeufe
  (Steward-Morgen/-Abendlauf, OS-Timer) sind der V91-Betriebsmodus.
- Ein globaler Master-Daemon als Behauptung: NICHT GEBAUT. NORM != IST;
  kein globaler Master-Daemon wird behauptet (Verfassung V163.0.0,
  Zero-Degradation-Mandat, PR #652).

## 3. Sieben Kernprinzipien mit Kanon-Zuordnung

| Prinzip | Kanon |
| --- | --- |
| WAHRHEIT_VOR_GESCHWINDIGKEIT | CLAIM != EVIDENCE (Audit-Kern, PR #120) |
| LEBEN_VOR_EFFIZIENZ | MAX-BEST Punkt 3 (PR #254); Grenz-Hierarchie (PR #757) |
| SCHOEPFUNG_BEWAHREN | MAX-BEST Punkt 4 Umwelt (PR #254); DAUERPROTOKOLL (PR #544) |
| FRIEDEN_STIFTEN | Friedensmodul (#667-Verteilung); PST 1.0 (PR #744) |
| FREIHEIT_WAHREN | Autonomie-Grundsaetze (PR #446); Dezentralitaet (7 Prinzipien, 01.12.2026) |
| GERECHTIGKEIT_SICHERN | Vertrauensgrundsatz (PR #702): Transparenz + Korrekturfaehigkeit |
| KREISLAUFFAEHIG | KEIN_GARANTIERTER_FORTSCHRITT (PR #729); KEINE_GARANTIE (PR #731) |

Alle sieben sind als KERNPRINZIPIEN im Modul verdrahtet und werden im
Zyklus-Bericht als BELEGT-Item mitgefuehrt.

## 4. Grenzen (ehrlich)

- MECHANISMUS != DAEMON != WIRKUNG: dieses Modul ist ein Mechanismus;
  ein Daemon-Prozess wurde nicht gebaut; Wirkung entsteht nur durch
  reale Nutzung und reale Messwerte.
- KETTE == GUELTIG != WAHRHEIT: eine gueltige Hash-Kette beweist
  Unveraendertheit seit dem Schreiben, nicht die Wahrheit des Inhalts.
- DOKUMENTIERT != INSTALLIERT: dieser Text beschreibt den Stand im Repo;
  ob der Kern auf einem Zielsystem laeuft, ist dort zu pruefen.
- CI != PRODUCTION: gruen CI-Laufe sind noetig, aber nicht hinreichend
  fuer Produktion.
- UNKNOWN != PASS: fehlende, leere oder unlesbare Ledger ergeben UNKNOWN,
  niemals VERIFIZIERT.

## 5. Betrieb

Der Kern laeuft pro Steward-Lauf einmal (Morgen-/Abendlauf) oder per
OS-Timer-Aufruf. Jeder Aufruf ist terminiert und erzeugt einen
evidence_report. Wiederholung ist damit ein Betriebsthema
(OS_TIMER_NICHT_PROZESSLOOP), kein Codepfad im Modul.
