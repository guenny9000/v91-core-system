# V91-KOMPETENZ-ABLAUF (Block 23a, Befund B aus PR #831)

Status: UMGESETZT (read-only Ableitung) | Verifikation: Tests + CI
Massstab: controller/kompetenz_ablauf.py + tests/test_kompetenz_ablauf.py

## Zweck

Der Block-23a-Integrationsaudit (PR #831, Befund B) hat gezeigt: Der
Berufsfelder-Katalog leitet Pruefrhythmen ab (Stufe 2: 24 Monate,
Stufe 3: 12 Monate), aber die Statusableitung im Kompetenzregister
wertet diese Fristen NICHT aus. Alte Nachweise plus alte Freigaben
erscheinen unbegrenzt als BELEGT. Dieses Modul leitet die zeitliche
Gueltigkeit READ-ONLY ab:

- BELEGT_GUELTIG (innerhalb der Richtfrist),
- BELEGT_UNBEFRISTET (Stufe 1, kein Pruefintervall im Katalog),
- ABGELAUFEN (Prueffrist ueberschritten; Anzeige, kein Entzug),
- NICHT_BELEGT (Praxis oder Freigabe fehlt; Ablauf unanwendbar),
- UNKNOWN (fail-closed: naive Zeitstempel, ungueltige Stufe,
  manipulierte Kette; NIEMALS 0-Ersatz).

## Nutzung

    python3 controller/kompetenz_ablauf.py \
        --ledger <register>.jsonl --modul <modul_id> --stufe 2 \
        [--jetzt 2026-12-16T12:00:00+00:00]

Exitcodes: 0 = BELEGT_GUELTIG, 1 = ABGELAUFEN/NICHT_BELEGT,
2 = Eingabefehler, 3 = UNKNOWN. `--self-check` prueft den Mechanismus
ohne Datenfiktion (reale_registerdaten bleibt NICHT_GEPRUEFT).

## REUSE (keine zweite Wahrheit)

- Gelesen wird dieselbe append-only Hash-Kette wie im Register
  (controller/ledger.py; verify_chain bleibt Massstab, Manipulation
  => UNKNOWN).
- Die Statuslogik ZIEL/IN_PRUEFUNG/BELEGT bleibt allein in
  controller/garten_kompetenzregister.py; dieses Modul ergaenzt nur
  die zeitliche Komponente und schreibt nichts (ABLEITUNG != SCHREIBEN).
- Pruefintervalle kommen aus controller/garten_berufsfelder.PRUEFINTERVALL
  (Richtwerte/ANNAHME, keine gesetzlichen Fristen).

## Gueltigkeitsbasis

Massgeblich ist das juengste Datum eines PRAXIS-/EXTERNE_QUALIFIKATION-
Nachweises beziehungsweise der juengste Ledger-Zeitstempel einer
gueltigen Vier-Augen-Freigabe, je das spaetere. TEILNAHME zaehlt nicht.

## Ehrliche Grenzen

- ABLAUF != ENTZUG: ABGELAUFEN ist eine Anzeige; Ruecknahme, Sperre und
  Wiederfreigabe als Ledger-Ereignisse (inklusive Ereignisreihenfolge:
  eine spaetere Sperre ueberstimmt aeltere positive Eintraege) bleiben
  eine eigene, getrennt zu testende Erweiterung.
- Die Verknuepfung Modul -> Berufsfeld-ID (Befund A aus PR #831) bleibt
  OFFEN; die Stufe wird im CLI als Angabe uebergeben (ANGABE != BEWEIS).
- STATUS != WIRKUNG: auch BELEGT_GUELTIG ist kein zertifizierter
  Abschluss und keine behoerdliche Berechtigung.
- Prueffristen sind lokale Richtwerte; vor produktiver Nutzung fachlich
  zu validieren. RICHTWERT != GESETZLICHE FRIST.
- Kein Daemon, kein Timer, kein Netzwerk (SCRIPTED != RUNNING).

## Messplan / Operator-Schritt

Ein erster echter Betriebsbeleg braucht ein reales Register mit
mindestens einem Modul mit PRAXIS-Nachweis und Vier-Augen-Freigabe
vor Ort (Garten Edendorf, Betreiber). Ohne echte Registerdaten bleibt
die Wirkung aussen UNKNOWN (WIRKUNG AUSSEN != REGISTRIEREN INNEN).
