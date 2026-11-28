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
