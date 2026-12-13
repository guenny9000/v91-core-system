# Adaptive Energie- und Versorgungsresilienz – V91 / Garten Edendorf

**Status:** [DESIGN] – Planungs- und Prüfraster (DOKUMENTIERT != IMPLEMENTIERT)  
**Bezug:** [Garten Edendorf – regionales Resilienzkonzept](GARTEN_EDENDORF_REGIONAL_RESILIENCE.md)  
**Ergänzung:** [Wiesenwissen Vogelsberg](GARTEN_EDENDORF_WIESENWISSEN_BNE.md)  
**Geltungsgrenze:** Dieses Dokument ist kein Anlagenentwurf, keine Genehmigung, keine Sicherheitsfreigabe und kein Nachweis realer Energieversorgung.

## 1. Leitprinzip: anpassungsfähig statt abhängig

Ein resilientes Versorgungssystem soll nicht auf eine einzige Energiequelle, einen einzigen Brennstoff, einen einzigen Lieferanten, ein einziges Netz oder eine einzelne Steuerung angewiesen sein.

**Nicht eine Technologie muss jede Krise überstehen. Das Gesamtsystem muss bei Ausfall einzelner Komponenten in einen sicheren, angepassten Betriebszustand wechseln können.**

Grundregeln:

- Bestehende, funktionierende Anlagen nicht vorschnell ersetzen. Erst Zustand, Nutzen, Risiken und Anpassungsmöglichkeiten prüfen.
- Vorhandene Technik nach Möglichkeit weiterverwenden, warten und reparieren.
- Energiequellen, Speicher, Umwandlung, Netze, Steuerungen und Verbraucher getrennt betrachten.
- Redundanz durch unterschiedliche, möglichst unabhängige Wege schaffen; nicht nur mehrere identische Geräte desselben Typs vorsehen.
- Kritische Funktionen priorisieren und nicht notwendige Lasten bei Engpässen geordnet reduzieren.
- Versorgungssicherheit, Gesundheit, Umwelt, Arbeitsschutz und rechtliche Anforderungen sind gleichrangige Planungsgrenzen.
- Keine Technologie wird allein aufgrund eines Schlagworts wie „erneuerbar“, „unterirdisch“, „Wasserstoff“ oder „grundlastfähig“ als sicher oder krisenfest eingestuft.
- Fehlende Messwerte und Prüfungen bleiben UNKNOWN.

## 1a. Bestandseinordnung und REUSE (NO_DUPLICATE_SYSTEMS)

Dieses Dokument ist ein Prüfraster [DESIGN]. Es ersetzt kein bestehendes V91-Modul und legt keine zweite Datenquelle, keinen zweiten Rechner und keine zweite Status-Taxonomie an.

