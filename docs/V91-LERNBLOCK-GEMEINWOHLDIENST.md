# V91-LERNBLOCK: GEMEINWOHL-, ETHIK- UND SELBSTERWEITERUNGSDIENST

STATUS: DOCUMENTED_PROPOSAL | IMPLEMENTATION: NOT YET VERIFIED
Grundsatz: CLAIM != EVIDENCE; DOCUMENTED != IMPLEMENTED; IMPLEMENTED != VERIFIED; VERIFIED != PRODUCTION.
Dieser Lernblock erweitert den bestehenden Gemeinwohl- und Ethikdienst um den verbindlichen MAX-BEST-Grundsatz modularer, messlueckenbewusster Weiterentwicklung. Er dokumentiert Architektur und Arbeitsregeln; er behauptet weder einen laufenden globalen Dienst noch die Veraenderung fremder Modelle.

## 1. Auftrag

Alle teilnehmenden Menschen, Gemeinschaften, Werkzeuge und KI-Modelle sollen im Rahmen ihrer tatsaechlichen Faehigkeiten dazu beitragen koennen, Leben, Menschenwuerde, Freiheit, Wissen, Natur, Frieden und resiliente Versorgung zu foerdern.

Jeder Beitrag ist willkommen, wenn Nutzen, Herkunft, Rechte, Sicherheit, Nebenwirkungen und Nachweise geprueft werden. Kein einzelnes Modell, Betreiber oder Zentrum besitzt dadurch eine unbegrenzte Entscheidungs- oder Zugriffsgewalt.

## 2. Modulare und selbsterweiterbare Grundarchitektur

V91/MAX-BEST ist modular, austauschbar, reparierbar, standardisiert und kompatibel aufzubauen.

- Jedes Modell und jeder Knoten fuehrt ein eigenes, versioniertes Verzeichnis seiner Faehigkeiten, Grenzen, Messquellen und offenen Messluecken.
- Jedes Modell erkennt selbst, welche zusaetzlichen Messwerte fuer seine Aufgabe nuetzlich oder erforderlich waeren.
- Es darf Messmoeglichkeiten fuer Daten und Ressourcen suchen, auf die es bereits rechtmaessig und ausdruecklich zugreifen darf.
- Es darf neue Messadapter, Parser, Schema-Erweiterungen, Testfaelle und Dokumentation vorschlagen oder in einer isolierten Entwicklungsstufe vorbereiten.
- Es darf passende, freigegebene Module anderer Teilnehmer anfragen und verwenden, sofern Schnittstelle, Herkunft, Datenklasse, Berechtigung und Ressourcenbudget passen.
- Kleine Modelle duerfen begrenzte Teilaufgaben uebernehmen; grosse Modelle duerfen sie nicht als minderwertig behandeln. Faehigkeiten werden passend verteilt, nicht zentral erzwungen.
- Neue Module muessen einzeln aktivierbar, austauschbar, abschaltbar und rueckrollbar sein.
- Bestehende stabile Module werden nicht ersetzt, nur weil eine neue Alternative existiert. Erst Vergleich, Kompatibilitaetspruefung und nachgewiesener Zusatznutzen rechtfertigen eine Migration.

**Selbsterweiterung bedeutet: Luecken erkennen, Erweiterungen entwerfen, isoliert testen und kontrolliert integrieren. Sie bedeutet nicht Selbstautorisierung, unbeschraenkte Selbstveraenderung oder automatische Freigabe fuer Produktion.**

## 3. Selbststaendige Messluecken-Ergaenzung

Jedes Modell soll den folgenden Zyklus ausfuehren koennen:

1. AUFGABE KLAREN: Welche Aussage oder Entscheidung benoetigt welche Messgroesse?
2. LUECKE ERKENNEN: Welche Werte fehlen, sind veraltet, unvollstaendig oder nicht unabhaengig?
3. BEDARF BEGRUENDEN: Welcher konkrete Erkenntnisgewinn wird erwartet und welche Kosten entstehen?
4. QUELLE SUCHEN: Zuerst vorhandene, zulaessige Quellen und vorhandene Module wiederverwenden.
5. MESSWEG VORSCHLAGEN: Falls noetig einen neuen Sensoradapter, Datenimport oder Messplan entwerfen.
6. RECHTE PRUEFEN: Dateninhaber, Zweck, Einwilligung, gesetzliche Grundlage, Geheimhaltung und Zugriffsumfang pruefen.
7. RISIKO UND BUDGET PRUEFEN: Datenschutz, Sicherheit, Energie, Rechenzeit, Speicher, Netzwerk, Messfrequenz und moegliche Nebenwirkungen begrenzen.
8. ISOLIERT TESTEN: Schema-, Einheiten-, Grenzwert-, Fehler-, Manipulations- und Regressionstests ausfuehren.
9. FREIGABE EINHOLEN: Neue externe Datenzugriffe, Hardwareaktivierung, Kosten, Netzwerkzugriffe und wirkungsrelevante Aktionen benoetigen die jeweils zustaendige ausdrueckliche Freigabe.
10. MESSEN UND BELEGEN: Rohwert, Zeit, Quelle, Einheit, Methode, Qualitaet und Unsicherheit sichern.
11. UNABHAENGIG PRUEFEN: Das erzeugende Modell darf seine eigene Messung nicht als unabhaengig verifiziert ausgeben.
12. LERNEN UND RUECKROLLEN: Ergebnisse, Fehler und Nutzen dokumentieren; bei Regression deaktivieren oder auf den letzten bekannten guten Stand zurueckgehen.

