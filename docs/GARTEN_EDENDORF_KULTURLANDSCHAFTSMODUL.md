# Garten Edendorf: Kultur- und Kulturlandschaftsmodul (Block 23-Erweiterung)

**Status:** IMPLEMENTIERT_AUF_MAIN (Dokument + pinnende Tests, CI-gruen) | PHYSISCHE UMSETZUNG VOR ORT: NICHT_GEPRUEFT | WIRKUNG AUSSEN: UNKNOWN | Absolute Vollstaendigkeit: NICHT_BEHAUPTET
**Verifikation:** CI am exakten Merge-Head (audit-checks, disarmament-tests u.a.) und pinnende Tests in tests/test_kulturlandschaftsmodul.py. Produktiv getestet sind Dokument und Tests in der Produktions-CI; die physische Kulturlandschaft ist nicht Gegenstand dieses Dokuments (DOKUMENTIERT != IMPLEMENTIERT, GEMERGT != WIRKUNG).
**Einordnung:** Zusatz-Ebene ueber Block 21 (Grundlagen bewirtschaften), Block 22 (Lebenssysteme erhalten) und Block 23 (Menschen befaehigen, Wissen weitergeben). Ersetzt nichts, dupliziert nichts (NO_DUPLICATE_SYSTEMS); die Bildungslogik bleibt allein in Block 23 und dem Kompetenzregister (controller/garten_kompetenzregister.py).
**Provenienz:** Entwurf Sebastian Guenter (31.12.2026), ergaenzt um Befunde einer unabhaengigen Vollstaendigkeitspruefung; jede Abweichung vom Entwurf steht mit Grund, Wirkung und Nachteil in Abschnitt 22.
**Leitprinzip:** Eine Gemeinschaft baut nicht nur Gebaeude. Sie erhaelt ein zusammenhaengendes Lebenssystem und das Wissen, dieses System ueber Generationen zu tragen und nach Krisen wieder aufzubauen.

## 1. Grundverstaendnis: keine Einzelobjekte

Historische Bauwerke, Tempel, Palaeste, Burgen, Brunnen, Heiligtuemer, Versammlungsorte und Siedlungen werden nicht isoliert betrachtet. Sie koennen Bestandteile einer groesseren Kulturlandschaft gewesen sein, in der folgende Bereiche zusammenwirkten:

- Natur, Landschaft und Geologie
- Wassergewinnung, Brunnen, Quellen und Speicherung
- Landwirtschaft, Boeden, Waelder und Tierwelt
- Energie, Waerme und Materialversorgung
- Gebaeude, Schutzanlagen und Verkehrswege
- Kalender, Jahreszeiten, Himmelsbeobachtung und Zeitmessung
- Religion, Ethik, Recht und Gemeinschaft
- Bildung, Handwerk und Wissensweitergabe
- Gesundheit, Hygiene und Pflege
- Handel, Vorraete und regionale Wirtschaft
- Kunst, Geschichten, Musik und kulturelle Identitaet
- Herrschaft, Verantwortung und gemeinschaftliche Entscheidungsstrukturen

Pruefregel: Jede Einrichtung wird im Zusammenhang mit ihrem natuerlichen, technischen, sozialen und kulturellen Umfeld untersucht.

## 2. Unterschiedliche Standorte, unterschiedliche Aufgaben

Nicht jedes Dorf, jeder Tempel und jedes Bauwerk erfuellt dieselben Funktionen. Standorte koennen Schwerpunkte entwickeln: Wasser- und Quellenschutz, Landwirtschaft und Saatgutbewahrung, Handwerk und Reparatur, Bildung und Wissensvermittlung, Gesundheit und Pflege, Kultur und gemeinschaftliche Rituale, Lagerung und regionale Versorgung, Naturbeobachtung und Forschung, Schutz und Katastrophenvorsorge.

Jeder Standort erhaelt eine eigene Standortanalyse. Keine Einheitlichkeit wird erzwungen; Vielfalt bleibt erhalten und wird sinnvoll verbunden. Spezialisierung darf keine gefaehrliche Abhaengigkeit erzeugen: Kritische Grundfunktionen bleiben lokal oder durch verlaessliche Alternativen erreichbar.

## 3. Kreislaeufe und Abhaengigkeiten

