# V91-MAX-BEST-PURGE-2026-11-29 (Betreiber-Auftrag: max best all incl max best purge)

**Status:** PURGE-ENTSCHEIDUNGS-BERICHT, CLAIM != EVIDENCE, UNKNOWN != PASS.
**Schema:** v91.max_best_vorlauf.v2 (controller/max_best_vorlauf.py, PR #648/#651).
**Ausfuehrung:** 29.11.2026, Vorlauf-Inventur ueber alle erreichbaren
Betreiber-Baeume, Purge-Entscheidung je Kandidat nach Pruefliste.
Der Runner loescht nichts (NUR_MELDEN_NICHT_LOESCHEN); jede Massnahme
bleibt separat autorisiert und rueckrollbar (MASSNAHME != MELDUNG).

## 1. Bestand (Inventurwerte, keine Ersparnis-Behauptung)

| Baum | Dateien | Bytes logisch | Vollstaendig |
|---|---|---|---|
| core (main c1c4c5b6) | 810 | 5554791 | JA (frischer Tarball) |
| agathon (main) | 57 | 235028 | JA (frischer Tarball) |
| ledger (main caa0f220) | 8 | 27626 | JA (App-Nachmessung: 14/14 Commits, 8 lebende Dateien bytetreu gespiegelt) |
| aurelia (main 8f603824) | NICHT_INVENTARISIERT | NICHT_INVENTARISIERT | NEIN (Operator-Schritt, Abschnitt 4) |

## 2. Kandidaten und Entscheidungen (Pruefliste je Kandidat)

1. MAX-BEST-AGATHON.md (6321 B, identisch in core/agathon/ledger):
   BEHALTEN. Die Datei dokumentiert ihre eigene beabsichtigte
   Multi-Repo-Einpflanzung (parallel in den V91-Repos eingepflegt,
   PR #548) und den Grundsatz Betreiber- und Plattformunabhaengigkeit.
   Lokale Kopien sind gewollte Verfuegbarkeits-Redundanz.
2. LICENSE (1074 B, identisch in core/agathon/ledger): BEHALTEN.
   Lizenz je Repository erforderlich (Rechtswirkung erst bei
   Oeffentlichkeit, #262 bleibt Operator-Entscheidung); legitimer
   Grund Lizenz- und Hinweisdateien.
3. FORMELN.md-Verweis (957 B, identisch in agathon/ledger): BEHALTEN.
   P3-Regel-Sync hat beide Dateien bewusst als Verweisdateien auf den
   Core-Kanon angelegt; identischer Verweistext ist Folge, keine
   entbehrliche Redundanz.
4. docs/V91-MAX-BEST-DAUERPROTOKOLL.md (4586 B, identisch in
   agathon/ledger): BEHALTEN. Verbindliches Dauer- und
   Notfallprotokoll; lokale Kopie je Repo ist Verfuegbarkeits-Redundanz
   fuer Notfallbetrieb (Zweck des Dokuments).
5. Leerdateien v99/core, v99/filter, v99/recovery, v99/security je
   __init__.py (4x 0 B, core): BEHALTEN. Python-Paketmarker,
   referenziert durch tests/test_agathon_header.py; Funktionsdateien,
   kein Abfall.
6. Grossdatei docs/archive/V91-ARCHITEKTUR-AENDERUNGSLOG.md (318980 B,
   core): BEHALTEN. Append-only-Audit-Log mit Aufbewahrungsfunktion;
   Verdichtung waere Datenverlust, keine Ressourcenverschwendung im
   Sinne des Mandats.

## 3. Purge-Entscheidung

GELOESCHT: 0 Dateien. Kein Kandidat uebersteht die Pruefliste: alle
identischen Inhalte sind belegte, beabsichtigte Redundanz
(Verfuegbarkeit, Lizenz, Notfallbetrieb, Kanon-Verweis) oder
Aufbewahrungsdaten. Die rechnerische Obergrenze von 20333 Bytes logisch
ist damit NICHT realisierbar und wird NICHT als Ersparnis ausgegeben.
Realisierte Ersparnis: 0 B (nichts geloescht). Physische
Speicherersparnis: NICHT_GEPRUEFT (logische Bytes sind keine
Datentraeger-Bloecke; Hardlinks, Deduplizierung und Kompression
bleiben ungemessen). CO2: NICHT_GEPRUEFT; ohne Messreihe wird CO2
nie geschaetzt oder erfunden (UNGEMESSEN != GESCHAETZT).

## 4. Grenzen und Operator-Schritte

- Aurelia-Prisma: vollstaendige Baum-Inventur ohne clone-Zugriff nicht
  effizient belegbar (ueber 200 Commits, Verzeichnis-Listings sind
  ueber die verbundenen Werkzeuge nicht abrufbar). OPERATOR-SCHRITT:
  read-only clone-Zugang (deploy key) fuer den Steward bereitstellen;
  danach Inventur wie bei core, agathon und ledger.
- Betreiber-Rechner-Baeume: von der Arbeitsumgebung nicht erreichbar,
  NICHT_GEPRUEFT.
- MAX-BEST bleibt Prozess: jeder kuenftige Kandidat durchlaeuft
  dieselbe Pruefliste vor jeder Loesch-Empfehlung
  (REVERSE groesser als FINAL, ISOLATE_NOT_DESTROY).
