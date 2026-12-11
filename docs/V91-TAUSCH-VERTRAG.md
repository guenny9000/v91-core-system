# V91 Tausch-Vertrag (V91_TAUSCH_VERTRAG.v1)

Tausch- und Handelsvertraege zwischen freiwilligen Teilnehmern
(Dorf-/Knoten-Handel ohne Banken). Umsetzung des Betreiber-Entwurfs
vom 10.12.2026 ('MAX-BEST Proaktiv-Plan, Punkt 2: Blockchain-basierter
Dorf-Handel') als EHRLICH lokales Modul.

## Bausteine

- `controller/tausch_vertrag.py` (Modul, CLI `--self-check`)
- `tests/test_tausch_vertrag.py` (26 Tests, SYNTHETIC_TEST_DATA)
- Journal-Speicher: REUSE `controller/ledger.py` (HashChainLedger,
  inkl. Interprozess-Lock und verify_chain). KEIN Zweit-Ledger,
  NO_DUPLICATE_SYSTEMS.

## Vertragsmodell (append-only)

1. `vertrag_anlegen(...)` haengt Ereignis `VERTRAG_ANGELEGT` an.
2. `vertrag_erfuellen(vertrags_id, beleg)` haengt `ERFUELLUNG_BELEGT` an.
3. `vertrag_stornieren(vertrags_id, grund)` haengt `STORNIERT` an.

Jede Aenderung ist ein NEUES Ereignis. Vergangene Ereignisse werden
NIE veraendert (APPEND_ONLY); der Zustand wird bei jedem Zugriff durch
REPLAY aus der Journal-Datei bestimmt (Datei ist Massstab, nicht
Speicher). Manipulation am Journal verweigert HashChainLedger das
Oeffnen (MANIPULIERT != STARTFAEHIG).

Arten: `GELD` (preis_eur > 0, keine Gegenleistung) und `TAUSCH`
(preis_eur == 0, Gegenleistung PFLICHTFELD). Falschkombinationen werden
fail-closed verweigert (GELD != TAUSCH).

## Korrekturen gegenueber dem Fremd-Entwurf (Nachmessung 10.12.2026)

- KEINE Mutation alter Ledger-Eintraege: der Entwurf aenderte
  `latest_contract["data"]["status"]` und haengte die veraenderte Kopie
  erneut an. Das zerstoert Append-only. Hier: neues Ereignis statt
  Rewrite.
- KEIN Phantom-Modul: `immutable_worm_ledger` existiert im Bestand
  nicht; REUSE des echten `controller/ledger.py`.
- KEIN Dauerloop: kein `while True` im Modul; Aufruftakt ist
  Betreiber-/OS-Sache (Dauerbetrieb = OS-Timer).
- KEIN Geldaufkommen: das Modul erzeugt keine Waehrung, kein Token,
  keine Guthaben. 'Blockchain' heisst hier ehrlich 'Hash-Kette'
  (LEDGER != BLOCKCHAIN).

## Ehrliche Grenzen

- LEDGER != BLOCKCHAIN: lokal manipulationsevident, nicht
  manipulationssicher; KEIN Konsens zwischen Doerfern, KEIN Mining.
- VERTRAG != LIEFERUNG: ERFUELLT_BELEGT heisst 'Beleg erfasst',
  NICHT 'Ware geprueft'. Reale Lieferung: NICHT_GEPRUEFT.
- BELEG != WARE: der Beleg-String ist eine Aufrufer-Angabe, keine
  automatisierte Warenpruefung (UNKNOWN != PASS).
- KEIN_GELDSYSTEM: preis_eur ist eine vereinbarte Zahl, KEIN
  Zahlungsvorgang; kein Zahlungsdienst, keine Bankenanbindung.
- KEIN_NETZ: kein Transport (LoRa-Vernetzung bleibt ausserhalb,
  z. B. controller/lora_range_eval; kein Versand in diesem PR).
- FREIWILLIG: nur Angaben freiwilliger Teilnehmer; das Modul erzwingt
  nichts und greift in kein fremdes System ein. Reale Eingriffe
  bleiben allowlist-pflichtig je Aktion.
- SCRIPTED != INSTALLED: Existenz hier ist kein laufender Handel;
  WIRKUNG AUSSEN bleibt NICHT_GEPRUEFT bis echte Vorgaenge gemessen
  sind (Messpfad #101/#100, 2. Knoten #103 Betreiber).

## Betrieb (Betreiber-Rezept, NICHT automatisch)

- Journal-Pfad je Standort waehlen (z. B. `vertrag_journal.jsonl`).
- Aufruf: `python3 -m controller.tausch_vertrag --journal <pfad>
  --stand <vertrags_id>`; Selbstpruefung: `--self-check`.
- Sicherung: Journal append-only sichern; Kopf-Hash veroeffentlichen
  schafft verteilte Nachpruefbarkeit (LEDGER-ANCHOR-Prinzip).

## Offen (bewusst NICHT behauptet)

- LoRa-Transport zwischen Doerfern: NICHT GEPRUEFT (kein Netz hier).
- Multi-Dorf-Konsens ueber geteilte Journals: OFFEN (Federation bleibt
  receiver/sender/transport).
- KI-gestuetzte vorausschauende Wartung (Entwurfspunkt 1): NICHT
  umgesetzt, weil ohne echte Trainings- und Messdaten jede Vorhersage
  Fiktion waere (ANNAHME != MESSUNG). Erst nach Messdaten aufnehmen
  (#101).

## Lebenszyklus-Haertung (11.12.2026)

SONDE-nachgemessene Luecken am eigenen Baustein (#795), geschlossen:

1. DOPPELANLEGEN != NEUER_VERTRAG: `vertrag_anlegen` mit identischem
   Inhalt UND identischem Zeitpunkt erzeugt dieselbe `vertrags_id`;
   ein Retry konnte einen ERFUELLT_BELEGT- oder STORNIERT-Vertrag per
   Re-Anlege auf OFFEN zuruecksetzen (Zustands-Rewrite durch die
   Hintertuer, danach Doppel-Erfuellung moeglich). Jetzt fail-closed
   verweigert: existierende `vertrags_id` im Journal -> Ablehnung.
   Ein echter Zweitvertrag mit gleichem Inhalt liegt zu einem anderen
   Zeitpunkt an und bekommt damit eine eigene ID.
2. ZEITREISE != CHRONOLOGIE: Erfuellung/Storno mit `now_iso` VOR dem
   ANGELEGT-Zeitstempel war akzeptiert. Jetzt fail-closed verweigert;
   gleicher Zeitpunkt ist erlaubt.
3. TEXT != ZEIT: `now_iso` wurde nur auf nicht-leer geprueft
   ('quatsch-kein-datum' war akzeptiert). Jetzt ISO-8601-Pruefung
   fail-closed; naive Angaben gelten als UTC (ANNAHME != MESSUNG,
   gepinnt im Test). Legacy-Journale mit ungueltigem ANGELEGT-Stempel
   bleiben lesbar, sind aber nicht mehr erfuellbar/stornierbar
   (KEINE_STUMME_KORREKTUR).

Bestandstest-Hinweis: `test_id_deterministisch` bekam fuer das
Zweit-Journal einen eigenen Pfad. Pin-Inhalt (gleicher Inhalt ->
gleiche ID unabhaengig vom Journal) ist unveraendert; vorher zeigten
beide Journal-Objekte versehentlich auf dieselbe Datei, was den
Doppel-Anlege-Pfad als Nebenwirkung verankert hatte.

GRENZEN unveraendert: LEDGER != BLOCKCHAIN, VERTRAG != LIEFERUNG,
BELEG != WARE, SCRIPTED != INSTALLED; WIRKUNG AUSSEN NICHT_GEPRUEFT.