Jedes Vorhaben wird auf Wechselwirkungen geprueft. Beispiele: Wasser beeinflusst Boden, Pflanzen, Tiere, Gesundheit und Energie. Waelder beeinflussen Wasserhaushalt, Klima, Baustoffe und Artenvielfalt. Gebaeude beeinflussen Waermebedarf, Materialverbrauch, Gesundheit und Landschaft. Landwirtschaft braucht Wissen ueber Boeden, Wetter, Saatgut, Vorraete und Wasser. Kalender und Zeitmessung helfen bei Aussaat, Ernte, Wartung und gemeinschaftlicher Planung. Kultur und Ethik beeinflussen Vertrauen, Verantwortung, Konfliktloesung und Zusammenarbeit. Bildung entscheidet, ob technische und gesellschaftliche Faehigkeiten erhalten bleiben.

Keine Einzeloptimierung darf unkontrolliert das Gesamtsystem verschlechtern (Verlagerungs- und Rebound-Pruefung; technische Entsprechung im Bestand: controller/rebound_conflict_check.py).

## 4. Resilienz und Krisenfestigkeit: 12 Ausfallkategorien

1. Krankheiten und Epidemien.
2. Ausfall von Fachkraeften und Wissenspersonen.
3. Duerre, Frost, Hochwasser und extreme Wetterlagen.
4. Verunreinigung von Wasser, Boden oder Lebensmitteln.
5. Ernteausfaelle und Verlust von Saatgut.
6. Energie- und Versorgungsausfaelle.
7. Unterbrechung von Handelswegen.
8. Konflikte, Machtwechsel und politische Instabilitaet.
9. Verlust von Gebaeuden und Infrastruktur.
10. Ausfall digitaler Systeme und Kommunikationsnetze.
11. Verlust kultureller Traditionen und handwerklicher Faehigkeiten.
12. Generationenwechsel und gesellschaftlicher Wandel.

Je kritischer Funktion sind zu dokumentieren: moegliche Ausfallursachen, Auswirkungen auf andere Bereiche, Fruehwarnzeichen, Schutzmassnahmen, Ersatzverfahren, Wiederherstellungszeit, benoetigte Ressourcen, verantwortliche Rollen.

Krankheiten werden nicht nur medizinisch betrachtet: Sie treffen gleichzeitig Arbeitskraft, Pflege, Landwirtschaft, Versorgung und Wissensweitergabe. Dazu gehoeren Hygiene, Trinkwasserqualitaet, Abwasserentsorgung, Lueftung, medizinische Versorgung, freiwillige Schutzmassnahmen und gegenseitige Unterstuetzung.

## 5. Keine gefaehrlichen Einzelabhaengigkeiten (Single Points of Failure)

Ein Gesamtsystem darf nicht an einem einzigen Tempel, Brunnen, Speicher, Herrscher, Experten oder digitalen Server haengen. Fuer kritische Funktionen sind vorzusehen: mehrere geeignete Versorgungswege, raeumlich getrennte Reserven, unabhaengige Kommunikationsmoeglichkeiten, unterschiedliche Energiequellen soweit sinnvoll, alternative handwerkliche Verfahren, dokumentierte Notfallablaeufe, lokale Entscheidungsfaehigkeit.

Dezentralisierung ist kein Selbstzweck, Zentralisierung nicht grundsaetzlich schlecht. Entscheidend sind nachgewiesene Zuverlaessigkeit, Zugaenglichkeit, Verantwortlichkeit und Ausfallsicherheit.

## 6. Wissensbewahrung ueber Generationen

Je kritischer Faehigkeit benoetigt: eine verstaendliche schriftliche Anleitung, eine praktische Demonstration, mindestens zwei voneinander unabhaengige Wissenstraeger, dokumentierte Fehler und Grenzen, regelmaessige Wiederholungspruefungen, eine Aktualisierungsmoeglichkeit.

Wissen muss unabhaengig von Cloud, Internet und einzelnen Plattformen verfuegbar bleiben: digitale lokale Archive, zusaetzliche Offline-Kopien, gedruckte Handbuecher, Zeichnungen und Bauplaene, Material- und Ersatzteillisten, Karten und Messprotokolle, muendliche Ueberlieferung, Lehrwerkstaetten und praktische Uebungen.

