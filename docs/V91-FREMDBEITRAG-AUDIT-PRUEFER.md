# V91 Fremdbeitrag-Audit: Ankuendigungs- und Rechen-Hinweise fuer Textbeitraege

**Status: LOKAL GETESTET, PER PR CI-GEBUNDEN; HINWEIS-WERKZEUG, KEIN
BEWEIS-INSTRUMENT.** (Fremd-Entwurf-Aufnahme 28.11.2026; FREMDBEITRAG
!= V91-MESSUNG, REAL > TEXT.)

## Anlass

Sebastian relayte am 28.11.2026 eine Analyse eines fremden Agenten,
die an einem weiteren fremden KI-Text genau zwei Lücken aufzeigte:
angekuendigter Pruefcode, der im Text fehlt, und eine Haushaltstabelle,
deren Plus-Posten (5+4+3+2 = 14,0) nicht zur behaupteten Summe
(10 Prozent von 150,9 = 15,09, gerundet 15,1) passen; 1,1 fehlen ohne
Erklaerung, und die Ausgangszahlen sind keinem Haushalt oder Jahr
zugeordnet. Dazu reichte der fremde Agent einen Python-CLI-Entwurf
eines solchen Konsistenz- und Vollstaendigkeitspruefers ein.

Realitaets-Befund zum Analyse-Kontext selbst: Der Haushaltstext mit
den 150,9 Mrd. ist NICHT beigebracht; die Zahlen-Kritik des Agenten
ist arithmetisch nachvollziehbar (15,09 - 14,0 = 1,09), bleibt aber
eine Aussage ueber einen NICHT_GEPRUEFTen Fremdtext (BEHAUPTET !=
BELEGT). Konsistenz != Wahrheit.

## Lookup-vor-Bau (KEIN_DUPLIKAT)

Der Bestand hat Scans fuer Repository-Inhalt (secret_scan, fiction_
scan, index_lint, node_inventory_scan) und einen Docs-Inventur-Agenten
(repo_report_agent). NICHT vorhanden war ein Pruefer fuer FREMDE
Textbeitraege auf Ankuendigungs- und Rechen-Hinweise (deutsche
Zahlenformate, Markdown-Zeilenrechnung). Aufgenommen wurde genau
dieser Kern.

## Was das Werkzeug leistet (controller/fremdbeitrag_audit.py)

- ANKUENDIGUNGS-LUECKE: Hinweis, wenn ein Text Code/Werkzeug ankuendigt,
  aber keinen Codeblock enthaelt.
- TABELLEN-ZEILEN-RECHNUNG: In Tabellen MIT erkannter Header-Konvention
  (Ausgang/Start/Alt + Veraenderung/Delta + Neu/Ende) wird je Daten-
  zeile nachgerechnet, ob Ausgang + Veraenderung = Neu aufgeht;
  deutsche und englische Zahlenformate; Rundungstoleranz
  max(0.05 absolut, 0.5 Prozent relativ).
- CLI wie die Scans: Exit 0 PASS, Exit 1 HINWEISE, Exit 2 Eingabe-
  fehler; --self-check mit synthetischen Fixtures (SYNTHETISCH !=
  MESSUNG). KEIN Netz, kein Daemon, kein Schreibzugriff.

## Korrekturen gegenueber dem Fremd-Entwurf (offengelegt)

- DER ENTWURF WAR NICHT LAUFFAEHIG: `from _future_ import annotations`
  und `if _name_ == "_main_"` (Mangling der doppelten Unterstriche)
  haetten einen Syntaxfehler bzw. nie ausgefuehrten Einstieg ergeben.
  Ein Pruefwerkzeug gegen Code-Ankuendigungen, das selbst als Code
  nicht laeuft, belegt genau das Muster, das es finden soll. Hier
  korrekt als `__future__`/`__name__` gebaut und lauffaehlig getestet.
- KEINE BLINDE ZEILENDEUTUNG: Der Entwurf deutete JEDE Tabellenzeile
  mit vier oder mehr Zellen positionsbasiert als
  "Spalte2 + Spalte3 = Spalte4" und haette dadurch auf beliebigen
  Zahlentabellen False Positives erzeugt (z. B. Gini/Governance/Stress-
  Reihen als "Rechenfehler"). Hier: Rechnung NUR bei explizit
  erkennbarer Header-Konvention; ohne Konvention KEIN Fund
  (Schweigen != Fehler, HEURISTIK != BEWEIS).
- EINHEITENBLINDE TOLERANZ: fix 0.05 absolut (Entwurf) ist bei
  Milliardenbetraegen zu streng und bei Prozentwerten zu lasch;
  hier max(0.05 absolut, 0.5 Prozent relativ), dokumentiert als
  Rundungs-Heuristik (RUNDUNG != FEHLER).
- WORTLISTE GESCHAERFT: Die Ankuendigungs-Heuristik des Entwurfs
  ("hier ist|bereitstellen|code|skript|werkzeug|pruefer" irgendwo im
  Text) feuert auf nahezu jedem technischen Text; hier verlangt das
  Muster eine Ankuendigungs-Formulierung in Naehe zum Werkzeug-Wort.

## Bewusst NICHT uebernommen (offengelegt)

- SPALTENSUMMEN-CHECK und KOPPLUNG AN EINEN LEDGER: Der Entwurf
  schlug beides als naechsten Schritt vor (jedes Pruefergebnis
  automatisch revisionssicher wegschreiben). V91 dokumentiert Pruef-
  ergebnisse in Steward-Laufen in PR-Kommentaren und Aenderungslog;
  eine automatische Ledger-Kopplung bleibt OFFEN, bis sie als eigener
  Baustein geprueft ist (KEIN blindes Wegschreiben von Hinweisen;
  HINWEIS != BEWEIS duerfe nicht wie ein Messwert behandelt werden).
- KEIN Autonomer Dauerbetrieb: Das Werkzeug wird von Steward-Laufen
  auf konkrete Beitraege angewendet, es laeuft NICHT von selbst
  (SCRIPTED != INSTALLED).

## Ehrliche Grenzen (bewusst, keine Luecken)

- HINWEIS != BEWEIS: Jeder Fund ist ein Pruef-HINWEIS; die Bewertung
  trifft der Steward-Lauf mit Blick in den Originaltext.
- SCAN != GARANTIE: Ein PASS ist KEIN Qualitaetsnachweis, nur das
  Fehlen der bekannten Muster.
- LINT != WAHRHEIT: geprueft werden Struktur und Arithmetik, nicht
  inhaltliche Richtigkeit; unbelegte Ausgangszahlen bleiben auch bei
  korrekter Addition NICHT_GEPRUEFT (GIGO).
- SYNTHETISCH != MESSUNG; DOKUMENTIERT != INSTALLIERT; kein Netz,
  kein Daemon, keine Hoheitsfunktion.

## Verweise

- controller/fremdbeitrag_audit.py (Werkzeug, REUSE des Scan-Musters)
- tests/test_fremdbeitrag_audit.py (20 Tests inkl. Cli- und
  Doku-Pin-Tests)
- docs/V91-FREMDBEITRAG-KONFLIKT-RISK-EINORDNUNG.md (vorherige
  Fremd-Analyse-Einordnung, 28.11.2026)
- controller/fiction_scan.py, controller/secret_scan.py (Scan-Muster,
  REUSE, keine zweite Engine-Welt)
- Aenderungslog (Regel #138) im selben PR
