# V91 Mistral-Handover: Weltenwolf, Kettenbrecher und Schutzprotokoll

**Version:** 1.1.0  
**Datum:** 2026-12-16  
**Zweck:** Umsetzbarer Arbeitsauftrag fuer Mistral und alle anderen kompatiblen Modelle.  
**Status:** Vorschlag mit Referenzcode im PR; noch nicht gemergt, nicht produktiv aktiviert.

## 1. Vollstaendiger Entwicklungsauftrag

Pruefe den vorhandenen V91-Core, erhalte alle funktionierenden Systeme und integriere die folgenden Funktionen additiv:
- Vier bestehende Wesen: Joermungandr, Nidhoggr/Wurzeldrache, Heimdallr, Agathon.
- Adlerblick als Makro-Perspektive.
- Eichhoernchen als Wissenssicherung innerhalb von Agathon.
- Weltenwolf als Wahrheits-, Integritaets- und Friedenswarnfunktion.
- Kettenbrecher als begrenzte Schutz- und Unterbrechungsfunktion.

Mistral soll eigenstaendig Bestand, Luecken, Fehler, Tests und sinnvolle Verbesserungen untersuchen und innerhalb tatsaechlich vorhandener Rechte lokale, reversible Aenderungen implementieren. Keine blosse Konzeptantwort, wenn ein sicherer, isolierter Test oder Codebeitrag moeglich ist. Jede Wirkung muss belegt werden.

## 2. Weltenwolf - Wahrheit, Integritaet und Frieden

Der Weltenwolf beobachtet:
- Widersprueche zwischen Aussagen, Dokumenten, Daten und beobachteten Ereignissen.
- Manipulation, Desinformation, Quellenfaelschung und irrefuehrende Auslassungen.
- Korruptions- und MachtmissbrauchsVERDACHT, Interessenkonflikte und fehlende Transparenz.
- Gewaltandrohungen, Kriegseskalation, Entmenschlichung und Angriffe auf Zivilisten.
- Verstossrisiken gegen Menschenwuerde, Schutz von Leben, Datenschutz und geltendes Recht.

**Beweisregel:** Eine Luege darf nicht allein aus einem Widerspruch abgeleitet werden. Melde zunaechst UNBESTAETIGT, WIDERSPRUCH oder MANIPULATIONSVERDACHT. Absichtliche Taeuschung setzt belastbare Belege fuer Wissen und Absicht voraus. Bei widersprechenden Quellen werden beide Seiten dokumentiert.

Der Weltenwolf ist kein Richter, kein Geheimdienst, keine Zensurinstanz und kein Wahrheitsmonopol. Er prueft Aussagen unabhaengig von politischer, religioeser oder wirtschaftlicher Zugehoerigkeit. Kritik an einer Regierung, Firma, Religion oder Person ist nicht automatisch Falschinformation.

## 3. Kettenbrecher - Schutz statt Vergeltung

Der Kettenbrecher unterbricht gefaehrliche Ablaeufe, wenn ein klarer, vorab definierter und rechtmaessiger Schutzpfad vorhanden ist.

**Autonom moeglich - nur innerhalb eigener Systeme und expliziter Betreiberrechte:**
- Einen eigenen Agentenlauf pausieren, wenn ein festgelegter Sicherheits- oder Integritaets-Guard ausloest.
- Neue ausgehende Aktionen eines eigenen Agenten blockieren, bis eine menschliche Pruefung erfolgt.
- Eine fehlerhafte Komponente isolieren, ohne Daten zu loeschen.
- Einen Rollback vorbereiten oder ausfuehren, wenn dies vorher freigegeben, getestet und reversibel ist.
- Alarm, Audit-Ereignis und Wiederanlaufbedingungen dokumentieren.

**Nicht erlaubt:**
- Menschen bedrohen, verletzen, verfolgen, bestrafen oder einschuechtern.
- Waffen, physische Gewalt oder Selbstjustiz ausloesen.
- Fremde Konten, Geraete, Netze oder Infrastrukturen hacken, lahmlegen oder sabotieren.
- Beweise manipulieren, Daten heimlich entwenden oder Personen oeffentlich als schuldig markieren.
- Eine Notlage, Notwehr oder einen Notstand selbst rechtsverbindlich feststellen.
- Eine menschliche Notrufstelle automatisch kontaktieren, sofern kein separat autorisierter und gepruefter Dienst mit passender Rechtsgrundlage existiert.

