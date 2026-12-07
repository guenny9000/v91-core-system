# V91 / MAX-BEST: Materialkreislauf-Baustein MATERIAL_CIRCULARITY_V1

Version 1.0 | 07.12.2026 | Passt zu controller/material_circularity.py
(ausfuehrbar; CLI: python3 -m controller.material_circularity
--eingabe datensatz.json | --vergleich a.json b.json | --self-check).

STATUS: SPEC + AUSFUEHRBARER KERN | ANNAHME != MESSUNG, FORMEL !=
MESSUNG, RECHNEN != ENTSCHEIDEN. Reale Stuecklisten (Wasserrad-Variante
D, Vogelsberg-Energiesystem) sind NICHT_GEPRUEFT, bis Betreiber-
Messdaten vorliegen. Gesamtnutzen/Risiko rechnet allein der MAX-BEST-
Rechner (controller/max_best_rechner.py); dieses Modul liefert nur
Material- und Lebenszyklusmetriken als Eingaben (NO_DUPLICATE).

Leitsatz: Materialeffizienz x Energieeffizienz x Lebensdauer x
Wiederverwendung. Ziel ist NICHT, moeglichst viel neue Technik zu
produzieren, sondern mit moeglichst wenig neuem Material moeglichst
viel dauerhaften Nutzen zu schaffen. Jede Verbesserung muss sich an
realen Daten messen lassen.

## Design-Gate: Substitution (vor jedem Lebenszyklus)

Substitution ist KEINE Kreislaufstufe, sondern eine uebergreifende
Design-REGEL: Materialersatz wird bei JEDER Konstruktion geprueft
(Ex-ante-Materialwahl, z. B. Eisen-Phosphat statt Kobalt/Nickel,
heimisches Laerchen-/Eichenholz statt Tropenholz). Kriterium: Anteil
kritischer/knapper Rohstoffe ersetzt, NUR mit dokumentiertem Nachweis
technischer Gleichwertigkeit OHNE Problemverlagerung
(NACHWEIS != BEHAUPTUNG). Ohne Nachweis: NICHT_GEPRUEFT.

## Die sieben Kreislaufstufen (Hierarchie)

1. VERMEIDEN
2. DIREKT_WEITERVERWENDEN
3. REPARIEREN
4. WIEDERAUFBEREITEN
5. ZWEITNUTZEN_UMWIDMEN
6. STOFFLICH_RECYCELN
7. RESTSTOFFE_VERWERTEN_ENTSORGEN (unvermeidbare Reststoffe
   energetisch verwerten oder sicher entsorgen)

## Kernmetriken (Input != Output, Nenn != Lebensdauer)

| Metrik | Formel | Pruefregeln |
|---|---|---|
| Design-Gate Substitution | ersetzte kritische Rohstoffe [%] | Gleichwertigkeits-Nachweis Pflicht |
| Primaerrohstoff-Intensitaet | m_Primaer [kg] / E_Nutz,Lebensdauer [kWh] | E_Nutz mit echten Verlusten + Degradation |
| Wiederverwendungsquote | m_Reuse / m_Gesamt [%] | zerstoerungsfreie Demontierbarkeit |
| REZYKLATANTEIL (INPUT) | m_Rezyklat / m_neu [%], je Einzelelement | zertifizierter Anteil in der BOM |
| RECYCLINGQUOTE (OUTPUT) | m_rueckgewonnen / m_Altgeraet [%], NETTO | nach Abzug von Schlacke-/Prozessverlusten |
| Reparatur-/Modulfaehigkeit | Austauschzeit [min], Werkzeugindex | keine unloesbaren Klebe-/Vergussverbindungen an Verschleissteilen |
| Aufbereitungsaufwand | E_Prozess [kWh/kg] (+ Wasser [L/kg]) | Netto-Bilanz inkl. Transport |
| Lieferketten-Konzentration | max. Laenderanteil Abbau/Raffination [%] | Herkunftsnachweis bis Rohstoffgewinnung |

REZYKLATANTEIL (Input-Seite) und RECYCLINGQUOTE (Output-Seite) werden
STRIKT getrennt gemessen: eine hohe Rueckgewinnungsquote entlastet
nichts, solange neue Hardware aus 100 % Primaerrohstoffen gebaut wird.

Lebensdauerleistung statt Nennleistung: fuer Energiespeicher wird die
tatsaechlich abgegebene Nutzenergie ueber die Lebensdauer gemessen,
aus Vollzyklen, Round-Trip-Effizienz eta_rt und SoH-Degradation
(lineare Annahme, bis echte SoH-Kurven gemessen sind):
E_Nutz = vollzyklen * kapazitaet * eta_rt * (soh_start + soh_ende) / 2.
UNKNOWN-Regel wie im MAX-BEST-Rechner: fehlt ein Wert, ist das
Ergebnis NICHT_GEPRUEFT - niemals 0, niemals geraten. Domain-
verletzungen sind fail-closed Fehler (KEIN stilles Clampen).

## JSON-Eingabeschema (Materialkreislauf-Datensatz v1)

Alle Felder optional; fehlende Felder propagieren zu NICHT_GEPRUEFT.

    {
      "m_primaer_kg": 100.0,        # Primaerrohstoff-Masse
      "m_neu_kg": 120.0,            # Masse neuem Material
      "m_rezyklat_kg": 30.0,        # Input-Rezyklat
      "m_gesamt_kg": 120.0,         # Gesamtmasse Produkt
      "m_reuse_kg": 24.0,           # direkt weiterverwendet/repariert
      "m_rueckgewonnen_kg": 60.0,   # NETTO am Lebensende
      "m_altgeraet_kg": 100.0,      # Masse Altgeraet
      "e_nutz_lebensdauer_kwh": null,   # oder aus Zyklen berechnet:
      "vollzyklen": 3000, "kapazitaet_kwh": 10.0, "eta_rt": 0.9,
      "soh_start": 1.0, "soh_ende": 0.8,
      "ersetzungsanteil": 0.5, "gleichwertig_nachweis": true,
      "austauschzeit_min": 30, "sonderwerkzeug_flag": false,
      "e_prozess_kwh": 200.0, "m_kg": 120.0, "wasser_l": 600.0,
      "laenderanteile": [0.4, 0.3, 0.3]
    }

## Anwendungsfaelle (OFFEN, bis Betreiber-Daten)

1. Wasserrad-Pruefstand Variante D: wechselbare Schaufelkammern statt
   kompletter Neubauten. Vergleich: python3 -m
   controller.material_circularity --vergleich variante_d.json
   monoblock.json. Erforderliche Eingabe: reale Stuecklisten
   (Massen/Materialien je Baugruppe) vom Betreiber. OHNE diese Daten
   bleibt der Vergleich NICHT_GEPRUEFT.
2. Vogelsberg-Energiesystem: Speicher, Leitungen, Erzeugung
   bedarfsgerecht dimensionieren; Ziel ist Vermeidung unnoetigen
   Materialeinsatzes (Stufe 1). Dimensionierungsdaten NICHT_GEPRUEFT.

Meilenstein: reproduzierbarer Material- und Lebenszyklusvergleich fuer
Variante D ( wartet auf Betreiber-Stuecklisten), anschliessend
Uebertragung auf das dezentrale Energiesystem. Nicht nur Energie
nachhaltig erzeugen, sondern auch die dafuer benoetigte Technik selbst
nachhaltig machen.
