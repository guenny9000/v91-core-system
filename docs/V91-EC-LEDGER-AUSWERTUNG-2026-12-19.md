# V91 EC-Ledger-Auswertung 2026-12-19 (Ist-Aufnahme, Fenster seq 0..43)

Status: AUSGEWERTET (CALCULATED aus dem verifizierten Bestand). Dieses
Dokument beschreibt den VORHANDENEN Datenbestand; es behauptet keine
Wirkung, keine Vorhersage und keine eigene Messung.

## Zweck und Einordnung

- Betreiberauftrag 19.12.2026 (Issue #592, Kommentar 2026-12-19T22:23Z):
  Ausfuehrung innerhalb vorhandener Berechtigungen; Baselines nur bei
  verfuegbaren realen Daten; UNKNOWN bleibt UNKNOWN. Diese Auswertung
  macht den verfuegbaren realen Datenbestand sichtbar und reproduzierbar.
- Werkzeug: controller/energy_charts_auswertung.py (NEU, nur-lesend,
  fail-closed). Befehl am Repo-Bestand:
  `python3 -m controller.energy_charts_auswertung --ledger docs/ledgers/energy-charts-pilot-2026-11-29.jsonl --bis-seq 43`
- Fenster: seq 0..43, Stand 19.12.2026 (LETZTER ingestierter Slot
  2026-12-19T01:00:00+00:00, PR #849). Das Fenster ist FEST: spaetere
  RESOURCE_DAILY-Appends veraendern diese Tabelle nicht; fuer den
  aktuellen Bestand das Fenster weglassen oder neu setzen.
- Verifikation: Hash-Kette 44/44 chain_valid (verify_chain, REUSE
  controller/ledger.py) vor jeder Zahl; Kaputte Zeile oder ungueltige
  Kette = AUSWERTUNG_VERWEIGERT, keine Teilzahl.

## Gemessener Bestand (Fenster seq 0..43, 44 Records)

Quelle je Record: energy-charts (Datenbasis ENTSO-E Transparency, Lizenz
CC BY 4.0 Fraunhofer ISE). Bewertung: ANBIETERWERT. Verarbeitung:
CALCULATED. Keine Imputation: nur Records mit status VALID fliessen in
die Kennzahlen ein; NICHT_GEPRUEFT-Records werden gezaehlt und
ausgewiesen, niemals ersetzt.

### erneuerbar_anteil_erzeugung (anteil, Region de)

| Kennzahl | Wert |
|---|---|
| Records im Fenster | 22 |
| davon VALID | 19 |
| davon NICHT_GEPRUEFT (Quarantine, Quelle lieferte None) | 3 (seq 4, 18, 20) |
| Minimum | 0.184 (2026-12-06) |
| Maximum | 0.718 (2026-12-17) |
| Median | 0.481 |
| Mittelwert | 0.4663 |
| Erster Quelle-Zeitpunkt | 2026-11-29T18:00:00+00:00 |
| Letzter Quelle-Zeitpunkt | 2026-12-19T01:00:00+00:00 |
| seq-Bereich | 0..42 |

### netzlast_mw (MW, Region de)

| Kennzahl | Wert |
|---|---|
| Records im Fenster | 22 |
| davon VALID | 22 |
| davon NICHT_GEPRUEFT | 0 |
| Minimum | 46526.3 (2026-12-19T01:00Z) |
| Maximum | 63644.6 (2026-11-29T18:00Z) |
| Median | 51970.35 |
| Mittelwert | 51801.3818 |
| Erster Quelle-Zeitpunkt | 2026-11-29T18:00:00+00:00 |
| Letzter Quelle-Zeitpunkt | 2026-12-19T01:00:00+00:00 |
| seq-Bereich | 1..43 |

## Ehrliche Grenzen (NICHT_VERHANDELBAR)

- ANBIETERWERT != EIGENE MESSUNG: Kein Sensor vor Ort; alle Werte sind
  Anbieterwerte der oeffentlichen energy-charts-API (ohne Key).
- RECORD == LETZTER SLOT je Abruf: Der RESOURCE_DAILY nimmt je Lauf EINEN
  Letztstand auf. Die Auswahl der Abrufzeitpunkte (~02:00-03:00 UTC)
  praegt die Verteilung; Median/Mittelwert sind KEIN Lastgang-Profil,
  keine Repraesentativmessung und kein Jahreswert.
- AUSWERTUNG != VORHERSAGE, VERGANGENHEIT != ZUKUNFT.
- KEINE_IMPUTATION: Die 3 NICHT_GEPRUEFT-Slots (Quelle lieferte None)
  bleiben Luecken; keine Schluesselfunktion ergaenzt sie.
- WIRKUNG AUSSEN: UNKNOWN. Diese Auswertung reduziert, speichert oder
  schaltet nichts; sie ersetzt keine Vorher-/Nachher-Messung und keine
  Baseline im Sinne von controller/baseline_register.py (dort gelten
  die Gates von impact.py fuer echte Messreihen).
- SCRIPTED != RUNNING: Das Werkzeug ist kein Daemon; der Betrieb bleibt
  dem RESOURCE_DAILY-Rhythmus (Betreiber-Dauerauftrag 29.11.2026)
  ueberlassen.

## Abgrenzung (NO_DUPLICATE_SYSTEMS)

- controller/ledger.py: ALLEINVERBINDLICH fuer Ketten-Verifikation und
  Schreiben; die Auswertung ruft nur verify_chain auf und schreibt nie.
- controller/energy_charts_adapter.py: ALLEINVERBINDLICH fuer Abruf und
  Append.
- controller/energy_ledger_export.py: ALLEINVERBINDLICH fuer den
  CSV-Export ins impact.py-Format (Gueltigkeits-Bewertung bleibt dort).
- controller/baseline_register.py: ALLEINVERBINDLICH fuer
  Vorher-/Nachher-Registrierung echter Messreihen.
- Diese Auswertung ist eine NEUE, additive Beschreibungsschicht: keine
  zweite Impact-Definition, keine zweite Status-Schnittstelle.

## Verriegelung

tests/test_energy_charts_auswertung.py pinnen die Tabellenwerte gegen das
ECHTE Repository-Ledger (Fenster bis_seq=43) sowie die fail-closed-Pfade
(kaputte Kette, malformed Zeile, fehlende Datei, bis-seq-Validierung,
unendliche Werte, Nur-NICHT_GEPRUEFT) und CLI-Exitcodes 0/1/2.
