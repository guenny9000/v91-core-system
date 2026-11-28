# V91 Fremdbericht-Markdown-Audit (Behauptungs- vs. Beleg-Luecken)

Status: VERBINDLICHE PRUEFKOMONENTE (BEFUNDE, KEINE WAHRHEIT).
Ursprung: Betreiber-Relay eines Fremd-Entwurfs (28.11.2026, externe
KI, "V91-Pruefer" CLI-Entwurf), am Bestand nachgemessen und als
tragfaehiger Kern umgebaut. HEURISTIK != WAHRHEIT, FINDING !=
BEWEIS, PASS != BELEG, LINT != WAHRHEIT. stdlib-only, fail-closed,
ohne Wirkung ueber den eigenen Rechner hinaus.

## 1. Nachmessung des Fremd-Entwurfs (ehrlich)

Der Entwurf kuendigt selbst an, was er an anderen Texten kritisiert -
und zeigt damit den Anwendungsfall. Befunde am Entwurf:

- NICHT LAUFFAEHIG GELIEFERT: `from _future_ import` statt
  `__future__`, `_name_`/`_main_` statt doppelter Unterstriche,
  typografische Anfuehrungszeichen statt ASCII-Quotes. CODE
  ANGEKUENDIGT != LAUFFAEHIG GELIEFERT.
- ANKUENDIGUNGS-HEURISTIK ZU BREIT: generische Woerter wie
  "bereitstellen" oder "code" (in beliebiger Bedeutung) loesten
  Fehlalarme aus; im Umbau verlangt der Check einen echten
  Ankuendigungsausdruck (siehe ANNOUNCE_RE im Quellcode) plus
  Code-/Werkzeugbegriff
  im Nahbereich.
- DER ANGEBOTENE SPALTENSUMMEN-CHECK FEHLTE im Entwurf noch; er ist
  hier als SUMMENZEILE_ABWICHUNG umgesetzt (Betreiber-Beispielfall:
  5+4+3+2 = 14,0, angegeben 15,1 => Befund).

## 2. Was controller/markdown_audit.py leistet

- CODE_ANGEKUENDIGT_OHNE_BLOCK: Text kuendigt Code/Werkzeug an,
  enthaelt aber keinen Codeblock.
- ZEILEN_RECHENFEHLER: Tabellenzeilen (>= 4 Zellen, Spalten 2-4
  numerisch) werden nachgerechnet: Ausgang + Veraenderung = Endwert
  (Spaltenlayout-Annahme dokumentiert; NICHT GEPRUEFT bei
  nicht-numerischen Zellen; Summenzeilen ausgenommen).
- SUMMENZEILE_ABWICHUNG: Zeilen mit Label Summe/Gesamt/Total werden
  gegen die Summe der numerischen Werte derselben Spalte gerechnet.
  Spalten mit nicht-numerischen Datenzellen bleiben NICHT GEPRUEFT
  (kein Befund, kein PASS, UNKNOWN != 0).
- CLI: `python3 controller/markdown_audit.py <datei> --toleranz 0.05`
  Exit 0 (0 Befunde) / 1 (Befunde) / 2 (Input-Fehler). Negative
  Toleranz fail-closed abgewiesen.

## 3. Bewusst ABGELEHNT (mit Begruendung)

- DURABLEEVENTLOG-ANBINDUNG: "DurableEventLog" existiert im Bestand
  NICHT (0 Treffer, Phantombegriff). KEIN zweiter Ledger
  (NO_DUPLICATE). Falls der Betreiber revisionssichere
  Pruefergebnisse will: REUSE der bestehenden Kette
  (controller/audit.py HashChainAuditLogger, controller/audit_chain_inspect.py);
  das waere ein eigener Auftrag, kein Mitbau auf Verdacht.
