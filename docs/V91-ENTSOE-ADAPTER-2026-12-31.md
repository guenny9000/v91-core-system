# V91 ENTSO-E-Adapter (2026-12-31)

Status: AUF MAIN, SCRIPTED. Umsetzung des Entwurfs C aus Issue #526
(Betreiber-Entscheidungsvorlage dort; dieser Adapter ist der
Energie-Modulvertrag-Baustein). CI-gruen am Merge-Head bedeutet NICHT
Produktionsbetrieb (CI_PASS != PRODUCTION, GEMERGT != WIRKUNG).

## Zweck

OPTIONALER Live-Ingest fuer ENTSO-E-Transparency-Platform-Daten
(Total Load A65, Erneuerbaren-Anteil aus Generation per Type A75)
in den HashChainLedger, nach dem Muster controller/iea_stats_adapter.py
(PR #536/#537, ADAPTER_PROTOCOL, REUSE statt Neubau).

## Mechanismus

- poll_once: EIN Abruf -> GENAU EIN Ledger-Record VALID oder
  NICHT_GEPRUEFT (wert null, NIEMALS 0-Ersatz, UNKNOWN != PASS).
- REUSE: measurement_ingest.validate_measurement bleibt alleinverbindlich
  fuer die Wertpruefung; controller/ledger.py fuer die Hash-Kette.
  KEINE zweite Prueflogik, KEIN Zweit-Ledger.
- Beweisgrenzen: total_last_mw 0..200000 MW; erneuerbar_anteil_
  erzeugung [0, 1]. Nicht-endliche Werte fail-closed NICHT_GEPRUEFT
  (Lektion PR #538).
- KEIN_NETZ_IM_MODULKERN: fetch/url_builder werden injiziert; Tests und
  Betrieb nutzen Stubs bzw. die reale Fetcher-Funktion real_fetch.
- Sicherheitstoken NUR aus env ENTSOE_API_KEY, wandert in den
  Authorization-Header, NIE in URLs; fehlt er -> NOT_CONFIGURED-
  UNKNOWN-Record (KEINE_SECRETS_IM_REPO).
- poll_batch SEQUENZIELL (REPRODUZIERBARKEIT > SCHNELLIGKEIT).
- Betriebsbruecke: Der Modulkern erhaelt Werte in EINER normalisierten
  Huelle {"values": {<metrik>: wert}, "as_of": <quell_ts>}; die
  Uebersetzung der nativen ENTSO-E-A65/A75-Antworten ist Teil des
  BETREIBER-Betriebsrezepts (ADAPTER_PROTOCOL.payload_huelle).

## Tests

tests/test_entsoe_adapter.py, 20 Tests, alles ohne Netz (Stub-Fetcher,
realer urlopen-Pfad bewusst ungetestet): VALID-Buchung, Grenzwert-
Verletzungen -> UNKNOWN, nicht-endliche Werte fail-closed,
NOT_CONFIGURED ohne Token, QUARANTINE bei Abruffehlern (3 Fehlabrufe
-> 3 UNKNOWN-Records), Kettenvaliditaet nach Mehrfach-Poll,
Namensraum-Trennung zu iea-stats, fail-closed bei unbekannter Metrik/
leerer Region/leerem Batch, Self-Check-CLI.

## Ehrliche Grenzen

- KEIN echter Abruf in diesem PR: kein Token, kein Timer, kein
  echter Lauf (SCRIPTED != RUNNING). Inbetriebnahme NUR Betreiber:
  Transparency-Platform-Token, OS-Timer, Lizenzpruefung je Nutzung
  (FREIGABE != BERECHTIGUNG Dritter).
- NETZDATEN != EIGENE_MESSUNG: abgerufene Werte sind Katalog-/Netz-
  Momentaufnahmen des Anbieters, kein Sensor vor Ort.
- Erneuerbaren-Anteil aus A75 ist eine ABLEITUNG aus Typsummen, die
  der Betreiber-Bruecke rechnet; der Adapter prueft nur die Grenzen.
- Wirkung (Einsparung, Autarkie) bleibt NICHT_GEPRUEFT (WIRKUNG
  AUSSEN != REGISTRIEREN INNEN).

## Verweise

- Issue #526 (Entwurf C), Muster controller/iea_stats_adapter.py
  (PR #536/#537), ADAPTER_PROTOCOL, Regel-#138-Archivzeile zu diesem
  PR.
