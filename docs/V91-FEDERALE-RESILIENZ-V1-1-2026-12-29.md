# V91 Foederale Resilienz V1.1 - Implementierung und Testfall-Vorlage

Status: CODE + TESTS + SYNTHETISCHES BEISPIEL. CI- und Merge-Nachweis
siehe zugehoeriger PR. REALRUN und gesellschaftliche Wirkung: NICHT_GEPRUEFT.
Datum: 29.12.2026. Eigener Text ASCII-pure.

## 1. Ergebnis statt nur Vorlage

Die Betreiber-Vorlage "V91 - Foederale Resilienz V1.1" ist als offline
ausfuehrbares Audit umgesetzt:

- `controller/federale_resilienz_audit.py`: strikte Eingangsvalidierung,
  deterministische Ausfall- und Trennungssimulation, zwoelf Pruefungen,
  Odin-Warn-Datensaetze und CLI.
- `tests/test_federale_resilienz_audit.py`: positive, negative, Disput-,
  Common-Mode-, Datenschutz-, CLI- und Dokumentations-Tests.
- `examples/federale-resilienz-v1.1-synthetic.json`: direkt ausfuehrbares
  Beispiel, ausschliesslich SYNTHETIC_TEST_DATA.
- Dieses Dokument: Implementierungs-Mapping, Audit-Schema und ausfuehrliche
  Testfall-Vorlage mit Erwartungswerten.

Verbesserung gegenueber der Textvorlage: Die Beispiele CHK-01 bis CHK-06
werden nicht mehr hart auf PASS/WARN gesetzt. Ein PASS entsteht nur aus
einem erfuellten synthetischen Szenario UND formal unabhaengiger,
reproduzierbarer Evidenz nach dem vorhandenen Evidenzmodul. Fehlt etwas,
bleibt der Datensatz NICHT_GEPRUEFT. Widerstreitende Belege erzeugen
OPEN_DISPUTE. Die reale Wirkung ist auch bei lauter synthetischen PASS
ausdruecklich NICHT_GEPRUEFT.

## 2. REUSE und Abgrenzung

| Vorhandener Kanon | Weiterverwendung | Keine Doppelung |
|---|---|---|
| `controller/evidenz_integritaet_record.py` | Belegklassifikation, Unabhaengigkeit, Disput | Kein zweites Evidence-Gate |
| `controller/appeal_process.py` | Kanon fuer Beschwerde-/Review-Lebenszyklus | Keine zweite Fallverwaltung |
| `controller/finding_registry.py` | Kanon fuer Findings und Korrekturen | Kein zweites Finding-Ledger |
| `controller/resilience_simulation.py` | Kanon fuer Ressourcenverbraeuche | Keine zweite Ressourcenbilanz |
| `controller/ratatoskr.py` | Kanon fuer Informationszustaende/Fencing | Kein zweiter Ratatoskr |
| `controller/resilience_mesh.py` | Kanon fuer lokale Unit-Verifikation | Kein neuer Daemon oder Port |
| `controller/verbund_stufen_audit.py` | Kanon fuer Stufen A-E | Kein zweiter Stufenplan |

Neu ist nur die foederale Pruefebene aus der neuen Betreiber-Vorlage:
Gruppen, gemeinsame Abhaengigkeiten, Ausfall-/Trennungsszenarien,
zwoelf Pruefdatensaetze und datensparsame Odin-Warnungen.

## 3. Saeulen und Pruefkatalog