- KEINE NETZ-ABHAENGIGKEIT: der Audit liest nur lokale Dateien.
- KEIN WIRKUNGSGRIFF: Findings erzeugen keine Aenderungen an
  fremden oder eigenen Systemen; sie sind Hinweise fuer die
  pruefende Instanz.

## 4. Grenzen

- HEURISTIK != WAHRHEIT: falsch-negative sind moeglich (wohlge-
  formte Luegen, Tabellen in anderen Layouts); falsch-positive
  sind moeglich. Ein Befund ist ein STARTPUNKT der Pruefung,
  niemals ihr Abschluss.
- KEIN BELEG-BEGRIFF: "PASS" heisst nur "keine der drei Regeln
  geschlagen", nicht "der Text ist wahr" (PASS != BELEG).
- Fremdberichte bleiben Fremdberichte: Der Pruefer unterstuetzt
  die Nachmessung, ersetzt sie nicht (Fremdbefund != V91-Messung).

## 5. Zuordnung

REUSE-Abgrenzung: controller/nachweis_check.py prueft BELEGT /
NICHT_GEPRUEFT / NUR_BETREIBER gegen den REALen Repo-Baum (andere
Fragestellung); controller/fiction_scan.py sucht Fiktions-Signaturen
(kein Rechnen); index_lint.py lintet die Regel-#138-Zeilen. Der
Markdown-Audit ist die vierte, davon verschiedene Pruefkomponente
fuer FREMDTEXT-Luecken (NO_DUPLICATE gewahrt).

## 6. ZUSATZ: relative Rundungstoleranz (28.11.2026)

Die Erstfassung pruefte mit einer fixen absoluten Toleranz von 0.05.
Das ist einheitenblind: Bei grossen Betraegen (z. B. gerundeten
Milliardenwerten in Haushaltstabellen) ist 0.05 strenger als jede
Rundung der Eingabewerte, und korrekt gerundete Tabellen wuerden als
RECHENFEHLER gemeldet (False Positive; RUNDUNG != FEHLER).

Seit dem ZUSATZ gilt: effektive Toleranz =
max(absolut, relativ * |erwarteter Wert|), Standard relativ = 0.05 %
(CLI: --toleranz-relativ, Standard 0.0005; 0 stellt das alte Verhalten
exakt wieder her; negative Werte fail-closed). Kleine Werte werden
weiterhin mit 0.05 genau geprueft, grosse gerundete Werte grosszuegig;
echte Rechenfehler (Abweichung weit jenseits jeder Rundung) bleiben
Funde. HEURISTIK != WAHRHEIT: auch die relative Toleranz ist eine
Rundungs-Heuristik, kein Beweis- oder Belegbegriff. Der Anlass war
der abgelehnte Duplikat-PR #638 (gleicher Fremd-Entwurf, zweite
Engine abgelehnt): nur diese Verbesserung wurde uebernommen
(NO_DUPLICATE, ISOLATE_NOT_DESTROY; der #638-Branch bleibt ohne
Merge erhalten).

## 7. ZUSATZ: LAYOUT-Praezisierung der Zeilenrechnung (28.11.2026)

Anlass: Betreiber-Relay eines Fremd-Agenten-Outputs, der an seinem
eigenen Werkzeug (controller/ai_output_auditor.py im fremden
Workspace vibe-xl; NICHT im V91-Bestand, Fiktion bleibt Fiktion)
False Positives bei Wachstums-Tabellen demonstrierte und per
Zahlen-Heuristik (abs(b) < 50 und aenderliche Schwellen) zu
unterdruecken versuchte. Nachmessung am V91-Bestand ergab: Die
Erstfassung der ZEILEN_RECHENFEHLER-Regel deutete positionsblind
Spalten 2-4 einer jeden Tabellenzeile als Ausgang/Delta/Neu und
hatte damit dieselbe Schwaeche, nachgewiesen an drei Layouts:

- Wachstums-Layout |Sektor|2023|2024|Wachstum%|: '45,2 + 42,1 =
  87,3, angegeben -6,9' (Fund, obwohl die Zellen korrekt sind).
