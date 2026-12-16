# V91 Block 23a: Berufsfeld-Bindung im Kompetenzregister (Befund A aus PR #831)

Status: DOKUMENTIERT und GETESTET (24/24 unittest lokal, CI siehe PR). Ke.in
Feldbetrieb, keine Wirkung nach aussen (WIRKUNG AUSSEN UNKNOWN).

## Befund

PR #831 (Block 23a Integrationsaudit) dokumentierte Befund A: Die
Berufsfeldgrenze wurde nicht durchgaengig erzwungen - ein Modul konnte
sich ohne Bezug zu einem Katalog-Berufsfeld anmelden, Pruefrhythmus und
Stufe waren freie Metadaten.

## Umsetzung (REUSE, kein Neubau)

- Der Berufsfelder-Katalog bleibt ALLEIN in `controller/garten_berufsfelder.py`
  (NO_DUPLICATE_SYSTEMS). `garten_kompetenzregister.berufsfeld_katalog()` laedt
  ihn lazy (der Import erfolgt erst beim Aufruf, weil garten_berufsfelder selbst
  SCHUTZ_MARKER/normalisiere aus dem Register importiert - Zirkelbezug auf
  Modulebene waere sonst die Folge).
- `modul_anmelden(..., berufsfeld_id=...)` bindet ein Modul an eine Katalog-ID:
  - unbekannte oder leere ID -> ValueError, NICHTS wird geschrieben
    (fail-closed, UNKNOWN != PASS);
  - bei Bindung ohne explizites `pruefintervall_monate` wird das Intervall aus
    der Katalog-Stufe abgeleitet (Stufe 1: None, Stufe 2: 24, Stufe 3: 12);
  - ein explizit angegebenes Intervall hat Vorrang und wird wie bisher
    validiert (positive ganze Zahl);
  - `berufsfeld_id` und `berufsfeld_stufe` werden im MODUL_ANGEMELDET-Payload
    gespeichert und von `status()` wieder ausgegeben.
- Rueckwaertskompatibel: Anmeldungen ohne `berufsfeld_id` bleiben zulaessig und
  speichern `berufsfeld_id: None` (bestehender Bestand wird nicht umgeschrieben).

## Ehrliche Grenzen

- BINDUNG != QUALIFIKATION: eine Berufsfeld-ID ist ein Katalogverweis, kein
  Nachweis fachlicher Eignung.
- KATALOG != BEDARF; PRUEFINTERVALL ist ein Richtwert (ANNAHME), keine
  gesetzliche Frist; PRUEFRHYTHMUS != GESETZLICHE ZULASSUNG.
- STATUS != WIRKUNG; SCRIPTED != RUNNING; KEIN Netz, KEIN Daemon, KEIN Eingriff.
- Befund C aus PR #831 (Digest-Datenschutzkonzept) bleibt offen.