Ehrlichkeit der Speichermedien: Digitale Medien altern ohne Wartung, Strom und Formatmigration (typischerweise innerhalb von 5 bis 15 Jahren); Papier braucht trockene, schaedlingsfreie Lagerung; fuer 50 bis 100 Jahre ohne Strom kommen saeurefreies Papier, gravierte Tafeln sowie Keramik oder Metall fuer Basiskarten in Betracht. Kein Medium ist dauerhaft ohne Pflege.

Alte Verfahren gehen nicht allein deshalb verloren, weil eine neue Technik eingefuehrt wird. Neue Technik darf alte Verfahren ersetzen, wenn ihre Vorteile nachgewiesen sind und die Folgen fuer Versorgungssicherheit, Reparierbarkeit und Unabhaengigkeit geprueft wurden.

## 7. Triage-Stufen der Dokumentation (gegen Buerokratie-Drift)

- Stufe 1 UEBERLEBENSKRITISCH (Wasser, Hygiene, Saatgut, Erste Hilfe, Abwasser, Basisenergie): Anleitung, zwei Wissenstraeger, Wiederholungspruefung alle 12 Monate.
- Stufe 2 ERHALTEND (Gebaeudepflege, Handwerk, Vorratshaltung, Gesundheitsvorsorge): Wiederholung je 24 bis 36 Monate.
- Stufe 3 KULTURELL_VERTIEFEND (Geschichte, Rituale, Kuenste): Weitergabe ohne Pflichtturnus, Dokumentation freiwillig.

Damit wird der Widerspruch zwischen vollstaendiger Dokumentation und der Regel gegen unnoetige Ueberkomplexitaet aufgeloest: Die Tiefe der Dokumentation richtet sich nach der Kritikalitaet.

## 8. Sorgearbeit, Demografie und Pflege (Pflegeoekonomie)

Nicht nur Technik braucht Wartung. Kinderbetreuung, Altenversorgung, Pflege Kranker sowie Trauer- und Sterbekultur sind kritische Gemeinschaftsfunktionen ueber Generationen. Altert oder erkrankt eine Gemeinschaft, bricht nicht nur Handwerksarbeit weg, sondern auch die Versorgung von Abhaengigen.

Notfallplan: dokumentiertes Szenario fuer den Ausfall von 30 Prozent der gesunden Arbeitskraefte (Wer pflegt gleichzeitig Kranke, Kinder, Alte und Tiere?). Sorgearbeit wird nicht als Restkategorie, sondern als eigene Faehigkeit gefuehrt (Anbindung an Block 23 und das Kompetenzregister).

## 9. Konfliktloesung, Allmende und Recht

Historisch scheiterten viele Bewaesserungs- und Gemeinschaftssysteme nicht an der Technik, sondern an ungelosten Verteilungs- und Machtkonflikten (vgl. Elinor Ostroms Befunde zur Allmendeverwaltung; externes Wissen, hier nicht selbst nachgemessen).

Deshalb: eine schriftliche, mehrstufige Schlichtungsregel (wer entscheidet bei Duerre und Mangel?), bekannt und geuebt; Machtbegrenzung und transparente Entscheidungswege; klare Regeln zu Eigentum, Gemeingut (Allmende), Nutzungsrechten und Erbfolge, sonst zersplittern Flaechen oder fallen an Einzelinteressen. Historisches Beispiel fuer schriftliche Wasserrechte ueber Jahrhunderte: die Aflaj-Verteilungsregeln in Oman.

## 10. Psychosoziale Belastbarkeit

Wiederaufbau nach Epidemien, Krieg oder Katastrophen scheitert oft an Erschoepfung, Sinnverlust oder Spaltung, nicht nur an fehlenden Werkzeugen. Rituale, gemeinsames Essen, Musik, Erinnerung und Ruhephasen sind resilienzstabilisierende Infrastruktur, keine Dekoration. Trauerarbeit und die kollektive Verarbeitung harter Zeiten werden als eigene Gemeinschaftsaufgabe geplant (Verbindung zu Abschnitt 8 und zu Psychologie und Resilienz in Block 23).

## 11. One Health: Menschen, Tiere, Umwelt

Tierhaltung, Wildtiermanagement, Bestaeuber (Bienen und andere Insekten), Zoonosen und Schaedlingsabwehr bilden eine eigene Pruefkategorie. Die Gesundheit von Menschen, Tieren, Boeden und Wasser wird zusammen bewertet, nicht getrennt.

