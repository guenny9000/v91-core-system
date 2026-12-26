# Garten Edendorf: Pflanzen-, Heilpflanzen- und Pilzlernblock

**Status:** DOCUMENTED / ENTWURF. Keine lokale Anbau-, Ertrags-, Gesundheits- oder Produktionswirkung nachgewiesen.  
**Projektbezug:** Issue #779; Ergaenzung zu `GARTEN_EDENDORF_REGIONAL_RESILIENCE.md`, `GARTEN_EDENDORF_BILDUNG_KREISLAUF_KRISENKOMPETENZ.md`, `GARTEN_EDENDORF_WIESENWISSEN_BNE.md` und `V91-SAATGUT-NACHWEIS.md`.  
**Zweck:** Ein gemeinsames, lernbares und regional pruefbares Register fuer Nahrungspflanzen, Heil- und Gewuerzpflanzen, Dauerkulturen und Speisepilze. Dieses Dokument legt keine zweite Saatgut- oder Kompetenzdatenbank an.

## 1. Leitgedanke

Nicht moeglichst viele Arten sammeln, sondern Pflanzen und Pilze nach ihrem belegten Nutzen, ihren Grenzen und ihren Wechselwirkungen auswaehlen.

Jede Kultur wird nach diesen Funktionen bewertet:

1. Grundversorgung: Energie, Protein, Fett, Mikronaehrstoffe und essbare Menge.
2. Gesundheit und Wissen: traditionelle Verwendung, Inhaltsstoffe, klinische Evidenz und Risiken getrennt.
3. Oekologie: Boden, Bestaeuber, Lebensraeume, Wasserbedarf und Nebenwirkungen.
4. Autarkie: Vermehrbarkeit, Lagerfaehigkeit, Saatgut-/Kulturmaterial, Werkzeuge und externe Abhaengigkeiten.
5. Kreislauf: geeignete Reststoffe, Kompostierbarkeit und sichere Rueckfuehrung.
6. Bildung: sichere Lernaufgabe, Bestimmung, Ernte, Verarbeitung und Wissensweitergabe.

**MAX-BEST:** Moeglichkeit -> Pruefung -> Nachweis -> Nutzen -> Monitoring -> Verbesserung -> erneute Pruefung.

## 2. Registerstruktur und Status

Das vorhandene Saatgutwerkzeug bleibt die einzige technische Quelle fuer Saatgut-Chargen und Keimproben: `controller/seed_inventory.py`, `controller/saatgut_nachweis.py`, `controller/uas_record.py` und `controller/evidence_report.py`. Dieses Dokument fuehrt keine zweite Keimstatistik, keinen zweiten Validator und kein paralleles Kompetenzregister ein.

Fachliche Datensaetze erhalten mindestens:

- `record_id`: stabile Kennung, z. B. PLANT-001 oder FUNGI-001.
- `common_name`, `scientific_name`, `cultivar_or_strain`: gebrauchter Name, botanischer Name und Sorte/Stamm, soweit bekannt.
- `guild`: Grundnahrung / Wurzel-Knolle / Blatt-Frucht / Heil-Gewuerz / Dauerkultur / Pilz.
- `edible_parts`, `non_edible_or_toxic_parts`: essbare und nicht essbare Pflanzenteile.
- `site_requirements`: Licht, Temperatur, Boden/Substrat, Wasser, Belueftung und Saison.
- `propagation`: Samen, Knolle, Teilung, Steckling, Wurzelstueck oder Pilzbrut.
- `food_role`: Energie, Protein, Fett oder Mikronaehrstoff-Ergaenzung; keine Schaetzung ohne Quelle.
- `traditional_use`: Ueberlieferung mit Herkunft, Zeitraum und Quelle.
- `evidence_level`: TRADITION / LABOR / OBSERVATIONAL / CLINICAL / GUIDELINE.
- `risks`: Verwechslung, Allergie, Kontamination, Nebenwirkungen, Lager- und Hygienerisiken.
- `local_status`: UNKNOWN / CANDIDATE / TRIAL / ESTABLISHED / DISCONTINUED.
- `evidence_refs`: Quelle, Datum, Messmethode, Beleg und Einschraenkung.

