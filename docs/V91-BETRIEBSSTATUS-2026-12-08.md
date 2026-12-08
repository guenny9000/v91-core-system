# V91 BETRIEBSSTATUS 2026-12-08 (Betrieb-Klassen, kein Fiktionsstatus)

Betreiber-Auftrag 08.12.2026: "Betrieb muss laufen, Nachreichbares
klar kennzeichnen, nichts darf den Betrieb einschraenken."
Umsetzung: KLASSIFIZIERUNG statt Status-Fiktion. Kein offener Punkt
wird geloescht oder geschwaecht (ISOLATE_NOT_DESTROY,
NO_RULE_WEAKENING); nachreichbare Punkte BLOCKIEREN den Betrieb
NIEMALS.

## A) BETRIEB: LAEUFT (belegt am 08.12.2026)

- CI-Kette audit-checks / disarmament-tests / governance-gate:
  success am aktuellen main (squash-Merges 901df0a8, 424ed346,
  80c5ab5f mit je 3/3 am exakten Head via check-runs).
- Messdaten-Ledger mit SHA-256-Kette: verify 22/22 (#777, #778).
- Resource-Daily-Datenzug: taeglich geplant (Morgen-/Abend-Steward
  07:00/19:00 Europe/Berlin; GEPLANTER ZYKLUS != 24/7-DAEMON).
- Ausfuehrbare Kerne: max_best_rechner, material_circularity,
  energie_bedarf (#782), Modulvertrag-Register (#776),
  Energy-Charts-/WHO-Adapter (#777).

STATUS FESTLEGUNG: SOFTWARE-BETRIEB (Repo-/CI-/Ledger-/Datenzug-
Kette) = BETRIEB, belegt. Das ist KEIN Weltwirkungs-Status.

## B) NACHREICHBAR (blockiert den Betrieb NICHT, Betrieb laeuft weiter)

| Punkt | Was fehlt | Nachreichbedingung |
|---|---|---|
| FAO-/WHO-Adapter | Quellanbindung | Betreiber-Freigabe Quellen/Lizenzen |
| IEA-Inbetriebnahme | IEA_API_KEY, Lizenz, cron | Betreiber liefert Key/Lizenz |
| Friedensmonitor (#748) | Quellenauswahl UCDP/ReliefWeb | Betreiber-Entscheidung A-D |
| Kern-Quorum (#167), Föderation (#103) | 2. Hardware | Betreiber-Hardware + Aufbau |
| #419-Rest, #484/#492-Rest, LEDGER-Rest | Facharbeit | eigene CI-gepruefte PRs |
| Echter Windows-Lock-Lauf (#23) | Windows-Host-Beleg | lokaler Lauf am Host |

REGEL: Kein Punkt dieser Liste darf den Betrieb als "blockiert"
oder "eingeschraenkt" markieren (BLOCKIERT != OFFEN !=
NACHREICHBAR). Der Betrieb laeuft ohne alle Zeilen dieser Tabelle.

## C) NUR BETREIBER (blockieren reale AUSSEN-Wirkung, NICHT den Softwarebetrieb)

- #239 Provider-Schluesselrotation: SICHERHEITSPRIORITAET (alte
  Credentials bleiben in 2 oeffentlichen Historie-Commits bis
  Rotation kompromittiert); danach erst git filter-repo.
- #262 Public-Visibility: an #239 gebunden.
- #581 Main-Branch-Schutz (Repo-Admin-Einstellung).
- #101 echte Alsfeld-Messdaten (Messpfad), #103 2. Hardware.
- Garten-Edendorf-Standort-/Bedarfsdaten (#779) als Eingabe fuer
  controller/energie_bedarf.py.

## Status-Festlegung (verbindlich, ehrlich)

- SOFTWARE-BETRIEB: BETRIEB (fuer die Kette A belegt).
- PRODUCTION / WIRKUNG AUSSEN: NICHT_GEPRUEFT (kein realer
  Messpfad am Standort). Wird NICHT durch Behauptung auf Betrieb
  gesetzt (CLAIM != EVIDENCE, SCRIPTED != INSTALLIERT,
  UNKNOWN != PASS).
- Kein Status wird uebersprungen; Betrieb wird von nichts aus
  Liste B eingeschraenkt; Liste C bleibt Betreiber-Aufgabe.

Schlussprinzip: Betrieb laufen lassen, wo er belegt laeuft;
Nachreichbares nachreichen, ohne den Betrieb anzuhalten; nie einen
Status behaupten, der nicht gemessen ist.