## 12. Rotation unattraktiver Schluesselaufgaben

Freiwilligkeit (Block 23) ist ethisch stark, birgt aber das Risiko, dass unattraktive, schmutzige oder anstrengende Schluesselaufgaben (Abwasserreinigung, Brunnenwartung im Winter, Nachtwache) keine zwei unabhaengigen Wissenstraeger finden.

Regel: nachweisbare Besetzung aller Wartungsrollen einschliesslich Vertretung, rotierende Verteilung, keine dauerhafte Ueberlastung einer Einzelperson. Niemand wird gezwungen; aber eine kritische Funktion ohne Besetzung ist ein offener Befund, kein normales Risiko (UNKNOWN != PASS).

## 13. Kultur, Geschichte und Erinnerung

Zu dokumentieren: historische Gebaeude und ihre Funktionen, Bauphasen und spaetere Umbauten, Wasser- und Versorgungssysteme, regionale Handwerksverfahren, Sagen, Mythen und muendliche Ueberlieferungen, religioese und philosophische Traditionen, fruehere Herrschafts- und Gemeinschaftsformen, historische Krisen und Fehler, erfolgreiche Anpassungen, verlorene oder wiederentdeckte Faehigkeiten.

Trennregel: HISTORISCH_BELEGT, UEBERLIEFERUNG, HYPOTHESE und MODERNE_DEUTUNG werden getrennt gekennzeichnet. Keine Mythologie wird als archaeologisch bewiesen ausgegeben; umgekehrt wird eine Ueberlieferung nicht allein wegen fehlender vollstaendiger Beweise wertlos gemacht.

Fail-Log (Museum der Irrtuemer): Fehler werden oft aus Scham geloescht, wodurch die naechste Generation sie wiederholt. Mindestens ein dokumentierter Fehlschlag oder ein verworfenes Verfahren pro Jahr, mit Ursache, Auswirkung und Lerneffekt, im Offline-Archiv; Fehlerprotokolle werden nicht nachtraeglich geloescht (append-only).

## 14. Wandel und Epochenwechsel

Zu dokumentieren: Was wird weitergefuehrt? Was wird verbessert? Was wird bewusst aufgegeben, und warum? Welche Faehigkeiten gehen dadurch verloren, und sind sie spaeter wiederherstellbar? Welche historischen Fehler duerfen sich nicht wiederholen?

Alte Gebaeude koennen umgenutzt werden, Traditionen koennen sich veraendern, Wissen kann korrigiert werden. Die Gruende und Folgen dieser Entscheidungen bleiben nachvollziehbar. Fortschritt darf nicht bedeuten, das Gedaechtnis der Gemeinschaft zu loeschen.

## 15. Natur- und Umweltgrenzen

Je Einrichtung wird geprueft: Wasserentnahme und Grundwasserneubildung, Bodenfruchtbarkeit und Erosion, Biodiversitaet und Lebensraeume, Materialherkunft und Materialkreislaeufe, Energieverbrauch und Emissionen, Abwasser und Schadstoffeintraege, Laerm und Licht, Flaechenverbrauch, Auswirkungen auf benachbarte Gemeinden.

Eine Loesung darf nicht auf Kosten anderer Doerfer oder zukuenftiger Generationen funktionieren. Unvermeidbare Eingriffe werden offengelegt, begrenzt und soweit moeglich ausgeglichen.

## 16. Messung und Bewertung

Je Standort wird eine dokumentierte Ausgangslage erfasst: Wasserverfuegbarkeit und Wasserqualitaet, Energiebedarf und Versorgungssicherheit, Nahrungsmittelversorgung, Boden- und Naturzustand, Gebaeudezustand und Reparaturbedarf, Gesundheits- und Hygienerisiken, Wissensbestand und Fachkraefteverfuegbarkeit, Erreichbarkeit und Barrierefreiheit, Krisenfaehigkeit und Wiederherstellungsdauer, Abhaengigkeiten von externen Lieferanten.

Messwerte, Annahmen, historische Daten und Simulationen werden getrennt gekennzeichnet. UNBEKANNT != BESTANDEN; das Statusmodell des Kompetenzregisters (ZIEL, IN_PRUEFUNG, BELEGT) bleibt unveraendert alleinverbindlich.

## 17. Historische Vergleichsforschung

