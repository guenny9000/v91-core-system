# V91 Welt- und Friedensmonitor (V91-WELT-FRIEDENS-MONITOR.v1)

Status: READ-ONLY-BEWERTUNGSBAUSTEIN (KEIN DAEMON, KEIN DATENFEED, KEIN
AUTOMATISCHER NACHRICHTENDIENST). Betreiber-Empfehlung vom 13.12.2026:
Friedensmonitor und weltweiten Nachrichtenmonitor zusammenfuehren, als
GETRENNTE, NUR LESENDE Funktionen. Vorher war der Friedensmonitor nur
ein ANTRAG; dieser Baustein ist die read-only Umsetzung
(ANTRAG != FEED; FEED != EINGRIFF).

BEZUG (REUSE, KEIN ZWEITES BEWERTUNGSSYSTEM):
docs/V91-WELTBERICHT-REGELN.md ist ALLEINVERBINDLICHER Kanon fuer die
drei Gewinntypen und die Fuenf-Stufen-Bewertung (Anzeige des
MAX-BEST-2.0-Pruefstatus). Dieses Modul ZAEHLT Meldungen nur, es
bewertet nichts neu (NO_DUPLICATE_SYSTEMS).

## 1. Zwei getrennte, nur lesende Funktionen

- wertet_weltmonitor: Weltnachrichten je Kategorie NATURGEWINN,
  RESSOURCENGEWINN, MENSCHHEITSGEWINN, BAD_NEWS.
- wertet_friedensmonitor: Friedenslage je Kategorie KONFLIKT,
  ZIVILE_GEFAEHRDUNG, DEESKALATION, WIEDERAUFBAU.

Die Funktionen teilen KEINE Kategorien und verwerfen keine Meldungen
des jeweils anderen Monitors.

## 2. Meldungsfelder

Pflicht je Meldung: kategorie, quelle (Originalquelle),
ereignis_datum und veroeffentlichungs_datum (ISO YYYY-MM-DD),
sachverhalt, pruefstatus (BELEGT, NICHT_GEPRUEFT, FORSCHUNG,
IN_ENTWICKLUNG, NEGATIV_BEFUND), stufe (GRUEN, GELB, BLAU, NEUTRAL,
ROT). Optional: bedeutung, konsequenz. Jede Zahl braucht Primaerquelle
und Veroeffentlichungsdatum (KEIN_FIKTIVER_NACHWEIS).

## 3. Ehrlichkeitsregeln

1. stufe GRUEN nur mit pruefstatus BELEGT (CLAIM != EVIDENCE,
   SZENARIO != ERREICHT).
2. ereignis_datum nach veroeffentlichungs_datum ist ein Verstoss.
3. Keine gueltige Meldung = UNKNOWN, nie geraten (UNKNOWN != PASS);
   GRUEN und ROT gleichzeitig = GEMISCHT, nichts wird gedroppt.
4. Fail-closed: malformed Wurzel = INPUT_ERROR (exit 3); ungueltige
   Einzelmeldungen werden mit Begrundung gefuehrt (exit 1).
5. BEWERTUNG != FAKT, MONITOR != WAHRHEIT.

## 4. MAX-BEST-Auswertung (nur lesend)

max_best_auswertung zaehlt UEBERNEHMEN (GRUEN und BELEGT), PRUEFEN
(GELB/BLAU), NICHT_GEPRUEFT und HANDLUNGSBEDARF (ROT) ueber beide
Monitorfunktionen. Sie loest KEINE Aktion aus: MONITOR != EINGRIFF,
DETECTION != AUTHORIZATION; reale Eingriffe bleiben allowlist-
pflichtig je Aktion.

## 5. Grenzen

KEIN Konflikt-Datenfeed implementiert (weiter NICHT_VERFUEGBAR);
Meldungen kommen als Eingabe von Menschen oder Agenten. Betrieb nur
per Aufruf (CLI --input/--self-check), SCRIPTED != BETRIEB.