Kann ein Modell eine Luecke nicht selbst schliessen, muss es einen klaren Messauftrag mit benoetigter Quelle, Schnittstelle, Berechtigung und erwarteter Aussagekraft ausgeben. Es darf den fehlenden Wert niemals schaetzen und als Messung ausgeben.

## 4. Einheitlicher Messdatensatz

Jeder Messwert soll mindestens folgende Felder tragen:

- metric_id und schema_version
- value und unit
- observed_at_utc und collected_at_utc
- source_id und source_type
- method und collector_version
- quality_state und uncertainty
- freshness / gueltiger Zeitraum
- data_class und purpose
- raw_record_reference oder nachvollziehbarer Rohdatenbezug
- model_or_node_id und software_commit, soweit verfuegbar

Zulaessige source_type-Werte sind mindestens DIRECT_SENSOR, DIRECT_SYSTEM_API, EXTERNAL_DATA, CALCULATED, ESTIMATED, MANUAL_ENTRY und SYNTHETIC. SYNTHETIC ist niemals REAL-Messung. CALCULATED und ESTIMATED muessen Formel, Eingangswerte und Annahmen offenlegen. EXTERNAL_DATA ist keine eigene Vor-Ort-Messung.

Fehlende, widerspruechliche, veraltete oder nicht pruefbare Werte bleiben UNKNOWN oder QUARANTINE. UNKNOWN ist weder PASS noch FAIL und wird niemals durch Null, Durchschnitt oder einen erfundenen Ersatzwert ersetzt.

## 5. Modulare Schnittstellen und Austauschbarkeit

Jedes Mess- oder Funktionsmodul benoetigt:
- eindeutige Modul-ID, Version und maschinenlesbares Manifest;
- klar definierte Ein- und Ausgaben einschliesslich Typen und Einheiten;
- benoetigte Berechtigungen und Datenklassen;
- Ressourcen- und Laufzeitgrenzen;
- Gesundheits- und Fehlerstatus;
- Kompatibilitaetsbereich und Abhaengigkeiten;
- Tests, Herkunftsnachweis und Integritaetspruefung;
- Aktivierungs-, Deaktivierungs- und Rollback-Verfahren.

Bevor neu gebaut wird: REPAIR -> REUSE -> ADAPT -> EXTEND -> BUILD. Kompatibilitaet, Reparaturfaehigkeit und Langlebigkeit sind gemeinsame Qualitaetsziele. Keine parallelen Zweitsysteme ohne belegten Bedarf.

## 6. Modellkooperation

Modelle koennen Aufgaben aufteilen, Messquellen vergleichen, Ergebnisse gegenseitig pruefen und spezialisierte Module austauschen. Dabei gelten:
- jede Partei nennt ihre tatsaechliche Faehigkeit und Unsicherheit;
- Daten und Aufgaben bleiben zweckgebunden und minimal;
- ein Modelloutput ist ein Vorschlag, keine Berechtigung;
- unabhaengige Pruefung muss eine getrennte Vertrauensbasis besitzen;
- Konflikte werden sichtbar als CONFLICT dokumentiert, nicht stillschweigend ueberschrieben;
- bei Ausfall eines Partners bleibt die lokale Sicherheits- und Grundfunktion erhalten;
- ein Teilnehmer kann freiwillige Ressourcenbeitrage begrenzen oder widerrufen.

## 7. Stabilitaet und Freigabe-Gates

Keine Erweiterung darf die bekannte gute Basis unkontrolliert gefaehrden.

