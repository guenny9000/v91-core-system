# Garten Edendorf: Kompetenzregister (Block 23a)

**Status:** MECHANISMUS / Werkzeug. Kein Kursbetrieb, keine ausgestellte Qualifikation, keine Personendatei.
**Zweck:** Die Statustrennung aus den Bildungsmodulen (ZIEL / IN_PRUEFUNG / BELEGT) technisch nachvollziehbar machen, ohne eine zweite Wahrheit neben dem Ledger zu erzeugen.
**Modul:** `controller/garten_kompetenzregister.py`, Tests: `tests/test_garten_kompetenzregister.py`.

## 1. Was das Register tut

- **Module anmelden:** Modulkennung, Titel, Bereich, Zielgroesse, optional Baseline. Eine Anmeldung setzt immer ZIEL.
- **Nachweise eintragen:** Teilnahme, Praxis oder externe Qualifikation mit Quelle und ISO-Datum. Teilnahme allein hebt den Status nie ueber ZIEL.
- **Vier-Augen-Freigabe:** zwei verschiedene Pruefpersonen; gespeichert werden nur kurze Digests, keine Namen.
- **Status ableiten:** ZIEL, IN_PRUEFUNG (Praxis oder Freigabe, aber nicht beides) oder BELEGT (Praxis und Freigabe). Unbekannte Module bleiben UNKNOWN.
- **Berufsfelder vorschlagen:** offener Katalog fuer weitere Berufe und Traditionen. Angebote an der Schutzgrenze (Herstellung von Waffen, Munition, Sprengstoff) werden abgelehnt und als Ablehnung protokolliert.
- **Geschuetzte Meldung:** nur Thema und Digest einer Kurzfassung; der Klartext wird nicht gespeichert.
- **Integritaet:** nutzt `verify_chain` aus dem bestehenden Ledger.

## 2. Was das Register bewusst nicht tut

- Keine zweite Ketten-, Lock- oder Auditlogik (REUSE: `controller/ledger.py`).
- Keine Rangliste, keine Gesundheits- oder Leistungsprofile, keine Bewertung von Personen.
- Keine Behauptung, dass eine Faehigkeit real beherrscht wird. Ein Eintrag ist ein Dokument, nicht die Praxis.
- Kein Ersatz fuer gesetzlich geregelte Ausbildung, Jagdschein, Approbation oder Meisterpflicht.

## 3. Grenzen

- **GUARD != GELTUNG:** eine gueltige Kette belegt die Unversehrtheit der Bytes, nicht die Wahrheit des Inhalts.
- **STATUS != WIRKUNG:** BELEGT ist ein dokumentierter Registerzustand, kein Zertifikat.
- **SELF_CHECK != FELDBETRIEB:** der Selbsttest prueft den Mechanismus in einem temporaeren Verzeichnis, nicht den Dorfalltag.
- Zielquoten gibt es nur mit Baseline und Begruendung; fehlende Werte bleiben UNKNOWN.