Reality-First-Status: UNKNOWN -> DOCUMENTED -> IMPLEMENTED -> TESTED -> VERIFIED -> AUDITED -> PRODUCTION. Eine Art im Register ist noch keine Kultur vor Ort. Ein Saatguteintrag ist noch keine Keimprobe. Ein Versuch ist noch kein belastbarer Ertragsnachweis.

## 3. Pflanzen-Gilden fuer die regionale Pruefung

Die folgenden Arten sind Kandidaten fuer eine Standortpruefung, keine Anbauempfehlung fuer eine konkrete Parzelle. Winterhaerte, Sorte, Boden, Wasser, Schaedlinge, Ertrag und rechtliche Grenzen sind vor Ort zu pruefen.

### 3.1 Unterirdische und bodennahe Nahrung

| Kandidat | Essbarer Teil / Funktion | Vermehrung | Pruefpunkte |
|---|---|---|---|
| Kartoffel | Knolle; wichtige Staerke- und Energiequelle | Pflanzknolle | Krautfäule, Lagerung, Fruchtfolge, Gruenfaerbung und Solanin |
| Topinambur | Knolle; lagerfaehig im Boden | Knollen | Kann stark wuchern; Flaeche begrenzen und Erntezugang sichern |
| Moehre | Speicherwurzel; Mikronaehrstoff-Ergaenzung | Samen | Bodenstruktur, Sorte, Lagerverluste |
| Pastinake | Speicherwurzel; Energie und Geschmack | Samen | Keimung, Kulturzeit, sichere Bestimmung |
| Schwarzwurzel | Wurzelgemuese | Samen | Arbeitsaufwand, Ernte und Lagerung |
| Rote Bete | Speicherwurzel; vielseitige Kuechennutzung | Samenknauel | Sortenwahl, Lagerung, Nitrat-/Bodenbedingungen |
| Meerrettich | Wurzel als Gewuerz; Senfoel-System | Wurzelstuecke | Ausbreitung, Ernte, Schaerfe und individuelle Vertraeglichkeit |

Wurzel- und Knollenkulturen koennen Ernte und Lagerung ergaenzen, ersetzen aber keine Flaechen-, Naehrstoff- und Kalorienbilanz. Eine unterirdische Lagerung oder Kultivierung ist nur nach Pruefung von Grundwasser, Radon, Feuchte, Drainage, Lueftung, Brandschutz und Fluchtwegen zulaessig.

### 3.2 Oberirdische Grund- und Ergaenzungskulturen

| Kandidat | Hauptfunktion | Vermehrung | Pruefpunkte |
|---|---|---|---|
| Ackerbohne / Erbse | Protein-Ergaenzung; Leguminosen | Samen | Sorten, Rankhilfe, Verarbeitung, Fruchtfolge |
| Busch-/Stangenbohne | Protein und Erntevielfalt | Samen | Rohverzehr vermeiden; Bohnen ausreichend garen |
| Getreide (Hafer, Roggen, Gerste, Weizen je Standort) | Energie und Lagerfaehigkeit | Samen | Flaeche, Erntetechnik, Verarbeitung, Fruchtfolge |
| Kuerbis | Frucht; Energie und Lagerkueche je Sorte | Samen | Sortenreinheit; keine bitteren Zier-/Kreuzungsfruechte verzehren |
| Kohlarten | Vitamin- und Mineralstoff-Ergaenzung | Samen/Jungpflanze | Kohlhernie, Fruchtfolge, Lagerung |
| Zwiebel / Knoblauch | Kuechen- und Gewuerzfunktion | Samen/Steckzwiebel/Zehen | Lagerung, Sorten und Pflanzenkrankheiten |
| Sonnenblume | Samen und Oelpotenzial | Samen | Ertrag, Pressung, Lagerung und Vogelfrass |
| Raps | Oel-Potenzial | Samen | Anbau- und Verarbeitungstechnik, Lebensmittelsicherheit; nur mit realer Bilanz |

