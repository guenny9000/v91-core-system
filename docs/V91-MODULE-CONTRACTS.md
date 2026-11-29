# V91 Modulvertraege – Energie, Digital, Kreislauf (Issue #526)

Status dieses Dokuments: [IMPLEMENTIERT] – Code und Tests vorhanden; CI am
exakten Head gefordert. Keine reale Messung, kein Sensorzugang, keine
Betriebsberechtigung wird behauptet (SENSOR != ANGABE, WERT != MESSUNG).

## Ziel

Praefbare, schlanke Nachweisbloecke fuer die drei Betreiber-Module,
damit jedes Modul nach seinen TATSAECHLICHEN Faehigkeiten, Datenquellen
und Befugnissen beitraegt. Fehlende Daten bleiben UNKNOWN bzw.
NICHT VERFUEGBAR – niemals interpoliert oder als Realität ausgegeben.

## Kern: controller/module_contracts.py (15,9 kB, Akzeptanz < 64 kB)

`validiere_modul(daten, domaene, heute)` prueft fail-closed:

1. Einheitlicher Nachweisblock: module_id, ziel, systemgrenze, messung
   (groesse/einheit/definition/zeitraum), quelle (referenz, zeitstempel,
   methode, rohdaten, unsicherheit, grenzen), status, autorisierung
   (GETRENNT von Bewertung), baseline, ergebnis, nebenwirkungen,
   rollback (NOT_ALLOWED ist Stille, NOT_AVAILABLE ist erlaubt),
   naechste_pruefung (schritt, rolle, datum).
2. BELEGT ohne quelle.referenz wird verweigert (CLAIM != EVIDENCE).
3. Datum-Regel: naechste_pruefung.datum vor dem Prueftag ist ein
   BEFUND (ueberfaellig), kein stiller Auslauf.

### Domaenenpruefungen

- Energie: eta wird NACHGEWIESEN (eta ~ e_nutz/e_gesamt, Toleranz 0.01);
  e_gesamt <= 0 fail-closed; Vergleiche nur bei identischer Systemgrenze
  (GLEICHE GRENZE != GEGEBEN). eta > 1 wird NICHT pauschal verworfen
  (Waermepumpe), sondern nur auf Konsistenz geprueft (HEURISTIK != URTEIL).
- Digital/Betrieb: Fehlerquote verlangt Nenner >= 1; Verfuegbarkeit
  verlangt Zeitfenster; Betriebsansprueche (DAUERBETRIEB/WORM/PRODUKTIV)
  verlangen Laufzeit-Belege (HASH != MANIPULATIONSSCHUTZ, TEST != BETRIEB,
  DOKUMENTIERT != PRODUKTIV); recovery_zeit_min verlangt eine
  Protokoll-Referenz (Restore-Drill-Beleg, GEMESSEN != BEHAUPTET).
- Ressourcen & Kreislauf: wiederverwendungsquote in [0, 1]; ausschuss >= 0;
  Einsparungsbehauptungen verlangen verlagerungspruefung.geprueft = true
  MIT Ergebnis (KEINE EINSPARUNG AUS EINER TEILGRENZE; Rebound-Denkregel
  aus controller/rebound_verlagerung.py, ohne zweite Implementierung).

## Mapping auf vorhandene Vertraege (Akzeptanz 1, keine Parallelstruktur)

| Nachweisblock-Feld | Vorhandener Baustein (REUSE) |
|---|---|
| status | evidence_report.VALID_STATUSES (BELEGT/IN ARBEIT/VORSCHLAG/NICHT GEPRUEFT/UNKNOWN) + NICHT VERFUEGBAR |
| BELEGT-ohne-Evidenz-Gate | evidence_report._validate_item (gleiche Regel) |
| autorisierung | uas_record 113.0.0 authorization (AUFRUFER_ANGABE, SYNTAX_ERTEILT_KEINE_BERECHTIGUNG) |
| quelle/origin | uas_record 113.0.0 origin (actor, source, timestamp) |
| rollback | uas_record 113.0.0 rollback + RECOVERY_FIRST-Gate |
| nebenwirkungen/verlagerung | rebound_verlagerung (Denkregel, maschinenpruefbar dort) |
| messung/zeitfenster | measurement_core-Muster (Einheit, Grenze, Quelle, Kalibrierstatus) |

KEINE zweite UAS-, Evidence- oder Ledger-Schnittstelle; der Validator
prueft Form und Konsistenz von AUFRUFER_ANGABEN und misst nichts Reales.

## Verifikation

- `python3 controller/module_contracts.py --self-check` (SYNTHETIC_TEST_DATA).
- `tests/test_module_contracts.py`: 19 Tests; je Domaene gueltig,
  fehlend, veraltet (ueberfaellige Pruefung) und widerspruechlich
  (Akzeptanz 3); Fixtures sind SYNTHETIC_TEST_DATA und niemals reale
  Messung (Akzeptanz 4).
- CI 3/3 am exakten Head, bevor dieser Stand [GETESTET] heisst.

## Grenzen

- Keine automatische Aenderung an Energieanlagen, Fremdsystemen, Diensten
  oder Bestaenden (Issue #526 Nr. 6): der Validator bewertet nur.
- Energie-/Versorgungsdaten, reale Laufzeit, Sensoranbindung und
  Wiederherstellung gelten erst nach tatsaechlichen Quellen-/
  Betriebsnachweisen als verfuegbar (Nr. 5).
- Die drei Module sind Vertragsformate; Betrieb entsteht erst mit
  Sebastians realen Daten (DOCUMENTED != OPERATING).

HEURISTIK != WAHRHEIT; UNKNOWN != PASS; CLAIM != EVIDENCE; FORM != MESSUNG.