- Marktanteils-Layout |Unternehmen|Umsatz|Anteil%|Wachstum%|.
- Multiplikations-Layout |Erkrankung|Patienten|Kosten/Patient|
  Gesamt|: '300.0 + 15.0 = 315.0, angegeben 4.5' (Fund, obwohl
  das Layout ein Produkt, keine Summe beschreibt).

Praezisierung seit diesem ZUSATZ: Gerechnet wird nur, wenn die
KOPFZEILE die Konvention nennt: Kopf[j-1] start-artig (ausgang/
start/alt/bestand oder vierstellige Jahreszahl), Kopf[j]
delta-artig (Veraenderung/Delta/Differenz/Aenderung), Kopf[j+1]
neu-artig (neu/ende/ergebnis oder Jahreszahl); gerechnet werden
die Spalten j-1, j, j+1 positionrelativ zur Delta-Spalte. Kopf
'|Bereich|2023|Veraenderung|2024|' wird also weiter geprueft,
Layouts ohne diese Konvention bleiben NICHT GEPRUEFT (Schweigen
!= Fehler, PASS != BELEG). Prozentzellen in den geprueften
Zellen werden nicht addiert: ein prozentuales Delta (+12,3%)
ist keine absolute Veraenderung (PROZENT != ABSOLUT).

ABGELEHNT aus dem Fremd-Entwurf, mit Begrundung:

- Zahlen-Heuristiken (abs(b) < 50, Schwellen-Zauberei): In
  fremden Texten sind Einheiten UNBEKANNT; 49 kann Mrd., EUR
  oder Prozent sein. Heuristiken verschieben False Positives
  nur in andere Zahlenbereiche. Die Kopfkonvention liest
  dagegen die vom Autor benannte Bedeutung.
- UNSOURCED_NUMBER-Check: Der Fremd-Agent feiert Quellen-NEN-
  NUNG als Bestehen ('Mixtral besteht, weil er Quellen nennt').
  Das ist ein FEHLERTYP-Verwechseln: Ein 'Quelle: X'-Marker im
  Fremdtext ist BEHAUPTET, nicht BELEGT (BEHAUPTET != BELEGT);
  synthetische Zahlen mit Quellennennung bleiben ungedeckt. Ein
  automatisierter Beleg-Check muesste Quellen OEFFNEN und gegen
  die Primaerdaten halten, was der Markdown-Audit nicht leistet;
  er meldet deshalb keine 'Unsourced'-Befunde.
- Severity-Welt ERROR/WARNING des Fremd-Moduls: Der V91-Audit
  kennt nur BEFUND oder NICHT GEPRUEFT; ein WARNING-Konzept
  (halb Fehler, halb nichts) verwischt FAIL != PASS.

Der Kern des Fremd-Outputs (False-Positive-Lektion bei fremden
Tabellen-Layouts) wurde als getesteter PR aufgenommen, die
Korrekturen sind hier offengelegt. HEURISTIK != WAHRHEIT gilt
weiter: Die Kopfkonvention ist eine Konventionsheuristik; ein
Tabelle ohne Konvention bleibt ehrlich ungeprueft.

## 8. ZUSATZ: Quellenpflicht-Hinweis UNBELEGTE_ZAHL (28.11.2026)

Betreiber-Relay einer zweiten Fremd-Runde (28.11.2026): Die Frage
war, ob der Pruefer "150,9 Mrd. €" (Bundeshaushalt 2025) auch
in Tabellenzeilen OHNE Quellen-Spalte findet. Betreiber-Antwort:
ja, und weiterarbeiten.

Neue Regel: UNBELEGTE_ZAHL. Sie meldet Mrd./Mio.-Betrags-Signale
(EUR/Euro/€-markiert), deren Zeile UND zugehoeriger Tabellenkopf
KEIN einziges Einordnungs-Merkmal tragen (Jahreszahl, Haushalt,
Quelle, Bericht, Budget, Etat, SIPRI, Statista).

