# V91 WHO-GHO-Pilot: Erster echter externer Datendurchlauf (2026-11-29)

Bezug: Betreiber-Auftrag 29.11.2026 ("Messwerte egal Wirkung zaehlt, go -
jeder macht, was ihm moeglich und sinnvoll ist"). Dieser Pilot ersetzt
keine Sensor-Messung; er ist der erste ECHTE Datenzug des Projekts ueber
eine oeffentliche Primaerquelle mit voller Provenienz.

CLAIM != EVIDENCE gilt weiter: Der Katalogwert IST ein Claim der WHO
(Quelle, Zeitstempel und Validierungsgrenzen stehen im Record).

## Was ECHT passiert ist (belegbar)

- ABRUF: 29.11.2026 ~19:38 UTC, WHO-GHO-Open-Data-API
  `https://ghoapi.azureedge.net/api/WHOSIS_000001?$filter=SpatialDim eq 'DEU'`
  (Lebenserwartung bei Geburt, Deutschland; offener Abruf ohne Key,
  im Record ausgewiesen als abruf_ohne_key: true).
- ANTWORT: 72 Saetze (Jahrgaenge 2000-2023, Dimensionen SEX_BTSX /
  SEX_FMLE / SEX_MLE). Rohantwort liegt im Lauf dieses Pilots vor;
  der fuer Tests eingebettete Auszug ist ein begrenzter TEIL davon.
- TRANSFORMATION (deterministisch, BEWEISGRENZEN): juengster Jahrgang
  der Reihe Dim1 == SEX_BTSX (beide Geschlechter) -> 2023;
  NumericValue 81.0 (WHO-Anzeige "81 [80.2-81.8]");
  quelle_ts = TimeDimensionEnd "2023-12-31T00:00:00+01:00".
- AUFNAHME: controller/who_gho_bridge.poll_gho -> who_stats_adapter.
  poll_once -> measurement_ingest.validate_measurement -> HashChainLedger.
  Ergebnis: 1 Record, status VALID, wert 81.0, Einheit jahre,
  Grenzen [0, 120], Kette gueltig.
- LEDGER: docs/ledgers/who-gho-pilot-2026-11-29.jsonl (1 Record,
  verify_chain: chain_valid true, records_checked 1).

## Was NEU im Repository ist

- controller/who_gho_bridge.py: geschlossene Metrik->Indikator-Karte
  (lebenserwartung_jahre -> WHOSIS_000001), url_builder (ISO-3166-1-
  Alpha-3 fail-closed), transform_gho_response (SEX_BTSX, juengster
  TimeDim, TimeDimensionEnd als quelle_ts, Mehrregion-Mehrdeutigkeit
  und nicht-endliche Werte -> leere values -> ehrlicher UNKNOWN-Record),
  poll_gho (Delegation an who_stats_adapter.poll_once, REUSE, keine
  zweite Validierung), CLI --self-check / --poll (KEIN Daemon).
- tests/test_who_gho_bridge.py: 19 Tests, lokal 19/19, offline
  (echter GHO-Auszug als eingebettete Fixture, KEIN Netz).

## Ehrliche Grenzen (bindend)

- KATALOG != SENSOR, JAHRWERT != LIVE: 81.0 ist ein gerundeter,
  veroeffentlichter Katalogwert fuer den Jahrgang 2023, keine
  Echtzeitmessung und kein Sensordatensatz.
- EIN Wert, EIN Land, EIN Indikator: bewusst schmal (ein Ziel pro Werk);
  weitere Metriken (impfquote_anteil, gesundheitsausgaben_bip_anteil)
  brauchen je eigene Indikator-Mappings mit Wertebereichs-Nachweis.
- SEX_BTSX ist eine BEIDE-GESCHLECHTER-Konvention, keine Messauswahl.
- Der Pilot-Ledger in docs/ledgers/ ist eine DOKUMENTIERTE Kopie; der
  Betriebstab (cron auf dem Betreiber-Host) bleibt NUR_BETREIBER.
- IEA-Inbetriebnahme (API-Key + Lizenz) und FAO-Abruf bleiben offen;
  dieser Pilot aendert daran nichts (NO_DUPLICATE).
- Wirkung entsteht daraus NICHT automatisch: Katalogdaten sind Kontext,
  keine Einsparung (WIRKUNG AUSSEN != REGISTRIEREN INNEN).

## Reproduktion (Betreiber-Host)

```
python3 -m controller.who_gho_bridge --self-check
python3 -m controller.who_gho_bridge --poll lebenserwartung_jahre \
  --region DEU --ledger /pfad/zum/ledger.jsonl
```

## Taeglicher Datenzug 30.11.2026 (RESOURCE_DAILY, 02:00 UTC)

- DUPLIKAT-SCHUTZ GRIFF: Echter GHO-Abruf 30.11.2026 02:29 UTC
  lieferte 72 Saetze; juengster SEX_BTSX-Jahrgang unveraendert
  (lebenserwartung_jahre 81.0, TimeDim 2023, quelle_ts
  2023-12-31T00:00:00+01:00) -> KEIN neuer Ledger-Record, kein
  WHO-spezifischer Dateninhalt in diesem PR.
- BETRIEBSBUG GEFUNDEN UND GEFIXT: who_gho_bridge.url_builder erzeugte
  einen NICHT percent-encodeden OData-Filter ("...?$filter=SpatialDim
  eq 'DEU'"); urllib.request lehnt URLs mit Leerzeichen ab -> reale
  Betriebsabrufe ueber die Bridge scheiterten mit
  QUARANTINE/NICHT_GEPRUEFT (SCRIPTED != RUNNING; der 29.11.-Record
  war per curl-Injektion entstanden). Fix: Filter wird mit
  urllib.parse.quote(safe="") kodiert (Leerzeichen %20, Hochkommata
  %27; Form gegen Azure-GHO per echtem Abruf verifiziert). Zwei
  URL-Pins in tests/test_who_gho_bridge.py angepasst + 1 neuer Test
  (keine rohen Leerzeichen in der URL), 20/20 lokal gruen.
- KATALOG != SENSOR, JAHRWERT != LIVE bleiben unveraendert.
