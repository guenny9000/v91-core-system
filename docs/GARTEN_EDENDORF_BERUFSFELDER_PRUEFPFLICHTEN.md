# Garten Edendorf: Berufsfelder, Traditionen und Pruefpflichten

**Status:** KATALOG / Struktur. Kein Nachweis, dass eines der Felder im Dorf betrieben wird, keine ausgestellte Qualifikation.
**Zweck:** Der offene Berufsfelder-Katalog aus der Kompetenzmatrix (PR #828) liegt hier als pruefbare Datenstruktur: je Feld Verantwortungsstufe, Qualifikationsgrenze, Pruefrhythmus und die Frage, ob das Dorf es ueberhaupt vermitteln darf.
**Modul:** `controller/garten_berufsfelder.py`, Tests: `tests/test_garten_berufsfelder.py`.

## 1. Verantwortungsstufen

| Stufe | Bedeutung | Nachweis | Vier-Augen | Pruefrhythmus |
|---|---|---|---|---|
| 1 | Grundfaehigkeit fuer alle | keiner | nein | keiner |
| 2 | sensible Aufgabe | Praxis/Qualifikation | nein | 24 Monate (Richtwert) |
| 3 | kritische Aufgabe (Leben, Umwelt, Versorgung) | Praxis + Freigabe | ja | 12 Monate (Richtwert) |

Die Intervalle sind ANNAHME und lokal anpassbar. Sie ersetzen keine gesetzlichen Fristen.

## 2. Regelungsarten

- **FREI:** im Dorf vermittelbar, Stufe 1.
- **FACHKUNDE:** im Dorf mit Unterweisung und Nachweis vermittelbar, Grenzen schriftlich.
- **GESETZLICH:** nicht im Dorf ausbildbar. Das Dorf begleitet den Weg in eine zugelassene Stelle und fuellt keine Fachtaetigkeit aus.

## 3. Umfang des Katalogs

Abgedeckt: Lebensgrundlagen (Garten, Wiese, Tiere, Saatgut, Vorrat, Wildbiologie), Handwerk und Infrastruktur (Holz, Metall, Textil, Wasser, Abwasser, Elektro, PV, Wind, Waerme, Muehle, Fahrzeug), Gesundheit/Pflege/Sicherheit, Versorgung und Gemeinschaft, digitale und organisatorische Faehigkeiten, Tradition und Kultur (Trockensteinmauer, Flechtwerk, Saisonkueche, Dorfchronik, Brauchtum).

Nicht enthalten und nicht aufnehmbar: Anleitungen zu Waffen, Munition, Sprengstoff, Treibmitteln. Die Pruefung nutzt dieselben Marker wie das Kompetenzregister.

## 4. Monats- und Jahresrhythmus

`monatsaufgaben(monat)` liefert je Monat vier Saisonaufgaben mit Nachweisform und den fuenf Schritten des Monatszyklus (Bedarf pruefen, eine praktische Uebung, Maengel verfolgen, Wissen dokumentieren, Rueckmeldungen auswerten).

Regel: **PLAN != DURCHFUEHRUNG.** Ein Termin gilt erst mit Nachweis als erledigt.

## 5. Grenzen

- **KATALOG != BEDARF:** die Aufnahme eines Feldes begruendet keinen Kurs und keine Ausstattung.
- **AUFNAHME != QUALIFIKATION:** die Einstufung ist eine Planungsannahme, kein Zertifikat.
- **ANZAHL != QUALITAET:** viele Felder bedeuten nicht gute Bildung.
- **SELF_CHECK != FELDBETRIEB:** geprueft wird die Struktur, nicht die Praxis.
- Rechtsstand vor jeder Aufnahme erneut pruefen; keine Rechtsberatung.