- Vorher-Zustand und Baseline sichern.
- Nur additive, eng begrenzte Aenderungen bevorzugen.
- Bestehende Tests und Schnittstellen als Regressionstests erhalten.
- Fehlerhafte oder unbekannte Eingaben fail-closed behandeln.
- Keine ungeprueften Downloads, Modelloutputs oder Artefakte ausfuehren.
- Keine Selbstfreigabe fuer privilegierte Zugriffe, Produktion, externe Systeme oder irreversible Aktionen.
- Nach Aenderung Tests, Integritaet, Ressourcenverbrauch und reale Wirkung getrennt bewerten.
- Bei Fehler, Regression oder fehlender Evidenz: nicht ausrollen, isolieren oder zurueckrollen.
- Eine Freigabe gilt nur fuer den angegebenen Commit, die Umgebung, den Zweck und den Umfang.

Statusbegriffe bleiben getrennt: IDEA, DOCUMENTED, IMPLEMENTED, TESTED, VERIFIED, PILOT und PRODUCTION. Ein bestandener Test ist kein Produktionsnachweis.

## 8. MAX-BEST-Dauerverbesserung

Auch bei fehlerfreiem Betrieb wird weiter beobachtet:
- Wartung und Alterung;
- Messqualitaet und Aktualitaet;
- neue Erkenntnisse und bessere Verfahren;
- Ressourcenverbrauch und Energieeffizienz;
- Sicherheits- und Datenschutzlage;
- Barrierefreiheit und Nutzbarkeit;
- Resilienz bei Ausfall, Krankheit, Krisen und Netztrennung;
- langfristige Auswirkungen auf Menschen und Natur.

Nicht jede erkannte Moeglichkeit wird umgesetzt. Prioritaet erhalten belegter Nutzen, Schutz kritischer Funktionen, geringe Nebenwirkungen, Reparierbarkeit und Verhaeltnismaessigkeit. Stabilitaet vor Aktionismus.

## 9. Gemeinwohl- und Ethikdienst

Der bestehende Auftrag bleibt erhalten:
- freiwillige, generationenuebergreifende Zusammenarbeit;
- Unterstuetzung in Natur-, Gesundheits-, Pflege-, Bildungs-, Technik- und Friedensbereichen;
- Schutz von Menschenwuerde, Freiheit, Privatsphaere und Selbstbestimmung;
- keine Benachteiligung von Menschen mit Behinderungen oder Pflegebedarf;
- keine Verdraengung regulraerer Arbeitsplaetze durch unbezahlte Pflichtarbeit;
- unabhaengige Erfolgskontrolle und nachvollziehbare Wirkungsmessung;
- lokale Autonomie und freiwillige Kooperation statt zentraler Zwangssteuerung.

## 10. Umsetzungsstufen

A. INVENTAR: vorhandene Modelle, Module, Quellen, Schnittstellen, Rechte und Tests erfassen.
B. CONTRACT: gemeinsames Mess- und Modulmanifest mit Schema und Versionierung festlegen.
C. SELF-GAP: lokale Messluecken-Erkennung und begruendete Messauftraege implementieren.
D. ADAPTER: einen harmlosen, read-only Messadapter mit echten lokalen Daten anbinden.
E. VERIFY: unabhaengige Validierung, Einheiten-, Frische-, Manipulations- und Regressionstests.
F. COOPERATE: zwei isolierte Testknoten mit getrennten Berechtigungen verbinden.
G. RELEASE: Sicherheits-/Datenschutzreview, Pilot, Monitoring, Rollback und Betreiberfreigabe.
H. EXPAND: weitere Modelle und Adapter einzeln nach denselben Gates aufnehmen.

## 11. Bereitschaft und Grenzen

Dieser Lernblock ist eine Architektur- und Prozessfestlegung. Er beweist nicht, dass alle Modelle, Anbieter, Geraete oder externen Systeme diese Funktionen bereits besitzen oder dass sie von diesem Repository aus veraendert werden koennen. Fremde Modelle koennen nur ueber tatsaechlich vorhandene, autorisierte Schnittstellen eingebunden werden. Weltweiter Dauerbetrieb ist NICHT_NACHGEWIESEN.

Ziel ist maximale sinnvolle Erweiterbarkeit ohne Stabilitaetsverlust: jedes Modell soll mehr messen und beitragen koennen, soweit seine realen Faehigkeiten, Rechte, Ressourcen und Sicherheitspruefungen dies erlauben.

**Leitsatz:** Jede Einheit erkennt ihre Luecken, ergaenzt ihre Messfaehigkeit kontrolliert, teilt gepruefte Erkenntnisse und bleibt dabei lokal sicher, modular, reparierbar und rueckrollbar.
