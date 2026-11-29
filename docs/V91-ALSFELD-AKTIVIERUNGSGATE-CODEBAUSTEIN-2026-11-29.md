# V91 Alsfeld-Aktivierungsgate: Codebaustein (2026-11-29)

Bezug: Issue #101 (Alsfeld-Runbook-Review) und der Auftrag des Betreibers
29.11.2026 ("mehr Leistung, mehr Wirkung, alles MAX-BEST"). Dieser PR liefert
die CODE-SEITE des Aktivierungsgates. Was davon NICHT im Repository liegen
kann, bleibt NUR_BETREIBER und steht hier ehrlich dabei.

CLAIM != EVIDENCE: Nichts davon laeuft irgendwo. SCRIPTED != INSTALLED,
SHIPPING != INSTALLATION, PROBE != BETRIEB.

## Lookup vorher (REUSE_BEFORE_BUILD, NICHT doppelt gebaut)

- controller/ledger.py: verify_chain() ist der ALLEINVERBINDLICHE
  Kettenpruefer (KANON). Es gibt bereits scripts/v91_watchdog.py, aber
  der ist ein Claim-Ledger-Watchdog (EXPIRE-Logik), KEIN sd_notify-
  Protokollbaustein. sd_notify/WATCHDOG_USEC existierte im Bestand
  NICHT (grep-Nachweis im Laufbericht).
- v99/os/systemd/v91-cycle.service: existing oneshot-Template mit
  Hardening-Muster (Vorlage fuer die neuen Unit-Dateien).

## Was dieser PR liefert

1. controller/sd_notify_heartbeat.py (Issue #101 Korrektur 1):
   READY=1/WATCHDOG=1/STATUS/RELOADING/STOPPING-Meldungen, EIN
   AF_UNIX-Datagramm je notify(), NOTIFY_SOCKET/WATCHDOG_USEC fail-closed,
   Heartbeat-Intervall = WatchdogSec/2 (systemd-Konvention), BEGRENZTE
   Taktfolge beat(iterations) mit injizierbarem sleep, --self-check.
   KEIN Daemon, KEIN Endlos-Loop (Dauerbetrieb = Host-Prozess/OS-Timer).
2. controller/alsfeld_health_export.py (Korrektur 5): vollstaendige
   Kettenpruefung UEBER controller.ledger.verify_chain (REUSE, keine
   zweite Wahrheit), Verdict VERIFIED/EMPTY/CORRUPT/UNKNOWN,
   UNKNOWN != PASS, EMPTY != GESUND, read-only (schreibt nie in ein
   Ledger), Exit 0/1/3/4.
3. v99/os/systemd/v91-alsfeld-pipeline.service (Korrektur 1 + 2):
   Type=notify + WatchdogSec=30, KEIN root, KEIN Nice=-10, KEIN
   OOMScoreAdjust=-900, Hardening wie v91-cycle.service.
4. v99/os/systemd/v91-alsfeld-health.service (Korrektur 5 + 7):
   read-only oneshot; CORRUPT/UNKNOWN lassen ihn bewusst fehlschlagen.

Tests: tests/test_sd_notify_heartbeat.py (22) und
tests/test_alsfeld_health_export.py (20), lokal 42/42 gruen, alle
Dateien ausschliesslich im eigenen tempdir, KEIN Netz (ein echter
lokaler AF_UNIX-Datagramm-Socket im tempdir als Mechanismusstest).

## Gate-Punkte aus Issue #101: Stand danach

| Gate-Punkt | Code-Seite | Betreiber-Seite (bleibt) |
|---|---|---|
| 1. Watchdog READY/WATCHDOG | sd_notify_heartbeat.py + Unit-Template | echte Integration vor Ort, sd_notify auf echtem systemd |
| 2. Kein root, Least-Privilege | v91-alsfeld-pipeline.service | Nutzer v91 anlegen, systemd-analyze verify vor Ort |
| 3. Alert-Pfad begrenzt | offen (nicht Teil dieses PR) | Beweise erhalten, kein Freeze ohne Beweis |
| 4. Orchestrierung atomar | offen (nicht Teil dieses PR) | Dry-Run + Fehlerinjektion vor Ort |
| 5. Health = vollstaendige Kettenpruefung | alsfeld_health_export.py | echte Ledger-Pfade verdrahten |
| 6. Quarantine-Race/Dauerhaftigkeit | offen (nicht Teil dieses PR) | Crash-Injektion vor Ort |
| 7. Backup-Restore vor Rotation | offen (nicht Teil dieses PR) | restore-Drill vor Ort belegen |
| 8. Wiederanfahren nach Stromausfall | offen (nicht Teil dieses PR) | Vor-Ort-Nachweis |

Punkte 3/4/6/7/8 sind bewusst NICHT Teil dieses PR (ein Ziel pro PR);
sie brauchen echte Vor-Ort-Evidenz oder eigene Umsetzungsrunden.

## Ehrliche Grenzen (bindend)

- WATCHDOG != MESSRICHTIGKEIT: Ein Heartbeat belegt Prozess-Lebendigkeit,
  nicht dass Sensoren korrekt messen (UNKNOWN != PASS).
- SENT != DELIVERED: Datagramm-Versand ohne Empfaenger schlaegt fehl.
- Abstract sockets sind Protokoll-Default, aber auf einem echten
  systemd-Host NICHT GEPRUEFT (lokal existiert kein systemd).
- Health-Export ist read-only; er sagt NICHTS ueber Betrieb oder
  Sensorlieferung (HEALTH != BETRIEB).
- CI-gruen begruendet KEINEN Produktionsanspruch fuer Alsfeld.
- Alsfeld bleibt UNKNOWN, bis echte Messdaten im Ledger stehen
  (WIRKUNG AUSSEN != REGISTRIEREN INNEN).