Hülsenfruechte, Getreide und Oelfruechte sind fuer eine vollstaendige Versorgung wichtiger als eine grosse Vielfalt kalorienarmer Blatt- und Gewuerzpflanzen. Die konkrete Bilanz braucht Einwohnerzahl, Flaeche, Ernteverluste, Lagerung, Wasser und Arbeitszeit.

### 3.3 Heil- und Gewuerzpflanzen

| Kandidat | Tradition / heutige Einordnung | Sicherheits- und Evidenzgrenze |
|---|---|---|
| Kapuzinerkresse (Tropaeolum majus) | Essbare Blaetter, Blueten und junge Samen; Glucosinolat-/Senfoel-Chemie | Antimikrobielle Laborbefunde sind kein Beweis fuer eine Behandlung von Infektionen mit der frischen Pflanze |
| Meerrettich (Armoracia rusticana) | Wurzel als Lebensmittel und traditionelle Pflanzenanwendung | Reizt Schleimhaeute; konzentrierte Arzneimittelanwendung nicht mit Kuechenverwendung gleichsetzen |
| Kapuzinerkresse + Meerrettich | Bestimmte standardisierte Kombinationen wurden klinisch untersucht | Studienergebnisse gelten fuer untersuchte Praeparate und Indikationen, nicht automatisch fuer selbst gemischte Hausmittel |
| Thymian (Thymus vulgaris) | Gewuerz und traditionelle Anwendung bei Husten | Praeparat, Dosis und Indikation sind entscheidend |
| Salbei (Salvia officinalis) | Gewuerz und traditionelle Anwendung im Mund-/Rachenbereich | Thujongehalt und konzentrierte/innerliche Anwendung beachten |
| Kamille (Matricaria recutita) | Traditionelle Anwendung, u. a. fuer Magen-Darm und aeusserliche Pflege | Korbbluetler-Allergie und Produktqualitaet beachten |
| Spitzwegerich (Plantago lanceolata) | Traditionelle Anwendung bei Reizungen im Mund-/Rachenraum und Husten | Klinische Evidenz je Anwendung begrenzt; Wildsammlung nur sauber und sicher bestimmt |
| Ringelblume (Calendula officinalis) | Traditionelle aeusserliche Hautpflege | Keine sterile Wundbehandlung; Allergien moeglich |
| Schafgarbe (Achillea millefolium) | Traditionelle Kraeuteranwendung | Verwechslung und Korbbluetler-Allergie beachten |

**Historische Einordnung:** Kapuzinerkresse stammt aus Suedamerika und kam erst nach dem Beginn des europaeischen Kolonialhandels nach Europa. Sie ist daher keine klassische mittelalterliche europaeische Klostergartenpflanze. Spaetere Kraeuter- und Volksheilkunde ist von antiker oder mittelalterlicher Ueberlieferung zu unterscheiden. Fuer jede historische Behauptung werden Quelle, Ort und Zeitraum benoetigt.

**Medizinische Grenze:** Pflanzenregister und Lernblock sind keine Therapieanweisung. Bei Infektionszeichen, starken Beschwerden, Fieber, Atemnot, Flankenschmerz oder Verschlechterung ist medizinische Abklaerung erforderlich. Heilpflanzen koennen Arzneimittelwirkungen, Allergien und Nebenwirkungen haben.

### 3.4 Mehrjaehrige Nahrung und Dauerkulturen

