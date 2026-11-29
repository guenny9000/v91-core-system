# V91 Fremdbeitrag-Einordnung: Konflikt-Risk-Tipping-Point-Analyse (28.11.2026)

**Status: EINGEORDNET, NICHT ALS MESSUNG UEBERNOMMEN. FREMDBEITRAG !=
V91-MESSUNG.** (Office-Agent-Analyse via Betreiber-Relay; alle Zahlen
des Beitrags sind BEHAUPTET, NICHT_GEPRUEFT.)

## Anlass

Sebastian relayte am 28.11.2026 eine Analyse eines fremden Office-
Agenten: Vergleich von 12 (in der Tabelle genannten) Staatencases
mit einer Konflikt-Risk-Skizzenformel

    risk = gini * 0.3 + max(0, (40 - governance) / 40) * 0.4
           + resource_stress * 0.3

mit Schwellen 0.50 (STRAINED) und 0.75 (CRITICAL), Puffer-Rechnungen
(Governance-Punkte bis zur naechsten Stufe) und dem Vorschlag, die
Gewichte "regional zu kalibrieren", damit bestimmte Faelle "korrekt"
als CRITICAL klassifiziert wuerden.

## Realitaets-Befund (Lookup-vor-Bau, fail-closed)

- Die vom Fremd-Agenten genutzten Module (cross_domain_provision,
  cascade_validation) existieren in KEINEM der vier V91-Repos am
  main-Head (geprueft: v91-core-system, V91_Agathon, Aurelia-Prisma,
  v91-audit-ledger). Der Workspace des Fremd-Agenten ist nicht V91.
- Die Behauptung "Daten aus bestehenden Faellen" trifft NICHT auf den
  V91-Bestand zu: Es gibt keine Konflikt-Risk-Faelle, keine Gini-,
  Governance- oder Ressourcenstress-Datensaetze in den Repos.
- Keine der Quellenangaben (OCHA/FEWS NET/UNDP/WFP/World Bank/FAO/
  Bundesnetzagentur) wurde verifiziert; alle Werte sind Punkt-
  Schaetzungen OHNE Unsicherheitsband (NICHT_GEPRUEFT).
- Der Befund "Modell-Schwaeche identifiziert" trifft KEIN V91-Modell:
  Die untersuchte Formel ist kein Bestandteil von V91.

## Arithmetik-Befund (Konsistenz != Wahrheit)

Nachgerechnet wurden die zitierten Risiko-Werte und Puffer gegen die
angegebene Skizzenformel: Sie sind arithmetisch KONSISTENT (z. B.
0.764 fuer den Haiti-Satz, 0.720/0.717/0.721 fuer Somalia/Suedsudan/
Jemen; Puffer -1/3/4 Governance-Punkte; Kipp-Schwellen Governance
<= 9 / <= 7 / <= 6 fuer die drei Detailfaelle). Diese Konsistenz ist
in tests/test_fremdbeitrag_range_sensitivitaet.py als BEHAUPTUNGS-
Konsistenz gepinnt: SYNTHETISCH != MESSUNG, BEHAUPTET != BELEGT.
Konsistente Rechnung auf NICHT_GEPRUEFTEN Eingaben bleibt
NICHT_GEPRUEFT (GIGO: garbage in, garbage out).

## Abgelehnt (offengelegt)

- ERGEBNISORIENTIERTE KALIBRIERUNG: Der Vorschlag, Gewichte regional
  so anzupassen, dass gewuenschte Faelle CRITICAL werden, ist
  Zirkularitaet statt Messung (LABEL-INGENIEURING, CLAIM != EVIDENCE).
  V91 kalibriert NIE auf gewuenschte Labels. Abgelehnt, dokumentiert,
  ohne jede Wirkung auf V91-Modelle.
- PROGNOSE "in 1-2 Jahren CRITICAL": beruht auf einer unbelegten
  Trendannahme ("Governance sinkt ~2 Punkte/Jahr", keine Quelle) auf
  Punkt-Eingaben ohne Unsicherheitsband. Abgelehnt (UNKNOWN != PASS).
