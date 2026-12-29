# V91 Deeskalations-CLI-Integration (Issue #899)

Datum: 2026-12-29
Vorgaenger: PR #900, controller/deeskalation_kommunikation.py
Schema: v91.deeskalation_kommunikation.v1

## Zweck und REUSE

Das vorhandene Deeskalationsgate ist jetzt ueber einen optionalen Befehl
in der bestehenden V91-CLI erreichbar:

  python controller/v91_cli.py deeskalation-check --antrag antrag.json

Die Datei enthaelt EINEN Antrag oder eine Liste von Antraegen im bereits
durch PR #900 definierten Schema. controller/v91_cli.py delegiert an die
vorhandene main-Funktion von controller/deeskalation_kommunikation.py.
Es gibt KEINE zweite Regelengine, KEINE kopierten Entscheidungskriterien
und KEINE neue Mustererkennung (NO_DUPLICATE_SYSTEMS, REUSE_BEFORE_BUILD).

## Exit-Codes und Ausgabe

Die Exit-Codes und die JSON-Ausgabe bleiben exakt die des Bestands-Gates:

- 0: Pruefung ausgefuehrt, kein VERWEIGERT und kein NICHT_GEPRUEFT.
  NACHFRAGEN und WEITERLEITEN_AN_MENSCH bleiben als Ergebnis sichtbar.
- 1: mindestens ein Ergebnis VERWEIGERT oder NICHT_GEPRUEFT.
- 2: Eingabedatei fehlt, ist unlesbar oder enthaelt ungueltiges JSON;
  auch ein formal ungueltiger Antrag wird fail-closed mit 2 gemeldet.

Das Original wird exakt ausgegeben und nicht veraendert. Ein alternativer
Text erscheint ausschliesslich als markierter VORSCHLAG, niemals als
automatisch veroeffentlichte Umschreibung.

## Nachweisblock

- Ziel: lokaler, optionaler produktiver Aufruf des vorhandenen Gates ueber
  die V91-CLI, ohne Bestandsbefehle zu veraendern.
- Messgroesse: Anzahl und Ergebnis der lokalen Integrations- und
  Regressionstests; keine Kommunikations- oder Friedenswirkung.
- Belegquelle: tests/test_v91_cli_deeskalation.py (10 Tests) und
  tests/test_deeskalation_kommunikation.py (28 Bestands-Tests).
- Lokaler Stand 2026-12-29: 38/38 Tests GRUEN, py_compile GRUEN.
  Die Tests rufen die echte CLI auch per Subprozess auf und pruefen
  Exit-Codes, Originalerhalt, Mehrdeutigkeit, Rechte-Grenzen und das
  Fehlen zusaetzlicher Dateien im Arbeitsverzeichnis.
- CI-Nachweis: Check Runs am exakten PR-Head, siehe PR; CI_PASS != PRODUCTION.
- Status: IMPLEMENTIERT + LOKAL GETESTET. DEPLOYED auf Betreiber-Hardware,
  echte NLP-Mustererkennung und reale Wirkungsmessung bleiben NICHT_GEPRUEFT.
- Wiederherstellungspfad: Revert des Integrations-Merge. Das Gate selbst
  und seine 28 Bestands-Tests bleiben unveraendert; es wurden keine
  Ledger-, Outbox- oder Kommunikationsdaten geschrieben.

## Grenzen und offene Restpunkte

- Nur lokaler CLI-Aufruf: keine automatische Integration in Assistenz-
  antworten, keine Veroeffentlichung und kein Eingriff in fremde Kanaele.
- Eskalationsmuster bleiben AUFRUFER_ANGABEN; dieser Befehl ist kein NLP-
  Klassifikator und erkennt keine Sprache selbst.
- GATE != ENTSCHEIDUNG != AUTORISIERUNG != DURCHFUEHRUNG.
- VORSCHLAG != UMSCHREIBUNG != VEROEFFENTLICHUNG.
- KOMMUNIKATIONSQUALITAET != FRIEDENSWIRKUNG; reale Wirkung bleibt UNKNOWN.
- Baseline, Stichprobe und Zeitraum einer spaeteren Wirkungsmessung legt
  der Betreiber fest. Ein echter Hardware-/Produktivlauf bleibt #23/#101.