| ID | Name | Saeule | Erwartungswert fuer PASS |
|---|---|---|---|
| CHK-01 | Ausfallsicherheit | Resilienz | Nach dem Ausfall bleiben die Mindest-Gruppenzahl und alle Pflichtfaehigkeiten verfuegbar. |
| CHK-02 | Unabhaengigkeit | Eigenstaendigkeit | Keine zentrale Kontrolle, gemeinsame Abhaengigkeit oder Datenquellen-Monopolstellung. |
| CHK-03 | Faktenqualitaet | Mindestrahmen | Quellenverweise vorhanden und Belege unabhaengig reproduzierbar. |
| CHK-04 | Konfliktfaehigkeit | Konfliktloesung | Widerspruch, unabhaengige Vermittlung, Dokumentation, kein Zwang. |
| CHK-05 | Missbrauchsschutz | Mindestrahmen | Finanzierung sichtbar und Beleglage geklaert. |
| CHK-06 | Vielfalt | Querschnitt | Kleine Initiativen sind voll beteiligt und nicht verdraengt. |
| CHK-07 | Lokale Arbeitsfaehigkeit | Resilienz | Jede betriebsbereite Restgruppe kann `local_work` selbst ausfuehren. |
| CHK-08 | Wiederherstellung | Resilienz | Backup vorhanden und Restore getestet; UNKNOWN bleibt offen. |
| CHK-09 | Offene Schnittstellen | Lose Koordination | Alle Gruppen nutzen eine deklariert offene Schnittstelle. |
| CHK-10 | Unabhaengige Datenquellen | Eigenstaendigkeit | Mindestens zwei Quelleninhaber je Gruppe, kein Gesamtmonopol. |
| CHK-11 | Geregelte Trennung | Konfliktloesung | Trennung geregelt und Restnetz im Szenario arbeitsfaehig. |
| CHK-12 | Warn- und Datenschutz | Querschnitt | Nur Organisationsebene, Zweckbindung, Mensch-prueft, keine Profile/Massnahmen. |

Zusaetzlich zu den urspruenglichen sechs Pruefungen decken CHK-07 bis
CHK-12 die im Text genannten Technik- und Weltenbaum-Anforderungen ab.

## 4. Maschinenlesbares Audit-Schema

Jede Pruefung und jede Warnung ist ein eigener JSON-Datensatz.

| Feld | Bedeutung |
|---|---|
| `id` | Stabile ID, zum Beispiel CHK-01 oder ODIN-POWER-001. |
| `record_type` | PRUEFUNG oder WARNUNG. |
| `pillar` | Eine der fuenf Saeulen oder QUERSCHNITT. |
| `name` / `warning_type` | Menschenlesbarer Pruef- oder Warntyp. |
| `criterion` / `expected` | Nachpruefbarer Erwartungswert. |
| `observed` | Tatsaechlich aus dem Eingang berechneter Befund. |
| `evidence_type` | UNABHAENGIGE_REPRODUZIERBARE_EVIDENZ. |
| `evidence_status` | PASS, OPEN_DISPUTE oder NICHT_GEPRUEFT. |
| `evidence` | Reduzierte Klassifikation ohne zusaetzliche Personendaten. |
| `verification_mode` | SYNTHETIC_SIMULATION_PLUS_EVIDENCE oder OPERATOR_CLAIMS_PLUS_EVIDENCE. |
| `technical_status` | Ergebnis der Szenariologik, nur bei Pruefungen. |
| `status` | Kombinierter Status nach der unten stehenden Precedence. |
| `status_scope` | Immer NUR_SZENARIO_UND_BELEGSTRUKTUR. |
| `real_world_effect` | Immer NICHT_GEPRUEFT. |
| `action` | Bei Warnungen nur menschliche Pruefung, nie automatische Massnahme. |
| `limits` | Verbindliche Nicht-Behauptungsregeln. |

Statusprecedence je Pruefung:

```text
FAIL > OPEN_DISPUTE > WARN > NICHT_GEPRUEFT > PASS
```

Ein technisches FAIL kann durch Belege nicht ueberschrieben werden.
Ein Disput wird nicht automatisch zugunsten einer Seite aufgeloest.
Nur VERIFIZIERT aus `evidenz_integritaet_record` ist pass-faehig;
BEHAUPTET, BEOBACHTET, UNBEKANNT und STRITTIG sind es nicht.

