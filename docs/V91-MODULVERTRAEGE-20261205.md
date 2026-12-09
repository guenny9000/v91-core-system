# V91 Modulvertraege (Issue #526, Stand 05.12.2026)

Gegenstand: pruefbare Modulvertraege fuer die drei Arbeitsauftraege aus
Issue #526 (Energie, Digital/Betrieb, Kreislaufressourcen). Jeder
Vertrag ist maschinenpruefbar gegen Schema `v91.modulvertrag.v1`
(controller/modulvertrag.py, CLI: `python -m controller.modulvertrag
--check PFAD`, NUR LESSEND).

Grundsaetze (fail-closed, REUSE statt Neubau):

- VERTRAG == BEKRICKERTER VERWEIS != ZWEITE WAHRHEIT: Der Vertrag
  referenziert den kanonischen Aktions-/Uebergabevertrag
  `controller/uas_record.py` Schema 113.0.0 (Herkunft, Autorisierung,
  Risiko, Rollback, Lebensschutz). Der Loader prueft NUR die Referenz;
  echte UAS-Records werden allein durch `uas_record.batch_report`
  geprueft.
- Evidenz-Items folgen dem kanonischen Austauschformat
  `controller/evidence_report.py` (BELEGT ohne Evidenz-Referenz wird
  verweigert, UNKNOWN != PASS).
- Ohne Sensor-/Betreiberdaten bleibt eine Messgroesse NICHT_GEPRUEFT
  oder NICHT_VERFUEGBAR. Zahlenfelder sind im Vertrag unzulaessig
  (KEINE_FIKTIVEN_NACHWEISE); Messwerte gehoeren allein in den
  Messpfad (measurement_ingest -> pipeline -> store).
- Aktionen (Lastanpassung, Umschaltung, Abschaltung) sind
  BETREIBER_AUTORISIERT und getrennt vom Mess-/Bewertungsmodul
  (KLASSIFIKATION != EINGRIFF, Allowlist-Pflicht je Aktion).
- DOKUMENTIERT != IMPLEMENTIERT: Kein Modul ist hiermit in Betrieb
  genommen; SCRIPTED != RUNNING.

## Vertrag 1: Energie

```json
{
  "schema_version": "v91.modulvertrag.v1",
  "vertrag_id": "modul-vertrag-energie-20261205",
  "modul": "ENERGIE",
  "ziel": "Versorgungssicherheit und Wirkungsgrad",
  "messgroessen": [
    {
      "name": "e_gesamt_kwh",
      "einheit": "kWh",
      "quelle": "NICHT_VERFUEGBAR",
      "status": "NICHT_GEPRUEFT",
      "messgrenze": "Zaehler vor Ort (Issue #101 Alsfeld)",
      "kalibrierstatus": "NICHT_GEPRUEFT"
    },
    {
      "name": "e_nutz_kwh",
      "einheit": "kWh",
      "quelle": "NICHT_VERFUEGBAR",
      "status": "NICHT_GEPRUEFT",
      "messgrenze": "Zaehler vor Ort (Issue #101 Alsfeld)",
      "kalibrierstatus": "NICHT_GEPRUEFT"
    },
    {
      "name": "erneuerbar_anteil_erzeugung",
      "einheit": "anteil [0,1]",
      "quelle": "VERFUEGBAR",
      "status": "VERFUEGBAR",
      "messgrenze": "ANBIETERWERT != EIGENE MESSUNG (Energy-Charts/ENTSO-E, RESOURCE_DAILY)",
      "kalibrierstatus": "NICHT_GEPRUEFT"
    }
  ],
  "kennzahl": {
    "name": "eta",
    "formel": "E_nutz / E_gesamt",
    "vergleichsregel": "nur bei gleicher Systemgrenze und vergleichbaren Zeit-/Lastbedingungen"
  },
  "aktionen": "BETREIBER_AUTORISIERT",
  "uas_record": {
    "schema_version": "113.0.0",
    "action_ref": "uas://modulvertrag/energie-20261205"
  },
  "items": [
    {
      "claim": "Erneuerbar-Anteil der Erzeugung wird taeglich ueber RESOURCE_DAILY abgerufen und ins Ledger gestellt",
      "status": "BELEGT",
      "evidence": ["ledger::energy-charts-seq-12"],
      "note": "ANBIETERWERT != EIGENE MESSUNG"
    },
    {
      "claim": "eta ist mit lokalen Zaehlern messbar",
      "status": "NICHT GEPRÜFT",
      "evidence": [],
      "note": "Zaehlerdaten fehlen bis Betreiber-Messpfad #101"
    }
  ],
  "bekannte_grenzen": "KATALOG != SENSOR; Systemgrenze muss je Vergleich dokumentiert werden"
}
```

## Vertrag 2: Digital / Betrieb

