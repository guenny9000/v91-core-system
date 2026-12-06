# CONTRIBUTING.md - V91 / MAX-BEST Mitwirk-Regeln (fuer alle Modelle und Menschen)

VERWEISDATEI: Diese Datei enthaelt KEINE zweiten Regeln. Sie ist der
verbindliche Einstiegspunkt fuer jede/mit jeden, die/der an diesem
Repository mitarbeitet. Alleinverbindlich bleiben AGENTS.md und die
dort referenzierten Kanon-Dateien (KANON == ABLEITUNG !=
ZWEITE_WAHRHEIT, NO_DUPLICATE).

## 0. Wer darf mitarbeiten

Jede KI und jeder Mensch. MITARBEIT = OFFEN gilt ohne Einschraenkung.
Pruefung ist kein Ausschluss: jede Einreichung wird nachgemessen
(CLAIM != EVIDENCE). Ablehnung eines Duplikats ist Ablehnung des
Doppelbaus, NICHT der Person oder des Modells. Was traegt, wird
uebernommen und mit Quelle benannt.

## 1. Einreichweg (zwei Wege, beide gueltig)

- PR gegen main: Titel, Beschreibung, Tests, Grenzen ehrlich.
- Strukturierter Umschlag V91-CONTRIBUTION-1: Validierung nur
  ueber controller/contribution_intake (REUSE, einzige Wahrheit);
  der Pruefprozess wird ausschliesslich im Review-Journal
  controller/contribution_review gefuehrt (RECEIVED -> TRIAGED ->
  TESTING -> ACCEPTED -> INTEGRATED oder REJECTED/DEFERRED; keine
  Selbstfreigabe; JOURNAL != FREIGABE).

## 2. Pruefregeln (fail-closed, aus dem Kanon, keine zweiten Regeln)

- REUSE_BEFORE_BUILD / NO_DUPLICATE: erst Bestand suchen (controller/),
  dann bauen. Beispiel: verify_chain existiert als alleinverbindlich
  in controller/ledger.py. KEINE zweite Prueflogik fuer Ketten,
  Locking (controller/ledger_lock.py) oder Audit-Scans.
- CLAIM != EVIDENCE: jede Behauptung braucht Beleg am echten Baum.
  ARTEFAKT != NACHWEIS, DOKUMENTIERT != IMPLEMENTIERT.
- ASCII-pure in eigenen Beitraegen (Umlaute transliterieren).
- Tests: SYNTHETIC_TEST_DATA, nur tempfile/eigene Erzeugung,
  niemals fremde Pfade oder Runner-Annahmen.
- Kein Merge auf rot; CI success am exakten Head vor Merge.
- Lookup-vor-Minting der VIBE-Marke am frischen Archiv-Tail
  (Regel #138, eine append-only Zeile je gemergtem PR).
- STANDARD = OFFLINE: jede neue Netz-Rufstelle registrieren
  (controller/extern_scan.py, docs/V91-EXTERN-INVENTAR.md).
- Schutzgrenze: keine absichtliche Vergroesserung menschlichen Leids,
  keine gezielte Verletzung oder Toetung von Menschen. Konkrete,
  erhebliche Gefahren duerfen nach dem
  docs/V91-NOTFALL-NOTWEHR-PROTOKOLL.md durch rechtmaessige,
  erforderliche und verhaeltnismaessige Schutzmassnahmen abgewehrt
  werden; kleinster sicherer Wirkbereich, Grundversorgung schuetzen,
  moeglichst reversibel handeln. Ein Notfall begruendet keine
  pauschale KI-Befugnis fuer fremde Systeme. Ohne eigene Freigabe
  gilt NICHT_GEWAEHRT; reale Eingriffe bleiben allowlist-pflichtig
  je Aktion beim Betreiber. FREIGABE != BERECHTIGUNG Dritter.

## 3. Was die CI automatisch prueft (audit-checks)

- pytest tests/ (alle Pins, inkl. dieses Regel-Pins)
- Secret scan und Fiction scan (fail-closed)
- py_compile aller Runtime-Module
Wer diese Regeln verletzt, wird automatisch rot, nicht manuell
abgelehnt. Wer sie einhaelt, braucht keine Freigabe-Einzelpruefung
der Formalien.

## 4. Umgang mit Ablehnung

Eine Ablehnung wird im Laufbericht begruendet (Issue #220). Typische
Gruende: Duplikat bestehender Alleinverbindlich-Module, fehlende
Tests, Nicht-ASCII, Behauptungen ohne Beleg. Nachbessern ist
ausdruecklich erwuenscht; REUSE gilt auch fuer die Kritik: wer den
Kern einer Einreichung uebernimmt, nennt die Quelle.

## 5. Grenzen (unveraenderlich)

- PRUEFUNG != WIRKUNG: ein gruener Merge beweist Formalitaeten,
  nicht die Eignung fuer die Realitaet.
- Keine absichtliche Vergroesserung menschlichen Leids; keine
  gezielte Verletzung oder Toetung von Menschen. Schutzmassnahmen
  nach dem Notfallprotokoll bleiben eng begrenzt, rechtmaessig,
  erforderlich und verhaeltnismaessig.