## 5. Odin-Warnsignale mit Schutzgrenze

| ID | Ausloeser | Statuslogik | Verbotene Kurzschlussfolge |
|---|---|---|---|
| ODIN-POWER-001 | Zentrale Entscheidungskontrolle, gemeinsame Dependency oder Datenmonopol | WARN, bei Disput OPEN_DISPUTE | Keine automatische Isolierung oder Sperrung. |
| ODIN-EXCLUSION-001 | Kleine Initiative nur LIMITED oder EXCLUDED | WARN, bei Disput OPEN_DISPUTE | Keine automatische Ausgrenzung oder Bewertung von Personen. |
| ODIN-FUNDING-001 | Finanzierung nicht PUBLIC oder Beleglage nicht PASS | WARN, OPEN_DISPUTE oder NICHT_GEPRUEFT | Fehlende Daten bedeuten nicht "verborgene Finanzierung" und keine Schuld. |

Odin verarbeitet im Modul nur Organisations-IDs und Strukturmerkmale.
Personenprofile, Diagnosen, Verhaltensinferenzen und automatische
Massnahmen sind durch CHK-12 und negative Tests gesperrt. Eine Warnung
ist ein Pruefauftrag an Menschen, kein Urteil.

## 6. Weltenbaum-Ebene als technische Zuordnung

| Weltenbaum-Element | Umsetzung |
|---|---|
| Wurzeln | Mindestrahmen: Menschenwuerde, Gewaltfreiheit, Transparenz, nachpruefbare Aussagen. |
| Stamm | Die fuenf Saeulen und das gemeinsame Audit-Schema. |
| Aeste | Eigenstaendige Gruppen mit eigenen Entscheidern, Faehigkeiten und Quellen. |
| Blaetter | Einzelne Forderungen als pruefbare CHK-/Evidenz-Datensaetze, nicht als Wahrheitsautomat. |
| Ratatoskr | Vorhandener Informations- und Fencing-Kanon bleibt unveraendert. |
| Odin | Nur strukturelle Warn-Datensaetze mit Mensch-prueft und Datenschutz. |
| AGATHON | CHK-04, CHK-06 und CHK-12 sowie die Nicht-Behauptungsgrenzen. |

## 7. Tatsaechliches Ergebnis des mitgelieferten Synthetic-Beispiels

Ausfuehrung:

```bash
python controller/federale_resilienz_audit.py \
  --scenario examples/federale-resilienz-v1.1-synthetic.json \
  --output /tmp/federale-resilienz-report.json
```

Das Beispiel enthaelt eine gemeinsame, nicht ausgefallene Dependency,
zwei widerstreitende Finanzbelege und einen nicht getesteten Restore.
Alle Quellen und Pruefer sind synthetisch. Ergebnis des deterministischen
Laufs:

| ID | Technischer Befund | Evidenz | Status |
|---|---|---|---|
| CHK-01 | PASS | PASS | PASS |
| CHK-02 | WARN | PASS | WARN |
| CHK-03 | PASS | PASS | PASS |
| CHK-04 | PASS | PASS | PASS |
| CHK-05 | PASS | OPEN_DISPUTE | OPEN_DISPUTE |
| CHK-06 | PASS | PASS | PASS |
| CHK-07 | PASS | PASS | PASS |
| CHK-08 | NICHT_GEPRUEFT | PASS | NICHT_GEPRUEFT |
| CHK-09 | PASS | PASS | PASS |
| CHK-10 | PASS | PASS | PASS |
| CHK-11 | PASS | PASS | PASS |
| CHK-12 | PASS | PASS | PASS |

Summe: 9 PASS, 1 WARN, 1 OPEN_DISPUTE, 1 NICHT_GEPRUEFT, 0 FAIL.
Warnungen: ODIN-POWER-001 = WARN, ODIN-FUNDING-001 = OPEN_DISPUTE.
Gesamtstatus: OPEN_DISPUTE. Reale Wirkung: NICHT_GEPRUEFT.
CLI-Exit ist hier absichtlich 1, weil das Beispiel offene Punkte zeigt.

