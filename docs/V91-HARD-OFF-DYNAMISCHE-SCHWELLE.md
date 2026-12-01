# V91 HARD_OFF-Dynamische Schwelle (Autonomie INNERHALB fester Grenzen)

Stand: 01.12.2026. Betreiber-Direktive (Sebastian Guenter, 01.12.2026):
"Die Schwellenwerte sitzen doch selbst im System bei jedem LM,
Sprachmodell oder Agenten. Es ist doch Autonomie. Du musst das
dynamisch reinschreiben, dass sie das selbst festlegt, so gut wie
er arbeiten kann und will."

Umsetzung: controller/hard_off_schwelle.py + tests/test_hard_off_schwelle.py.
DIREKTIVE != BELIEBIGKEIT: Die Autonomie gilt INNERHALB der festen
Betreiber-Regeln; sie hebt KEINE Regel auf (AUTONOMIE != UNBEGRENZTE
BEFUGNIS, FREIGABE != BERECHTIGUNG bleibt unangetastet).

## Grundsatz: feste Grenzen aussen, Autonomie innen

- RUHEPOSITION (Betreiber-Regeln 29.11.2026, unveraendert gepinnt):
  AN 500 W, AUS 200 W, Totband 300 W, Min-ON 15 Min, Min-OFF 30 Min.
- BEWEGUNGSREGEL: Das System waehlt die Schwellen-Mitte je Lauf
  SELBST aus einer echten Ueberschuss-Messreihe - deterministischer
  Median, mindestens 12 Messwerte (3 Stunden im 15-Min-Takt),
  geklemmt auf die festen Grenzen (SchwellenGrenzen.mitte_min_w,
  mitte_max_w). AN = Mitte + 150 W, AUS = Mitte - 150 W.
- TOTBAND-BEWAHRUNG: on - off bleibt EXAKT 300 W; bewegt wird nur die
  Mitte. Die Hysterese-, Kernlast- und Aufwachkosten-Logik des
  Regelkreises (controller/hard_off_controller.py) gilt unveraendert
  weiter (NO_DUPLICATE_SYSTEMS: dieses Modul liefert nur eine
  SystemConfig, entscheiden tut der Regelkreis allein).
- PROGNOSE != MESSUNG: Bewegt wird NUR nach gemessenen Werten. Kein
  LSTM, keine KI-Vorhersage (zurueckgewiesen, Nachmessung 01.12.,
  Laufbericht issuecomment-7297916396): eine Prognose waere keine
  Messung und haette im Entscheidungs-Ledger nichts Verifizierbares.

## Fail-closed: NICHT_GEPRUEFT statt Bewegung

Keine Bewegung (Ruheposition bleibt), wenn:
1. keine festen Grenzen geliefert werden (KEIN Raten von Grenzen),
2. keine Messreihe geliefert wird (UNKNOWN != BEWEGUNG),
3. weniger als 12 gueltige Messwerte vorliegen,
4. ein Messwert ungueltig ist (HardOffSchwelleError, kein stiller
   Skip), oder Grenzen ungueltig sind (min >= max, off wuerde
   negativ, keine Zahl, nicht endlich).
Jede Festlegung liefert einen NACHWEIS-Dict (alte/neue Schwelle,
Grenzen, Median, n, quelle) fuer das Entscheidungs-Ledger des
Runners: die Autonomie ist auditierbar, nicht geraten.

## Reversibilitaet

Jede Festlegung gilt nur fuer EINEN Lauf. Ohne Messreihe oder
Grenzen gilt wieder die Betreiber-Ruheposition (REVERSIBLE
bevorzugt, Ragnaroeck-Regel; KEIN Dauerzustand ohne Beschluss).

## Inbetriebnahme (NUR_BETREIBER, SCRIPTED != INSTALLED)

1. Sebastian legt die festen Grenzen der Mitte fest (Vorschlag
   dieses Moduls als ANREGUNG, kein Beschluss: 300..600 W, so dass
   AUS >= 150 W und AN <= 750 W bleiben; jede andere Grenze mit
   mitte_min_w > 150 W und mitte_min_w < mitte_max_w ist zulaessig).
2. Optional: hard_off_runner kann vor einem Lauf
   lege_schwelle_fest(messreihe, grenzen) aufrufen und die
   zurueckgegebene SystemConfig an den Regelkreis reichen; der
   Nachweis-Dict gehoert in den Entscheidungs-Ledger-Record.
3. Echte Messreihen kommen erst mit dem Messpfad vor Ort (Issue
   #101/#103); bis dahin bleibt die Dynamik SCRIPTED, NICHT
   installiert und ungemessen (SIMULATION != ECHTLAUF).

## Grenzen (ehrlich)

- WIRKUNG AUSSEN != REGISTRIEREN INNEN: ob die dynamische Schwelle
  real Energie spart, ist ungemessen, bis Zaehlerdaten vorliegen.
- Der Median ueber die Vergangenheit ist Statistik, KEINE
  Vorhersage ueber die Zukunft (ANNAHME != MESSUNG bleibt gewahrt).
- Dieses Dokument beschreibt den MECHANISMUS; es erteilt KEINE
  Schaltberechtigung (ENTSCHIEDUNG != VOLLZUG; jede reale Aktion
  bleibt allowlist-pflichtig je Aktion).