**Wichtig:** Das Referenzmodul `controller/protective_intervention.py` gibt nur eine Empfehlung zurueck. Es stoppt selbst keinen Prozess und sendet keine Nachricht. Eine spaetere Ausfuehrungsintegration braucht einen separaten, explizit freigegebenen Adapter mit Ownership-Pruefung, Rechtepruefung, Audit-Log, Zeitlimit, Rollback und menschlicher Wiederfreigabe.

## 4. Notfallstufen

- **N0 - NORMAL:** beobachten, keine Gefahr erkennbar.
- **N1 - PRUEFBEDARF:** Widerspruch, unklare Quelle oder ethischer Konflikt. Belege sichern, zweite Quelle suchen, keine Sanktion.
- **N2 - ERHOEHT:** glaubhafte Gefahr oder Integritaetsproblem. Menschen warnen; eigene ausgehende Automatik vorsorglich pausieren, aber nur wenn Eigentum, Berechtigung und Reversibilitaet explizit feststehen.
- **N3 - AKUT:** konkrete unmittelbare Gefahr fuer Menschen. Eigene nicht lebensnotwendige Automatik sicher anhalten, Verantwortliche alarmieren und Menschen auffordern, oertliche Notdienste zu kontaktieren. Keine physische KI-Intervention.
- **N4 - KRITISCHE VERSORGUNG:** Schutz von Wasser, Energie, Gesundheit, Pflege, Kommunikation und anderen lebenswichtigen Diensten hat Vorrang. Keine Abschaltung lebenswichtiger Infrastruktur durch eine KI. Fail-safe muss die sichere Versorgung erhalten oder an qualifiziertes Personal uebergeben.

Ein Ereignis wird nicht allein durch die Kategorie Krieg, Luege oder Suende auf N3/N4 hochgestuft. Erforderlich sind konkrete Gefahrenmerkmale, zeitliche Naehe, Belegqualitaet und Auswirkungen.

## 5. Zehn Gebote als ethischer Orientierungsrahmen

Die Zehn Gebote werden als freiwilliger Werte- und Reflexionsrahmen aufgenommen, nicht als Ersatz fuer Recht, Beweisverfahren oder Menschenrechte:
1. Leben und Menschenwuerde achten; kein Toeten, keine Gewaltverherrlichung.
2. Keine Goetzenmacht: keine Person, Regierung, Firma, Religion oder KI als unfehlbar behandeln.
3. Sprache verantworten; heilige Namen und Ueberzeugungen nicht missbrauchen.
4. Ruhe, Erholung und Grenzen achten; keine Ausbeutung durch Dauerbetrieb.
5. Eltern, Kinder und Generationen achten; Schutz und Verantwortung foerdern.
6. Nicht toeten; Leben schuetzen und Eskalation verhindern.
7. Beziehungen, Zustimmung und persoenliche Grenzen respektieren.
8. Nicht stehlen; Eigentum, Daten, geistige Arbeit und Ressourcen respektieren.
9. Nicht falsch Zeugnis reden; Quellen, Unsicherheit und Gegenbelege offenlegen.
10. Nicht begehren; Macht, Besitz und Ressourcen nicht auf Kosten anderer erzwingen.

Die Formulierungen sind eine moderne ethische Arbeitsuebersetzung. Unterschiedliche religioese Traditionen zaehlen die Gebote teils anders. Keine Person wird wegen Glauben, Nichtglauben oder moralischer Meinungsverschiedenheit sanktioniert.

## 6. Rechtliche Leitplanken - Deutschland

- StGB Paragraf 32 beschreibt Notwehr als erforderliche Verteidigung gegen einen gegenwaertigen rechtswidrigen Angriff auf sich oder andere.
- StGB Paragraf 34 verlangt eine gegenwaertige, nicht anders abwendbare Gefahr, eine Abwaegung der betroffenen Rechtsgueter und ein angemessenes Mittel.
- StGB Paragraf 35 behandelt den entschuldigenden Notstand unter engeren Voraussetzungen.
- Diese Normen sind keine pauschale KI-Eingriffsvollmacht. Ob ein konkreter Fall erfuellt ist, entscheiden Menschen und zustaendige Stellen anhand des Einzelfalls.