| Kandidat | Funktion | Vermehrung | Pruefpunkte |
|---|---|---|---|
| Johannis-/Stachelbeere | Frucht, Vitamine und Verarbeitung | Steckling/Absenker | Sorten, Pilzkrankheiten, Schnitt |
| Himbeere | Frucht | Auslaeufer | Ausbreitung, Rank-/Drahtsystem, Ernte |
| Apfel/Birne | Frucht, Lagerung und Verarbeitung | Veredelung | Unterlage, Bestaeubung, Lagerkrankheiten |
| Haselnuss | Nuss und Fett-/Energie-Ergaenzung | Pflanzgut/Vermehrung | Jahre bis Ertrag, Sortenbestaeubung, Flaeche |
| Rhabarber | Stiele; mehrjaehrige Kultur | Teilung | Nur Blattstiele essen; Blaetter nicht verzehren |
| Spargel | Mehrjaehrige Kultur | Jungpflanzen/Samen | Lange Standzeit, Pflege und Erntefenster |

Mehrjaehrig bedeutet nicht pflegefrei oder sofort ertragreich. Pflanzabstand, Bestaeubung, Ertragsbeginn, Schnitt, Schaedlinge und Klimaresilienz sind zu dokumentieren.

## 4. Eigenes Pilzmodul – Nahrung aus geeignetem Reststoff

Pilze sind ein eigenstaendiger Produktionszweig und werden nicht als Unterpunkt von Gemuese behandelt. Sie betreiben keine Photosynthese. Viele Kulturpilze benoetigen kein Sonnenlicht als Energiequelle; fuer normale Fruchtkoerperentwicklung brauchen Arten wie Austernseitlinge und Shiitake jedoch geeignete Lichtreize. Champignons koennen weitgehend dunkel kultiviert werden. Lichtbedarf, Temperatur, Luftfeuchte, Frischluft/CO2 und Substrat sind artspezifisch.

| Pilz | Geeigneter Kulturweg (zu pruefen) | Rolle | Grenzen |
|---|---|---|---|
| Austernseitling (Pleurotus ostreatus) | Pasteurisiertes, geeignetes Stroh oder zugelassene saubere Holzsubstrate | Relativ zugangliche Lern- und Speisepilzkultur | Hygiene, Schimmelkonkurrenz, Frischluft, Feuchte |
| Shiitake (Lentinula edodes) | Geeignete Laubholzstaemme oder fachgerecht vorbereitetes Substrat | Langfristige Holzstamm-/Substratkultur | Laengere Kulturzeit, Holzart, Feuchte und Temperatur |
| Champignon (Agaricus bisporus) | Fachgerecht hergestellter und hygienisch kontrollierter Kompost | Kultur in lichtarmen Raeumen | Kompostierung, Hygiene, Klima und Schaedlingskontrolle |
| Reizker (Lactarius deliciosus-Gruppe) | Mykorrhizapilz mit lebenden passenden Wirtsbaeumen | Regionale Waldbeobachtung und fachkundige Speisepilzkunde | Kein einfacher Substrat-Zuchtpilz; nicht als planbare Krisenproduktion ansetzen |

**Wichtige Trennung:** Austernseitling, Shiitake und Champignon sind realistische Kandidaten fuer kontrollierte Kulturversuche. Reizker leben in Symbiose mit passenden Baeumen und sind nicht wie Austernseitlinge auf Stroh zu kultivieren. Wildpilze bleiben Naturbeobachtung und saisonale Zusatznahrung, keine garantierte Grundversorgung.

### 4.1 Pilze und Ernaehrung

Frische Speisepilze enthalten viel Wasser. Sie liefern je nach Art Ballaststoffe, B-Vitamine, Mineralstoffe und Protein, aber meist deutlich weniger Energie als Getreide, Kartoffeln, Oelfruechte oder Nuessse. Sie sind eine wertvolle Ergaenzung, kein alleiniger Kalorien- oder Proteinplan. Vitamin-D-Gehalte variieren stark und haengen unter anderem von Art und UV-Exposition ab; keine pauschale Versorgung behaupten.

