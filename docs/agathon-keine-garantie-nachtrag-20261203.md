# AGATHON-KEINE-GARANTIE-NACHTRAG (Dritte Fremd-Weiterleitung nachgemessen, 03.12.2026)

**Status:** Dritter Nachtrag der Agathon-Linie (nach docs/agathon-verfassungsnachtrag-20261202.md
und docs/agathon-erneuerungskreislauf-nachtrag-20261203.md). NACHTRAG != KANON-ERSATZ:
dieses Dokument ergaenzt, es ersetzt nichts.

**Anlass:** Identische Zweit-Weiterleitung des Fremdmodell-Entwurfs "universeller
Erneuerungskreislauf" (Betreiber-Weiterleitung 03.12.2026 mit Auftrag "proaktiv
michtmachen"; gleicher Wortlaut wie die Erst-Weiterleitung, wieder abgebrochen mitten
im zweiten Beispiel). FREMD-ENTWURF == ANREGUNG != KANON. Die Erst-Vermessung steht
(Erneuerungskreislauf-Nachtrag 03.12.2026; Laufbericht Issue #220, Kommentar 7367270645):
KEIN Adoptionsbedarf. Dieser Nachtrag verriegelt die bei der Messung offengelegte
verbleibende Grenzregel und ordnet den Rest zu.

## 1. ZWITVERMESSUNG: Befund UNVERAENDERT (kein neues Element des Entwurfs)

| Element des Fremd-Entwurfs | Befund (siehe Erst-Vermessung) |
|-----------------------------|-------------------------------|
| Vier-Satz-Betriebskern, 6-Phasen-Tabelle, 3 Saeulen, Nidhoegg als Pruefer | Bereits entschieden im Erneuerungskreislauf-Nachtrag: ZWEITE_LEITLINIE abgelehnt, KONDENSAT mit Bestandszuordnung, ZUSAMMENFASSUNG, Nidhoegg-Zweitdeutung abgelehnt (Ebenen-Trennung BELEGT/DEUTUNG/METAPHER bleibt Pflicht). |
| Automatisierte Audits (24 h), Legacy-Check | BEREITS_IMPLEMENTIERT in lesender Form: CI audit-checks + governance-gate je Push; Artikel-Erfuellungsspiegel (#722, SPIEGEL != RECHNER, SPIEGEL != MACHTINSTANZ); Regel-#138-Append-only-Ledger. |
| Tool-Einkaufsliste (Blockchain, Prometheus + Grafana, Reinforcement Learning) | ABGELEHNT nach REUSE_BEFORE_BUILD/KEIN_BLINDTOOL; Eigenbauten existieren (Hash-Ketten-Ledger, energy_charts_adapter + Messkette, Agent-Quorum mit Allowlist). |
| Vorgedruckte "Ergebnis"-Zeilen (100 % erneuerbare Energien, 95 % Recyclingquote, 30 % guenstiger Strom, 10-15 % Einsparung, 0 g CO2/kWh) | NICHT UEBERNOMMEN. ERGEBNISZEILE != NACHWEIS: vorgedruckte Ergebniszeilen sind BEHAUPTUNGEN (CLAIM != EVIDENCE). Gegen-Evidenz aus dem eigenen Bestand: energy-charts-Ledger misst fuer DE am 03.12.2026 00:30Z einen Erneuerbaren-Anteil von 0.306 (ANBIETERWERT != EIGENE MESSUNG, ENTSO-E-Basis, CC BY 4.0); die EU-Ziellage ist BELEGT im Batterieverordnungs-Lagebild #716 (Rueckgewinnung Li 50 %/80 %, Co/Cu/Pb/Ni 90 %/95 %, Recyclingeffizienz Li-Batterien 65 %/70 %, gestaffelt bis 2031). |

## 2. DEPRECATION UND ENTFERNUNG: BEREITS_KANON, hier explizit zugeordnet

Der Fremd-Vorschlag ("Deprecation-Warnungen: Modul Y wird in 6 Monaten entfernt, wenn
kein BELEGT-Nachweis erbracht wird") wird an der bestehenden Kanon-Regel gemessen
(docs/V91-BASIC-NEEDS-PEACE-RESOURCE-STEWARDSHIP-ANHANG.md): Vor Entfernung oder
Abschaltung wird geprueft (Verbraucher, Vertraege, dynamische Nutzung, Datenhaltung,
Sicherheitsfunktion, Wiederherstellung, Offline-Abhaengigkeiten); zuerst messen, dann
reversibel testen, erst danach MIT BERECHTIGUNG dauerhaft aendern; keine Loeschung von
Audit- oder Nutzdaten ohne gepruefte Regeln. Daraus folgt fuer Deprecation:

- Deprecation-WARNUNG == zulaessige DOKUMENTATION (Evidenzebene: "Funktion unklar,
  Nachweis fehlt, Pruefung empfohlen"; Ledger append-only).
- ENTFERNUNG == REALER EINGRIEF: ALLOWLIST-PFLICHTIG JE AKTION; FREIGABE !=
  BERECHTIGUNG; ISOLATE_NOT_DESTROY; SPIEGEL != MACHTINSTANZ (#722).
- FRIST-TIMER == HINWEIS != BEFEHL: KEIN Timer und KEIN Automatismus entfernt,
  spaert oder klemmt etwas ab. Eine Frist erzeugt eine Pruefpflicht, keine Loeschung.

## 3. NEUAUFNAHME: KEINE_GARANTIE (verbindliche Sprach- und Berichtsregel)

Der Fremd-Entwurf fordert als Saeulenziel "Sicherheit garantieren". Das wird ABGELEHNT
und durch die folgende Regel ersetzt, die KEIN_GARANTIERTER_FORTSCHRITT
(Erneuerungskreislauf-Nachtrag) von Fortschritt auf alle Zusage-Arten erweitert:

- V91 GARANTIERT NICHTS: keine Sicherheit, keine Wirkung, keine Ergebnisse, keinen
  Fortschritt, keine Erneuerung. ZUSAAGEN != ZUSTAENDE.
- Sicherheit ist ein GEPRUEFTER, laufend VERBESSERTER ZUSTAND mit ehrlichem Bericht,
  keine zugesicherte Eigenschaft. UNSICHERHEIT WIRD BENANNT, nicht durch
  Garantiesprache ueberschrieben (UNKNOWN != PASS; ZAHLEN_BINDEN_NICHT).
- "Fail-Closed (bei Zweifel: Sperrung + Pruefung)" ABGELEHNT: kanonisch bleibt
  NICHT_GEPRUEFT fuehrt NIEMALS zur blinden Abschaltung (Dauerprotokoll-Matrix,
  7 Zustaende; Systemmanifest Abschnitt 3, Regel 5). Bei Zweifel: PRUEFEN,
  PROTOKOLLIEREN, BERICHTEN statt SPERREN; die Grundversorgung bleibt unangetastet
  (critical_service_gate.py, emergency_supply.py).
- Stattdessen gilt der Kreislauf: PRUEFEN, MESSEN, VERBESSERN, EHRLICH BERICHTEN -
  ohne Garantie am Ende, mit Messung am Anfang (WIRKUNG AUSSEN != REGISTRIEREN INNEN).

## 4. GRENZEN (ehrlich)

- NACHTRAG != KANON-ERSATZ; die Zweitvermessung aendert an der Erst-Entscheidung nichts.
- KEINE_GARANTIE ist eine Sprach- und Berichtsregel, keine neue Mechanik und keine
  Abschwachung bestehender Schutzregeln: die unveraenderlichen Grenzen (Menschenwuerde,
  KEINE Gewalt gegen Menschen, Qual-Element NICHT uebersetzt) bleiben unberuehrt.
- DOKUMENTIERT != IMPLEMENTIERT: auch diese Regel wirkt ueber Berichts- und
  Review-Praxis, nicht automatisch.
- Reale Wirkung bleibt an echte Messdaten gebunden (#101/#103, Betreiber).
