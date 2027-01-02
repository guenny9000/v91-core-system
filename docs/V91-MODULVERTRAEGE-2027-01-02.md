# V91 / MAX-BEST: Modulvertraege v91.module_contracts.v1 (Issue #526)

Version 1.0 | 02.01.2027 | Morgen-Steward-Lauf (Vibe, autonom innerhalb
der Schutz- und Freigabegrenzen; Zukunftsauftrag vom 01.01.2027).

STATUS: VERTRAG == PRUEFBARKEIT != MESSUNG. Die drei Modulvertraege
(Energie, Digitaler Betrieb, Ressourcen/Kreislauf) definieren nur,
WAS pruefbar waere und mit welchen vorhandenen Bausteinen. Ohne echte
Messwerte bleibt jeder Modul-Status NICHT GEPRUEFT (UNKNOWN != PASS,
CLAIM != EVIDENCE). Kein Betrieb, kein Daemon, kein Netz.

## 1. Zweck und REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS)

Issue #526 verlangt pruefbare Modulvertraege ueber die BESTEHENDEN
Bausteine. Dieser Block baut genau das, ohne zweite Taxonomie,
ohne zweites Schema, ohne zweiten Ledger:

- Vertraege: controller/module_contracts.py (nur-lese Definitionen)
- Datensatz-Form: controller/uas_record.py Schema 113.0.0,
  Stufe HYPOTHESIS (keine Autorisierung, keine Ausfuehrung)
- Berichts-Form: controller/evidence_report.py (EvidenceReport v1)
- Evidenz-Referenzpruefung: v99/filter/source_quality.py
  (_is_valid_reference, Evidenz-Vertrag v2)

## 2. Die drei Vertraege

- M-ENERGIE: Versorgungssicherheit/Wirkungsgrad, eta = E_nutz/E_gesamt,
  Zaehlerdaten + Kalibrierstatus; Aktionen bleiben Betreiber-autorisiert.
- M-DIGITAL: Verfuegbarkeit/Integritaet/Wiederherstellbarkeit; Quoten
  nur mit explizitem Zeitfenster und Nenner; CI-SHAs am exakten Head;
  kein WORM-/Dauerbetriebsanspruch aus Hash oder Test.
- M-RESSOURCEN: Erhalt/Reparatur/Wiederverwendung ohne Schadens-
  verlagerung; Vergleich nur bei vollstaendiger Systemgrenze,
  Rebound/Verlagerung mit vorhandenen Bausteinen.

Jeder Vertrag traegt: module_id, Ziel, Systemgrenze, Messgroessen
(Name, Einheit, Definition), geforderte Datenquellen, Autonomie-Grenze.

## 3. Fail-closed-Regeln des Blocks

- Unbekannter Modulvertrag wird abgelehnt.
- Evidenz-Eintraege muessen strukturell gueltige Referenzen sein
  (EVIDENCE_SUPPLIED != EVIDENCE_VALID).
- Ein Datensatz ohne Evidenz MUSS mindestens einen unknown-Eintrag
  tragen (KEIN_BELEG_BLEIBT_UNBELEGT).
- Nur Stufe HYPOTHESIS: kein authorization-Feld, kein Aktor
  (DETECTION != AUTHORIZATION, Allowlist je Aktion bleibt Pflicht).
- ci_checks.overall_status bleibt ehrlich UNKNOWN, solange keine CI
  am konkreten Head gemeldet wird.
- Jeder erzeugte Datensatz wird gegen den echten uas_record-Validator
  geprueft; nicht-konforme Ausgaben werden verweigert, nie repariert.

## 4. Bedienung

    python3 controller/module_contracts.py --list
    python3 controller/module_contracts.py --self-check

self-check: exit 0 = Mechanismus geprueft, exit 2 = Fehler. Der
Exit-Code sagt nichts ueber die Realitaet aus; reale_messreihe
bleibt immer NICHT GEPRUEFT (SYNTHETIC_TEST_DATA != MESSUNG).

## 5. Offene Punkte (ehrlich)

- Keine echte Datenquelle verbunden: Alle drei Module bleiben
  NICHT GEPRUEFT (Betreiber: #101 Alsfeld-Messpfad, 2. Hardware #103).
- Der Datensatz-Export ist nur-lese; ein eventueller Ledger-Anhang
  waere ein eigener, freigabepflichtiger Schritt.
