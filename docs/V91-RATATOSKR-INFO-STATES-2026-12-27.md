# V91 Ratatoskr Information States (Weltenbaum-Weiterentwicklung) - 2026-12-27

Umsetzung der Betreiber-Weiterentwicklung des Weltenbaum-Modells
(27.12.2026): Ratatoskr transportiert Information nicht ungeprueft,
sondern prueft Bedeutung, Herkunft und Zuverlaessigkeit in fuenf
Zustaenden. Implementiert als `controller/ratatoskr.py`
(Schema `v91.ratatoskr.info_state.v1` + Probe-Schema
`v91.ratatoskr.kooperations_probe.v1`), nur-lesend, fail-closed,
kein Netz, kein Daemon, keine Ausfuehrung realer Eingriffe.

Betreiber-Notiz 27.12.2026: Diagramme/ASCII mit zwei kooperativ
arbeitenden Modulen waren nicht vorhanden und wurden hier
selbststaendig ergaenzt (Abschnitt Diagramme).

## Nachweisblock

- Ziel: fuenf Informationszustaende + Fencing als pruefbaren
  Mechanismus im Bestand verankern (Betreiber-Auftrag 27.12.2026:
  Einschraenkung des Schreibzugriffs umsetzen, wenn sie den Betrieb
  schuetzt; Beobachten/Lernen/Austauschen bleibt frei).
- Messgroesse: formale Zustaende der Claims und Fencing-Verdikte
  (keine externen Inhalte, keine fremden Systeme).
- Belegquelle: dieser PR + Tests (lokale Ausfuehrung + CI);
  keine externe Messung behauptet.
- Status: IMPLEMENTIERT/TESTED (lokal + CI); SCRIPTED != INSTALLED,
  GATE != ENTSCHEIDUNG != AUTORISIERUNG != DURCHFUEHRUNG.
- Wiederherstellungspfad: PR revert; Modul ist additiv und read-only.

## Die fuenf Zustaende

| Zustand | Bedeutung |
|---|---|
| VERIFIED | durch ueberpruefbare Belege bestaetigt |
| PLAUSIBLE | begruendet, aber nicht abschliessend bestaetigt |
| UNKNOWN | nicht ausreichend bekannt |
| CONFLICT | widerspruechliche Informationen |
| REJECTED | nachweislich falsch oder unzulaessig |

Harte Regeln:

- UNKNOWN wird NIEMALS automatisch zu VERIFIED (keine Hochstufung
  durch Zeit, Wiederholung oder Mehrheit; nur ein verifizierter
  Beleg hebt nach VERIFIED). In Tests verriegelt: 100 Wiederholungen
  eines UNKNOWN-Claims bleiben UNKNOWN.
- CONFLICT verschwindet NICHT durch Mehrheitsentscheidung (5:1
  Belege loesen nicht auf). Aufloesung nur durch explizite
  menschliche Klaerung mit zusaetzlichem verifiziertem Beleg
  (`bewerte_mit_klaerung`), sonst bleibt CONFLICT.
- Fencing: beobachten/lernen/austauschen ist fuer JEDEN Akteur
  erlaubt, auch ohne Schreibfreigabe. Aenderungen an geschuetzten
  Daten brauchen einen gueltigen Token der aktuellen Epoche;
  abgelaufene Tokens -> FENCED_OUT, zukuenftige Epochen ->
  UNZULAESSIG, nicht autorisierte Akteure -> VERWEIGERT.

## Diagramm 1: Klassifikation in die fuenf Zustaende

```
                 claim (Behauptung + Belege)
                          |
                          v
                +--------------------+
                | Ratatoskr classify |
                +--------------------+
        |           |          |          |
        v           v          v          v
  +---------+ +---------+ +----------+ +-----------+
  | REJECTED| | CONFLICT| | VERIFIED | | PLAUSIBLE |
  +---------+ +---------+ +----------+ +-----------+
 widerlegter  verifizierter  verifizierter   beobachteter
 verifizierter Widerspruch   Beleg, kein    Beleg, keine
 Beleg        (STRITTIG      Widerspruch    unabh. Pruefung
              oder verif.
              Gegenbeleg)
                                     |
                                     v
                                 +---------+
                                 | UNKNOWN |
                                 +---------+
   Default (nur Behauptung / Pflichtfeld fehlt);
   UNKNOWN steigt NIEMALS automatisch auf VERIFIED
```

## Diagramm 2: Zwei verschiedene Module kooperativ (mit Fencing)

```
+------------------------+        claim / Beobachtung
| Modul A                |        austauschen (frei, kein Token noetig)
| Beobachter             | --------------------------------------+
| schreibrecht: NEIN     |                                       |
+------------------------+                                       v
        |                                              +----------------------+
        | beobachten/lernen                           | Ratatoskr            |
        | (erlaubt ohne Freigabe)                      | 5 Zustaende + Gate  |
        v                                              +----------------------+
+------------------------+                                   | verdict
| Informationsaustausch  |<----------------------------------+
+------------------------+                                   v
                                                  +------------------------+
                                                  | geschuetzter Speicher  |
                                                  +------------------------+
                                                  ^   ^            ^
        +-----------------------------------------+   |            |
        | gueltiger Fencing-Token (aktuelle Epoche)   |            |
        |                                            |            |
+------------------------+   ohne Token / ohne   | stale Token|
| Modul B                |   Schreibrecht        | (alte Epoche)|
| Schreiber              | -------------------> VERWEIGERT  FENCED_OUT
| schreibrecht: JA       |   mit gueltigem Token -> ERLAUBT -> Eintrag
+------------------------+
```

Beide Module bleiben eigenstaendig; Modul A kann voll am
Informationsfluss teilnehmen, ohne je Schreibzugriff zu erhalten.

## REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS)

- `controller/evidenz_integritaet_record.py` bleibt alleinverbindlich
  fuer die Beleg-Klassifikation (VERIFIZIERT/BEOBACHTET/BEHAUPTET/
  UNBEKANNT/STRITTIG); ratatoskr.py mappt per REUSE darauf und
  ergaenzt nur REJECTED, Fencing und die Kooperations-Probe.
- `controller/ledger_lock.py` bleibt alleinverbindlich fuer die
  physische prozessuebergreifende Ledger-Sperre.
- Kein zweites Status-System, kein zweiter Parser, kein Register.

## Ehrliche Grenzen

- REPRODUZIERBAR != WAHR: auch VERIFIED belegt nur den Beleg, nicht
  die Wirkung (WIRKUNG AUSSEN != REGISTRIEREN INNEN).
- Das Fencing-Gate prueft formale Token-Gueltigkeit, nicht die
  inhaltliche Richtigkeit einer Aenderung.
- Keine realen Eingriffe: reale Aktionen bleiben allowlist-pflichtig
  je Aktion (FREIGABE != BERECHTIGUNG Dritter).
- WIRKUNG AUSSEN bleibt UNKNOWN (REALRUN_UNKNOWN != REALRUN_PASS).

## CLI

- `--self-check`: Struktur-Selbstpruefung, Exit 0.
- `--probe`: kooperative Zwei-Modul-Probe als JSON, Exit 0.
- `--claim <json>`: Exit 0 = VERIFIED, 3 = nicht VERIFIED,
  1 = ungueltiger Claim, 2 = ungueltige Eingabe (fail-closed).
