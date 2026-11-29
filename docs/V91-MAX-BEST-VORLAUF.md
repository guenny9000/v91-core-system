# V91 MAX-BEST-Vorlauf: Purge-Audit-Inventur (29.11.2026; #649/#650-Korrektur)

Betreiber-Direktive 29.11.2026: Vor jedem Steward-Durchlauf MAX-BEST
inkl. globalem Purge mit CO2-Ersparnis und weiteren Ressourcen.
Genauigkeits-Korrektur desselben Tages (Issues #649/#650): identischer
Inhalt ist ein KANDIDAT, kein Redundanz-Nachweis; Byte-Summen sind
obere Grenzen ueber LOGISCHE Dateigroessen; Ausfuehrungs-Claims nur
noch mit Beleg.

## Umfang (gebaut und getestet)

controller/max_best_vorlauf.py (stdlib-only, Schema
v91.max_best_vorlauf.v2):

- scan_tree: ein Betreiber-Baum -> Inventur, nur gemessen:
  IDENTICAL_CONTENT_CANDIDATE (SHA-256, ab 64 Bytes) UEBER alle
  Baeume hinweg, GROSSDATEIEN (> 64 KiB) und LEERDATEIEN (0 B ohne
  .gitkeep/.keep) als PRUEFHINWEISE (Triage-Signal, kein
  Nutzlosigkeitsnachweis, kein Ballast-Urteil). Symlinks werden nie
  gefolgt; Lesefehler fail-closed (VorlaufError), nie still uebersprungen.
- vorlauf_report: OBERGRENZE ueber logische Bytes
  (identische_inhalte_bytes_logisch_obergrenze). realisierte
  Ersparnis bleibt NICHT_GEPRUEFT (nichts geloescht); physische
  Speicher-Ersparnis bleibt NICHT_GEPRUEFT (Hardlinks, Deduplizierung,
  Sparse Files, Dateisystem-Kompression: logischer Pfad != physischer
  Block). Report fuehrt legitime Gruende identischer Dateien und die
  Pruefliste vor jeder Loesch-Empfehlung (Pfadrolle, Referenzen,
  Build-/Installationsmanifest, Eigentuemer, Kritikalitaet, Lizenz,
  Backup-/Retention-Funktion, Hardlink-/Dateisystem-Verhalten,
  Wiederherstellung).
- co2_bilanz: CO2 NUR aus echter Messreihe (CSV Baseline vs. Nach)
  mit explizitem Emissionsfaktor, ausgewertet mit
  controller/impact.compute_impact [REUSE]. Ohne Messreihe bleibt CO2
  NICHT_GEPRUEFT; ungemessene CO2-Tonnen werden nie erfunden oder
  geschaetzt (UNGEMESSEN != GESCHAETZT, Betreiber-Vorgabe).
- CLI: python controller/max_best_vorlauf.py --baum core=/pfad
  [--baum agathon=/pfad ...]; JSON-Report, Exit 0/1/2.

## Ausfuehrungs-Status (ehrlich, Issue #650)

- Getaktet: der Routine-Workflow (.github/workflows/
  v91_routine_check.yml) ruft seit dieser Korrektur EINEN read-only
  Inventur-Scan des ausgecheckten Core-Baums auf. Ergebnis sind
  Inventurwerte im Job-Log, KEINE Speicher-Ersparnis-Behauptung.
- Eine globale Mehr-Repository-Inventur ist NICHT getaktet angebunden
  und nur mit ausdruecklich begrenztem read-only Zugriff des
  Betreibers auf die jeweiligen Repos (private Repos nie ueber
  ungepruefte Tokens). Sie bleibt je Steward-Lauf/manuellem Aufruf
  und ist je Lauf zu belegen (GEPLANT != AUSGEFUEHRT,
  SCRIPTED != INSTALLED).
- Steward-Bezug: die Betreiber-Prompts ordnen den Vorlauf vor jedem
  Durchlauf an; die AUSFUEHRUNG jedes Laufs wird im Laufbericht
  belegt. Fruehere Formulierung 'Steward rufen auf' ohne
  Ausfuehrungsbeleg war ueberzogen und ist entfernt.

## Bindende Regeln

- NUR_MELDEN_NICHT_LOESCHEN / READ_ONLY_INVENTUR: das Modul loescht
  nichts. Unsichere Faelle bleiben UNKNOWN; niemals automatisch
  loeschen oder verschieben. Jeder Purge wird als PR mit Blick
  entschieden und ist separat autorisiert + rueckrollbar
  (ISOLATE_NOT_DESTROY, DOCUMENTED != IMPLEMENTED).
- 'Global' = alle Betreiber-eigenen Repos, NIE fremde Systeme
  (FREIGABE != BERECHTIGUNG Dritter).
- Report-Evidenz ist keine Wirkung: WIRKUNG AUSSEN != REGISTRIEREN
  INNEN; RECHNUNG != MESSUNG; Erfolg ist erst eine belegte, sichere
  Nettoeinsparung nach autorisierter Massnahme und
  Vorher-/Nachher-Messung.

## Ehrliche Grenzen

- Kein Host-Ressourcen-Monitoring: Byte-Zaehlung ueber Dateien ist
  keine Aussage ueber Laufzeit-Speicher oder Energie eines Hosts.
- CO2 braucht ECHTE Messreihen (Issue #101 Messpfad) und einen
  Emissionsfaktor mit Quelle; beides bleibt Betreiber-Aufgabe.
- Berechtigungsfehler-Tests koennen in der root-Sandbox nicht ueber
  echte chmod-Sperren laufen; der Fail-closed-Pfad ist per
  simuliertem Fehler gepinnt (dokumentiert, kein Messwert).
- Der Vorlauf ist ein Werkzeug, keine Wirkung: erst der ausgefuehrte,
  autorisierte Purge reduziert Ballast, und auch das ist
  REPO-INNERE Arbeit (REAL_SAVING_NOT_MEASURED != PASS).
