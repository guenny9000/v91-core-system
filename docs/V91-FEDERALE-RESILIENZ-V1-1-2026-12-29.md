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
- `tests/test_federale_resilienz_audit.py`: 55 Tests mit Positiv-, Negativ-,
  Disput-, Common-Mode-, Mandats-, Datenschutz-, CLI- und Dokumentationsfaellen.
- `examples/federale-resilienz-v1.1-synthetic.json`: direkt ausfuehrbares
  Beispiel, ausschliesslich SYNTHETIC_TEST_DATA.
- Dieses Dokument: Implementierungs-Mapping, YAML-Abgleich, Audit-Schema und
  ausfuehrliche Testfall-Vorlage TC-01 bis TC-30 mit Erwartungswerten.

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
| `controller/einfluss_transparenz_gate.py` | Kanon fuer reale Einfluss- und Finanztransparenz | Nur Szenario-Inhaber, kein zweites Finanzgate |
| `controller/interessenkonflikt_register.py` | Kanon fuer reale Mandats- und Konfliktdokumentation | Nur Szenario-Claims, kein zweites Mandatsregister |

Neu ist nur die foederale Pruefebene aus der neuen Betreiber-Vorlage:
Gruppen, gemeinsame Abhaengigkeiten, Ausfall-/Trennungsszenarien,
zwoelf Pruefdatensaetze und datensparsame Odin-Warnungen.

## 3. Saeulen und Pruefkatalog

| Kanon-ID | Name | YAML-ID | Saeule | Erwartungswert fuer PASS |
|---|---|---|---|---|
| CHK-01 | Ausfallsicherheit | CHK-01 | Resilienz | Nach dem Ausfall bleiben Mindest-Gruppenzahl und Pflichtfaehigkeiten verfuegbar. |
| CHK-02 | Unabhaengigkeit | CHK-02 | Eigenstaendigkeit | Keine zentrale Kontrolle, gemeinsame Finanzierung/Infrastruktur oder Datenmonopolstellung. |
| CHK-03 | Faktenqualitaet | CHK-03 | Mindestrahmen | Quellenverweise vorhanden und Belege unabhaengig reproduzierbar. |
| CHK-04 | Konfliktfaehigkeit | CHK-04 | Konfliktloesung | Widerspruch, unabhaengige Vermittlung, Dokumentation, kein Zwang. |
| CHK-05 | Missbrauchsschutz | kein YAML-CHK, Zusatz | Mindestrahmen | Finanzierung sichtbar und Beleglage geklaert. |
| CHK-06 | Vielfalt | CHK-05 | Querschnitt | Kleine Initiativen sind voll beteiligt und nicht verdraengt. |
| CHK-07 | Lokale Arbeitsfaehigkeit | CHK-06 | Resilienz | Jede betriebsbereite Restgruppe kann `local_work` selbst ausfuehren. |
| CHK-08 | Wiederherstellung | CHK-07 | Resilienz | Backup vorhanden und Restore getestet; UNKNOWN bleibt offen. |
| CHK-09 | Offene Schnittstellen | CHK-08 | Lose Koordination | Alle Gruppen nutzen eine deklariert offene Schnittstelle. |
| CHK-10 | Unabhaengige Datenquellen | CHK-09 | Eigenstaendigkeit | Mindestens zwei Quelleninhaber je Gruppe, kein Gesamtmonopol. |
| CHK-11 | Geregelte Trennung | CHK-10 | Konfliktloesung | Trennung geregelt und Restnetz im Szenario arbeitsfaehig. |
| CHK-12 | Warn- und Datenschutz | CHK-11 | Querschnitt | Nur Organisationsebene, Zweckbindung, Mensch-prueft, keine Profile/Massnahmen. |
| SIG-01 | Odin-Warnsignal | SIG-01 | Querschnitt | Eigene Mitglieder duerfen vertreten werden; fuer alle Gruppen ist ein Mandat noetig. |