### 4.2 Pilzraum und Licht

Vor einem Kulturversuch werden getrennt gemessen:

- Temperatur und Verlauf,
- relative Luftfeuchte,
- Frischluftwechsel und CO2,
- Lichtdauer und Beleuchtungsstaerke passend zur Art,
- Substratart, Herkunft, Feuchte und Vorbehandlung,
- Kontaminations-/Schimmelereignisse,
- Erntemasse frisch und gegebenenfalls Trockenmasse,
- Arbeitszeit, Wasser und Energie.

Dunkelheit allein macht einen Raum nicht pilztauglich. Dauerfeuchte, schlechte Lueftung und Schimmel koennen Gesundheit und Ernte gefaehrden. Unterirdische Raeume benoetigen vor Nutzung eine bauliche und gesundheitliche Eignungspruefung (Radon, Grundwasser, Drainage, Lueftung, Fluchtweg, Brandschutz). Ein Keller ist nicht automatisch geeignet.

### 4.3 Reststoffkreislauf

Moeglicher Kreislauf: geeignete Pflanzenreste/Holz -> kontrolliertes Substrat -> Pilzkultur -> geerntete Nahrung -> verbrauchtes Substrat -> Pruefung und geeignete Kompostierung -> Bodenverbesserung.

Nicht jeder Reststoff ist geeignet. Lackiertes, behandeltes, verschmutztes, schimmelbelastetes oder unbekannt kontaminiertes Material ist ausgeschlossen. Substrat wird nicht automatisch als sicherer Kompost oder Duenger freigegeben. Art, Herkunft, Prozess, Kontamination und lokale Vorgaben bestimmen die weitere Nutzung.

## 5. Kombinationen und funktionale Gruppen

Pflanzenkombinationen werden nach nachgewiesener Funktion bewertet, nicht nach Schlagworten wie Mischkultur oder Synergie.

Beispiele fuer Pruefgruppen:

- **Kalorienbasis:** Kartoffel/andere Knollen + Getreide + geeignete Lagerkulturen.
- **Protein:** Bohnen/Erbsen/Ackerbohnen + weitere regionale Proteinquellen.
- **Fett:** Nuesse und Oelfruechte; Press- und Lagertechnik gesondert bilanzieren.
- **Mikronaehrstoffe und Kueche:** Kohl, Wurzelgemuese, Beeren, Kraeuter.
- **Senfoel-Pflanzengruppe:** Kapuzinerkresse und Meerrettich; Kuechen- und Arzneimittelanwendung strikt unterscheiden.
- **Pilzsubstratgruppe:** Holz-/Strohsubstrate fuer passende Kulturpilze; Reizker separat als Mykorrhiza-Waldpilz fuehren.
- **Boden- und Lebensraumgruppe:** Leguminosen, mehrjaehrige Kraeuter, Blueten- und Rueckzugsbereiche; Wirkung nur mit Baseline und Beobachtung belegen.

Mischkultur ersetzt keine Fruchtfolge, Pflanzenhygiene, Sortenpruefung oder Naehrstoffbilanz.

## 6. Ernte, Lagerung und Lebensmittelsicherheit

- Jede Art und jeder essbare Pflanzenteil muessen sicher bestimmt sein.
- Keine unbekannten Wildpflanzen oder Pilze verzehren. Pilzbestimmung bei Unsicherheit durch eine qualifizierte Pilzsachverstaendige oder einen anerkannten Pilzberater pruefen lassen.
- Keine Ernte von Strassenraendern, belasteten Flaechen, behandelten Holzsubstraten oder kontaminierten Boeden ohne Untersuchung.
- Kartoffeln mit Gruenfaerbung oder bitterem Geschmack nicht als normale Speisekartoffeln verwenden; Solaninrisiko beachten.
- Bohnen ausreichend garen; rohe Bohnen sind gesundheitsschaedlich.
- Rhabarberblaetter nicht essen.
- Pilze frisch und hygienisch verarbeiten, kuehlen und nicht roh als Vorrat lagern. Trocknung, Einfrieren oder andere Konservierung nur mit geeigneten, artspezifischen Verfahren.
- Fermentation und Einmachen brauchen sichere, erprobte Verfahren; ein Rezept ohne Prozesskontrolle ist kein Haltbarkeitsnachweis.
- Bei Krisenereignissen Pflanzen, Wasser, Staub und Substrate vor Nutzung auf moegliche Kontamination pruefen.