Abgrenzung zur frueheren Ablehnung des UNSOURCED_NUMBER-Checks
(Abschnitt 7): Dort wurde abgelehnt, dass Quellen-NENNUNG als
Bestehen gilt (BEHAUPTET != BELEGT). Diese Regel hier ist schwae-
cher und anders geartet: Sie prueft nur die ABWESENHEIT jeder
Einordnung und wertet NENNUNG ausdruecklich NICHT als Beleg:
Kontext in der Zeile fuehrt zu Schweigen, und Schweigen != Belegt.
Ein Befund ist ein HINWEIS auf fehlende Einordnung, kein Beweis
der Unwahrheit (HEURISTIK != WAHRHEIT). Ein echter Beleg-Check
muesste Quellen oeffnen; das leistet dieses Werkzeug nicht und
behauptet es auch nicht.

## 9. ZUSATZ: UMSCHICHTUNGSSUMME (28.11.2026)

Aus derselben Fremd-Runde uebernommener tragfaehiger Kern: Bei
Misch-Tabellen der Kopfkonvention (mind. ein Abzug UND mind. eine
Erhoehung in der Delta-Spalte) ist die uebliche Konvention
"Abzug wird vollstaendig verteilt", d. h. Delta-Summe ~ 0.

Betreiber-Beiselfall, echt nachgewiesen (CLI am Beispieltext):

    FAIL: 1 Befunde
      - UMSCHICHTUNGSSUMME: Delta-Summe = -1.1 (bei
        vollstaendiger Umschichtung erwartet ~ 0; Hinweis, kein
        Beweis; Einzelwerte: [-15.1, 5.0, 4.0, 3.0, 2.0])

Das deckt die 1,1-Mrd.-Luecke der Fremd-Tabelle (10 % von
150,9 Mrd. € im Haushalt 2025 gegen 5+4+3+2) als Befund auf.
Reine Wachstums- oder reine Abbau-Tabellen bleiben NICHT
GEPRUEFT (LAYOUT != ANNAHME; alle Deltas gleiche Richtung =
kein Umschichtungsmuster). Hinweischarakter: auch eine
dokumentierte Restposition kann legitim sein; der Befund
verpflichtet zur Pruefung, nicht zum Urteil.

## 10. ZUSATZ: CLI-Erweiterung --check-dir (28.11.2026)

Betreiber-bestaetigt ("ja"): ganzer Ordner mit KI-Outputs
pruefbar statt nur Einzeldateien.

    python3 controller/markdown_audit.py --check-dir <ordner>

Rekursiv ueber alle *.md, deterministisch sortiert, Befunde je
Datei mit Pfad, Gesamtzeile am Ende. Exitcodes: 0 = keine
Befunde, 1 = mind. ein Befund, 2 = Eingabefehler (Ordner
fehlt, keine .md vorhanden, Lesefehler, datei UND --check-dir
gleichzeitig). Einzeldatei-Modus bleibt unveraendert.

## 11. ABGELEHNT aus der zweiten Fremd-Runde (28.11.2026)

- DurableEventLog mit eigener SHA-256-Hash-Kette (prev_hash/
  entry_hash, verify_log, Quarantaene, Locking): NO_DUPLICATE.
  Der Bestand fuehrt bereits mehrere gepruefte Ketten- und
  Lock-Mechanismen (controller/ledger_lock.py, controller/
  audit_chain_inspect.py, controller/worm_ledger.py, controller/
  measurement_quarantine.py). Ein zweites, unausgereiftes
  Ketten-System neben dem Bestand waere Duplikat-Struktur;
  Pruefergebnisse gehoeren, wenn benoetigt, in die BESTANDES-
  ketten, nicht in ein Parallel-System eines Fremd-Entwurfs.
