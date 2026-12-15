# MAX-BEST Zivilisationszyklus: Fruehwarn- und Praeventionsrahmen

**Status:** DESIGN / PRUEFVORLAGE; keine produktive Fruehwarnanlage  
**Datum:** 2026-12-15  
**Einordnung:** Ergaenzung zu `docs/MAX_BEST_AGENT_COOPERATION_LEARNING_BLOCK_2_0.md`, `docs/MAX_BEST_COOPERATIVE_EVOLUTION_PROTOCOL.md` und `docs/V91-REGIONAL-RESILIENCE-MONITOR.md`.  
**Nicht-Ziel:** kein zweiter Monitor, kein neuer Statuskanon, keine automatische politische oder gesellschaftliche Bewertung.

## 1. Zweck

Der ueberlieferte Zivilisationszyklus (Aufbau, Machtkonzentration, Massverlust, Warnung, Krise/Zusammenbruch, Neubeginn) wird als kulturelles Denkmodell genutzt, nicht als Naturgesetz oder sichere Zukunftsprognose. Historische Faelle muessen einzeln und quellenbasiert geprueft werden. Mythologische Erzaehlungen sind keine historischen Beweise.

Der technische Zweck ist enger: fruehe, beobachtbare Belastungssignale sichtbar machen, damit Menschen rechtzeitig freiwillige, friedliche und reversible Gegenmassnahmen pruefen koennen.

## 2. Sechs Signalbereiche

Jeder Bereich ist ein Prueffeld, kein Urteil ueber eine Person, Bevoelkerung oder Institution.

1. **Macht und Rechenschaft:** Konzentration von Entscheidungsbefugnissen, geschwaechte Kontrolle, Interessenkonflikte, fehlende Transparenz, blockierte Beschwerde- oder Korrekturwege.
2. **Ressourcen und Kreislauf:** steigende Verschwendung, kritische Abhaengigkeiten, sinkende Reparierbarkeit, fehlende Redundanz, nicht nachhaltige Entnahme oder unklare Folgekosten.
3. **Wissen und Weitergabe:** Verlust kritischer Kompetenzen, fehlende Dokumentation, ausfallende Ausbildung, nur eine Wissensperson fuer kritische Aufgaben, ungesicherte Archive.
4. **Natur und Lebensgrundlagen:** messbare Verschlechterung von Boden, Wasser, Biodiversitaet, Klimaresilienz oder Gesundheit der Oekosysteme.
5. **Teilhabe und Zusammenhalt:** dokumentierte Ausgrenzung, ungleicher Zugang zu Grundversorgung, Gewaltindikatoren, Vertrauensverlust oder blockierte friedliche Konfliktloesung.
6. **Warnung und Erneuerungsfaehigkeit:** ignorierte Pruefbefunde, fehlende Korrektur, keine Wiederherstellungsplaene, nicht getestete Rueckwege und wiederholte ungelernte Fehler.

## 3. Mindestdatensatz je Signal

Vor jeder Bewertung sind mindestens festzuhalten:

- Signal-ID und Themenbereich;
- konkrete, eng gefasste Behauptung;
- Quelle und Originalfundstelle;
- Beobachtungsort und betroffener Geltungsbereich;
- Ereignisdatum und Veroeffentlichungsdatum getrennt;
- Baseline, Messmethode, Einheit und Zeitraum, soweit quantifizierbar;
- Unsicherheit, Gegenbelege und alternative Erklaerungen;
- moegliche Betroffene und erkennbare Nebenwirkungen;
- Status gemaess bestehendem V91-Evidence-Vertrag;
- naechster Pruefschritt und verantwortliche Stelle.

Fehlt eine belastbare Quelle oder Vergleichsbasis, bleibt das Signal **UNKNOWN / NICHT_GEPRUEFT**. Fehlende Daten sind kein Beweis fuer Entwarnung und auch kein Beweis fuer Gefahr.

## 4. Prueflogik ohne kuenstlichen Gesamtscore

- Kein einzelner Indikator beweist einen Zivilisationszyklus oder einen bevorstehenden Zusammenbruch.
- Keine Gewichtung, Rangliste oder Ampel fuer Staaten, Gruppen oder Personen ohne wissenschaftlich validierte Methode und legitimen Zweck.
- Keine erfundenen Schwellenwerte. Schwellen duerfen nur aus geeigneten Fachstandards oder transparenten, lokal begruendeten Baselines stammen.
- Trends muessen ueber vergleichbare Zeitraeume und Methoden betrachtet werden.
- Korrelation ist keine Ursache. Einzelereignisse sind kein Trend.
- Gegenbelege, positive Entwicklungen und Unsicherheit muessen gleich sichtbar bleiben.
- Ein Warnsignal loest eine Pruefung aus, niemals automatisch Sanktion, Abschaltung, Meldung an Behoerden oder Eingriff.

## 5. Praeventions- und Reaktionsleiter

1. **Beobachten:** nur rechtmaessig zugaengliche, notwendige Daten erfassen.
2. **Pruefen:** Quelle, Kontext, Gegenbelege und Fehlalarmrisiko kontrollieren.
3. **Verstehen:** Betroffene und fachlich zustaendige Stellen freiwillig einbeziehen.
4. **Verbessern:** kleinste wirksame, friedliche und reversible Massnahme vorschlagen.
5. **Messen:** Vorher-Nachher-Werte und moegliche Schaeden dokumentieren.
6. **Lernen:** wirksame Verfahren teilen; unwirksame korrigieren oder beenden.

