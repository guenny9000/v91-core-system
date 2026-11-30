# V91 Lauf-Pruefkette: Leitlinie fuer Simulationen, Pruefketten, eigene Dokumentationen (30.11.2026)

Status: BETREIBER-LEITLINIE (Sebastian, 30.11.2026) + zwei ausfuehrbare
NEU-Kerne. Ergaenzt, ersetzt NICHT: Ergebnisordnung Grundversorgung,
HARD_OFF-Regler, MAX-BEST-Dauerprotokoll, Ragnarok-Grundsatzkatalog,
Autonomie-Groundsaetze (#446).

## Kern der Leitlinie (wortgetreu, transliteriert)

Ohne reale Zaehlerdaten, physische Weckpfade und eine verifizierte
Telemetrie bleibt jeder Lauf eine reine Modell- oder Logikpruefung und
kein realer Eingriff (SIMULATION != ECHTLAUF).

### 1. Grundversorgung als harte Schutzgrenze
- Vorrang der Grundversorgung: Wasser, Waerme, Strom fuer
  Grundbeduerfnisse sowie medizinische und familiare Notfaelle haben
  unbedingten Vorrang vor Abschalt- oder Sparregeln.
- Sperrpflicht bei Unklarheit: fehlt ein gueltiger Zaehler- oder
  Zustandsnachweis (UNKNOWN oder meter_verified=False), wird eine
  Abschaltung BLOCKIERT statt geraten.
- Erhalt von Infrastruktur und Betrieb: grundlegende Versorgungs- und
  Alltagsstrukturen bleiben von pauschalen Abschaltregeln ausgenommen,
  solange kein nachgewiesener, gefahrloser Sparpfad vorliegt.

### 2. Verschwendung anhand messbarer Kriterien bewerten
- Nur belegte Verluste zaehlen: Leerlaufverbrauch, unnoetige Rechenlast
  oder ungenutzte Ressourcen gelten erst als Verschwendung, wenn sie
  durch nachvollziehbare Messwerte oder klar gekennzeichnete
  Modellannahmen belegt sind.
- Aufwach- und Schaltkosten einrechnen: ein Abschaltvorgang gilt nur
  als Einsparung, wenn der eingesparte Betrag den Aufwand fuer
  Herunterfahren, Aufwachen und Wiederanfahren uebersteigt.
- Kein verdeckter Schaden: Einsparungen duerfen weder Ausfaelle bei
  Kernlasten noch unkontrollierte Folgekosten erzeugen.

### 3. Reparatur und Instandsetzung vor Abschaltung
- Fehlerhaft heisst nicht automatisch unbrauchbar: ein Modul oder
  Knoten mit behebbarem Fehler wird zuerst geprueft und instand
  gesetzt, sofern kein Sicherheitsrisiko besteht.
- Saubere Zustandsuebergaenge: nach einem Eingriff oder Neustart
  erfolgt eine erneute Pruefung von Zustand, Berechtigung und
  Protokollkette, BEVOR der regulaere Betrieb fortgesetzt wird.
- Abschaltung nur bei klarem Ausschlussgrund: erst wenn ein System
  dauerhaft keinen sinnvollen Nutzen liefert und keine Wiederherstellung
  greift, wird der Zustand als abgeschaltet oder verworfen markiert.

### 4. Pruef- und Protokollregeln fuer eigene Laeufe
- Eingabe und Ergebnis trennen: Messwerte, Schaltentscheidungen,
  Freigaben und Protokolleintraege werden als getrennte Schritte
  nachvollziehbar festgehalten.
- Simulation klar kennzeichnen: Testdaten, Soll-Regeln und reale
  Zaehlerwerte duerfen nicht vermischt werden, damit keine unbelegten
  Erfolge entstehen.

## Umsetzung (Lookup-vor-Bau am main 1ba8b1fa, 30.11.2026)

| Leitlinie | Bereits kanonisch (REUSE, NUR Verweis) | NEU hier |
|---|---|---|
| 1 Grundversorgung | V91-ERGEBNISORDNUNG-GRUNDVERSORGUNG.md Abs. 2; hard_off_controller.py (Kernlast-Schutz vor Zaehler-Gate, meter_verified, UNKNOWN = Stopp) | - |
| 2 Verschwendung messbar | hard_off Netto-Regel (Aufwecken teurer => ON); Ergebnisordnung Abs. 1 (nur impact.py Vorher/Nachher, CO2 nur mit Quelle); max_best_vorlauf (PRUEFHINWEISE) | - |
| 3 Reparatur vor Abschaltung | Ergebnisordnung Abs. 3 (HEILEN VOR ISOLIEREN, REPAIR > FINAL) | controller/lauf_pruefkette.py: pruefe_zustandsuebergang() |
| 4 Pruef-/Protokollregeln | evidence_report.py, impact.py, audit-Hashketten (getrennte Berichtsteile) | lauf_pruefkette.py: klassifiziere_datenherkunft() + pruefe_keine_vermischung() |

controller/lauf_pruefkette.py (stdlib-only, kein Netz, kein Datei-I/O,
keine Schalthardware; CLI --self-check, Exit 0/1/2):

- pruefe_zustandsuebergang(): BETRIEB_FREIGEGEBEN nur bei verifiziertem
  Zustand UND gueltiger Berechtigung UND gueltiger Protokollkette mit
  Eintrag; nach Neustart zusaetzlich neu_verifizierte Berechtigung
  (kein Mitnehmen alter Freigaben); sonst GESPERRT mit benanntem
  Grund (fail-closed).
- klassifiziere_datenherkunft(): MESSWERT_REAL nur mit meter_verified
  (echtes bool), endlichem Wert, Quelle UND Datum; sonst
  NICHT_GEPRUEFT. MODELLANNAHME/TESTDATUM bleiben klar gekennzeichnete
  Klassen (ANNAHME != MESSUNG, TESTDATUM != MESSUNG).
- pruefe_keine_vermischung(): anspruch 'real' nur freigegeben, wenn
  ALLE Datensaetze MESSWERT_REAL sind; Fremdklassen oder unbelegte
  Saetze => BLOCKIERT_VERMISCHT, gesamt NICHT_GEPRUEFT (NIEMALS
  0-Ersatz, keine Teilvergabe). Leere Datenmenge ist KEIN Pass.

tests/test_lauf_pruefkette.py: 23 Tests (alle Pfeiler- und
Blockierfaelle, Neustart-Zwang, fail-closed-Eingaben, Herkunfts- und
Vermischungssaetze, Primitive-Sonden, CLI-Selbstpruefung).

## Ehrliche Grenzen

- PRUEFUNG != AUTORISIERUNG != VOLLZUG: das Modul schaltet nichts;
  reale Eingriffe bleiben allowlist-pflichtig je Aktion.
- Ein Lauf ohne reale Zaehlerdaten, physische Weckpfade und verifizierte
  Telemetrie bleibt MODELL-/LOGIKPRUEFUNG, kein realer Eingriff.
- Reale Einsparung bleibt an #101-Vorher/Nachher-Daten gebunden und
  wird nur via controller/impact.py mit Quelle gerechnet.
- SCRIPTED != INSTALLED: auch dieser Mechanismus ist erst mit
  Installation und Echtlauf auf einem Host Betriebsnachweis.