```json
{
  "schema_version": "v91.modulvertrag.v1",
  "vertrag_id": "modul-vertrag-digital-20261205",
  "modul": "DIGITAL",
  "ziel": "Verfuegbarkeit, Integritaet und Wiederherstellbarkeit",
  "messgroessen": [
    {
      "name": "dienst_verfuegbarkeit_zeitfenster",
      "einheit": "verfuegbar/gesamt im genannten Zeitfenster",
      "quelle": "VERFUEGBAR",
      "status": "VERFUEGBAR",
      "messgrenze": "Zeitfenster muss explizit genannt werden (KEIN pauschaler Dauerbetriebs-Claim)",
      "kalibrierstatus": "NICHT_GEPRUEFT"
    },
    {
      "name": "fehlerquote_mit_nenner",
      "einheit": "fehler/gesamt",
      "quelle": "VERFUEGBAR",
      "status": "VERFUEGBAR",
      "messgrenze": "Nenner muss genannt werden (Workload-Nenner-Regel)",
      "kalibrierstatus": "NICHT_GEPRUEFT"
    },
    {
      "name": "gemessene_recovery_zeit",
      "einheit": "s",
      "quelle": "NICHT_VERFUEGBAR",
      "status": "NICHT_GEPRUEFT",
      "messgrenze": "Restore-Test auf echtem Host steht aus (Betreiber)",
      "kalibrierstatus": "NICHT_GEPRUEFT"
    }
  ],
  "kennzahl": {
    "name": "verfuegbarkeit",
    "formel": "verfuegbar / gesamt (im Zeitfenster)",
    "vergleichsregel": "nur bei identischem Zeitfenster und identischem Dienstumfang"
  },
  "aktionen": "BETREIBER_AUTORISIERT",
  "uas_record": {
    "schema_version": "113.0.0",
    "action_ref": "uas://modulvertrag/digital-20261205"
  },
  "items": [
    {
      "claim": "CI-Stand wird je Head am exakten Commit geprueft",
      "status": "BELEGT",
      "evidence": ["https://github.com/guenny9000/v91-core-system/actions"],
      "note": "CI_PASS != PRODUCTION"
    },
    {
      "claim": "Recovery-Zeit wurde gemessen",
      "status": "NICHT GEPRÜFT",
      "evidence": [],
      "note": "Restore-Drill auf echtem Host offen (DESIGN != DEPLOYED)"
    }
  ],
  "bekannte_grenzen": "CI-Evidenz ist Runner-Evidenz; WINDOWS != POSIX bleibt separat zu pruefen"
}
```

## Vertrag 3: Kreislaufressourcen

```json
{
  "schema_version": "v91.modulvertrag.v1",
  "vertrag_id": "modul-vertrag-kreislauf-20261205",
  "modul": "KREISLAUF",
  "ziel": "Kreislauffaehige Ressourcennutzung (Wasser, Material, Elektroschrott)",
  "messgroessen": [
    {
      "name": "zisternenstand_l",
      "einheit": "l",
      "quelle": "NICHT_VERFUEGBAR",
      "status": "NICHT_GEPRUEFT",
      "messgrenze": "Basisablesung Alsfeld (Operator-Schritt Teil D, Betreiber)",
      "kalibrierstatus": "NICHT_GEPRUEFT"
    },
    {
      "name": "material_wiederverwendung_kg",
      "einheit": "kg",
      "quelle": "NICHT_VERFUEGBAR",
      "status": "NICHT_GEPRUEFT",
      "messgrenze": "keine Waage/Buchung vor Ort",
      "kalibrierstatus": "NICHT_GEPRUEFT"
    },
    {
      "name": "e_schrott_recyclingquote",
      "einheit": "anteil [0,1]",
      "quelle": "VERFUEGBAR",
      "status": "VERFUEGBAR",
      "messgrenze": "EU-Batterieverordnung-Lagebild (Strukturdaten-Set auf main, keine Eigenmessung)",
      "kalibrierstatus": "NICHT_GEPRUEFT"
    }
  ],
  "kennzahl": {
    "name": "kreislaufquote",
    "formel": "wiederverwendete Menge / Gesamtmenge",
    "vergleichsregel": "nur bei gleicher Stoffgruppe und gleichem Erfassungszeitraum"
  },
  "aktionen": "BETREIBER_AUTORISIERT",
  "uas_record": {
    "schema_version": "113.0.0",
    "action_ref": "uas://modulvertrag/kreislauf-20261205"
  },
  "items": [
    {
      "claim": "Zisternenstand ist messbar, sobald der Betreiber die Basisablesung liefert",
      "status": "VORSCHLAG",
      "evidence": [],
      "note": "Operator-Schritt Teil D, WIRKUNG VOR AKTIVITAET"
    },
    {
      "claim": "Recyclingquote nach EU-Batterieverordnung wurde als Lagebild eingecheckt",
      "status": "BELEGT",
      "evidence": ["/docs/structure-reviews/eu-batterieverordnung-recycling-kreislauf-2026.json"],
      "note": "LAGEBILD != MESSUNG"
    }
  ],
  "bekannte_grenzen": "Lagebilder sind Strukturdaten, keine Betreiber-Messreihen"
}
```

## Evidenz-Aufloesung (08.12.2026, Abendlauf)

