# V91 Deeskalations-Kommunikationsgate (Issue #899)

Datum: 2026-12-28
Schema: v91.deeskalation_kommunikation.v1
Grundlage: Lernblock AGATHON_DEESKALATION_KOMMUNIKATION_V1
(guenny9000-uni-lern-bloc PR #17, Draft, 28.12.2026) und
Betreiber-Beschluss AGATHON-Deeskalationsprinzip V1 (28.12.2026).

## Nachweisblock

- Ziel: Unnoetig eskalierende Kommunikation erkennen und eine
  wahrheitsgetreue deeskalierende Alternative als VORSCHLAG
  zulaessig pruefen, ohne Fakten, Kritik, Warnungen oder
  Schutzinteressen zu verfaelschen.
- Messgroesse: Formaler Pruefstand je Antrag (Entscheidung aus
  definiertem Satz), keine Sprachmessung, keine Friedenswirkung.
- Belegquelle: controller/deeskalation_kommunikation.py +
  tests/test_deeskalation_kommunikation.py (lokal gruen, CI am PR).
- Status: DOKUMENTIERT + GETESTET am Branch; PRODUCTIV != BELEGT;
  reale Kommunikationswirkung UNKNOWN.
- Wiederherstellungspfad: Modul ist nur-lesend und ohne Seiteneffekte;
  Ruecknahme = Revert des Merge-Commits, Originaltexte wurden zu
  keiner Zeit veraendert.

## Was das Gate tut

1. Validiert jeden Antrag fail-closed (Pflichtfelder, Typen,
   erlaubte Felder, Wertbereiche). Unbekannte Felder und
   handgesetzte Status/PASS-Felder werden abgelehnt.
2. Fremde Systeme/Kanaele ohne BELEGTE Berechtigung: VERWEIGERT.
3. Akute Gefahr: WEITERLEITEN_AN_MENSCH (Schutz hat Vorrang).
4. DROHUNG: niemals automatisiert umschreiben -> WEITERLEITEN_AN_MENSCH.
5. Mehrdeutigkeit: NACHFRAGEN, kein automatisches Umschreiben.
6. Alternativvorschlag nur mit deklariertem Nachweis sinn_erhalten,
   fakten_erhalten, risiken_erhalten (je true); fehlend ->
   NICHT_GEPRUEFT mit benannter Liste; explizit false -> VERWEIGERT.
7. Muster ohne Vorschlag: DEESKALATIONS_BEDARF (nur Feststellung).
8. Sachliche Aussage ohne Muster: KEIN_BEDARF (keine Zwangsneutralitaet,
   legitime Kritik bleibt unangetastet).

## Ehrliche Grenzen

- GATE != ENTSCHEIDUNG != AUTORISIERUNG != DURCHFUEHRUNG.
- VORSCHLAG != UMSCHREIBUNG != VEROEFFENTLICHUNG; das Original
  bleibt immer unveraendert und wird im Ergebnis exakt echoed.
- Eskalationsmuster sind AUFRUFER_ANGABEN; das Modul ist KEIN
  NLP-Klassifikator. Eine echte Mustererkennung waere ein
  eigener, separat zu pruefender Block.
- KOMMUNIKATIONSQUALITAET != FRIEDENSWIRKUNG: Ein zulaessiger
  Vorschlag beweist keine Konfliktverhinderung (Teil D: UNKNOWN).
- DEESKALATION != WEHRLOSIGKEIT; Warnungen, berechtigte Gegenwehr
  und Sicherheitsgrenzen bleiben erhalten (durch Tests verriegelt).
- Keine Veraenderung fremder Kommunikationskanaele oder
  Datenstroeme ohne belegte Berechtigung und Zustimmung.

## Akzeptanzkriterien (Issue #899) und ihre Tests

- Mehrdeutige Aussagen werden nicht automatisch umgeschrieben:
  test_mehrdeutigkeit_nachfragen_kein_umschreiben.
- Keine Bedeutungsverschiebung/erfundene Tatsachen:
  test_vorschlag_sinnverfehlt_verweigert,
  test_vorschlag_faktenverfelschung_verweigert.
- Eskalationsmuster und deeskalierende Alternativen mit Testfaellen:
  test_muster_ohne_vorschlag_nur_feststellung,
  test_vorschlag_mit_allen_nachweisen_zulaessig.
- Sicherheits- und Rechte-Grenzen fail-closed:
  test_drohung_nie_automatisch_umschreiben,
  test_akute_gefahr_weiterleiten_an_menschen,
  test_fremdes_system_ohne_autorisierung_verweigert,
  test_kein_handgesetztes_pass.
- Sachliche Kritik/reale Gefahren nicht weichgezeichnet:
  test_sachliche_kritik_kein_bedarf_nicht_weichgezeichnet,
  test_kritik_darf_nicht_weichgezeichnet_werden,
  test_vorschlag_risiken_unterschlagen_verweigert.
- Kommunikationsqualitaet != nachgewiesene Friedenswirkung:
  test_grenzen_enthalten_wirkungsunterschied.

## Status und naechste Schritte

- Code und Tests: in diesem PR (CI 6/6 am exakten Head abwarten).
- Produktivintegration in konkrete V91-Komponenten (z. B.
  Assistenzantworten): NICHT erfolgt, eigener Betreiber-Block.
- Echte Mustererkennung (NLP): NICHT Teil dieses Moduls.
- Messung nach Lernblock Abschnitt 6 (Baseline, Stichprobe,
  Zeitraum): vor jedem Wirktest vom Betreiber festzulegen.
- Globale Ausrollung in fremde Systeme: nicht erfolgt und ohne
  jeweilige Berechtigung nicht zulaessig.

Leitsatz (Betreiber, 28.12.2026):
"Kein Wort unnoetig verschaerfen. Keine Wahrheit unnoetig
abschwaechen. Kein Missverstaendnis ungeprueft weitertragen."