Zusaetzlich zu den urspruenglichen sechs Pruefungen decken die kanonischen
CHK-07 bis CHK-12 die Technik- und Weltenbaum-Anforderungen ab. SIG-01 ist
ein SIGNAL-Datensatz und wird nicht nachtraeglich zu einer dreizehnten
CHK-Pruefung umetikettiert.

## 3.1 YAML-Abgleich ohne Parallelarchitektur

Die gelieferte YAML-Fassung wird nicht als zweites Testsystem abgelegt.
`YAML_CHECK_MAP` und das Ausgabefeld `template_check_id` bilden ihre IDs auf
die bereits bestehenden kanonischen IDs ab. Dadurch bleiben bisherige
Ergebnisse, Tests und Verweise stabil. Das zusaetzliche kanonische CHK-05
fuer Missbrauchsschutz erhaelt `template_check_id: null`.

Die YAML-`possible_results` werden nicht dazu benutzt, vorhandene Befunde
umzuetikettieren. Wo die YAML-Liste und der bereits pruefbare Kanon
auseinanderlaufen, etwa WARN bei kanonischem CHK-02 oder FAIL bei
kanonischem CHK-06, bleibt der kanonische Befund mit seiner Begruendung
erhalten. Das waere sonst eine nachtraegliche Schoenrechnung, keine neue
Pruefung. Hand geschriebene Statusfelder werden weiterhin abgelehnt.

Ausgegeben werden PASS, WARN, FAIL, OPEN_DISPUTE und NICHT_GEPRUEFT.
UNKNOWN ist ein Eingangs-/Tri-State-Wert und wird als NICHT_GEPRUEFT
sichtbar. BLOCKED und NOT_APPLICABLE sind in der YAML als zulaessige Werte
genannt, besitzen hier aber keine definierte Szenario-Semantik; sie werden
weder still auf PASS abgebildet noch ohne Pruefregel als neue Ausgabe
erfunden. Ihre spaetere Aufnahme braucht einen eigenen nachvollziehbaren
Anwendungsfall und Tests.

Praktische Unabhaengigkeit wird zusaetzlich ueber
`funding_dependency_owner` und `infrastructure_owner` je Gruppe geprueft.
Ein gemeinsamer bekannter Inhaber aller Gruppen erzeugt WARN, auch wenn die
Infrastruktur-IDs unterschiedlich lauten. UNKNOWN bei Entscheidungs-,
Finanzierungs-, Infrastruktur- oder Quelleninhabern verhindert PASS.
Diese Felder sind nur Szenario-Angaben. Reale Finanz-, Einfluss- und
Mandatsdokumentation bleibt bei den vorhandenen Kanon-Modulen.

Fuer SIG-01 enthaelt `representation_claims` genau einen Datensatz je
Gruppe. `OWN_MEMBERS` ist ohne Gesamtmandat zulaessig. `ALL_GROUPS`
erfordert `mandate: true` fuer einen technischen PASS; `false` erzeugt
WARN, `UNKNOWN` und ein unbekannter Scope erzeugen NICHT_GEPRUEFT.
Unabhaengige reproduzierbare Evidenz bleibt auch hier Pflicht; ein Disput
wird OPEN_DISPUTE. Die Signal-Ebene enthaelt nur Organisations-IDs und
loest keine automatische Massnahme aus.

## 4. Maschinenlesbares Audit-Schema

Jede Pruefung und jede Warnung ist ein eigener JSON-Datensatz.

| Feld | Bedeutung |
|---|---|
| `id` | Stabile ID, zum Beispiel CHK-01, SIG-01 oder ODIN-POWER-001. |
| `template_check_id` | YAML-Zuordnung bei PRUEFUNG und SIGNAL; null beim zusaetzlichen CHK-05. |
| `record_type` | PRUEFUNG, WARNUNG oder SIGNAL. |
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

CHK-Datensaetze stehen in `checks`, bisherige Odin-Warnungen in `warnings`
und SIG-01 in `signals`. Die drei Zaehlergruppen werden in `summary`
getrennt ausgewiesen. Dadurch werden keine alten CHK- oder Warnungswerte
durch die neue Signal-Ebene ueberschrieben.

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
| SIG-01 als SIGNAL | ALL_GROUPS ohne Mandat, UNKNOWN oder Belegdisput | PASS, WARN, OPEN_DISPUTE oder NICHT_GEPRUEFT | Eigene Mitglieder bleiben vertretbar; keine automatische Isolierung oder Sperrung. |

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

