# V91 Legacy-Inventar je Node (Issue #276-Rest, 30.11.2026)

Status: GESCHRIEBEN + GETESTET (21/21 lokal). NICHT installiert,
NICHT deployed. SCRIPTED != INSTALLED != RUNNING.

## Zweck

Erster Baustein zu Issue #276 (Faehigkeiten 1, 2 und 5):
schreibgeschuetzte Bestandsaufnahme (Inventar) von Datei-Artefakten
eines Verzeichnisbaums je Node, mit Duplikat-Befund ueber SHA-256
(Inhalt), ehrlicher Meldung unlesbarer Pfade und Symlinks.

## Was das Modul macht (controller/legacy_inventar.py)

- Schema v91.legacy_inventar.v1, stdlib-only, kein Netz.
- inventarisieren(root): laeuft os.walk, liest je Datei Groesse,
  SHA-256 (inhalt) und mtime. NUR LESEN.
- Befunde (kein stillschweigendes Uebergehen):
  - DUPLIKAT: identischer Inhalt in >1 Pfad (redundante_bytes sind
    Arithmetik, keine Einsparungsbehauptung).
  - NICHT_LESBAR: Zugriff fehlgeschlagen, wird als Befund gefuehrt.
  - SYMLINK_NICHT_VERFOLGT: Symlinks werden gemeldet, nicht verfolgt
    (follow_symlinks=True ist fail-closed abgelehgt).
- klassifizieren(...): Lebenszyklus je Komponente
  (UNTERSTUETZT/ERSETZEN/ISOLIEREN/RUHESTELLEN). Ohne owner,
  migrationsplan, rollback und reviewer: NICHT_GEPRUEFT mit benannten
  Luecken. UNKNOWN != PASS, kein 0-Ersatz.
- CLI: --root, --json, --self-check; Exit 0 (ohne Befunde) /
  1 (Befunde) / 2 (nicht pruefbar).

## Was es NICHT tut (Grenzen, verriegelt durch Tests)

- KEIN Loeschen, Verschieben, Umbenennen, Isolieren
  (ISOLATE_NOT_DESTROY; Quelle wird auf Schreib-APIs gepinnt).
- KEINE Bewertung politischer, fachlicher oder menschlicher
  Strukturen (INVENTAR != BEWERTUNG != VOLLZUG).
- KEIN Daemon, kein Dauerbetrieb: Aufruf per CLI / OS-Timer.
- KEINE Einsparungsbehauptung: redundante_bytes sind Mess- und
  Rechengroesse; die Wirkung einer Beseitigung bleibt
  NICHT_GEPRUEFT bis Vorher/Nachher (Issue #101-Pfad).
- KEINE Rechte an fremden Systemen: Evidenz ist lokal am Node.

## REUSE / NO_DUPLICATE

- Architektur-Bestandsdaten bleiben in
  docs/V91-ARCHITEKTUR-INDEX.md ( dieses Modul inventarisiert
  Dateisystem-Bestaende je Node, nicht die Repo-Architektur).
- Einspar-Auswertung bleibt bei impact.py / net_saving.py.
- Lookup vor Bau: legacy_inventar existierte nicht im Bestand
  (0 Code-Treffer, 30.11.2026).

## Betrieb (Betreiber, je Node)

1. python3 controller/legacy_inventar.py --root <pfad> --json
2. Befunde sichten; Duplikate heilen statt loeschen (Ergebnisordnung
   #674: REPARIEREN, HEILEN, ISOLIEREN [Betreiber je Aktion],
   ENTSORGEN).
3. Klassifizierung nur mit owner, migrationsplan, rollback, reviewer.

Reale Node-Bestaende: NICHT_GEPRUEFT bis ein echter Lauf auf
SOLAR-DESKTOP-01 dokumentiert ist (kein Rechnerzugriff aus der
Lauf-Sandbox).