## 8. Ausfuehrliche Testfall-Vorlage mit Erwartungswerten

Die folgende Vorlage ist durch `tests/test_federale_resilienz_audit.py`
ausfuehrbar hinterlegt. Neue Tests muessen zuerst den negativen Fall
reproduzieren und danach die Ursache beheben, nicht den Erwartungswert
nachtraeglich schoen rechnen.

| Testfall | Szenario | Erwartungswert | Nachweis |
|---|---|---|---|
| TC-01 | Drei unabhaengige Gruppen, G-B faellt aus, verifizierte Synthetic-Belege | CHK-01 bis CHK-12 PASS; Gesamt PASS_STRUCTURAL_ONLY | Handrechnung: G-A und G-C bleiben, zwei Gruppen, alle Pflichtfaehigkeiten. |
| TC-02 | Gleicher Eingang zweimal | Byte-gleicher JSON-Befund, Eingang unveraendert | Determinismus- und Mutationstest. |
| TC-03 | CHK-01 ohne Beleg | Technisch PASS, insgesamt NICHT_GEPRUEFT | UNKNOWN != PASS. |
| TC-04 | Pruefer == Quelle | BEOBACHTET, insgesamt NICHT_GEPRUEFT | Keine Selbstverifikation. |
| TC-05 | Eingabe enthaelt status=PASS | Eingang fail-closed abgelehnt | Kein handgesetztes PASS. |
| TC-06 | Gleiche Quelle+Locator, unterschiedliche Ergebnisse | OPEN_DISPUTE, keine automatische Wahrheitsentscheidung | Disput-Test. |
| TC-07 | Technischer Totalausfall trotz formal gueltiger Belege | FAIL | Evidenz ueberschreibt keinen technischen Befund. |
| TC-08 | Alle Gruppen teilen central-auth, diese Dependency faellt aus | CHK-01/07 FAIL, CHK-02 WARN, keine operativen Gruppen | Common-Mode-Test. |
| TC-09 | Alle Entscheider identisch | CHK-02 WARN und ODIN-POWER-001 | Machtkonzentration nur als Warn-Datensatz. |
| TC-10 | Kleine Initiative EXCLUDED | CHK-06 FAIL und ODIN-EXCLUSION-001 | Diversity nicht nur als Etikett. |
| TC-11 | Finanzierung UNKNOWN | CHK-05 und Warnung NICHT_GEPRUEFT, keine Schuldbehauptung | Fehlende Daten != verborgener Finanzierung. |
| TC-12 | Restore UNKNOWN | CHK-08 NICHT_GEPRUEFT | Keine Restore-Fiktion. |
| TC-13 | Backup false | CHK-08 FAIL | Negativkontrolle zu TC-12. |
| TC-14 | Trennungsszenario fehlt | CHK-11 NICHT_GEPRUEFT | Fehlende Pruefung bleibt sichtbar. |
| TC-15 | Trennung aller Gruppen | CHK-11 FAIL | Trennung darf nicht als Erfolg schoen gerechnet werden. |
| TC-16 | Proprietaere Schnittstelle | CHK-09 FAIL | Offene Schnittstellen technisch geprueft. |
| TC-17 | Alle Datenquellen beim selben Inhaber | CHK-02 und CHK-10 WARN | Quellenmonopol erkannt. |
| TC-18 | Odin mit Personenprofilen oder automatischen Massnahmen | CHK-12 FAIL | Datenschutz und Schutzgrenze fail-closed. |
| TC-19 | Unbekannte Gruppe, Quelle, Dependency, CHK-ID oder zusaetzliches Statusfeld | FederaleResilienzError, CLI-Exit 2 | Strikte Eingangskontrolle. |
| TC-20 | Mitgeliefertes Synthetic-Beispiel | 9 PASS, 1 WARN, 1 OPEN_DISPUTE, 1 NICHT_GEPRUEFT | Beispiel- und CLI-Test. |

