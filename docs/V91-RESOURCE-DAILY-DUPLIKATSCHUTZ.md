# V91 RESOURCE_DAILY Duplikat-Schutz (Betreiber-Regel 4)

V91-SYSTEM-HEADER (AGATHON-SEALED v2.4): STATUS: ACTIVE | VERIFICATION:
REQUIRED (CLAIM != EVIDENCE). Axiom: Schöpfung dient dem Erhalt, der
Regeneration und der Zukunft.

## Anlass

Der Betreiber-Auftrag RESOURCE_DAILY (29.11.2026) verlangt: Vor jedem
neuen Ledger-Record wird das frisch abgerufene Ergebnis mit dem LETZTEN
Record derselben Metrik+Region im selben Ledger verglichen. Bei
UNVERAENDERTEM wert UND unveraendertem quelle_ts: KEIN neuer Record,
KEIN PR, nur Kurzmeldung 'unveraendert'. Bis zu diesem Baustein war
die Regel nur Lauf-Doktrin (vom ausfuehrenden Agenten per Hand
befolgt); `controller/resource_daily_guard.py` verriegelt sie als
deterministischen, NUR LESENDEN Code mit Tests.

## Mechanismus

- `letzter_record_je_metrik(ledger_pfad)`: liest die JSONL lesend,
  ruft vorher `controller/ledger.py verify_chain` auf (fail-closed:
  INVALID-Kette -> Exception, keine Entscheidung).
- `ist_duplikat(letzter, kandidat)`: True nur wenn status beidseitig
  nicht NICHT_GEPRUEFT UND wert UND quelle_ts EXAKT identisch
  (KEINE Toleranz, KEINE Rundung, KEINE_STUMME_KORREKTUR).
- `entscheide(ledger_pfad, kandidaten)`: je Kandidat ANHAENGEN oder
  UNVERAENDERT mit Begruendung. Der Guard schreibt NIE (NUR_LESER);
  der Append bleibt Alleinverbindlichkeit der Adapter plus
  `controller/ledger.py`.
- SEQUENZ IN EINEM BATCH (Haertung 07.12.2026): Betreiber-Regel 4
  gilt VOR JEDEM Append, also auch zwischen den Kandidaten EINES
  Aufrufs. Ein mit ANHAENGEN entschiedener Kandidat wird intern zum
  prospektiven letzten Record seiner (metrik, region); ein spaeterer
  Kandidat desselben Batches mit EXAKT identischem wert UND quelle_ts
  wird UNVERAENDERT entschieden. Vor der Haertung erhielten zwei
  identische Kandidaten im selben Batch BEIDE ANHAENGEN (gemessene
  In-Batch-Luecke). Die Pflege betrifft NUR die interne Vergleichsmappe
  des Aufrufs; NUR_LESER bleibt unberuehrt (Ledger-Datei unveraendert).
- CLI: `--self-check` (kein Netz, kein Ledger), `--check JSON --ledger
  PFAD` (Entscheidung, exit 0 auch bei UNVERAENDERT; 1 Eingabefehler,
  3 Ledgerfehler).

## Bewusste Entscheidungen (ehrlich)

- UNKNOWN-Records (wert null) werden NIE als Duplikat unterdrueckt:
  Jeder (fehlgeschlagene) ABRUF ist ein eigenes Ereignis und bleibt
  dokumentiert (Adapter-Vertrag: EIN ABRUF -> EIN Record);
  wert null ist kein Beweis fuer 'unveraendert' (UNKNOWN != PASS).
  Das gilt auch INNERHALB eines Batches: zwei UNKNOWN-Kandidaten
  bleiben beide ANHAENGEN (UNCHANGED).
- Ein VALID-Kandidat nach UNKNOWN-Vorrecord ist immer ANHAENGEN.
- Nur (metrik, region)-Paare im SELBEN Ledger zaehlen als Vorrecord.
- GUARD != MESSUNG: der Guard produziert keine Werte
  (ANBIETERWERT != EIGENE MESSUNG bleibt unberuehrt).

## Grenzen

- NUR LESER: kein Schreiben, kein Sperren, kein Loeschen
  (ISOLATE_NOT_DESTROY). Die In-Batch-Sequenzpflege ist NUR eine
  interne Vergleichsmappe, KEIN Schreiben.
- Vergleicht nur die LETZTEN Records je (metrik, region); Aenderungen
  mitten in der Historie sind kein Anhaenge-Kriterium (Kette bleibt
  Massstab).
- KEIN Daemon, KEIN Scheduler, KEIN Netz (SCRIPTED != RUNNING); der
  Betriebstab bleibt aussen beim Betreiber-Lauf RESOURCE_DAILY.

## Zuordnung

- Baustein: `controller/resource_daily_guard.py`
- Tests: `tests/test_resource_daily_guard.py` (nur tempfile und
  eigene Erzeugung, kein Netz)
- REUSE: `controller/ledger.py` (verify_chain, HashChainLedger bleibt
  alleinverbindlich fuer Kette und Append)
- Laufberichte: Issue #220; RESOURCE_DAILY-Lauf-Doctrin gemaess
  Betreiber-Auftrag vom 29.11.2026.
