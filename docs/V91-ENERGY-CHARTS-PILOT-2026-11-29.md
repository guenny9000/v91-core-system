# V91 Energy-Charts-Pilot: Echte deutsche 15-Minuten-Netzdaten (2026-11-29)

Bezug: Betreiber-Auftrag 29.11.2026 ("Messwerte egal Wirkung zaehlt, go -
jeder macht, was ihm moeglich und sinnvoll ist"). Dieser Pilot ersetzt
keine Sensor-Messung; er fuehrt ECHTE deutsche Stromnetz-Daten in das
V91-Ledger ein, und zwar im selben 15-Minuten-Raster wie das
Kernmesssystem (Last, Platte, Netzstrom-Anteil).

CLAIM != EVIDENCE gilt weiter: Die Werte sind ANBIETERWerte (Fraunhofer
ISE / Datenbasis ENTSO-E Transparency), keine eigene Messung von
V91-Sonden.

## Quelle und Lizenz

- API: `https://api.energy-charts.info/public_power` (Fraunhofer ISE,
  energiecharts; offener Abruf ohne Key, im Record ausgewiesen als
  abruf_ohne_key: true).
- Lizenz der Datenplattform: CC BY 4.0 (Namensnennung Fraunhofer ISE;
  Datenbasis: ENTSO-E Transparency Platform). Diese Datei nennt Quelle
  und Lizenztraeger vollstaendig; der Adapter nennt sie im Quelltext.
- ENDEPUNKT: GET /public_power, Parameter `country` (ISO-3166-1 Alpha-2,
  hier `de`) sowie `start` / `end` (ISO-8601, URL-encoded; Zeitfenster
  ist Pflicht, sonst 4xx).
- ANTWORTFORMAT: `{unix_seconds: [...], production_types: [{name,
  data: [...]}], deprecated: bool}`; Reihen zeigt `unix_seconds[i]` und
  `data[i]` gemeinsam an. GET /public_power liefert Erzeugung nach
  Typ, `Renewable share of generation` (Prozent) und `Load` (MW) in
  EINER Antwort.

## Was ECHT passiert ist (belegbar)

- ABRUF: 29.11.2026 ~19:52 UTC, Zeitfenster start = end - 24 h,
  end = Abrufzeitpunkt (beide ISO-8601, URL-encoded), Land `de`.
- LETZTER-SLOT-REGEL (deterministisch): ausgewertet wird der letzte
  Index, bei dem ALLE benoetigten Typreihen einen endlichen Wert
  haben; quelle_ts ist genau dieser Slot, keine Aggregation, keine
  Mittelung. Ergebnis: Slot 18:00:00 UTC.
- WERTE (Slot 18:00 UTC, 29.11.2026):
  - erneuerbar_anteil_erzeugung: 48.1 % -> wert 0.481
    (SKALA 0.01, Einheit anteil, Bereich [0, 1]); status VALID.
  - netzlast_mw: 63644.6 MW -> wert 63644.6 (Skala 1.0,
    Einheit MW, Bereich [0, 200000]); status VALID.
- AUFWAERTS-KETTENLOESUNG: poll_batch haengt beide Records an
  docs/ledgers/energy-charts-pilot-2026-11-29.jsonl; verify_chain:
  chain_valid true, records_checked 2, errors [].
- FAIL-CLOSED: fehlende / nicht-endliche Werte fuehren zu einem
  ehrlichen UNKNOWN-Record (wert null) statt einer Erdichtung.

## Was NEU im Repository ist

- controller/energy_charts_adapter.py: Adapter-Protokoll wie iea /
  who_stats / fao_stats (METRIC_SPECS, poll_once, poll_batch,
  url_builder mit Land-Validierung: exakt 2 ASCII-Buchstaben,
  lowercase; now/fetch injizierbar; CLI --self-check / --poll /
  --land / --ledger, Exit 0/1/3; KEIN Daemon).
- tests/test_energy_charts_adapter.py: 21 Tests, lokal 21/21, offline
  (kompakte ECHTE API-Antwortstruktur als eingebettete Fixture mit
  den originalen Typnamen; KEIN Netz im Test).
- docs/ledgers/energy-charts-pilot-2026-11-29.jsonl: 2 VALID-Records
  (echter Lauf, Hashkette geprueft).

## Ehrliche Grenzen (bindend)

- ANBIETERWERT != EIGENE MESSUNG: 48.1 % und 63644.6 MW stammen aus
  der oeffentlichen Erhebung des Anbieters, nicht von V91-Sonden vor
  Ort. Die Kernmetrik "Netzstrom-Anteil" der Anlagenmessung bleibt
  davon unberuehrt.
- 15-MIN-RASTER DES ANBIETERS: Der letzte verfuegbare Slot kann je
  nach Abrufzeit einige Minuten bis eine Viertelstunde zurueckliegen
  (hier: Abruf 19:52 UTC, Slot 18:00 UTC wegen Datenverfuegbarkeit
  der Typreihen am Slot-Ende).
- `Renewable share of generation` ist die Anbieterdefinition des
  Erneuerbaren-Anteils an der Erzeugung; sie kann von anderen
  Definitionen (z. B. Verbrauchsanteil) abweichen.
- EIN Land (de), ZWEI Metriken, EIN Lauf: Der Pilot zeigt den
  Datenzug; der Dauerbetrieb (cron 02:00 UTC) ist Betreiber-Host
  bzw. Scheduled Task, nicht dieser Adapter (KEIN Daemon).
- IEA- und FAO-Abruf bleiben weiter NUR_BETREIBER (API-Key); dieser
  Pilot aendert daran nichts (NO_DUPLICATE).
- Wirkung entsteht daraus NICHT automatisch: Netzdaten sind Kontext
  und Referenzwert, keine belegte Einsparung (WIRKUNG AUSSEN !=
  REGISTRIEREN INNEN).

## Reproduktion (Betreiber-Host)

```
python3 -m controller.energy_charts_adapter --self-check
python3 -m controller.energy_charts_adapter --poll erneuerbar_anteil_erzeugung --land de --ledger PFAD
python3 -m controller.energy_charts_adapter --poll netzlast_mw --land de --ledger PFAD
python3 -m controller.energy_charts_adapter --poll erneuerbar_anteil_erzeugung,netzlast_mw --land de --ledger docs/ledgers/energy-charts-pilot-2026-11-29.jsonl
```

Selbsttest ohne Netz: `python3 -m pytest tests/test_energy_charts_adapter.py -q`

## Taeglicher Datenzug 30.11.2026 (RESOURCE_DAILY, 02:00 UTC)

- ABRUF: 30.11.2026 02:29 UTC (Betreiber-Auftrag 29.11.2026, taeglicher
  Task), Zeitfenster start = 2026-11-29T02:00:00+00:00 bis
  2026-11-30T02:00:00+00:00, Land `de`, offen ohne Key.
- LETZTER-SLOT-REGEL: Slot 2026-11-30T00:45:00+00:00 (92 Slots im
  Fenster, API liefert bis 00:45 UTC).
- WERTE (geaendert gegenueber 29.11., daher neue Records):
  - erneuerbar_anteil_erzeugung: 38.3 % -> wert 0.383, status VALID.
  - netzlast_mw: 50986.7 MW, status VALID.
- LEDGER: 2 neue Records (seq 2 + 3) an
  docs/ledgers/energy-charts-pilot-2026-11-29.jsonl angehaengt;
  verify_chain: chain_valid true, records_checked 4, errors [].
- DUPLIKAT-SCHUTZ: Werte UND quelle_ts gegenueber dem letzten Record
  (29.11., Slot 18:00 UTC, 0.481 / 63644.6) veraendert -> neuer Record
  + dieser PR. UNVERAENDERT haette KEINEN Record erzeugt.
- ANBIETERWERT != EIGENE MESSUNG bleibt unveraendert; KEINE
  Einsparungs-Behauptung (WIRKUNG AUSSEN != REGISTRIEREN INNEN).
