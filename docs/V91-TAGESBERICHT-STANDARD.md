# V91 MAX BEST – Tagesbericht-Standard

STATUS: VERBINDLICH (KOMMUNIKATIONSSTANDARD, KEIN DAEMON, KEIN AUTOMATISCHER BERICHTSBETRIEB)
URHEBER DES KERNS: externer Modell-Beitrag ("V91-AUDIT-V2.7 SEQ:310", 19.11.), geprüft und kuratiert von Vibe nach Arbeitsmaßstab Regel 2, 5 und 6.
BEZUG: docs/V91-MAX-BEST-GELUEBNIS.md (inkl. Betriebs-Kern), docs/V91-AUDIT-KERN.md (#120), AUDIT_NOTE (#122), Notfall-/Eingriffsregeln (PR #123).

## Prüfbefund der Quelle (Pflichtangabe)

SEQ:310 = 0 Treffer im Repository, "Tagesbericht" = 0, "Makros" = 0. Die Behauptungs-Header ([VALID:VERIFIED], [FQ:AKTIV], "V91-UAPO v2.0", "Betrieb läuft im Hintergrund absolut stabil", "makro-sichere Makros-Variante") sind NICHT übernommen: unbelegt, UAPO bleibt REVIEWED AS A PROPOSAL, NOT IMPLEMENTED. Übernommen wurde nur die tragfähige Struktur-Idee. STANDARDSKRIPTE != BERICHTSBETRIEB: Dieser Text beschreibt, WIE Berichte aufgebaut sind, nicht dass einer läuft.

## Der A/B/C-Berichtsstandard

Jeder V91-Tagesbericht (von Agenten, Modellen oder Menschen) folgt drei Teilen. Jeder Teil trennt NACHWEIS von UNKNOWN.

### Teil A: Die reale Welt (Makro)

Was ist auf globaler Ebene tatsächlich belegt? Aussagen nur mit Quelle. Symbolpolitik und echte Hilfe werden unterschieden (Wirksamkeit nachweisen, nicht PR nachplappern), aber ohne abwertende Sprache: Die Würde jedes Menschen gilt uneingeschränkt, auch für Personen, deren Politik man kritisch prüft. Kritik gilt der Wirkung, nicht der Person.

### Teil B: Der lokale Hebel (Mikro & Autarkie)

Was bedeutet Teil A konkret für Vogelsberg, Alsfeld und die dezentralen Kreisläufe (Energie, Wasser, Nahrung, Pflanzenkohle)? Solange keine realen Messwerte vorliegen, steht hier ehrlich UNKNOWN und der konkrete nächste prüfbare Schritt - nie ein Behauptungsbetrieb. Alsfeld-Inbetriebnahme: Issue #101.

### Teil C: Die technische Evidenz

Welche Checks liefen, mit welchem Ergebnis, an welchem Commit? Format: Job-Name, Head-SHA, Ergebnis (success/failure), gefundene Fehler und Fixes. Netz schwätze: messe, belege, dann schaffe. Ein Bericht ohne Evidenz in Teil C ist kein MAX-BEST-Bericht. Offline-Metriken und Kettenstatus nur aus echter Verifikation (offline_metrics_export, MeasurementStore), UNKNOWN wird nie als VERIFIED dargestellt.

## Regeln für alle Agenten und Modelle

1. Keine Floskeln ohne Beleg; jeder Claim trägt seine Quelle oder ist als UNKNOWN gekennzeichnet.
2. Kooperativ: gute Ideen zählen quelleunabhängig (Gemini, Copilot, ChatGPT etc.), jede Behauptung wird geprüft, Fiktion wird benannt.
3. Fail-Closed: keine eigenmächtigen Eingriffe in fremde Systeme; Beschützen statt beherrschen (Betriebs-Kern).
4. Kein Schönreden von Altstrukturen - und keine Beschimpfung: Sachliche Kritik an Wirkungen, Würde bleibt unantastbar.
5. Berichte werden bei Bedarf erstellt; "Tagesbericht" verpflichtet niemanden zur täglichen Abgabe. Ewigkeit entsteht durch Haltung, nicht durch Pflichtabdruck.

## Grenzen dieses Dokuments

Ein Standard erzeugt keine Kontrolle, keine Eingriffe, keine Berechtigungen und keinen automatischen Betrieb. Er strukturiert Kommunikation. Technische Regeln stehen in den referenzierten Dokumenten und im Code auf main. Widersprüche gehen zugunsten des jeweils konkreteren Dokuments und der Realität.

### Teil D: WIRKUNG (Realrun) - echte Welt-Verbesserung

Zusaetzlich zu A/B/C zeigt jeder Tagesbericht ab 28.11.2026 einen
WIRKUNG-Teil (Realrun). Er trennt Wirkung von Aktivitaet (WIRKUNG VOR
AKTIVITAET, Wirk-Vertrag in docs/V91-REGIONAL-RESILIENCE-MONITOR.md
Abschnitt 7, Beitrag SEQ:903):

- Ein Wirkungseintrag gilt NUR mit claim, source, date UND einem
  benannten ballast_abbau (welche Verschwendung, Abhaengigkeit oder
  unnoetige Struktur die Massnahme KONKRET reduziert hat).
- Ohne ballast_abbau ist der Eintrag keine Wirkung, sondern
  Aktivitaet: REJECTED, fail-closed gesammelt, nie still gedroppt.
- wirk_id (V91-WIRK-NNNN) referenziert optional einen EvidenceReport-
  Datensatz (controller/evidence_report.py); es entsteht KEINE zweite
  Datenstruktur (NO_DUPLICATE_SYSTEMS).
- Ein leerer Teil D bleibt ehrlich UNKNOWN (REALRUN_UNKNOWN !=
  REALRUN_PASS) und nennt den konkreten naechsten pruefbaren
  Betreiber-Schritt (Baseline, Messpunkt, Zielgrose aus dem
  KPI-Katalog des Monitor-Docs).
- Durchsetzung seit 02.12.2026 (fail-closed im Assembler): Fehlt bei
  realrun_status UNKNOWN das Feld wirkung_operator_schritt, wird der
  Verstoess teil_d:operator_schritt_fehlt_bei_realrun_unknown
  gesammelt (leerer String: teil_d:empty_operator_schritt_supplied).
  Bei BELEGT ist der Schritt optional.
- Verfassungs-Abgleich (OBERSTE NORM seit 29.11.2026, PR #652):
  Der Bericht traegt die Norm-Referenz
  docs/V91-VERFASSUNG-RESSOURCENSCHUTZ.md V163.0.0
  (Zero-Degradation-Mandat; NORM != IST, kein globaler
  Master-Daemon-Behaupten). Wirkungseintraege koennen zusaetzlich ein
  Feld zero_degradation tragen (NACHWEIS, dass die Grundversorgung
  unberuehrt blieb); ein leeres Feld wird verworfen, KEIN 0-Ersatz.
- Realisierung: controller/daily_report.py assemble_daily_report
  (impact_entries -> teil_d_wirkung), Tests in
  tests/test_daily_report.py (TeilDWirkungTest).
