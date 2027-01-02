# V91 / MAX-BEST: Modulvertrag-Export v91.module_contract_export.v1 (Issue #526-Rest)

Version 1.0 | 02.01.2027 | Morgen-Steward-Lauf (Vibe, autonom innerhalb
der Schutz- und Freigabegrenzen; Zukunftsauftrag vom 01.01.2027).

STATUS: EXPORT == FORM != MESSUNG. Dieser Block ERGAENZT den
Bestandsvalidator controller/module_contracts.py (Issue #526, main)
und ersetzt ihn nicht (NO_DUPLICATE_SYSTEMS). Er exportiert
nachweislich GUELTIGE Nachweisbloecke als maschinenpruefbaren
Uebergabevertrag:

- export_modul_record(): UAS-113-Datensatz, Stufe HYPOTHESIS
  (controller/uas_record.py), nur-lese, kein authorization-Feld,
  kein Aktor, ci UNKNOWN ehrlich.
- export_modul_evidence_report(): EvidenceReport v1
  (controller/evidence_report.py), subject
  module_contracts_export:<module_id>; Status-REUSE aus der
  EvidenceReport-Taxonomie; NICHT VERFUEGBAR wird ehrlich als
  UNKNOWN gemeldet, nie erfunden.

## 1. Fail-closed-Regeln

- Wer validiere_modul/validiere_nachweisblock nicht besteht, wird
  NICHT exportiert (Befund-Liste im Fehler).
- BELEGT uebernimmt quelle.referenz als Evidenz in den Record;
  jeder nicht-belegte Status erzeugt einen Pflicht-unknown-Eintrag
  (KEIN_BELEG_BLEIBT_UNBELEGT).
- Jeder erzeugte Record wird gegen den echten uas_record-Validator
  geprueft; nicht-konforme Ausgaben werden verweigert.
- Nur Stufe HYPOTHESIS: keine Ausfuehrung, keine Autorisierung
  (DETECTION != AUTHORIZATION, Allowlist je Aktion bleibt Pflicht).

## 2. Bedienung

    python3 controller/module_contract_export.py --self-check

exit 0 = Mechanismus geprueft, exit 2 = Fehler. Der Exit-Code sagt
nichts ueber die Realitaet aus; reale_messung bleibt immer
NICHT_GEPRUEFT (SYNTHETIC_TEST_DATA != MESSUNG).

## 3. Prozessnotiz (ehrlich)

Der erste Entwurf dieses Laufs (PR #924) wollte Issue #526 unter dem
bereits belegten Pfad controller/module_contracts.py NEU bauen und
waere damit ueber den gruenen Bestand gestossen. PR #924 wurde
bewusst NICHT gemergt und mit Begruendung geschlossen; dieser Block
ist die korrekte Ergaenzung. Lehre: LOOKUP_VOR_BAU gilt auch fuer
den Zieldateinamen.

## 4. Offene Punkte (ehrlich)

- Keine echte Datenquelle verbunden: alle Exporte bleiben
  NICHT GEPRUEFT (Betreiber: #101 Alsfeld-Messpfad, 2. Hardware #103).
- Ein eventuell freigegebener Ledger-Anhang des Exports ist ein
  eigener, freigabepflichtiger Schritt.
