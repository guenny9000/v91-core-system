# V91 HARD_OFF-Entscheidungslauf (29.11.2026, Fortsetzung #663)

Status: MECHANISMUS GETESTET. SCRIPTED != INSTALLED. ENTSCHEIDUNG !=
VOLLZUG. Der Lauf verbindet vier Bestandsbausteine zu einer Kette und
fuehrt selbst KEINE Schalthardware an. SIMULATION != ECHTLAUF.

## Auftrag

Betreiber-Direktive 29.11.2026 (im Originalton festgehalten): jeder
Beteiligte macht autark, was er kann; nicht alles auf den Betreiber
schieben. Konsequenz: die Software-Kette des HARD_OFF-Regelkreises wird
VOLLSTAENDIG gebaut und getestet, ohne auf Betreiber-Angaben zu warten.
Was danach fehlt, ist nur noch die physische Seite (Zaehler-Schnittstelle,
Relais, Weckpfad), NICHT ein Software-Rest.

## Kette

    MESSUNG (series.jsonl, v91.hard_off.series.v1)
      -> ENTSCHEIDUNG (controller/hard_off_controller.py, Regelkreis)
      -> AUTORISIERUNG (controller/verbund_arbeitszyklus.py,
         pruefe_steueraktion, NUR fuer SCHALT-Aktionen)
      -> BEFEHL-VERBUCHUNG (controller/ledger.py HashChainLedger,
         Manipulationsschutz beim Oeffnen fail-closed)

- Aktions-Map (offen): SCHALT_AUS -> ABSCHALTEN (Vertrag: Betreiber-
  Freigabe-Pflicht; die Freigabe ist ein EINMALIGER Registry-Eintrag,
  nicht je Lauf ein Klick), SCHALT_AN -> NEUSTARTEN.
- KEINE/GESPERRT-Entscheidungen kontaktieren die Registry NICHT.
- Unlesbare Messpunkte werden als GESPERRT-Record verbucht, NIEMALS
  uebersprungen (UNKNOWN = Stopp).
- Jeder Record traegt ausfuehrung = NICHT_GEPRUEFT_KEIN_ADAPTER:
  ein verbuchter BEFEHL ist ein autorisierter Datensatz, KEINE
  ausgefuehrte Schaltung. Der lokale Adapter des Betreibers konsumiert
  das Ledger; bis es ihn gibt, bleibt die Ausfuehrung UNKNOWN.

## Baustein

`controller/hard_off_runner.py`: laufe_reihe() (Kern, injizierbarer
Autorisierer, deterministisch), parse_series_zeile (fail-closed,
unbekannte Felder abgewiesen), default_autorisierer (REUSE
Verbund-Vertrag; policy_version ist die ERWARTETE Version des Laufs,
None = vom Registry-Eintrag uebernehmen), CLI --self-check /
--series --ledger --registry --config --peer-id --jetzt
(Exit 0/1/2/3). LEDGER-ZEITSTEMPEL = MESSZEITPUNKT (deterministisch,
NICHT Wanduhr).

`tests/test_hard_off_runner.py`: 23 Tests, lokal 23/23 (Kette komplett,
Freigabe-Pflicht, unbekannter Peer, fehlende Capability, Policy-Mismatch,
abgelaufene Identitaet, KEIN-Registry-Kontakt bei KEINE/GESPERRT,
unlesbare Messpunkte, Manipulation => Ledger-Start verweigert,
Determinismus, Netto-Regel, Zeitregression, ASCII-/Netz-Pin).

## REUSE (NO_DUPLICATE_SYSTEMS)

- controller/hard_off_controller.py: ENTSCHEIDUNG (alleinverbindlich).
- controller/verbund_arbeitszyklus.py: AUTORISIERUNG (alleinverbindlich,
  keine zweite Policy-Wahrheit im Runner).
- controller/ledger.py + controller/ledger_lock.py: Ledger + Lock
  (alleinverbindlich; append laeuft im kritischen Abschnitt unter
  Interprozess-Lock mit seq/head Neuabgleich).
- V91_Agathon control_adapter: VOLLZUGSSEITE (bleibt unberuehrt).

## Grenzen (bindend)

- Der BEFEHL ist ein Record, keine Schaltung. AUSFUEHRUNG bleibt
  NUR_BETREIBER (FREIGABE != BERECHTIGUNG Dritter, Allowlist je Ziel).
- Echte Einsparung bleibt NICHT GEPRUEFT bis echte Zaehlerdaten in der
  Series stehen (Issue #101/#100/#103, Alsfeld).
- Registry-Beispiele in Tests sind FIXTURES, KEINE Live-Allowlist.
- Dauerbetrieb = OS-Timer/Task des Betreibers; KEIN Daemon hier.

## Reproduktion

    python -m controller.hard_off_runner --self-check        # Exit 0/1
    python -m controller.hard_off_runner --series messung.jsonl \
        --ledger entscheidungen.jsonl --registry registry.json
    python -m pytest tests/test_hard_off_runner.py -q        # 23 Tests
    python -m controller.audit_chain_inspect --help          # Ledger-Pruefung
