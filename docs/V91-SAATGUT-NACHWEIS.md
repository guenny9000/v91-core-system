# V91 Saatgut-Nachweis (Issue #779, Baustein Saatgut)

Status: IMPLEMENTIERT ALS WERKZEUG (SCRIPTED != INSTALLIERT). Dieses
Modul verbindet keinen Sensor, wertet keine Charge ohne Betreiber-
Angabe und beweist keine reale Wirkung (WIRKUNG AUSSEN UNKNOWN,
GEMERGT != WIRKUNG).

## Zweck

Der fehlende Struktur-/Nachweisschritt zwischen dem fachlichen Rahmen
(docs/GARTEN_EDENDORF_REGIONAL_RESILIENCE.md Abschnitt 3.2) und der
Keimproben-Bewertung (controller/seed_inventory.py):

1. Keimfach-/Vermehrungs-Eintrag (ANZUCHT, STECKLING, JUNGPFLANZE,
   BAUMSCHULE) als BETREIBER_ANGABE mit Quelle + zeitzonen-bewusstem
   Datum.
2. Saatgut-Charge (batch_id, sorte, herkunft, lagerbedingungen,
   samenfest-Angabe) als BETREIBER_ANGABE.
3. Nachweisblock (Ziel, Messgroesse, Belegquelle, Status,
   Wiederherstellungspfad), gefuehrt als pruefbarer Modulvertrag im
   UAS-Schema 113.0.0 und als evidence_report.

## REUSE statt Neubau (NO_DUPLICATE_SYSTEMS)

- Keimprobe + Chargenbewertung: `controller/seed_inventory.py`
  (GerminationTest, evaluate_seed_batch; CLAIM != EVIDENCE bleibt dort).
- UAS-Vertrag: `controller/uas_record.py` (Schema 113.0.0, validate_record).
- Berichtsformat: `controller/evidence_report.py` (build/verify).
- Fachlicher Rahmen Saatgut/Wiederbegruenung: GARTEN_EDENDORF Abschnitt 3.2.
- KPI-Kontext: docs/V91-REGIONAL-RESILIENCE-MONITOR.md (KPI-Katalog).
- KEIN zweiter Validator, KEIN zweites Berichtsformat, KEINE zweite
  Keimstatistik.

## Vertrag (fail-closed)

1. Alle Strukturdaten sind BETREIBER_ANGABEN mit Pflichtfeld `quelle`
   und zeitzonen-bewusstem ISO-Datum (naive Angaben werden verworfen).
2. OHNE dokumentierte Keimprobe (seed_inventory.GerminationTest) bleibt
   die Keimrate `NICHT_GEPRUEFT` - KEIN erfundener Keimwert, NIEMALS
   0-Ersatz (UNKNOWN != PASS).
3. `BELEGT` nur mit gezaehlter Keimprobe (sample >= 20, gezaehlt,
   Datum + Bedingungen) UND samenfester Angabe; die behauptete Rate
   muss zur gezaehlten Probe passen (CLAIM != EVIDENCE, Pruefung in
   seed_inventory, Toleranz 0.01 Prozentpunkte).
4. Ungueltige Angaben (leere Quelle, unbekannte Vermehrungsart, bool
   als Zahl, kaputtes Datum) -> `SaatgutNachweisError`, kein Clampen,
   KEINE_STUMME_KORREKTUR.
5. NUR-LESEND/rechnend: kein Netz, kein Daemon, kein realer Eingriff
   (Dauerbetrieb = OS-Timer des Betreibers, nicht dieses Modul).

## Messplan (Operator, vor Ort)

| Messpunkt | Weg | Groesse | Wiederholung |
|---|---|---|---|
| Keimprobe je Charge | Keimschrank/Keimbeet, gezaehlt | sample >= 20, gekeimt, Datum, Bedingungen | je Charge + Erneuerungsdatum |
| Samenfestigkeit | Zuechterdokument / eigene Vermehrungshistorie | ja/nein (Angabe) | je Charge |
| Lagerbedingungen | Messung Lagerraum | Temperatur, Feuchte | laufend |
| Vermehrung (Keimfach) | Anzucht-Protokoll | Datum, Quelle, Art | je Vermehrung |

Mindest-Operator-Schritt fuer den ersten Wirkungseintrag (Teil D):
EINE dokumentierte Keimprobe (sample >= 20, gezaehlte Keimlinge,
Datum + Quelle) einer Charge in Alsfeld/Edendorf (Issue #101/#779).
Erst DANN wird `nachweis_block` von NICHT_GEPRUEFT zu BELEGT.

## CLI

`python3 controller/saatgut_nachweis.py --self-check`
(Werkzeugpruefung mit Fixture; `reale_keimprobe`, `reale_messreihe`
und `wirkung_aussen` bleiben NICHT_GEPRUEFT). Exit 0 bei Mechanismus-OK,
2 bei Fehlbedienung.

## Grenzen (ehrlich)

- Die Keimprobe ist ein Nachweis ueber die GEZAEHLTEN Werte, nicht ueber
  die Wahrheit der gesamten Charge (STICHPROBE != CHARGE).
- samenfest bleibt eine Betreiber-Angabe; das Modul kann Genetik
  nicht testen (ANGABE != BEWEIS).
- KEINE Ertragsprognose, KEINE Flaechenbilanz hier (das bleibt
  Abschnitt 3 des fachlichen Rahmens bzw. wasserrueckhalt_bilanz).
- SCRIPTED != RUNNING: kein Daemon, kein Timer in diesem Modul.
