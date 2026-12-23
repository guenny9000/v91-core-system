# V91 Einfluss-Transparenz-Gate (Issue #276, Faehigkeit 4) - 2026-12-23

STATUS: IMPLEMENTIERT + GETESTET (lokal 18/18, CI-Bericht siehe PR). NICHT INSTALLIERT,
NICHT IM BETRIEB, KEINE ECHTEN RECORDS ERFASST. SCRIPTED != INSTALLED != RUNNING.

## Zweck

Nur-lesendes Pruef-Gate fuer Einfluss-Transparenz-Records (v91.influence-record.v1)
gemaess Issue #276 Faehigkeit 4: lawfare-freie, privatsphaere-schonende Dokumentation
von Interessenkonflikten, Beschaffung, Ausgaben, Lobby-Offenlegung, Provenienz,
koordinierter Manipulation und Betrugsindikatoren - OHNE Korruptions-Inferenz aus
Assoziation oder politischer Position.

## Abgrenzung (NO_DUPLICATE_SYSTEMS)

- schemas/influence-transparency-record.schema.json (PR #865) bleibt KANON und
  alleinverbindlich fuer die STRUKTUR. Dieses Gate validiert KEIN zweites Schema.
- evidenz_integritaet_record.py (#872) bleibt alleinverbindlich fuer die allgemeine
  5-Stufen-Beleg-Klassifikation (BEHAUPTET/BEOBACHTET/VERIFIZIERT/UNBEKANNT/STRITTIG).
- oeffentliche_vermerke.py bleibt alleinverbindlich als REGISTER der oeffentlichen
  Vermerke. Dieses Gate ist KEIN Register, KEIN Speicher, KEIN Daemon.
- REUSE: Das Gate prueft nur die zusaetzlichen Faehigkeit-4-Invarianten, die das
  Schema nicht ausdrueckt.

## Invarianten (gegenueber dem Kanon zusaetzlich)

- I1 DISPUTED verlangt mindestens einen Gegenbeleg (counter_evidence_references).
- I2 Datums-Konsistenz: activity_date_end >= activity_date_start;
  evidence.retrieved_at >= published_at; recorded_at_utc >= published_at.
- I3 Straftat-/Korruptions-/Betrugs-SCHLUSS im summary nur mit Beweislage:
  status CORROBORATED, >= 2 Belege, >= 1 Primarbeleg UND >= 1 Beleg aus
  court_record oder regulator_record. Sonst fail-closed.
- I4 Subjekt ist Organisationsebene (entity_type org-only); personenbezogene
  Subjekte werden abgelehnt (KEIN_PERSONEN_PROFIL, PRIVATSPHAERE).
- I5 Kein Status-Hochstufen: DOCUMENTED != CORROBORATED, SCHEMA_KONFORM != WAHRHEIT,
  UNKNOWN bleibt UNKNOWN.

## Grenzen (ehrlich)

- GATE != ENTSCHEIDUNG; ANNOTATION != REGISTRIERUNG; BESTANDEN != WAHR.
- Sprachpruefung I3 ist eine Heuristik ueber Schlussbegriffe, KEINE Rechtsauskunft;
  false positives (Hinweistexte mit Begriff 'Betrugsindikator') werden bewusst
  fail-closed zurueckgewiesen, false negatives sind moeglich (SPRACHE != SEMANTIK).
- KEINE echten Records erfasst; Wirkung aussen UNKNOWN (REALRUN_UNKNOWN).
- Datenschutzpruefung bleibt Begrenztheit: Struktur erzwingt Organisationsebene,
  ersetzt aber KEINE Datenschutz-Folgenabschaetzung.

## Aufruf

controller/einfluss_transparenz_gate.py --self-check | --record-datei <datei.json>

Exitcodes: 0 BESTANDEN, 1 INVARIANTE VERLETZT (fail-closed), 2 PRUEFUNG_UNBEKANNT.

## Nachweisblock

- Ziel: Faehigkeit 4 aus Issue #276 (Abuse and influence transparency, nur-lesend).
- Messgroesse: Anzahl gepruefter Invarianten (5), Testabdeckung lokal 18/18.
- Belegquelle: PR mit CI 6/6 am exakten Head (siehe PR-Kommentar), lokale
  unittest-Laufe vom 2026-12-23.
- Status: IMPLEMENTIERT + GETESTET; NICHT INSTALLIERT; WIRKUNG UNBEKANNT.
- Wiederherstellungspfad: Modul ist rein lesend; Entfernung = Loeschen einer Datei,
  keine Datenhaltung, kein Zustand.
