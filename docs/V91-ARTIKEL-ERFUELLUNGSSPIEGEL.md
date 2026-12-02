# V91 ARTIKEL-ERFUELLUNGSSPIEGEL (V91_ARTICLE_FULFILLMENT_MIRROR)

**Status:** LERN-UND-VERBESSERUNGSBAUSTEIN, rein lesend (SPIEGEL != RECHNER,
SPIEGEL != MACHTINSTANZ). **Datum:** 03.12.2026.
**Kanon:** docs/V91-VERFASSUNG-RESSOURCENSCHUTZ.md V163.0.0 (PR #652),
alleinverbindlich (KEINE_DOPPELVERFASSUNG).
**Rechner:** controller/max_best_rechner.py (#525), alleinverbindlich
(KEIN_ZWEIT_RECHNER).
**Modul:** controller/article_fulfillment_mirror.py; Tests:
tests/test_article_fulfillment_mirror.py.

## 1. Ziel und drei Aufgaben

Der Spiegel macht die Erfuellung der kanonischen Verfassung fortlaufend
pruefbar, als Anzeige und Auswertung, nicht als neue Machtinstanz:

- AGATHON - Richtung: Was dient dem Leben, der Menschenwuerde, dem
  Frieden und der Schoepfung (Leitbild, nicht Simulationsziel).
- V91 - Erkenntnis: Was ist erfuellt, was fehlt, was ist geschaedigt,
  was muss verbessert werden (dieser Spiegel).
- MAX-BEST - Wirkung: Welche Verbesserung ist moeglich, wurde sie
  umgesetzt und hat sie nachweislich geholfen (bisher ueberall
  NICHT_GEPRUEFT, siehe Abschnitt 4).

## 2. Der 13-Artikel-Befund (NICHT_KANONISCH)

Bestandspruefung 03.12.2026 gegen den echten Kanon: Die im Gespraech
genannten 13 Verfassungsartikel existieren in V163.0.0 NICHT. Der Kanon
hat 5 Abschnitte plus zwei im Rang-Absatz genannte unveraenderliche
Grenzen (APLP-Grenze, Betreiber-Direktive). Die 13 Punkte wurden
deshalb bewusst NICHT als Ersatz eingefuehrt (NACHTRAG != KANON,
ERWEITERUNG != AUTOMATIK). Sobald der Betreiber sie formell erlaesst,
werden sie als zusaetzliche Normen in die Spiegel-Abbildung aufgenommen.
Der Spiegel ist dafuer erweiterbar, ohne eine zweite Verfassung zu
erzeugen.

## 3. Die Spiegel-Abbildung (7 Normen, 7 Felder)

Je Norm erfasst das Modul: Soll-Zustand, Ist-Zustand, Nachweis, Luecke,
Verbesserung, Wirkung, Rueckfallpruefung. Statuswerte sind nur
ERFUELLT_BELEGT, TEILWEISE_BELEGT, NICHT_GEPRUEFT.

| Norm (V163.0.0) | Status | Nachweis (Auszug) |
| --- | --- | --- |
| A1 Zero-Degradation-Mandat | TEILWEISE_BELEGT | tests/test_daily_report.py, tests/test_max_best_vorlauf.py |
| A2 Betriebsmodus | TEILWEISE_BELEGT | tests/test_daily_report.py, docs/V91-TAGESBERICHT-STANDARD.md |
| A3 Subsysteme REUSE | TEILWEISE_BELEGT | tests/test_module_contracts.py |
| A4 Norm != Ist-Trennung | ERFUELLT_BELEGT | tests/test_daily_report.py (V163-Pinning) |
| A5 Verpflichtung jedes Laufs | TEILWEISE_BELEGT | tests/test_daily_report.py (#708) |
| G APLP-Grenze (unveraenderlich) | ERFUELLT_BELEGT | tests/test_disarmament_guard.py, PR #446 |
| G Betreiber-Direktive | ERFUELLT_BELEGT | tests/test_agathon_systemmanifest.py, PR #718 |

Fehlende Nachweise werden automatisch als OFFEN markiert
(Nachweis fehlt (OFFEN)). Unbekannt bedeutet NICHT erfuellt
(UNKNOWN != PASS). Eine bestandene Softwarepruefung beweist noch keine
Verbesserung der Welt (WIRKUNG AUSSEN != REGISTRIEREN INNEN).

## 4. Pferdestaerke ehrlich einsetzen

Der Spiegel vergibt KEINE Punkte und keine Gewichte. Recherche,
Programmierung, Datenanalyse und Ressourcenoptimierung verbleiben in
den bestehenden, alleinverbindlichen Modulen (REUSE_BEFORE_BUILD):
daily_report, max_best_vorlauf, module_contracts, max_best_rechner,
impact, legacy_radar. Ein kleiner, funktionierender Beitrag zur
Grundversorgung ist wertvoller als tausend unbewiesene
Optimierungsversprechen; genau deshalb bleibt jedes Wirkungsfeld
NICHT_GEPRUEFT, bis der Betreiber echte Messwerte liefert
(Issues #101/#103, Zisternerstand-Baseline).

## 5. Abnahmekriterien (verriegelt durch Tests)

- KEIN zweiter MAX-BEST-Rechner: keine Fremdfelder, keine Scores
  (SPIEGEL != RECHNER).
- KEINE zweite Verfassung: Kanon-Verweis nur auf V163.0.0
  (KEINE_DOPPELVERFASSUNG).
- KEINE automatische Freigabe gefaehrlicher Eingriffe: rein lesend,
  reale Eingriffe bleiben allowlist-pflichtig je Aktion.
- UNKNOWN bleibt UNKNOWN: behauptete Wirkung fuehrt zu
  SPIEGEL-FEHLER, nie zu 0-Ersatz.
- Reproduzierbare Tests: tests/test_article_fulfillment_mirror.py,
  selbst enthalten (tempfile/eigene Erzeugung), CLI-Exitcodes 0/1/2.
- Bestehende Funktionen bleiben erhalten: der Spiegel fuegt nur
  lesende Anzeige hinzu (keine Aenderung an daily_report, Rechner
  oder Verfassung).
- Keine Verschlechterung des laufenden Systems: kein Daemon, kein
  Schreibzugriff, kein Scheduler.

## 6. Grenzen

DOKUMENTIERT != IMPLEMENTIERT: Der Spiegel ist Anzeige, kein Vollzug.
Betriebsmodus GLOBAL bleibt auf eine Anlage beschraenkt. Befolgung der
Betreiber-Direktive durch Dritte ist NICHT_GEPRUEFT (kein Zugriff auf
fremde Systeme). Der naechste echte Wirkungsschritt bleibt der
Betreiber: erste Baseline messen (#101/#103).