Summe der zwoelf CHK-Pruefungen, unveraendert: 9 PASS, 1 WARN,
1 OPEN_DISPUTE, 1 NICHT_GEPRUEFT, 0 FAIL.
Bisherige Warnungen, unveraendert: ODIN-POWER-001 = WARN,
ODIN-FUNDING-001 = OPEN_DISPUTE.
Additive Signal-Ebene: SIG-01 = PASS, `signals_total = 1`.
Die CHK- und Warnungszaehler werden nicht durch SIG-01 umgerechnet.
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
| TC-20 | Mitgeliefertes Synthetic-Beispiel | CHK und Warnungen unveraendert; zusaetzlich SIG-01 PASS | Beispiel- und CLI-Test mit getrennten Zaehlern. |
| TC-21 | Alle Gruppen haben denselben Finanzierungsinhaber | CHK-02 WARN und ODIN-POWER-001 | Praktische Abhaengigkeit statt nur Gruppenzahl. |
| TC-22 | Gleicher Infrastruktur-Inhaber, aber verschiedene Dependency-IDs | CHK-02 WARN | Common-Mode ueber den Inhaber erkannt. |
| TC-23 | UNKNOWN bei Finanzierungs- oder Quelleninhaber | Kein PASS; NICHT_GEPRUEFT, sofern kein hoeherwertiger WARN-Befund vorliegt | UNKNOWN != PASS. |
| TC-24 | Gruppe spricht nur fuer eigene Mitglieder, auch ohne Gesamtmandat | SIG-01 PASS mit gueltiger Evidenz | Eigene Mitgliedschaft wird nicht verboten. |
| TC-25 | ALL_GROUPS mit mandate false | SIG-01 WARN, Gesamtstatus WARN bei sonst sauberem Fall | Mandatsgrenze und menschliche Pruefung. |
| TC-26 | ALL_GROUPS mit mandate true und unabhaengiger Evidenz | SIG-01 PASS, weiterhin nur strukturell | Mandat wird nicht aus Behauptung abgeleitet. |
| TC-27 | ALL_GROUPS mit UNKNOWN oder SIG-Evidenz fehlt | SIG-01 NICHT_GEPRUEFT | Fehlendes Mandat oder Beleg bleibt offen. |
| TC-28 | Widerstreitende SIG-01-Belege | SIG-01 OPEN_DISPUTE | Keine automatische Mandatsentscheidung. |
| TC-29 | YAML-Mapping und hand geschriebene YAML-Statuswerte | Kanon-IDs stabil; Status-Eingabe fail-closed abgelehnt | Keine Parallelarchitektur und kein Ueberschreiben. |
| TC-30 | Gemeinsame bekannte Quelleninhaber plus zusaetzlicher UNKNOWN-Quelle | CHK-02 WARN; WARN hat Vorrang vor NICHT_GEPRUEFT | Common-Mode und Precedence gemeinsam geprueft. |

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
Finanz- und Infrastruktur-Inhaber sowie Vertretungsmandate mit den
vorhandenen Kanon-Nachweisen klaeren, Restore auf echter Hardware ueben,
zwei getrennte Knoten testen und gesellschaftliche Wirkung ueber einen
festgelegten Zeitraum messen. Das sind Betreiber-/Gemeinschaftsaufgaben,
keine automatisch abgeleiteten Rechte.

MAX-BEST-Einordnung: technische Entwicklung IN ENTWICKLUNG; synthetische
Regelpruefung BELEGT, reale Netzwerk-, Finanz- und Gesellschaftswirkung
NICHT_GEPRUEFT. SIMULATION != REALRUN. DOKUMENTIERT != IMPLEMENTIERT.
CI_PASS != PRODUCTION. GEMERGT != WIRKUNG.
