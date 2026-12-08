# V91-MAX-BEST-MASTERSTRUKTUR (verbindliche Betreiber-Leitlinie)

Provenienz: Betreiber-Uebermittlung 09.12.2026 (00:19 Berlin, Chat),
FREMD-ENTWURF-MODELL, aufgenommen wie Dauerprotokoll #543/#544:
wortgetreuer Kern + V91-seitige Abgrenzung. STATUS:
DOKUMENTIERT != IMPLEMENTIERT. Keine dieser Strukturen ist installiert,
gemessen oder in Betrieb (SCRIPTED != INSTALLED, WIRKUNG AUSSEN !=
REGISTRIEREN INNEN). Gilt fuer den V91/Agathon-Namensraum; keine
Befugnisse ueber fremde Systeme (FREIGABE != BERECHTIGUNG).

## 0. Grundprinzipien (unverhandelbar)

1. FAIL-CLOSED: Systeme gehen bei Stoerung in einen sicheren Zustand
   (Inselbetrieb, Handpumpe, Notfallkommunikation). Fail-closed heisst
   MELDEN + definierter Ruhezustand, NICHT autonomes Umschalten (reale
   Eingriffe bleiben je Aktion allowlist-pflichtig).
2. WORM-LEDGER: Jede Aenderung wird unverfaelschbar dokumentiert.
   Alleinverbindlicher Kanon ist die bestehende HashChainLedger-Kette
   mit File-Lock (#529/#530/#538). KEIN zweiter Ledger.
3. DEZENTRALITAET: Jedes Dorf behaelt eigene Datenhoheit,
   Zusammenarbeit nur freiwillig und reversibel.
4. NACHWEIS VOR BEHAUPTUNG: Keine Erfolgsmeldung ohne Messdaten
   (CLAIM != EVIDENCE, UNKNOWN != PASS, keine 0-Ersatzwerte).
5. KEINE SINGLE POINTS OF FAILURE: Redundanz bei kritischen
   Komponenten (z. B. 2 Pumpen, 3 Stromquellen).

Leitlinie (verbindlich): KEINE neue Abhaengigkeit schaffen, waehrend
eine alte beseitigt wird (Unabhaengigkeitsprinzip 01.12., REUSE vor
Neubau, NO_DUPLICATE_SYSTEMS).

## 1. Bloecke mit Prioritaet, Verantwortlichkeit, Messgroesse

Zielwerte 2027 sind ANGABEN (ANGABE != MESSUNG, FORMELN ==
LEITBILD != MESSUNG #547/#550). Kein Zielwert ist ein gemessenes
Ergebnis; jede Zielerreichung braucht eigenen Nachweis.

| Block | Prio | Verantwortlich | Naechster Nachweis | Messgroesse | Zielwert 2027 (ANGABE) |
|---|---|---|---|---|---|
| 11 Energie | 5/5 | Dorf-Energieteam | Verbrauchsmessung Stufe A/B/C | kWh/Tag, Spitzenlast, Autarkiegrad | 90% Autarkie Stufe A |
| 12 Wasser | 5/5 | Wasser-Koordinator | Mengen- und Qualitaetsmessung | Liter/Person/Tag, Nitrat | 50 l/Person/Tag Trinkwasser |
| 13 Landwirtschaft | 4/5 | Landwirtschaftsgruppe | Ernte- und Bodenwerte | kg/Ernte, pH, N | 80% Eigenversorgung (Kalorien) |
| 14 Reparatur | 3/5 | Werkstattleitung | Ersatzteil-/Reparaturfaehigkeit | % reparierbare Geraete, Lager | 95% Reparaturquote |
| 15 Krisenschutz | 4/5 | Notfallteam | Wiederanlauftest | Ausfallzeit (h), Recovery-Plan | <24 h Wiederherstellung Stufe A |
| 16 Wissensplattform | 3/5 | Bildungsbeauftragter | Redaktioneller Pruefprozess | aktive Nutzer, Versionen | 100% Doerfer mit Zugriff |
| 17 Kooperation | 2/5 | Netzwerk-Koordinator | Gegenseitige Hilfe, Ausfallplan | Anzahl Kooperationen, Ausfalltests | 5 Doerfer im Netzwerk |
| 18 Bildung | 2/5 | Schulteam | Workshops | geschulte Personen | 20 Workshops/Jahr |
| 19 Wirtschaft | 3/5 | Ressourcenmanager | Material-/Lebenszyklusbilanz | Lebenszyklus-Ledger, Kosten/Nutzen | 30% weniger externe Abhaengigkeiten |
| 20 Pruefung | 4/5 | Unabhaengiges Audit-Team | MAX-BEST-Pruefschleife | bestandene Pruefungen | 100% der Bloecke geprueft |

## 2. Umsetzung Energie (Block 11, Prioritaet 1)

- LASTSTUFEN A/B/C: Stufe A immer aktiv (Wasserpumpe,
  Medikamentenkuehlung, Notfallkommunikation); Stufe B nur bei
  Energieueberschuss (Muehle, Werkstatt); Stufe C nur bei 100%
  Autarkie (zusaetzliche Beleuchtung). Menschenleben und
  Grundversorgung zuerst (MAX-BEST-Grundsatz Punkt 3,
  Dauerprotokoll #543/#544).
- GRUNDLAST vs. VERSCHIEBBARE LAST: Trennen vor Dimensieren; echte
  Grundlastmessung bleibt offen bis Messpfad #101 (UNKNOWN).
- SPEICHER-DIMENSIONIERUNG: Formeln und Ausfuehrung bleiben
  ALLEINVERBINDLICH in controller/energie_bedarf.py (#782) und
  max_best_rechner (#525); diese Leitlinie enthaelt KEINE zweite
  Rechnung (NO_DUPLICATE).
- SCHWARZSTART/INSELBETRIEB: Als geplanter Test mit Vorher-Nachher-
  Nachweis; ein realer Umschaltvorgang ist ein Eingriff und je
  Aktion freizugeben (ISOLATE_NOT_DESTROY, REVERSIBLE bevorzugt).
- BETRIEB: Dauerbetrieb = OS-Timer (Taskplaner/systemd,
  Restart=always), NIEMALS Endlos-Loop im Python-Kern.

## 3. NEGATIVLISTE (ausdruecklich zurueckgewiesen)

- psutil-Schaetzung "10 W pro % CPU": UNGEMESSEN, erzeugt
  Schein-Evidenz im Ledger (Sebastian 2026-11: ungemessene Zahlen
  verworfen). Entweder echte Watt-Messdaten oder NICHT_GEPRUEFT.
- while-True/Sleep-Dauerschleifen im Modulkern: verstossen gegen
  Daueregel "Dauerbetrieb = OS-Timer".
- "API erkennt Ausfall und schaltet autonom auf Inselbetrieb um":
  realer Eingriff, je Aktion allowlist-pflichtig.
- Zweit-Ledger ohne prev_hash / ImmutableWOMLedger-Phantomklasse:
  Kanon bleibt HashChainLedger (KANON == ABLEITUNG != ZWEITE_WAHRHEIT).
- Zielwerte 2027 als ERGEBNIS ausgeben: sie sind ANGABEN.

## 4. Abgrenzung zu Bestandsdokumenten (NO_DUPLICATE)

- Dauerprotokoll Ressourcen-/Lebensschutz: #543/#544 (Matrix,
  Ausfuehrungsregeln) bleibt alleinverbindlich fuer Eingriffsordnung.
- Leitformeln: docs/V91-FORMELN.md (#550) alleinverbindliche
  Formelreferenz; Rechner: max_best_rechner #525,
  Datenbruecke #534, Energiebedarf #782.
- Materialkreislauf: docs/V91-MAX-BEST-MATERIAL-CIRCULARITY-V1.md.
- Gartendoerfer/Standortkonzept: GARTEN_EDENDORF_REGIONAL_RESILIENCE.md
  (#780, Issue #779) und Gartendoerfer-Programm-Wissensbasis;
  Masterstruktur liefert die BLOCKSTRUKTUR, keine Standortdaten.
- Notversorgung: controller/emergency_supply.py (#519);
  Energie-Ausschaltordnung: WELTWEITE-ENTSCHLACKUNG-LEITLINIE.

## 5. Grenzen (ehrlich)

- Keine Messdaten aus Alsfeld/Vogelsberg vorhanden (#101 offen):
  alle Kennzahlen dieser Struktur sind NICHT_GEPRUEFT.
- Kein Standort, keine Genehmigung, kein Betrieb: ENTWURF.
- Wirkung nach aussen: UNKNOWN bis echte Aussen-Daten
  (WIRKUNG AUSSEN != REGISTRIEREN INNEN).
- Diese Leitlinie erteilt KEINE Zugriffsrechte auf fremde Systeme
  und KEINE Pauschalfreigabe fuer Eingriffe (AUTORISIERUNG !=
  BESCHLUSS != DURCHFUEHRUNG).
