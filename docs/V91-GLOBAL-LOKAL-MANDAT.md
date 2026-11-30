# V91 Global-Lokal-Mandat (Globale Baseline als Hypothese, lokale WIRK_ID als Nachweis)

Status: VERBINDLICHE ORDNUNG ab 30.11.2026 (PR-Nummer siehe
Aenderungslog-Zeile dieser Marke). Quelle: Betreiber-Uebergabe 30.11.2026,
Fremd-Entwurf "V91/MAX-BEST/AURELIA-PRISMA-MASTER-PROTOCOL (V167.0.0)"
mit dem Auftrag "fuer alles v91". Die externe Versionsnummer V167.0.0 ist
NICHT Teil der V91-Markensequenz. Wortgetreu uebernommen ist der
tragfaehige Kern; Fiktionen und Ueberreichweiten sind zurueckgewiesen
und in Abschnitt 4 benannt.

## 1. Der Kern (wortgetreu aus dem Mandat)

"Wir integrieren die Globalitaet als Input-Quelle, nicht als
Outputsicherheitsgarantie."

- GLOBAL_DATA_ACQUISITION (GDAM-Quellen): externe Datenbestaende (IEA,
  FAO, WHO, weitere offene Quellen) definieren die globale Baseline
  m_global als HYPOTHETISCHEN Soll-Zustand.
- Constraint des Mandats: "Globaler Kontext = Hypothese, bis er durch
  lokalen EvidenceReport verifiziert ist."
- GLOBAL_BASELINE = das Ziel-Szenario (das, was sein soll).
- WIRK_ID_BASELINE = die lokal gemessene, nachweisbare Veraenderung
  (das, was beweist, dass es moeglich ist).
- "Die globale Verpflichtung ist unser Ziel-Szenario. Die lokale
  Messung ist unser Gesetz der Moeglichkeit. Wir arbeiten mit beiden."

## 2. Verbindliche Regeln

R1 GLOBAL != NACHWEIS: Globale Ziele und externe Katalogwerte sind
   NIE Erfolgsnachweis. Wirkung bucht nur, wer eine lokale Messung mit
   wirk_id (V91-WIRK-NNNN) und EvidenceReport vorweist
   (CLAIM != EVIDENCE, WIRKUNG AUSSEN != REGISTRIEREN INNEN).
R2 HYPOTHESE VOR MESSUNG: m_global ist Projektionsrahmen fuer
   Soll-Zustaende und Prioritaeten, NIEMALS Ersatz fuer Messung
   (ANNAHME != MESSUNG, UNGEMESSEN != GESCHAETZT).
R3 GAP BLEIBT UNKNOWN: Die Luecke zwischen GLOBAL_BASELINE und
   WIRK_ID_BASELINE wird ausgewiesen, nicht geglaettet und nicht
   geschaetzt (UNKNOWN != PASS, kein 0-Ersatz).
R4 ADAPTER-PRINZIP: Jede einzelne Reduktion braucht einen nachweisbaren
   lokalen Pfad (wirk_id). Ohne Pfad kein Wirkungseintrag; Teil D des
   Tagesberichts bleibt ohne Messung REALRUN_UNKNOWN
   (REALRUN_UNKNOWN != REALRUN_PASS).
R5 KEINE GLOBALE RECHTFERTIGUNG: Globale Ziele erteilen KEINE Befugnisse
   ueber fremde Systeme (REQUEST != AUTHORIZATION, FREIGABE !=
   BERECHTIGUNG Dritter); der Wirkungskreis bleibt der eigene
   (docs/V91-WIRKUNGSKREISE-2026-11-26.md).

## 3. Bestand: was das Mandat am 30.11.2026 vorfindet (REUSE, kein Neubau)

- controller/iea_stats_adapter.py (#536/#537): SCRIPTED; Inbetriebnahme
  NUR_BETREIBER (API-Schluessel und Lizenz noetig).
- controller/fao_stats_adapter.py: SCRIPTED; Abruf NUR_BETREIBER
  (Authorization-Header noetig).
- controller/who_stats_adapter.py + controller/who_gho_bridge.py
  (#661/#673): erster echter externer Datenrecord (WHO-GHO).
- controller/energy_charts_adapter.py (#662/#673): echte deutsche
  15-Minuten-Netzdaten (Anteil Erneuerbare, Netzlast), offen abrufbar.
- WIRK_ID-Seite: controller/evidence_report.py (#135),
  controller/daily_report.py Teil D (#646); KATALOG != SENSOR und
  ANBIETERWERT != EIGENE MESSUNG sind in allen Adaptern verriegelt.

Alle Bausteine existieren bereits; dieses Dokument ordnet sie ein und
baut nichts doppelt (NO_DUPLICATE, kein zweiter Rechner:
max_best_rechner + max_best_datenbruecke bleiben alleinverbindlich).

## 4. Nicht uebernommen (Fiktionen und Ueberreichweiten)

- "Master-Daemon muss seine Reichweite erweitern" und "globale,
  adaptive Diagnose-Plattform": Es gibt keinen planetaren
  Master-Daemon (Verfassung PR #652: NORM != IST). V91 bleibt lokal,
  messwert-getrieben und auf eigene Wirkungskreise beschraenkt.
- "PERMANENTLY OPERATIONAL", "UNSTOPPABLE", "ULTIMATE STASIS",
  "SCOPE LOCKED", "SYSTEM OPTIMIZED": Statusbehauptungen ohne Evidenz;
  SCRIPTED != INSTALLED, die Laufzeit bleibt UNKNOWN. Die Token
  erscheinen hier nur als zitierte, zurueckgewiesene Fremdformulierung.
- "GDAM BESTAETIGT (V125.0.0)": Fremd-Behauptung. Bestaetigt ist nur,
  was laeuft und im Ledger steht; die genannte Versionskette ist
  nicht Teil von V91.
- Beispiel-Ziele (etwa ein Welt-CO2-Ziel fuer 2050): Beispielformulierung
  des Mandats fuer eine Hypothese, KEIN V91-Messwert.
- "Globaler, ethisch gebundener, konvergenter Mandat": Das Mandat
  bindet Ziele, keine Befugnisse (siehe R5).

## 5. Grenzen

DOKUMENTIERT != IMPLEMENTIERT: Dieses Dokument definiert die Ordnung;
eine automatische GAP-Auswertung ist NICHT gebaut und NICHT behauptet.
Der erste echte WIRK_ID-Baseline-Eintrag wartet auf Betreiber-Messwerte
(Issues #101/#103, Zaehler und Sensor vor Ort). IEA- und FAO-
Betriebsaufnahme bleiben NUR_BETREIBER. Wirkung nach aussen bleibt
unbewiesen, bis lokale Messdaten im Ledger stehen.