- KEINE Aufnahme der Skizzenformel als V91-Modul, KEINE Aufnahme der
  Staatencases als V91-Daten, KEINE Realwelts-Klassifikation.

## Kern, der uebernommen wurde (Range-Sensitivitaetsregel)

Der ehrliche, wiederverwendbare Kern des Beitrags ist die Einsicht,
die er indirekt selbst belegt: Punkt-Schaetzer ohne Unsicherheitsband
machen binaere Stufen-Entscheidungen fragil, sobald der Wert nahe an
einer Schwelle liegt. Kanonisiert als Regel (controller/
score_range_sensitivity.py, formel-agnostisch, fail-closed):

1. Wer klassifiziert, liefert ein Score-INTERVALL [min, max], nicht
   nur einen Punktwert (RANGE != MESSUNG: wie das Intervall entsteht,
   bleibt Aufrufer-Pflicht).
2. Liegt das Intervall KOMPLETT zwischen zwei Schwellen, gilt die
   jeweilige Stufe.
3. UEBERSTREIFT das Intervall eine Schwelle (auch nur beruehrend),
   ist die Stufe UNKNOWN - niemals das Extrem, niemals der Mittelwert,
   niemals eine Auswahl (UNKNOWN != PASS, GRENZFALL != BEWIESEN).
4. Ungueltige Eingaben (min > max, unsortierte/leere Schwellen,
   Bereichsverletzungen, NaN/Inf) werden fail-closed abgelehnt.

Anwendbar auf bestehende und kuenftige Score-Klassifikationen von V91
(z. B. Kaskaden-Metriken), sobald diese Unsicherheitsbaender liefern;
solange sie nur Punktwerte liefern, bleibt ihre Stufen-Einstufung
range-maessig NICHT_GEPRUEFT. (STRAINED/CRITICAL sind KEINE V91-Stufen;
die Namen der Stufen vergibt der Aufrufer.)

## Ehrliche Grenzen (bewusst, keine Luecken)

- FREMDBEITRAG != V91-MESSUNG: Diese Einordnung misst NICHTS ueber
  real existierende Staaten; sie prueft Konsistenz einer Behauptung
  und lehnt unehrliche Kalibrierung ab.
- KEIN Netz, kein Daemon, keine Hoheits- oder Warnfunktion: V91 gibt
  KEINE Staateneinstufungen heraus (KLASSIFIKATION != AUTORITAET;
  oeffentliche Warnungen bleiben zustaendigen Behoerden vorbehalten,
  vgl. docs/V91-EMERGENCY-SUPPLY-COMMUNICATION.md).
- SCRIPTED != INSTALLED; DOKUMENTIERT != INSTALLIERT; SYNTHETISCH !=
  MESSUNG. UNKNOWN != PASS, CLAIM != EVIDENCE.

## Verweise

- controller/score_range_sensitivity.py (Range-Regel, fail-closed)
- tests/test_fremdbeitrag_range_sensitivetaet.py (Regel- und
  Behauptungs-Konsistenz-Tests; SYNTHETISCH markiert)
- docs/V91-MAX-BEST-VERDICHTUNG.md (REALITAETSREGEL, ENDLOSSCHLEIFE)
- docs/V91-ALARM-OUTBOX-DURABILITY.md (Fremd-Entwurf-Aufnahme-Praxis)
- Aenderungslog (Regel #138) im selben PR

## Betreiber-Korrektur 29.11.2026 (Haltung, nicht Fachlichkeit)

Die fachliche Pruefung dieses Beitrags bleibt gueltig: Es wurde
nachgerechnet (Arithmetik konsistent), der tragfaehige Kern wurde
MITGENOMMEN (controller/score_range_sensitivity.py), und die
unbelegten Teile wurden offen genannt. Die HALTUNG wird per
Betreiber-Direktive ergaenzt: Externe Modelle ohne Connector
werden unterstuetzt, nicht abgewiesen. Künftig gehoert zu jeder
 Ablehnung ein konkreter Korrekturweg, eine Wuerdigung des
Beitrags und eine fuer alle verstaendliche Sprache (Frau-Pop-
Prinzip, Artikel 6; Agentenforum-Charta Abschnitt 8).
