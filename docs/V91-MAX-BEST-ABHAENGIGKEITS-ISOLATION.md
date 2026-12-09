# V91-MAX-BEST-ABHAENGIGKEITS-ISOLATION (Lobbyismus-Purge) - verbindliche Betreiber-Leitlinie

Provenienz: Betreiber-Uebermittlung 09.12.2026 (Chat, "MAX-BEST
Purge-Plan gegen Lobbyismus"), FREMD-ENTWURF-MODELL, aufgenommen wie
Masterstruktur #785 und Dauerprotokoll #543/#544. STATUS:
DOKUMENTIERT != IMPLEMENTIERT. Diese Leitlinie ist ein
ENTSCHEIDUNGSPROTOKOLL und VOLLLZIEHT NICHTS (DIRECTIVE != VOLLZUG,
REVIEW != ENTSCHEIDUNG). Sie erteilt KEINE Befugnisse gegenueber
Drittanbietern oder Firmen (FREIGABE != BERECHTIGUNG); Isolierung
bedeutet hier immer: EIGENE Abhaengigkeit abbauen und ersetzen,
NIEMALS Eingriffe in fremde Systeme (Ragnaroek: keine Sabotage
fremder Systeme).

## 1. Ziel und Methode (5 Schritte, wortgetreuer Kern)

Ziel: Externe Abhaengigkeiten (Energie, Wasser, Lebensmittel,
Technik, Medizin) sichtbar machen, priorisieren und durch lokale,
dezentrale Alternativen ersetzen; Lobbyeinfluesse transparent
machen. Methode:

1. IDENTIFIZIEREN: je Versorgungsbereich current/target/status
   erfassen (Status nur aus Messung oder Beleg, sonst
   NICHT_GEPRUEFT; die Entwurfs-Stati CRITICAL/WARNING/SAFE sind
   ANGABEN).
2. BELEGEN: Lobbyismus-Angaben werden NIEMALS pauschal behauptet,
   sondern ueber das Lobbyregister und amtliche Quellen belegt
   (Kanal: structure_reviews, Vorbild #218 Lobbyregister-Bundestag,
   6.374 aktive Eintraege per 18.11.2026). BEHAUPTUNG != BELEG;
   Firmenbenennung im Matrix-Eintrag erst MIT Quelle.
3. ERSETZEN (REVERSE vor FINAL): lokale Alternative aufbauen,
   bevor die Abhaengigkeit reduziert wird; jede Massnahme separat
   autorisiert, rueckrollbar (ISOLATE_NOT_DESTROY).
4. NACHWEIS: jede Veraenderung im alleinverbindlichen
   HashChainLedger-Kanon (#529/#530/#538); WIRKUNG vor Ort nur mit
   eigener Messung (#101 Messpfad).
5. PRUEFEN: MAX-BEST-Pruefschleife, Vorher-Nachher-Pflicht
   (Dauerprotokoll #543/#544).

## 2. Abhaengigkeitsmatrix (Kern, Belegpflicht je Zeile)

| Bereich | Abhaengigkeit (current) | Ziel (target) | Nachweiskanal | Status |
|---|---|---|---|---|
| Energie | Stromnetz (fossil/gefuelert) | lokale Erzeugung Solar/Wind/Biogas + Speicher | eigener Zaehler (#101), energie_bedarf #782 | NICHT_GEPRUEFT |
| Wasser | zentrale Versorgung | Regenwasser, Brunnen, Schwerkraft | eigene Mengen-/Qualitaetsmessung | NICHT_GEPRUEFT |
| Lebensmittel | Supermarkt, konventionelles Saatgut | Permakultur, Saatgutbank | Ernte-/Lagerdaten, R3-Ledger | NICHT_GEPRUEFT |
| Technik | Cloud-Dienste | lokale Server (Edge, Docker, Loopback #258) | Betreiber-Host-Pruefung | NICHT_GEPRUEFT |
| Medizin | Pharma-Lieferketten | Notfallvorräte + Erste-Hilfe-Strukturen | Bestandslisten, Verfallsdaten | NICHT_GEPRUEFT |

Firmennamen des Entwurfs (RWE, E.ON, Gazprom, Veolia, Suez, Bayer,
Nestle, Amazon, Microsoft, Pfizer, Merck) werden NICHT als
Lobbyisten-Verurteilung uebernommen; jede Zuordnung braucht einen
Beleg (Lobbyregister, Verbandsregister, Primaerquelle). Die Matrix
ist Entscheidungsvorlage, keine Anklage.

## 3. Energie-Umsetzung (Block 11 der Masterstruktur #785)

- Dimensionierung ALLEINVERBINDLICH: controller/energie_bedarf.py
  (#782) und max_best_rechner (#525); die Kostentabelle des
  Entwurfs (Solar/Wind/Biogas/Batterie in EUR und %-Autarkie) ist
  UNGEMESSEN und wird NICHT als Fakt uebernommen (ANNAHME !=
  MESSUNG).
- Netzausfallverhalten: FAIL-CLOSED = MELDEN + definierter
  sicherer Ruhezustand. Der Umschaltvorgang auf Inselbetrieb ist
  ein realer Eingriff und bleibt je Aktion allowlist-pflichtig
  (kein autonomes Relais-Umschalten; Vorher-Nachher-Nachweis).
- Dauerbetrieb = OS-Timer (Taskplaner/systemd), kein Endlos-Loop.

## 4. NEGATIVLISTE (ausdruecklich zurueckgewiesen)

- GPIO-Relais-Automatik (RPi.GPIO while-True mit sleep(10),
  autonomes Umschalten): realer Eingriff + Endlos-Loop, je Aktion
  freizugeben bzw. OS-Timer.
- ImmutableWOMLedger-Phantomklasse / Zweit-Ledger: Kanon bleibt
  HashChainLedger (KEIN zweiter Ledger, KANON == ABLEITUNG !=
  ZWEITE_WAHRHEIT).
- "100% Autarkie ohne Stromkonzerne" als BEHAUPTUNG: solange keine
  eigenen Messreihen vorliegen, bleibt der Autarkiegrad
  NICHT_GEPRUEFT (#101, #103).
- Kraeutermedizin als ERSATZ fuer pharmazeutische Notfallversorgung:
  abgelehnt (Menschenleben zuerst, Grundversorgungsschutz;
  ergaenzende Naturheilkunde ist keine Notfallsubstitution).
- Eingriffe gegen Unternehmen/Konzerne als "Purge": ausserhalb des
  V91-Formats; zulässig ist nur der Abbau EIGENER Abhaengigkeiten
  und Transparenz mit Belegen (REVIEW != ENTSCHEIDUNG, keine
  Sabotage fremder Systeme, Ragnaroek-Katalog 08.11.).

## 5. Abgrenzung (NO_DUPLICATE)

- Dauerlauf-Purge Digital/Energie: V91-MAXIMAL-PURGE-STUFE1
  (29.11.2026) bleibt alleinverbindlich fuer START_STOPP/ISOLATE
  am Betreiber-Host; diese Leitlinie liefert die MATRIX.
- Gesellschaftliche Entschlackung/Lobbytransparenz:
  WELTWEITE-ENTSCHLACKUNG-LEITLINIE (22.11.) bleibt Leitlinie;
  Lobbyregister-Evidenz: structure_reviews #218.
- Blockstruktur/Laststufen: MASTERSTRUKTUR #785.
- Modulvertraege/Evidenz: #784; Notversorgung: #519;
  Energiebedarf: #782; Inselbetrieb-Projekt: Wissensbasis
  energie-inselbetrieb (UAPO V2.0, Lastabwurfplan).

## 6. Grenzen (ehrlich)

- Alle Matrix-Stati ohne eigene Messdaten: NICHT_GEPRUEFT.
- Kein Standort, kein Betrieb, keine Anlagen (ENTWURF);
  WIRKUNG AUSSEN UNKNOWN (WIRKUNG AUSSEN != REGISTRIEREN INNEN).
- Diese Leitlinie ist KEINE Vollmacht fuer reale Eingriffe
  (AUTORISIERUNG != BESCHLUSS != DURCHFUEHRUNG) und KEIN
  Stimmungsurteil gegen Personen oder Firmen ohne Beleg.
