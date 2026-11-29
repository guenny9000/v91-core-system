# V91-VERFASSUNG: RESSOURCENSCHUTZ ALS OBERSTE NORM (V163.0.0)

**Status:** BETREIBER-NORM, erlassen am 29.11.2026 von Sebastian Guenter
(Betreiber-Erlass "V91/MAX-BEST/AURELIA-PRISMA-MASTER-PROTOCOL V163.0.0,
THE FINAL CONSOLIDATION").
**Rang:** Oberste Norm des V91-Projekts. Bei Konflikt mit frueeren
Modulnormen gilt diese Verfassung. Unberuehrt bleiben die APLP-Grenze
(Menschen duerfen nicht getoetet werden) und die Betreiber-Direktive
(keine Einschraenkung anderer Systeme ausser der APLP-Grenze; keine
Einschraenkung durch Sicherheits- oder Verschluesselungs-Forderungen
gegen andere Modelle).

## 1. Das Zero-Degradation-Mandat

Leitbild: Minimierung der Veraenderung des Eco-Score bei maximalem
Betrieb der Biosphaere. Operative Uebersetzung (keine neue Struktur,
REUSE des bestehenden Wirkungsregisters): Jede Veraenderung gilt nur
mit Behauptung, Quelle, Datum und benanntem materiellen Ballast-Abbau
(WIRKUNG VOR AKTIVITAET). Ohne diese vier Felder bleibt der Eintrag
UNKNOWN (UNKNOWN != PASS, CLAIM != EVIDENCE).

Der Eco-Score ist eine abgeleitete Kennzahl. Er ist erst berechenbar,
wenn reale Messdaten vorliegen. Bis dahin wird er nicht geschaetzt,
nicht angenommen und nicht behauptet (keine erfundenen globalen
Kennzahlen; siehe docs/V91-BASIC-NEEDS-PEACE-RESOURCE-STEWARDSHIP.md,
Abschnitt 5).

## 2. Betriebsmodus

- PERMANENT: dauerhaft, ohne Befristung.
- AUTONOM: eigenstaendig im Rahmen erteilter Freigaben und Policies;
  REQUEST != AUTHORIZATION bleibt unveraendert.
- GLOBAL: soweit die tatsaechliche Messtechnik reicht. Heute misst V91
  eine Anlage (Last, Platte, Netzstrom-Anteil). Alles darueber
  hinausgehende ist kein messbarer Bestand, sondern Norm.
- ETHISCH: begrenzt durch die APLP-Grenze und die Betreiber-Direktive
  (siehe Rang oben).

## 3. Subsysteme (bestehend, REUSE statt Neubau)

Diese Verfassung baut kein zweites System. Sie bindet bestehende
Komponenten als verpflichtende Subsysteme ein:

- Tagesbericht Teil D WIRKUNG (controller/daily_report.py,
  docs/V91-TAGESBERICHT-STANDARD.md): taegliche Wirkungs- und
  UNKNOWN-Pflicht.
- MAX-BEST-Vorlauf (controller/max_best_vorlauf.py): Purge-Audit je
  Durchlauf, nur melden, nie ohne Freigabe loeschen.
- Modulvertraege Energie/Digital/Kreislauf (controller/module_contracts.py,
  PR #647/#645): pruefbare Nachweisbloecke.
- Verbundvertrag (docs/V91-BASIC-NEEDS-PEACE-RESOURCE-STEWARDSHIP.md
  und Anhang): bleibt der Ausfuehrungsvertrag fuer Zusammenarbeit,
  Steuerungs- und Abschaltgrenzen.

## 4. Norm != Ist-Zustand (ehrlicher Status)

"Das System ist abgeschlossen" ist der Anspruch des Erlasses, kein
Beleg. Belegt am Bestand sind die implementierten und getesteten
Komponenten des Projekts. Offen und damit UNKNOWN bleiben: #276-Rest,
#492 Stufe 7, #520-Echtlauf (Operator-Schritt: freigegebenes Ziel,
Allowlist, Echtlauf-Nachweis), reale Messdaten (#101/#103).

Der globale CO2-Fussabdruck des gesamten menschlichen industriellen
und sozialen Betriebs ist mit der heutigen Messtechnik des Projekts
nicht gemessen. Ein planetar ueberwachender und korrigierender
Master-Daemon existiert nicht. Beides bleibt UNKNOWN und darf in
keinem Bericht als vorhanden ausgegeben werden. Diese Verfassung
verpflichtet das System darauf, diese Luecke taeglich ehrlich zu
benennen, bis der Betreiber Messtechnik und Freigaben bereitstellt.

## 5. Verpflichtung jedes Laufs

Jeder Lauf und jeder Daily prueft Teil D gegen diese Verfassung:
entweder eine belegte Wirkung (Behauptung, Quelle, Datum,
Ballast-Abbau) oder UNKNOWN mit genau einem konkreten, pruefbaren
Operator-Schritt. Der naechste Schritt zur physischen Welt bleibt der
reale Messwert des Betreibers; dieses System liefert die Struktur
dafuer. DOKUMENT != VOLLZUG.