## 7. Saatgut, Brut und Vermehrung

Saatgut bleibt im vorhandenen V91-Saatgutnachweis. Das fachliche Register verlinkt auf Charge und Keimprobe, statt deren Daten zu kopieren.

Pilzbrut wird getrennt von Pflanzensaatgut dokumentiert: Art/Stamm, Lieferant oder eigene Herkunft, Charge, Datum, Lagerbedingungen, Substrat, Inokulationsdatum, Kontaminationspruefung und Kulturresultat. Eigene Brutvermehrung erst nach Hygiene- und Identitaetspruefung; keine unbekannten Wildisolate als sichere Speisepilzkultur ausgeben.

Saatgut- und Brutreserven benoetigen:
- Herkunft und Identitaet,
- Lagerbedingungen und Haltbarkeit,
- Rotations-/Erneuerungsdatum,
- Keim- bzw. Kulturtest,
- Duplikat an getrenntem, geeignetem Lagerort, wenn sinnvoll,
- Wiederherstellungsanleitung und Verantwortlichkeit.

## 8. Praxisversuche und Messplan

Jeder Versuch beginnt klein, getrennt und reversibel. Vor dem Versuch werden Ziel, Vergleich/Baseline, Messmethode, Zeitraum, Material und Abbruchkriterien festgelegt.

| Messgroesse | Einheit / Methode | Zeitraum | Status ohne Messung |
|---|---|---|---|
| Anbauflaeche je Kultur | m2, vermessen | je Saison | UNKNOWN |
| Saatgutmenge und Keimung | g/Stueck; gezielte Keimprobe | je Charge | UNKNOWN |
| Ernte je Kultur | kg frisch; ggf. kg Trockenmasse | je Ernte | UNKNOWN |
| essbarer Anteil und Verluste | kg und dokumentierter Prozess | je Charge | UNKNOWN |
| Wasser | Liter je Kultur/Zeitraum | laufend | UNKNOWN |
| Arbeitszeit | Personenstunden, freiwillig und datensparsam | je Arbeitsgang | UNKNOWN |
| Pilzertrag | kg frisch und ggf. Trockenmasse | je Flush/Kulturzyklus | UNKNOWN |
| Pilzraum | Temperatur, rel. Feuchte, CO2, Licht | Kulturzyklus | UNKNOWN |
| Substratkreislauf | kg Eingang/Ausgang, Herkunft und Freigabe | je Charge | UNKNOWN |
| Lagerverluste | kg / Anteil mit Bezugsmenge | monatlich | UNKNOWN |
| Boden | Labor-/Feldmethode, Probenort und Datum | vor/nach Versuch | UNKNOWN |

Keine Hochrechnung aus einer Einzelernte ohne Unsicherheitsangabe. Keine Produktions-, Autarkie- oder Gesundheitswirkung aus einem Lernblock ableiten.

## 9. Lernstationen und Wissensweitergabe