`ledger::`-Referenzen in BELEGT-Items sind ab sofort maschinell
aufloesbar (Issue #526: PUEFBARE Modulvertraege):

```
python -m controller.modulvertrag --evidenz VERTRAG_JSON [LEDGER_VERZ]
```

- NUR LESSEND, fail-closed, kein Netz, keine Provider-Dienste.
- Referenzform: `ledger::<ledger-name>-seq-<n>`; aufgeloest wird gegen
  die EINE Datei `<name>*.jsonl` im Ledger-Verzeichnis (Standard
  `docs/ledgers`). Kein Treffer, mehrere Treffer, kaputte Kette
  (verify_chain aus controller/ledger.py, REUSE) oder fehlende seq
  sind BELEG_LUECKE => Exit 1 (UNKNOWN != PASS, KEINE_STUMME_KORREKTUR).
- Erfolg: BELEGT_VERIFIZIERT. Das bedeutet ausschliesslich
  REFERENZ_VERIFIZIERT != CLAIM_WAHR: der Record existiert in einer
  verifizierten Kette; der inhaltliche Wahrheitsgehalt des Claims
  wird dadurch NICHT geprueft.
- URL-, Pfad-, SHA-256- und andere Referenzformate bleiben durch
  diesen Baustein NICHT_GEPRUEFT (KEIN_NETZ_IM_MODULKERN, kein
  zweiter Pfad-Kanon); sie sind keine Luecke, aber auch kein Nachweis.
- Items ohne Status BELEGT bleiben UNBERUEHRT (Bewertungssache des
  Kanons, nicht dieses Bausteins).
- Beispiel Bestand: `modulvertraege/energie.json` Referenz
  `ledger::energy-charts-seq-12` loest gegen
  `docs/ledgers/energy-charts-pilot-2026-11-29.jsonl` auf
  (erneuerbar_anteil_erzeugung, ANBIETERWERT != EIGENE MESSUNG).

## Betrieb

- Pruefung: `python -m controller.modulvertrag --check docs/V91-MODULVERTRAEGE-20261205.json`
  (sobald ein Vertrag als eigene JSON-Datei abgelegt wird; die Bloecke
  oben sind die Vertragstexte).
- Register-Pruefung (Haertung 06.12.2026, Vorbild IKR #743): wenn
  Vertraege als JSON-Dateien in EINEM Verzeichnis liegen, prueft
  `python -m controller.modulvertrag --check VERZEICHNIS` alle
  `*.json` und erzwingt fail-closed: globale `vertrag_id`-Eindeutigkeit
  (Duplikate auch in nicht benachbarten Dateien werden verweigert,
  KEINE_STUMME_KORREKTUR), jede Datei muss ein gueltiger Vertrag sein.
  Die Modul-Abdeckung (ENERGIE/DIGITAL/KREISLAUF, Issue #526) wird
  ehrlich gemeldet: fehlende Module sind NICHT_GEFUNDEN, KEIN Fehler,
  und werden nicht erfunden (KEINE_FIKTIVEN_NACHWEISE).
- Neue Vertragsversion = neue `vertrag_id` mit Datum, alte Vertraege
  bleiben nachvollziehbar (append-only-Denkweise, ISOLATE_NOT_DESTROY).
- Keine zweiten Ledger, keine zweite Statusschnittstelle
  (NO_DUPLICATE_SYSTEMS).

## Register-Evidenz-Gesamtpruefung (09.12.2026, Abendlauf)

- Ein Aufruf prueft das GESAMTE Register in einem NUR-LESENDEN Lauf:
  `python -m controller.modulvertrag --evidenz-register modulvertraege [LEDGER_VERZ]`
  (Standard LEDGER_VERZ=docs/ledgers; Exit 0 gueltig / 1 Luecke oder
  ungueltig / 2 Aufruffehler).
- Reihenfolge fail-closed: ZUERST Struktur, vertrag_id-Eindeutigkeit
  und Modul-Abdeckung (pruefe_register) - ist das Register ungueltig,
  wird KEINE Evidenz ausgewertet (kein halber Erfolg). Erst ein
  strukturell gueltiges Register wird je Datei auf Evidenz geprueft
  (pruefe_evidenz); jede BELEG_LUECKE macht den Gesamtaufruf False
  (fail-closed dominiert, KEINE_STUMME_KORREKTUR).
- REUSE statt Zweitbau: die Funktion ruft NUR pruefe_register und
  pruefe_evidenz auf; keine zweite Vertrags-, Ledger- oder
  Pfad-Schnittstelle (NO_DUPLICATE_SYSTEMS).
- Bericht: je Vertragsdatei vertrag_id, modul, ok und die vier
  Zaehlergebnisse (BELEGT_VERIFIZIERT / BELEG_LUECKE /
  NICHT_GEPRUEFT / UNBERUEHRT) plus Gesamtsummen und die
  Modul-Abdeckung. REFERENZ_VERIFIZIERT != CLAIM_WAHR und
  GESAMTLAUF != ENTSCHEIDUNG bleiben unveraendert: der Bericht
  zaehlt und prueft, er bewertet nicht und greift nie ein.