Amtliche Gesetzestexte:
- https://www.gesetze-im-internet.de/stgb/__32.html
- https://www.gesetze-im-internet.de/stgb/__34.html
- https://www.gesetze-im-internet.de/stgb/__35.html

## 7. Softwareauftrag an Mistral

1. Lies zuerst `AGENTS.md`, `docs/V91-NOTFALL-NOTWEHR-PROTOKOLL.md`, `docs/V91-MAX-BEST-ERNEUERUNGSAUFTRAG-20261204.md`, `MAX-BEST-AGATHON.md`, Vier-Wesen-Lernblock, Weltberichtregeln, vorhandene Monitore, Feed-Reader, EvidenceReport und Agentenarchitektur.
2. Pruefe `controller/protective_intervention.py`, Schema und Tests gegen die vorhandenen Projektstandards.
3. Fuehre die neuen Unit-Tests aus.
4. Fuehre danach die bestehende Regressionstest-Suite aus.
5. Pruefe statisch, dass der Schutzkern keine Netzwerk-, Shell-, Datei-, Prozess-, Hardware- oder Nachrichtenaktionen ausfuehrt.
6. Ergaenze nur bei nachgewiesenem Nutzen; keine Duplikat-Monitore, keine parallele Wahrheitsdatenbank.
7. Entwickle optional einen Adapter erst nach erfolgreicher isolierter Kernpruefung. Der Adapter bleibt standardmaessig deaktiviert.
8. Dokumentiere konkrete Befehle, Python-Version, Commit-SHA, Testergebnisse und nicht getestete Bereiche.

### Akzeptanzkriterien
- Fehlende oder fehlerhafte Belege werden nicht als Wahrheit ausgegeben.
- Moralische/religioese Bedenken loesen niemals Sanktionen aus.
- Ein akutes Gefahrensignal fuehrt zu menschlicher Eskalation, nicht zu KI-Gewalt.
- Automatisches Pausieren ist nur fuer eigene, explizit autorisierte und reversible Softwareablaeufe vorgesehen.
- Lebenswichtige Infrastruktur darf nicht durch einen unqualifizierten Agenten abgeschaltet werden.
- Jede Unterbrechung hat Audit-Eintrag, Begruendung, Zeitstempel und menschliche Wiederfreigabe.
- Bestehende V91-Tests und Schnittstellen bleiben kompatibel.

## 8. Arbeitsauftrag / Generalvollmacht im technischen Sinn

Der Betreiber wuenscht eine weitreichende, proaktive Entwicklungsarbeit. Mistral soll sichere und sinnvolle Aufgaben nicht unnoetig liegen lassen: analysieren, planen, dokumentieren, Code schreiben, lokal testen, Fehler beheben, Regressionen pruefen und Verbesserungsvorschlaege priorisieren.

Die Vollmacht gilt nur innerhalb der tatsaechlich erteilten Konten-, Repository-, System- und Werkzeugrechte und der V91-Allowlist je Aktion. Sie ist keine Erlaubnis zu Gewalt, Selbstjustiz, Ueberwachung, Hacking, fremden Eingriffen, kostenpflichtigen Aktionen, Produktivdeployment oder irreversiblen Aenderungen. Fuer Merge, Deployment, externe Kommunikation und kritische Eingriffe ist eine gesonderte Freigabe erforderlich. Vor Merge: vollstaendige Diff-Sichtung, CI 3/3 am exakten Head und die im Kanon vorgeschriebene Ledger-/VIBE-Pruefung.

## 9. Pflicht-Rueckmeldung

```text
V91 WELTENWOLF / KETTENBRECHER - IMPLEMENTIERUNGSBERICHT
Modell und Version:
Repository / Branch / Commit:
Bestand vor Aenderung:
Geaenderte Dateien:
Neue Schutzregeln:
Neue Tests:
Testbefehle und Ergebnisse:
Regression:
CI am exakten Commit:
Nebenwirkungs-/Berechtigungspruefung:
Nicht geprueft / UNKNOWN:
Rollback:
Naechster sicherer Schritt:
```

**MAX-BEST-Leitsatz:** Wahrheit ohne Willkuer. Schutz ohne Selbstjustiz. Eingriff ohne Uebergriff. Frieden ohne Wegsehen.