Vorlage fuer weitere reale Prueffaelle:

```text
Testfall-ID:
Szenario-ID und Data-Class:
Ausgangsbaseline mit Quelle und Datum:
Gruppen und unabhaengige Entscheider:
Ausgefallene Gruppen / Shared Dependencies:
Pflichtfaehigkeiten und Mindest-Gruppenzahl:
Erwartungswert je CHK-ID:
Tatsaechlicher Messwert je CHK-ID:
Evidenz-Locator und unabhaengige pruefende Stelle:
Abweichung und Korrekturmassnahme:
Wiederholungsmessung:
Reale Wirkung: NICHT_GEPRUEFT bis unabhaengig gemessen
```

## 9. Umsetzungs-Mapping der fuenf Implementierungsschritte

1. Saeulen definieren: `groups[].group_id`, `decision_owner`,
   `capabilities`, CHK-02 und CHK-06.
2. Mindestrahmen festlegen: CHK-03, CHK-05 und CHK-12; keine
   Selbstbehauptung als Evidence.
3. Lose Koordination: `open_interfaces`, Datenquellenregister, CHK-09
   und CHK-10; kein neuer Transport oder Daemon.
4. Konfliktloesung: CHK-04 und CHK-11; echte Appeals bleiben im
   vorhandenen `appeal_process`, Trennung wird als Szenario gerechnet.
5. Resilienz sichern: CHK-01, CHK-07 und CHK-08 mit Ausfall-, Common-Mode-
   und Restore-Zustaenden. Messbare reale Wirkung bleibt offen.

## 10. CLI und Exit-Codes

```text
0 = PASS_STRUCTURAL_ONLY, weiterhin keine Reale-Wirkung-Freigabe
1 = WARN, FAIL, OPEN_DISPUTE oder NICHT_GEPRUEFT vorhanden
2 = JSON-, Schema- oder Evidenz-Eingabefehler
```

`--output` schreibt nur eine ausdruecklich angegebene lokale JSON-Datei.
Das Modul selbst macht keine Netzaufrufe, startet keine Prozesse und
veraendert keine Gruppen, Finanzierung, Infrastruktur oder Fremdsysteme.

## 11. Nachweisblock und offene reale Arbeit

- Ziel: foederale Ausfaelle und Machtkonzentration frueh sichtbar machen.
- Messgroessen: Anzahl und Status der CHK-/Warn-Datensaetze, operative
  Restgruppen, fehlende Faehigkeiten, Quelleninhaber je Gruppe.
- Belegquelle: deterministische Unittests und das Synthetic-Beispiel.
- Status: lokale Code-/Teststruktur; CI und Merge werden separat am
  exakten Head nachgewiesen. Kein Produktionsnachweis.
- Wiederherstellungspfad: kein Bestand wird veraendert; neuer PR kann
  verworfen werden, vorhandene Kanon-Module bleiben unveraendert.

Offen fuer echte Nutzung: reale Gruppen und Entscheider benennen,
Baseline vor der Aenderung messen, unabhaengige Pruefung organisieren,
Finanzbelege klaeren, Restore auf echter Hardware ueben, zwei getrennte
Knoten testen und gesellschaftliche Wirkung ueber einen festgelegten
Zeitraum messen. Das sind Betreiber-/Gemeinschaftsaufgaben, keine
automatisch abgeleiteten Rechte.

MAX-BEST-Einordnung: technische Entwicklung IN ENTWICKLUNG; synthetische
Regelpruefung BELEGT, reale Netzwerk-, Finanz- und Gesellschaftswirkung
NICHT_GEPRUEFT. SIMULATION != REALRUN. DOKUMENTIERT != IMPLEMENTIERT.
CI_PASS != PRODUCTION. GEMERGT != WIRKUNG.