1. **Bestimmen:** Pflanzenfamilien, essbare Teile, giftige Doppelgaenger und Pilzgrundlagen.
2. **Anbauen:** Aussaat, Pflanzung, Knollen, Wurzelteilung, Stecklinge und Kulturpflege.
3. **Pilze verstehen:** Myzel, Substrat, Fruchtkoerper, Licht, Luft, Feuchte und Hygiene.
4. **Ernten und verarbeiten:** Kuechenhygiene, Trocknung, Lagerung und Konservierung.
5. **Heilpflanzen kritisch lesen:** historische Quelle, traditionelle Anwendung, Inhaltsstoff, Laborbefund, klinische Studie, Leitlinie und Risiko unterscheiden.
6. **Messen und weitergeben:** Ertrag, Wasser, Arbeitszeit, Verluste und offene Fragen dokumentieren.

Wissen wird offen und barrierearm geteilt. Teilnahme ist freiwillig. Kinder arbeiten nur altersgerecht, beaufsichtigt und ohne Verantwortung fuer Versorgung oder Betrieb. Gesundheitsdaten und personenbezogene Leistungsprofile werden nicht gesammelt.

## 10. Rechts-, Natur- und Sicherheitsgrenzen

Vor Ort sind Eigentum/Nutzungsrecht, Bau- und Wasserrecht, Lebensmittelhygiene, Saatgutrecht, Naturschutz, Wald-/Pilzsammelregeln, Arbeitsschutz, Brandschutz und Versicherung zu klaeren. Keine bauliche Nutzung unterirdischer Raeume ohne fachliche Eignungspruefung. Keine invasive oder geschuetzte Art entnehmen oder verbreiten. Keine Pflanzen- oder Pilzart ohne sichere Bestimmung als Lebensmittel freigeben.

Bei medizinischen Anwendungen gilt: historische Ueberlieferung ist keine Wirksamkeitsgarantie. Konzentrierte Extrakte und Arzneipraeparate sind nicht mit Kuechenmengen gleichzusetzen. Keine Therapie oder notwendige medizinische Behandlung durch Selbstmedikation ersetzen.

## 11. MAX-BEST-Abschluss und naechste Schritte

**Dokumentiert:**
- funktionale Registerstruktur,
- Kandidatengruppen fuer Wurzel-/Knollenkulturen, oberirdische Nahrung, Heil-/Gewuerzpflanzen und Dauerkulturen,
- eigenstaendiges Pilzmodul einschliesslich Austernseitling, Shiitake, Champignon und Reizker,
- Licht-/Klima-/Hygienefaktoren,
- Saatgut- und Bruttrennung,
- Mess- und Lernplan,
- Sicherheits- und Evidenzgrenzen.

**Noch UNKNOWN / vor Ort offen:**
- konkrete Flaechen und Standortdaten,
- Boden- und Wasseranalysen,
- Sorten und Pilzstaemme,
- lokale Saatgut-/Brutquellen,
- reale Keimung, Ertraege, Verluste und Arbeitszeit,
- geeignete Raeume und Energie-/Lueftungsbilanz,
- Genehmigungen, Versicherung und Fachpartner.

**Kleinste sichere Praxisfolge:**
1. Bestehende Standort- und Saatgutdaten aus Issue #779 und V91-Registern zusammenfuehren.
2. Eine kleine, gut zugaengliche Freiland-Testflaeche und einen separaten, hygienisch kontrollierbaren Pilzversuch auswaehlen.
3. Vorher Boden, Wasser, Licht, Temperatur, Flaeche und Ressourcen erfassen.
4. Mit wenigen robusten Kulturen beginnen; keine breite Einfuehrung ohne Baseline.
5. Pilzversuche zunaechst mit einer klar identifizierten Kulturart und geeignetem Substrat durchfuehren.
6. Nach einer vollen Kultur-/Erntesaison Daten und Verluste auswerten.
7. Nur bei positivem Netto-Nutzen und ohne oekologische oder gesundheitliche Verschlechterung ausweiten.

**Ergebnisstatus:** DOCUMENTED. Dieses Dokument ist ein fachlicher Lern- und Pruefrahmen. Es ist kein Beleg fuer Anbau, Pilzproduktion, medizinische Wirksamkeit, Selbstversorgung oder Autarkie.