| Thema | Bestehende Stelle (REUSE) |
|---|---|
| Energiebedarf, gleichzeitige Last, Speicher-Überbrückung | `controller/energie_bedarf.py` (`docs/V91-ENERGIE-BEDARF-V1.md`) |
| Notversorgung, Funk- und Bereitschaftsbewertung | `controller/emergency_supply.py` (Issue #519) |
| Wasser-Rückhalt, Zisternenstand, Regenertrag | `controller/wasserrueckhalt_bilanz.py` |
| Messgüte und Bezugssystem | `controller/kalibrierungs_bruecke.py` |
| Gesamtnutzen, Risiko, Effizienz | `controller/max_best_rechner.py` (alleinverbindlich) |
| Wasser-Fachrahmen, fünf Nutzungsstufen | `docs/GARTEN_EDENDORF_REGIONAL_RESILIENCE.md` Abschnitt 4 |
| Block- und Laststufen | `docs/V91-MAX-BEST-MASTERSTRUKTUR.md` |
| Wahrheitsregeln, Status-Sprache, KPI-Pflichtangaben | `docs/V91-REGIONAL-RESILIENCE-MONITOR.md` Abschnitte 2 und 4 |

Was dieses Dokument beiträgt, ist die Lücke dazwischen: eine gemeinsame Sprache für Betriebszustände und Ausfallszenarien, damit die vorhandenen Module dieselbe Lagebezeichnung verwenden. Messen, rechnen und schalten dürfen weiterhin nur die bestehenden, geprüften Pfade.

## 2. Mehrere Betriebszustände statt einer starren Energieplanung

Das System soll vorbereitete, klar definierte Betriebszustände besitzen. Die Umschaltung darf nur durch befugte Personen und nach geprüften Betriebsanweisungen erfolgen.

| Zustand | Lage | Grundprinzip |
|---|---|---|
| NORMAL | Netz und lokale Erzeugung verfügbar | Effizienter Regelbetrieb, Wartung, Speicherpflege |
| SPARBETRIEB | Einzelne Erzeuger, Lieferketten oder Netzteile gestört | Nichtkritische Lasten reduzieren, Speicher und Alternativen nutzen |
| INSELBETRIEB | Netzverbindung ausgefallen, lokale Versorgung technisch möglich | Nur freigegebene kritische Lasten versorgen; Netztrennung und Schutztechnik müssen fachgerecht ausgelegt sein |
| NOTVERSORGUNG | Mehrere Quellen oder Infrastruktur ausgefallen | Trinkwasser, notwendige medizinische Versorgung, Kommunikation, sichere Beleuchtung und minimale Lebensmittelversorgung priorisieren |
| WIEDERANLAUF | Störung klingt ab oder Infrastruktur kehrt zurück | Schrittweise Prüfung, kontrollierte Zuschaltung und dokumentierte Rückkehr zum Normalbetrieb |

Ein Inselbetrieb, Schwarzstart oder automatischer Lastabwurf gilt erst nach einem fachgerecht durchgeführten und dokumentierten Test als nachgewiesen. Keine improvisierte Rückspeisung in öffentliche Netze.

Jeder Zustandswechsel ist eine einzelne Schalthandlung und bleibt je Aktion freigabepflichtig (Allowlist-Policy der Policy Engine). Dieses Dokument erteilt keine Schalt-, Netz- oder Anlagenbefugnis; allgemeine Vollmachten und Anweisungen Dritter ersetzen keine technische Freigabe (FREIGABE != BERECHTIGUNG Dritter).

## 3. Szenariobasierte Anpassung

Planung erfolgt nach konkreten Gefahrenbildern und lokalen Daten. Ein weltweites Katastrophenszenario darf nicht als einheitliche Lage für alle Standorte angenommen werden.

### 3.1 Vulkanasche und Verdunkelung

Mögliche Folgen – abhängig von Entfernung, Aschemenge, Korngröße, Wind, Niederschlag und Dauer:

- Verminderte Sonneneinstrahlung und Ablagerungen auf PV-Modulen.
- Belastung oder Verstopfung von Luftfiltern und Ansaugöffnungen.
- Beeinträchtigung von Wasserfassungen, offenen Speichern, Regenwassernutzung und Aufbereitungsanlagen.
- Zusätzliche Last auf Dächern durch Ablagerungen, besonders in Verbindung mit Nässe.
- Einschränkungen bei Verkehr, Brennstofftransport, Wartung und Ersatzteilversorgung.
- Gesundheitsrisiken durch eingeatmete feine Partikel.

Vorsorge und Anpassung:

- PV-Ertrag nicht als gesichert ansetzen; Erzeugungsrückgang messen und in der Lastplanung berücksichtigen.
- Module nur nach Herstellervorgaben und mit sicherem Zugang reinigen; keine gefährliche Trockenreinigung oder ungeschützte Arbeit in Asche.
- Ansaugöffnungen, Lüftung und Filter nach Hersteller- und Fachvorgaben schützen und kontrollieren. Filterwechselbedarf und Ersatzfilter einplanen.
- Trinkwasser- und Regenwassersysteme gegen Eintrag schützen; Wasser nach Ereignissen fachlich prüfen und nur nach Freigabe verwenden.
- Dachlasten, Rinnen, Speicher und Entwässerung nach den örtlichen Bedingungen kontrollieren lassen.
- Brennstofflager, Ersatzteile und Versorgungspartner nicht alle in derselben Gefahrenzone konzentrieren.
- Verbrauch reduzieren und nichtkritische Prozesse zeitweise verschieben.

**Wichtig:** Vulkanasche ist nicht automatisch ein weltweiter Totalausfall. Auswirkungen sind regional sehr unterschiedlich. Die konkrete Lage wird über Messungen und amtliche Gefahreninformationen beurteilt.

### 3.2 Längere Dunkelheit, Kälte oder geringe Solarleistung

- Verbrauchsprofil und saisonale Erzeugung über mindestens ein vollständiges Jahr erfassen, sofern Daten verfügbar sind.
- Speicher nicht nur nach Nennkapazität, sondern nach nutzbarer Energie, Leistung, Temperaturverhalten, Alterung und Wiederaufladung bewerten.
- Wärmebedarf möglichst durch Dämmung, passive Maßnahmen, effiziente Wärmeerzeugung und geeignete Wärmespeicher senken.
- Wasserkraft, Wind, Biomasse, Netze und andere Quellen nur dort einbeziehen, wo Standort, Genehmigung, Ressourcennachhaltigkeit und Wartbarkeit dies tragen.
- Notstromaggregate sind zeitlich begrenzte Rückfallebenen, keine unbegrenzte Versorgung. Brennstoff, Abgasführung, Lärm, Wartung und sichere Aufstellung berücksichtigen.

### 3.3 Hochwasser, Dürre und Ausfall von Wasserinfrastruktur

- Energieversorgung und Wasserverfügbarkeit gemeinsam planen: Pumpen, Aufbereitung, Kühlung und Hygiene können voneinander abhängen.
- Elektrische Anlagen und Brennstofflager außerhalb plausibler Überflutungsbereiche planen; bestehende Anlagen fachlich bewerten.
- Wasserfassungen, Filter und Leitungen auf Sediment, Trübung und Kontamination prüfen.
- Wasserkraft nicht als sicher verfügbar voraussetzen: Niedrigwasser, Hochwasser, Treibgut, Sediment und ökologische Mindestanforderungen können Betrieb einschränken.
- Trinkwasser hat Vorrang vor nichtkritischer technischer Nutzung.

### 3.4 Sturm, Hitze, Frost und Lieferkettenausfall

- Lokale Netze, Leitungen, Dächer, Speicher, Kühlung und Steuerungen nach regionalen Gefahrenprofilen prüfen.
- Ersatzteile, Werkzeuge, Offline-Dokumentation und Fachkenntnisse dezentral sichern.
- Kritische Systeme so auslegen, dass Wartung und Reparatur auch ohne dauerhafte Cloud- oder Herstellerverbindung möglich bleiben, soweit technisch und rechtlich zulässig.
- Personal- und Fachkräfteausfall als eigenständiges Szenario behandeln; Vertretung und Wissenstransfer vorsehen.

## 4. Technologievergleich – keine pauschalen Sieger

Jede Option wird nach Wirkungsgrad, Verfügbarkeit, Lebenszyklus, Brennstoff- oder Rohstoffversorgung, Umweltfolgen, Wasserbedarf, Sicherheitsrisiken, Personal, Ersatzteilen, Genehmigung, Kosten und Wiederanlauf bewertet.

| Technologie | Möglicher Beitrag | Kritische Abhängigkeiten / Grenzen |
|---|---|---|
| Photovoltaik | Dezentrale Stromerzeugung, geringe bewegliche Teile | Einstrahlung, Asche/Staub/Schnee, Wechselrichter, Speicher, Ersatzteile |
| Windenergie | Ergänzende Erzeugung, auch bei geringer Solarleistung möglich | Windangebot, Standort, Genehmigung, Wartung, Netzanbindung |
| Wasserkraft | Planbare lokale Erzeugung an geeigneten Standorten | Wasserführung, Sediment/Treibgut, Ökologie, Wasserrecht, Bauwerkssicherheit |
| Batteriespeicher | Kurz- bis mittelfristige elektrische Pufferung und Regelung | Alterung, Temperatur, Leistung, Rohstoffe, Brandschutz, Ladequelle |
| Wärmespeicher | Entkopplung von Wärmeproduktion und Wärmebedarf | Speicherverluste, Platz, Temperaturbereich, Hygiene bei Warmwasser |
| Nachhaltige Biomasse / Biogas | Regelbare Energie bei geeigneter lokaler Reststoff- und Brennstoffbasis | Flächenkonkurrenz, Emissionen, Lagerung, Transport, Prozessstabilität |
| Kraft-Wärme-Kopplung | Gleichzeitige Strom- und Wärmenutzung | Brennstoff, Wartung, Abgasreinigung, Wärmeabnehmer |
| Wasserstoff | Speicher- und Energieträger für bestimmte Anwendungen und längere Zeiträume | Muss erst hergestellt werden; Umwandlungsverluste, Speicher, Transport, Leckage- und Sicherheitsfragen |
| Fossile Kraftwerke | Können in bestehenden Energiesystemen regelbare Leistung bereitstellen | Brennstofflogistik, Emissionen, Kühlung, Filter, Abhängigkeit von Transport und Infrastruktur |
| Kernenergie | Kann in dafür ausgelegten Stromsystemen kontinuierliche Stromerzeugung beitragen | Hohe technische und regulatorische Anforderungen, Kühlung, Fachpersonal, Brennstoffkreislauf, Abfall, Notfallplanung und lange Vorlaufzeiten |

Diese Tabelle ist ein Screening, keine Rangliste und keine Empfehlung zum Bau einer bestimmten Anlage.

## 5. Besondere Klarstellung: Wasserstoff

Wasserstoff ist kein Primärenergieträger, der einfach verfügbar ist, sondern ein Energieträger, dessen Herstellung Energie benötigt.

- Bei der Nutzung in einer Brennstoffzelle entsteht hauptsächlich Wasser; bei Verbrennung entsteht Wasserdampf.
- Daraus folgt nicht, dass Wasserstoff automatisch klimaneutral, effizient oder jederzeit verfügbar ist.
- Die gesamte Kette muss bilanziert werden: Herstellung, Stromquelle, Kompression oder Verflüssigung, Transport, Speicherung und Rückverstromung.
- Wasserstoff kann für ausgewählte Speicher-, Industrie- oder Mobilitätsaufgaben sinnvoll sein, ist aber nicht automatisch die beste kurzfristige Notstromlösung.
- Wasserstoffsysteme benötigen dafür ausgelegte Anlagen, Sensorik, Lüftung, Explosionsschutz, Wartung und geschultes Personal.

Die Entscheidung erfolgt anhand des konkreten Einsatzfalls und einer vollständigen Energiebilanz, nicht allein anhand des bei der Nutzung entstehenden Wassers.

## 6. Besondere Klarstellung: Kohle und andere Verbrennungsanlagen

Kohle kann in bestehenden Kraftwerken regelbare Energie liefern, ist aber in einer Asche- oder Luftbelastungslage nicht automatisch die robuste Wahl.

Zu prüfen sind insbesondere:

- Brennstoffvorrat und Transportfähigkeit.
- Luftansaugung, Filter, Abgasreinigung und Wartungszugang.
- Kühlwasserverfügbarkeit und Temperatur.
- Asche- und Reststoffbehandlung.
- Arbeitsschutz und Luftqualität.
- Abhängigkeit von zentralen Anlagen und langen Lieferketten.

Dies gilt sinngemäß auch für Öl, Gas, Dieselaggregate und Biomasseanlagen: Jede Verbrennungstechnik braucht geeignete Brennstoffe, Luft, Wartung und sichere Abgasführung.

## 7. Besondere Klarstellung: Kernenergie und unterirdische Bauweise

Kernenergie darf in einem regionalen Resilienzvergleich sachlich berücksichtigt werden. Daraus folgt keine pauschale Empfehlung für ein lokales Kleinkraftwerk und erst recht keine Annahme, dass eine unterirdische Bauweise eine Anlage automatisch sicher macht.

Zu beachten:

- Kerntechnische Anlagen benötigen einen vollständigen, gesetzlich geregelten Sicherheits- und Genehmigungsrahmen.
- Unterirdische Lage kann einzelne äußere Einwirkungen mindern, kann aber Zugang, Wärmeabfuhr, Überflutung, Belüftung, Wartung, Evakuierung und Notfallmaßnahmen erschweren.
- Kühlung und sichere Wärmeabfuhr müssen auch bei Stromausfall und extremen Umweltbedingungen gewährleistet sein.
- Brennstoffversorgung, qualifiziertes Personal, Abfallmanagement, unabhängige Aufsicht und langfristige Stilllegung gehören zur Gesamtbilanz.
- Kleine modulare Reaktoren oder andere neue Konzepte gelten nicht allein aufgrund ihrer Bezeichnung als verfügbar, wirtschaftlich oder standortgeeignet. Reifegrad, Zulassung und Betriebserfahrung sind einzeln nachzuweisen.

Für Garten Edendorf wird Kernenergie daher als möglicher Bestandteil der überregionalen Energieversorgung beobachtet, nicht als improvisierbare Dorfanlage geplant. Lokale Resilienz darf nicht davon abhängen, dass eine neue Kernanlage gebaut wird.

## 8. Priorisierte Lasten und lokale Inselversorgung

Für jeden Standort wird eine Lastenliste erstellt. Die Reihenfolge ist lokal und mit den Betroffenen festzulegen. Medizinisch notwendige Versorgung und Menschen mit besonderem Unterstützungsbedarf müssen ausdrücklich berücksichtigt werden.

Beispielhafte Funktionsgruppen:

1. Trinkwasser, Hygiene und notwendige Wasseraufbereitung.
2. Medizinisch notwendige Geräte und sichere Versorgung besonders gefährdeter Personen.
3. Kommunikation, Warnmeldungen und Notbeleuchtung.
4. Lebensmittelkühlung und -lagerung, soweit erforderlich.
5. Pumpen, Steuerungen und Anlagen, deren Ausfall andere kritische Funktionen gefährdet.
6. Wärmeversorgung nach Witterung und Schutzbedarf.
7. Produktion, Werkstätten und gemeinschaftliche Einrichtungen nach verfügbarer Leistung.
8. Komfort- und nichtkritische Verbraucher, die zeitweise verschoben werden können.

Jede Gruppe erhält Leistungsbedarf, tägliche Energiemenge, Anlaufstrom, zulässige Unterbrechung, alternative Versorgung und verantwortliche Rolle.
Die Überbrückungsdauer einer Gruppe wird nicht geschätzt, sondern abgeleitet: nutzbare Speicherenergie geteilt durch gleichzeitige Last (REUSE `controller/energie_bedarf.py`). Sie bleibt NICHT_GEPRUEFT, solange keine Zählerdaten vorliegen. Eine Kennzahl gilt erst mit Ausgangswert, Messzeitraum, Messmethode und verantwortlicher Stelle (`docs/V91-REGIONAL-RESILIENCE-MONITOR.md` Abschnitt 4); ohne diese vier Angaben ist sie UNKNOWN und wird weder interpoliert noch als Planungsgrundlage ausgegeben.

Ein lokales Mikronetz braucht fachgerecht ausgelegte Schutztechnik, Erdung, Selektivität, Netztrennung, Lastmanagement und sichere Wiederzuschaltung. Arbeiten an Netz- und Hochspannungssystemen sind ausschließlich qualifizierten Fachkräften vorbehalten.

## 9. Mess- und Entscheidungsmodell

Vor jeder Technologieentscheidung werden mindestens diese Daten erfasst:

- Elektrische Lastgänge und Spitzenleistung.
- Wärmebedarf und saisonale Verteilung.
- Erzeugungsprofile und tatsächliche Ausfallzeiten.
- Speicherzustand, nutzbare Kapazität und Lade-/Entladeleistung.
- Wasserbedarf und Wasserverfügbarkeit.
- Brennstoff-/Rohstoffverbrauch und gesicherte Lieferwege.
- Wartungsstunden, Ersatzteile, Qualifikationen und Ausfallursachen.
- Lebenszykluskosten und Umweltwirkungen.
- Kritische Abhängigkeiten von Cloud, Netz, Lieferanten, Software und Fachpersonal.

### Prüfstatus (kanonische Sprache)

Jede Aussage in diesem Dokument trägt genau einen Status der bestehenden V91-Status-Taxonomie. Eine eigene Skala wird bewusst nicht eingeführt: KEINE eigene Status-Taxonomie, NO_DUPLICATE_SYSTEMS.

| Status | Bedeutung | Mindestnachweis |
|---|---|---|
| [VISION] | Idee oder Zielbild | – |
| [DESIGN] | Prüfraster oder Architektur definiert | Dokument mit Grenzen |
| [IMPLEMENTIERT] | Code vorhanden | Commit auf main |
| [GETESTET] | Test erfolgreich dokumentiert | CI-Run am exakten Head |
| [VERIFIZIERT] | Nachweis liegt vor | Messung oder Protokoll mit Quelle |
| [PRODUKTIV] | real genutzt | Laufzeit-Evidenz, vom Betreiber bestätigt |
| [AUDITIERT] | unabhängig geprüft | Prüfung durch zweite, unabhängige Stelle |

Quelle: `docs/V91-REGIONAL-RESILIENCE-MONITOR.md` Abschnitt 2. Für Bewertungen gilt zusätzlich MAX-BEST 2.0 mit Reifegrad (VERFÜGBAR / IN ENTWICKLUNG / FORSCHUNG / VISION) und Prüfstatus (BELEGT / NICHT_GEPRUEFT / NICHT_VERFUEGBAR). Umgangssprachliche Zwischenstufen wie „Annahme“, „gemessen“ oder „getestet“ sind keine eigenen Statuswerte, sondern Planungsannahme, Messung oder [GETESTET].

Dieses Dokument selbst steht auf [DESIGN]: Raster vorhanden, Messung und Betrieb nicht nachgewiesen.

Modellrechnungen, Simulationen und Literaturwerte werden nicht als Messwerte ausgegeben. Ein erfolgreicher Test unter Normalbedingungen beweist nicht automatisch Krisenfestigkeit.

### Versicherbarkeit, Haftung und Betriebspflichten

Resilienz ist auch eine Frage von Schaden, Haftung und Nachweisbarkeit. Vor jeder Investition ist zu klären:

- Welche Schäden sind versicherbar, welche sind ausdrücklich ausgeschlossen (zum Beispiel Ascheablagerung, Hochwasser an Elektroanlagen, unsachgemäße Eigenreparatur)?
- Welche Betreiberpflichten entstehen (Wartung, wiederkehrende Prüfungen, Dokumentation, Fachbetriebsvorbehalt) und wer nimmt sie wahr?
- Welche Dokumentation braucht ein Schadensfall, damit Ursache und Verlauf belegbar sind? Ein Betriebsbuch mit Messwerten, Schalthandlungen und Wartungen ist Voraussetzung, nicht Kür.
- Wer haftet bei improvisierter Rückspeisung oder bei Betrieb ohne Freigabe? Diese Fälle müssen benannt und ausgeschlossen sein, bevor gebaut wird.

Versicherbarkeit ist eine Planungsgrenze, keine Deckungszusage. Ob und zu welchen Bedingungen Schutz besteht, entscheidet der Versicherer im Einzelfall.

## 10. Entscheidungsregel für MAX-BEST

Bei einer Störung wird nicht reflexartig eine Technologie hoch- oder heruntergefahren. Die Entscheidung folgt dieser Reihenfolge:

1. Lagebild und Warnungen aus verlässlichen Quellen prüfen.
2. Menschen, Trinkwasser, Wärme und medizinisch notwendige Versorgung schützen.
3. Zustand jeder verfügbaren Energiequelle und Infrastruktur messen.
4. Gefahren und Nebenwirkungen der möglichen Betriebsarten prüfen.
5. Nichtkritische Lasten geordnet reduzieren.
6. Sichere, geprüfte Alternativen zuschalten.
7. Wirkung, Emissionen, Vorräte und Ausfallrisiken überwachen.
8. Nach der Lage die Rückkehr zum Normalbetrieb kontrolliert und dokumentiert durchführen.

Wenn Daten fehlen, wird kein riskanter Betriebswechsel behauptet oder automatisch ausgelöst. Es gilt der sichere, fachlich vorgesehene Zustand.

## 11. Umsetzung in Garten Edendorf

Für den Vogelsberg-Piloten werden zunächst keine neuen Großanlagen vorausgesetzt. Die sinnvolle Reihenfolge ist:

1. Reale Strom-, Wärme- und Wasserbedarfe aufnehmen.
2. Vorhandene Infrastruktur, Netzanschlüsse und mögliche lokale Ressourcen erfassen.
3. Kritische Lasten und Abhängigkeiten dokumentieren.
4. Kleine, wartbare und rechtlich zulässige Ergänzungen prüfen.
5. Speicher, Lastmanagement und manuelle Alternativen bewerten.
6. Ausfallübungen und Wiederanlauftests mit Fachpersonal planen.
7. Erst danach Investitionen, Fördermittel und mögliche Kooperationsmodelle vergleichen.

Die regionale Ebene kann unterschiedliche Energiequellen und größere Anlagen einbeziehen. Das Dorf selbst soll jedoch nicht von einer einzigen überregionalen Anlage abhängig werden. Nachbarschaftliche Unterstützung bleibt freiwillig und gegenseitig.

## 12. Selbstbindung

- Dieses Dokument ist ein Prüfraster [DESIGN]; es ist kein Anlagenentwurf, keine Betriebsanweisung und keine Sicherheitsfreigabe.
- Es erteilt keine Schalt-, Netz- oder Anlagenbefugnis. Reale Eingriffe bleiben je Aktion allowlist-pflichtig.
- Es behauptet keine Krisenfestigkeit, keine Messwerte und keine Genehmigungsfähigkeit. DOKUMENTIERT != IMPLEMENTIERT != GETESTET != PRODUKTIV.
- Fehlende Daten bleiben UNKNOWN und NICHT_GEPRUEFT; es gibt keinen 0-Ersatz und keine geschätzte Kennzahl.
- Änderungen an diesem Dokument laufen über Pull Request mit CI am exakten Head und einer Änderungslog-Zeile (Regel #138).

## 13. Noch offene Nachweise

Derzeit nicht belegt sind:

- konkreter Garten-Edendorf-Standort und dessen Gefahrenprofil,
- reale Lastgänge, Energieerzeugung und Speicherwerte,
- Netzanschluss- und Inselbetriebsfähigkeit,
- örtliche Wasser- und Brennstoffverfügbarkeit,
- genehmigungsfähige Anlagenkonfigurationen,
- Kosten, Lieferangebote und Wartungsverträge,
- real durchgeführte Störfall- oder Wiederanlauftests,
- Förderfähigkeit konkreter Energieanlagen,
- Versicherungsschutz, Betreiberpflichten und Haftung für die vorgesehenen Betriebszustände,

Diese Punkte bleiben UNKNOWN, bis geeignete Daten und Prüfberichte vorliegen.

**Leitsatz:** Vielfalt schafft Optionen. Messung entscheidet. Sicherheit begrenzt. Anpassung erhält die Versorgung. Keine einzelne Technologie darf zum einzigen Rettungsanker werden.