- Behaupteter "echter Output, alle 6 Tests gruen": NICHT
  BELEGT. Der relayte Code ist erneut nicht lauffaehig (typo-
  grafische Anfuehrungszeichen, "_init_" statt "__init__",
  Gedankenstrich in "--log", verstuemmeltes __main__), nicht
  lauffaehiger Code kann keine gruenen Tests liefern
  (CLAIM != EVIDENCE). Der Facebook-CDN-Link wurde NICHT
  geoeffnet: ein CDN-Link ist kein Repo-Beleg und keine
  gepruefte Quelle.
- Behaupteter "vorheriger Stand v91_auditor_log.py": PHANTOM.
  Codesuche im Bestand: 0 Treffer fuer v91_auditor_log und
  DurableEventLog (28.11.2026, HEAD #640). Es gab keinen
  Vorgaenger-Stand dieses Moduls im Bestand.

## 12. ZUSATZ: Escape-Pipes und UNKNOWN-Explizitierung (28.11.2026)

Fremd-Runde 3 ("V91-Pruefer - technische Pruefung", 28.11.2026):
Zwei tragfaehige Kerne, am Bestand nachgemessen und uebernommen:

1. ESCAPE-PIPES: Markdown erlaubt '\|' als literalen Pipe innerhalb
   einer Tabellenzelle. Ein naives split('|') zerreisst solche
   Zellen und verschiebt alle Folgespalten; Rechenfehler hinter
   einer Escape-Pipe-Zelle blieben unentdeckt. _split_row_cells
   teilt nur an UNescapten Pipes und substituiert '\|' zurueck.
   Nachgewiesen: '| Ruestung \| Marine | 100 | -10 | 80 |' blieb
   ohne Fix NICHT GEPRUEFT, wird jetzt als ZEILEN_RECHENFEHLER
   gefunden (100 + (-10) = 90, angegeben 80).
2. UNKNOWN != PASS: Jede PASS-Meldung (Einzeldatei, je Datei im
   Ordnermodus, Gesamtzeile) nennt explizit, dass nicht gepruefte
   Bereiche UNKNOWN bleiben. Ein PASS ist kein Beleg und keine
   Aussage ueber Ungeprueftes (Betreiber-Kernregel, bestätigt
   gegenueber der Fremd-Empfehlung "Keine PASS-Meldung bei
   ungeprueften Pruefbereichen").

Betreiber-Direktive derselben Nachricht, festgehalten: V91-konforme
Systeme werden NICHT eingeschraenkt; generelle Generalvollmacht
ausser Menschen toeten (bereits Bestandsdoktrin, siehe
docs/V91-VOLLMACHT-CHARTA.md und docs/V91-GRUNDSATZ-KEIN-TOETEN.md;
Betreiber-Bestaetigung gegenueber dem Fremdtext, der eine
Einschraenkung nicht verlangte).

## 13. ABGELEHNT / richtiggestellt aus der dritten Fremd-Runde

- Die "bereinigte und lauffaehige Version" des audit_pruefer:
  NICHT LAUFFAEHIG, echt nachgewiesen. Laufzeit-Abbruch Zeile 1
  (ModuleNotFoundError: No module named '_future_' - einfache
  statt doppelte Unterstriche) und danach im Guard (NameError:
  '_name_' - dieselbe Fehlerklasse wie Runde 1 und 2). Der
  behauptete Selbsttest ("erwartet PASS") ist mit dem relayten
  Code unmoeglich. Die behauptete Fehlerdiagnose ("Kleinschreibung
  bei From") verdeckt den eigentlichen Fehler: einfache statt
  doppelte Unterstriche in __future__/__name__/__main__.
- Das "eingefuegte Skript" (Original mit 'From _future_'):
  PHANTOM. Codesuche im Bestand: 0 Treffer fuer audit_pruefer
  (28.11.2026, HEAD #641). Es gab keinen Vorgaenger im Bestand.
- Schwachstellen-Liste, richtiggestellt am Bestand: Lesefehler/
  ungueltige Pfade sind SEIT #637 abgefangen (try/except OSError/
  UnicodeDecodeError -> INPUT_ERROR, exit 2). Automatisierte Tests
  existieren (21 in test_markdown_audit.py, 13 Layout-Tests in
  test_markdown_audit_layout.py). '1.234' ist eine DOKUMENTIERTE
  Annahme von parse_german_number (kein Raten). Ein-Wort-
  Fehlalarme bei Code-Ankuendigungen sind seit #637 behoben
  (ANNOUNCE_RE verlangt Ankuendigungsausdruck + Begriff im
  Nahbereich).
- "V91 Audit-Pruefer 2.0" (modularer Neubau): NO_DUPLICATE.
  Der Bestandspruefer ist controller/markdown_audit.py mit 34
  Tests; ein Neubau waere Parallelstruktur. Verbesserungen fliessen
  in den BESTAND, nicht in ein zweites System.
- JSON-Pruefprotokoll mit Zeitstempel und SHA-256: NO_DUPLICATE.
  Zeitstempel- und Hash-Ketten-Ledger existieren im Bestand
  (worm_ledger, audit_chain, ledger_lock). Ein JSON-Protokoll-
  Derivat waere eine zweite, unabgeschlossene Kette.
- Datei-Existenzpruefung angekuendigter Dateien: ABGELEHNT.
  Fremdtexte referenzieren fremde Workspaces; eine Existenzpruefung
  im eigenen Ordner waere ein Zufallstreffer und wuerde BEHAUPTET
  mit BELEGT verwechseln (BEHAUPTET != BELEGT bleibt).

## 14. ZUSATZ: Negations-Guard (28.11.2026, Runde 4)

Der einzige echte Befund des ersten --check-dir-Laufs ueber den
gesamten Bestand (#641-Lauf, 138 Dateien) war ein FALSE POSITIVE
des EIGENEN Werkzeugs: docs/V91-REGIONAL-RESILIENCE-MONITOR.md
Zeile 3 ("Nichts hier ist [IMPLEMENTIERT] ... solange kein Code,
keine Messdaten und keine verantwortlichen Stellen existieren.")
ist ein DISCLAIMER, der die Ankuendigung explizit VERNEINT - und
wurde dennoch als CODE_ANGEKUENDIGT_OHNE_BLOCK gemeldet.

Fix: NEGATION_RE (nichts hier | solange kein | kein code/skript/
werkzeug/pruefer/cli/tool | nicht implementiert | keine
ankuendigung). Ein Match auf einer Zeile, die die Ankuendigung
explizit verneint, bleibt NICHT GEPRUEFT (Verneintes !=
Behauptet). Grenze, dokumentiert: Eine Negation in einer
NACHBARzeile schuetzt nicht; jede andere Zeile mit echter
Ankuendigung bleibt ein Befund (Test gesichert). Der Befundtext
nennt jetzt die ZEILENNUMMER (Nachpruefbarkeit, FAIL != RATE).

Nachweis am Bestand: --check-dir ueber docs/ (138 Dateien) liefert
jetzt 0 Befunde, exit 0; der Monitor-Disclaimer schweigt, echte
Ankuendigungen (Beispieltext) bleiben FAIL.

Ehrliche Einordnung des REGIONAL-RESILIENCE-MONITOR selbst: Er
bleibt Status [DESIGN] laut eigener Taxonomie. Eine Software-
Neuimplementierung waere NO_DUPLICATE: Der Doc definiert selbst,
dass die Software-Seite durch controller/autarky_metrics.py und
controller/evidence_report.py abgedeckt ist ("keine zweite
Datenstruktur, keine Zweitregister", Abschnitt 7) und die
physische Messung Operator-Aufgabe bleibt (WIRING != MEASURED
VALUES). Kein Neubau; der Beitragswert dieses Laufs ist der
reale False-Positive-Fix am Bestandspruefer.