Verglichen werden Erfolge, Grenzen, Ausfaelle, Anpassungen und Wissensverluste, ohne eine Kultur pauschal zum Ideal zu erklaeren:

- Petra: Tempel, Wasserfuehrung, Speicher, Terrassen, Landwirtschaft und Handelswege als zusammenhaengendes System; starke Abhaengigkeit der Architektur von der Wasserwirtschaft; Gebaeude verfallen ohne Pflege.
- Oman (Aflaj): Quellen, Kanaele, Felder, Siedlungen, Wachtuerme, Zeitmessung und gemeinschaftliche Wasserverteilung; teilweise seit Jahrhunderten in Betrieb; dokumentierte Gefahren: sinkende Grundwasserstaende und fehlende Gebaeudepflege.
- Angkor: Tempel und grosse Wasseranlagen, verbunden mit tausenden kleinerer Teiche, Siedlungen und Gemeinschaftstempeln; die Forschung beschreibt einen Wandel von dezentralen zu zentralisierten Versorgungsstrukturen und Druck durch jahrzehntelange Duerren mit extremen Monsunfluten. Lehre: Dezentralisierung allein schuetzt nicht vor regionweitem Klimawandel.
- Roemische Staedte: Wasserleitungen, Baeder, Strassen, Abwasser und oeffentliche Einrichtungen; nach dem Zerfall des Reichs ging viel Ingenieurwissen verloren.
- Keltische und germanische Landschaften: Hoehenbefestigungen, Siedlungen, Kultorte und regionale Herrschaftszentren.
- Mittelalterliche Kloester und Burgen: Landwirtschaft, Vorratshaltung, Handwerk, Bildung, Schutz und Verwaltung; Kloester als Wissensspeicher und Lehrwerkstaetten.

Quellenkategorie: UNESCO-Welterbe-Dokumentation und archaeologische Forschung (externes Wissen, hier nicht selbst vermessen; BELEGT nur als dokumentierte Forschung, nicht als eigene Messung).

## 18. Bildungs- und Kompetenzkreislauf (REUSE Block 23)

Wissen -> Anwenden -> Verstehen -> Weitergeben -> Verbessern -> Dokumentieren. Kompetenz = Wissen + Praxis + Verantwortung + Weitergabe. Kritische Faehigkeiten werden praktisch demonstriert und wiederholt geprueft. Bildung bleibt freiwillig, zugaenglich und lebenslang; unterschiedliche Talente, Interessen, koerperliche Faehigkeiten und Lebensphasen werden beruecksichtigt; Menschen mit Behinderungen erhalten gleichwertige Zugaenge. Die Bildungslogik bleibt allein in Block 23; dieses Modul liefert nur die Kulturlandschafts-Prueffragen dazu.

## 19. MAX-BEST-Pruefauftrag: 15 Fragen

1. Welche natuerlichen und gesellschaftlichen Voraussetzungen bestehen?
2. Welche Funktionen erfuellt das Bauwerk oder der Standort?
3. Mit welchen anderen Systemen ist es verbunden?
4. Welche Ressourcen benoetigt es?
5. Welche Folgen entstehen ausserhalb des Standorts?
6. Welche Risiken und Ausfallmoeglichkeiten bestehen?
7. Welche alternativen Verfahren gibt es?
8. Was passiert bei Krankheit, Krieg, Naturkatastrophe oder Machtwechsel?
9. Welche Kenntnisse werden benoetigt?
10. Wie werden diese Kenntnisse bewahrt und weitergegeben?
11. Wie kann das System repariert und angepasst werden?
12. Welche Funktionen bleiben ueber Generationen erhalten?
13. Welche Verbesserungen sind tatsaechlich messbar?
14. Welche Schaeden oder unbekannten Risiken bleiben?
15. Was passiert, wenn nichts veraendert wird?

## 20. Verbindliche Qualitaetsregeln

- Keine kuenstliche Perfektion behaupten.
- Keine unbelegten historischen Aussagen.
- Keine unbekannten Risiken als ausgeschlossen behandeln.
- Keine Abhaengigkeit von einer einzigen Person oder Institution.
- Keine irreversiblen Eingriffe ohne Pruefung und Zustimmung.
- Keine Verbesserung auf Kosten anderer Lebensbereiche.
- Keine Loeschung historischer Fehler oder negativer Erfahrungen.
- Keine unnoetige Ueberkomplexitaet.
- Jede kritische Funktion wird geprueft, dokumentiert und moeglichst wiederherstellbar gehalten.
- Absolute Vollstaendigkeit wird nicht behauptet.