Schutz von Menschen, Grundrechten, Natur und wesentlicher Versorgung hat Vorrang. Bei akuter Gefahr gelten zustaendige Notfall- und Fachstellen; ein V91-Indikator ersetzt keine professionelle Lagebeurteilung.

## 6. Kooperation ohne Verschlechterung: Gate vor jeder Umsetzung

Vor jeder technischen oder organisatorischen Aenderung:

- bestehende Funktionen und Ausgangszustand dokumentieren;
- Zweck, Nutzen, Betroffene und moegliche Schaeden benennen;
- Datenschutz, Rechte, Lizenzen und Zustaendigkeit pruefen;
- kleinsten Umfang und geringste Berechtigung waehlen;
- isoliert testen und Regressionen gegen den Bestand pruefen;
- Rueckweg und Wiederherstellung vorab festlegen;
- nur mit erforderlicher Betreiberfreigabe uebernehmen;
- Wirkung getrennt von Code, Dokumentation und Testresultat messen.

**Abbruchbedingung:** Bei nicht erklaerter Regression, unklarer Autorisierung, Datenschutzverletzung oder Gefahr fuer Menschen bzw. wesentliche Dienste keine Promotion. Isolieren statt zerstoeren; sichere Bestandsfunktion erhalten.

## 7. Anschluss an vorhandene V91-Bausteine

REUSE BEFORE BUILD:

- `controller/resilience_monitors.py`: vorhandene reine Prueffunktionen fuer konkret gelieferte Messwerte; keine Sensorik oder Datenerfassung behaupten.
- `docs/V91-REGIONAL-RESILIENCE-MONITOR.md`: vorhandene Bereiche Lebensgrundlagen, Versorgung, Gemeinschaft und Wahrheit sowie KPI-/Baseline-Regeln.
- `controller/welt_friedens_monitor.py`: bestehender netzwerkfreier Monitor; keine automatische Feed-Klassifikation oder Eingriffslogik ergaenzen.
- `controller/evidence_report.py`: vorhandenes EvidenceReport-Format wiederverwenden; kein zweites Register anlegen.
- `docs/MAX_BEST_COOPERATIVE_EVOLUTION_PROTOCOL.md`: freiwillige Teilnahme, Interoperabilitaet, Nichtverschlechterung und Ruecknahme.

Diese Referenzen sind Integrationshinweise. Sie belegen nicht, dass ein lokaler oder globaler Fruehwarnbetrieb laeuft.

## 8. Trennung von Kultur, Geschichte und Messung

- **Kulturelles Wissen:** Sintflut, Babel, Ragnarök, Prometheus und Apokalypse koennen als Erzaehlungen ueber Mass, Macht, Verantwortung und Erneuerung reflektiert werden.
- **Historische Forschung:** Westrom, Maya und spaetbronzezeitlicher Kollaps sind unterschiedliche, fachlich umstrittene Faelle mit mehreren Ursachen. Keine dieser Geschichten beweist einen absichtlichen globalen Reset.
- **Empirische Gegenwart:** Nur datierte, nachvollziehbare Quellen und Messungen duerfen aktuelle Signale stuetzen.
- **Ethische Leitlinie:** Macht begrenzen, Wissen bewahren, Lebensgrundlagen schuetzen, freiwillig kooperieren und frueh korrigieren.

## 9. Reifegrad und offene Arbeit

| Stufe | Bedeutung |
|---|---|
| DESIGN | Dieser Pruefrahmen ist beschrieben. |
| IMPLEMENTIERT | Erst nach Code und Commit-Nachweis. |
| GETESTET | Erst nach Tests am exakten PR-Head. |
| VERIFIZIERT | Erst mit belastbaren realen Daten und nachvollziehbarer Pruefung. |
| PRODUKTIV | Erst mit bestaetigtem Betrieb, Zustaendigkeit und Laufzeitnachweis. |
| AUDITIERT | Erst nach unabhaengiger Pruefung. |

Aktueller Stand: **DESIGN**. Es gibt hiermit weder einen laufenden Fruehwarnprozess noch einen globalen Datenbestand, automatische Warnungen oder nachgewiesene Praeventionswirkung.

## 10. Akzeptanzinvarianten

- CLAIM != EVIDENCE
- UNKNOWN != PASS
- SIGNAL != DIAGNOSE
- KORRELATION != URSACHE
- WARNUNG != EINGRIFFSAUTORISIERUNG
- DOKUMENTIERT != IMPLEMENTIERT
- GETESTET != PRODUKTIV
- KOOPERATION != ZWANG
- NO_REGRESSION
- ISOLATE_NOT_DESTROY
- REAL > TEXT

**MAX-BEST-Leitsatz:** Ragnarök verhindern heisst nicht, den Zusammenbruch vorherzusagen. Es heisst, vermeidbare Schaeden frueh zu erkennen, Macht zu begrenzen, Wissen zu bewahren, Lebensgrundlagen zu schuetzen und friedliche Korrektur moeglich zu machen.