## 21. Abschlussziel und Leitsatz

Ziel ist eine lernende, friedliche, vielfaeltige und langfristig lebensfaehige Kulturlandschaft. Sie soll Natur, Versorgung, Architektur, Bildung, Kultur und Verantwortung so miteinander verbinden, dass Menschen nicht nur heute gut leben koennen, sondern kommende Generationen das System verstehen, erhalten, veraendern und verbessern koennen.

Leitsatz: Nicht nur Bauwerke hinterlassen. Lebensfaehigkeit, Wissen, Verantwortung und eine intakte Umwelt hinterlassen. MAX-BEST: So autark wie sinnvoll, so vernetzt wie noetig.

## 22. Aenderungen gegenueber dem Betreiber-Entwurf (dokumentiert, nicht stillschweigend)

1. Triage-Stufen der Dokumentation (Abschnitt 7). Grund: Widerspruch zwischen Maximaldokumentation und der Regel gegen unnoetige Ueberkomplexitaet. Wirkung: Dokumentationslast richtet sich nach Kritikalitaet. Nachteil: Stufe-3-Wissen ist schwaecher gesichert.
2. Sorgearbeit und Pflegeoekonomie (Abschnitt 8). Grund: Demografie war ein Blindspot des Entwurfs. Wirkung: Pflege ist kritische Funktion mit 30-Prozent-Notfallplan. Nachteil: zusaetzliche Planungslast.
3. Konfliktloesung, Allmende und Recht (Abschnitt 9). Grund: Governance-Luecke des Entwurfs. Wirkung: Verteilungsstreit und Machtmissbrauch werden planbar. Nachteil: ein Regelwerk kann selbst neuen Konfliktstoff erzeugen.
4. Psychosoziale Belastbarkeit (Abschnitt 10). Grund: Wiederaufbau scheitert haeufig an Erschoepfung und Spaltung, nicht an Technik. Wirkung: Rituale und Trauerarbeit werden als resilienzstabilisierende Infrastruktur gefuehrt. Nachteil: schwer messbar.
5. One Health (Abschnitt 11). Grund: Tiere, Bestaeuber und Zoonosen fehlten als Pruefkategorie. Wirkung: gekoppelte Bewertung von Menschen-, Tier- und Umweltgesundheit. Nachteil: zusaetzliche Pruefkategorie.
6. Rotation unattraktiver Schluesselaufgaben (Abschnitt 12). Grund: Freiwilligkeit allein besetzt keine Abwasserwartung. Wirkung: Wartungsrollen inklusive Vertretung werden nachweisbar besetzt. Nachteil: Rotationsaufwand.
7. Fail-Log (Abschnitt 13). Grund: Fehlerloeschung aus Scham wiederholt Fehler. Wirkung: mindestens ein dokumentierter Fehlschlag pro Jahr im Offline-Archiv. Nachteil: ehrliche Fehlerkultur braucht Vertrauen.
8. Speichermedien-Ehrlichkeit (Abschnitt 6) und Klimawandel-Korrektiv (Abschnitt 17). Grund: zwei unaufgeloeste Annahmen des Entwurfs (digitale Archive und Dezentralisierung als alleinige Sicherheit). Wirkung: keine falsche Sicherheit. Nachteil: ehrliche Grenzen sind unbequemer als Verheissungen.

## 23. Ehrliche Grenzen und offene Fragen

- GEMERGT != WIRKUNG: Dieses Dokument ist NORM, keine Messung. Die physische Umsetzung ist NICHT_GEPRUEFT, bis vor Ort gebaut, gepflegt und gemessen wird.
- Historische Beispiele sind externes Wissen (UNESCO-Dokumentation, archaeologische Forschung), keine eigene Ausgrabung.
- Offene, ungepruefte Fragen: die maximale Dokumentationszeit pro Woche, die eine Gemeinschaft dauerhaft leisten kann; welches Medium 50 bis 100 Jahre ohne Strom uebersteht; wer im Knappheitsfall entscheidet, welches alte Wissen losgelassen wird.
- Absolute Vollstaendigkeit wird nicht behauptet.
