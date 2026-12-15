#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Garten Edendorf Block 23a: Berufsfelder, Traditionen und Pruefpflichten.

Zweck
-----
Der offene Berufsfelder-Katalog aus der Kompetenzmatrix (Dokumentation
PR #828) wird hier als pruefbare Datenstruktur hinterlegt. Zu jedem Feld
gehoeren Verantwortungsstufe, Qualifikationsgrenze, Pruefrhythmus und die
Frage, ob es im Dorf ueberhaupt vermittelbar ist.

Verantwortungsstufen (Kontrolle folgt Verantwortung)
----------------------------------------------------
- Stufe 1: Grundfaehigkeit fuer alle. Keine besondere Aufsicht, keine
  Vier-Augen-Pflicht.
- Stufe 2: sensible Aufgabe. Nachweis und regelmaessige Auffrischung.
- Stufe 3: kritische Aufgabe mit Risiko fuer Leben, Umwelt oder
  Versorgung. Vier-Augen-Pflicht, kurzer Pruefrhythmus, und wo Gesetze
  greifen: keine Vermittlung im Dorf, sondern Weg in eine zugelassene
  Ausbildungsstelle.

Grenzen
-------
- Rechtsstand ist eine ANNAHME zum Stand der Einfuehrung und vor jeder
  Aufnahme erneut zu pruefen; die Einstufung ersetzt keine Rechtsberatung.
- Pruefintervalle sind Richtwerte (ANNAHME), keine gesetzlichen Fristen.
- Der Katalog ist ein Ideenraum, keine Pflichtausstattung und keine
  Behauptung, dass eines dieser Felder im Dorf bereits betrieben wird.
- Inhalte an der Schutzgrenze (Waffen, Munition, Sprengstoff) kommen
  nicht in den Katalog; die Pruefung nutzt dieselbe Normalisierung und
  dieselben Marker wie controller/garten_kompetenzregister.py.
"""
from __future__ import annotations

import argparse
import json
from typing import Any, Iterable

try:
    from controller.garten_kompetenzregister import SCHUTZ_MARKER, normalisiere
except ImportError:  # direkter Start aus controller/ (flat-Pfad)
    from garten_kompetenzregister import SCHUTZ_MARKER, normalisiere

STUFEN = (1, 2, 3)
REGELUNGSARTEN = ("FREI", "FACHKUNDE", "GESETZLICH")
KATEGORIEN = (
    "Lebensgrundlagen",
    "Handwerk und Infrastruktur",
    "Gesundheit, Pflege und Sicherheit",
    "Versorgung und Gemeinschaft",
    "Digitale und organisatorische Faehigkeit",
    "Tradition und Kultur",
)

# Richtwerte in Monaten (ANNAHME, lokal anpassen): Stufe 3 kurz, Stufe 2 lang.
PRUEFINTERVALL = {1: None, 2: 24, 3: 12}

# id, name, kategorie, stufe, regelung, qualifikationsgrenze, dorf_vermittelbar
ROH = (
    ("gemuesebau", "Gemuese- und Gartenbau", "Lebensgrundlagen", 1, "FREI",
     "Grundfaehigkeit; keine Grenze", True),
    ("obstbau", "Obstbau und Baumschnitt", "Lebensgrundlagen", 1, "FREI",
     "Grundfaehigkeit; Kletterarbeit nur mit Sicherung", True),
    ("saatgutvermehrung", "Saatgutvermehrung", "Lebensgrundlagen", 2, "FACHKUNDE",
     "Sortenreinheit und Saatgutverkehr pruefen", True),
    ("boden-humus", "Bodenkunde und Humusaufbau", "Lebensgrundlagen", 1, "FREI",
     "Grundfaehigkeit; keine Grenze", True),
    ("wiese-heu", "Wiesepflege und Heugewinnung", "Lebensgrundlagen", 1, "FREI",
     "Grundfaehigkeit; Mahd nur mit Unterweisung an Geraeten", True),
    ("weidewirtschaft", "Weidewirtschaft und Weidewechsel", "Lebensgrundlagen", 2, "FACHKUNDE",
     "Tierwohl, Zaeunung und Weidepflichten", True),
    ("tierhaltung", "Nutztierhaltung und Tierpflege", "Lebensgrundlagen", 2, "FACHKUNDE",
     "Tierschutzgesetz beachten; kein Eingriff ohne Fachkunde", True),
    ("tiergesundheit", "Tiergesundheit und Behandlungen", "Lebensgrundlagen", 3, "GESETZLICH",
     "Tieraerztlicher Vorbehalt; Dorf nur Beobachtung und Uebergabe", False),
    ("imkerei", "Imkerei und Bestaeubung", "Lebensgrundlagen", 2, "FACHKUNDE",
     "Bienenseuchenrecht und Anzeigepflichten", True),
    ("forst-holzernte", "Forstwirtschaft und Holzernte", "Lebensgrundlagen", 3, "GESETZLICH",
     "Motorsaegenlehrgang, Unfallverhuetung, Waldrecht", False),
    ("brennholz", "Brennholztrocknung und Lagerung", "Lebensgrundlagen", 1, "FREI",
     "Grundfaehigkeit; Brandabstaende beachten", True),
    ("fischerei", "Fischerei und Gewaesserpflege", "Lebensgrundlagen", 3, "GESETZLICH",
     "Fischereischein und Gewaesserrecht", False),
    ("wildbiologie", "Wildbiologie und Beobachtung", "Lebensgrundlagen", 1, "FREI",
     "Grundfaehigkeit; keine Entnahme", True),
    ("jagd-ausuebung", "Jagd (Ausuebung)", "Lebensgrundlagen", 3, "GESETZLICH",
     "Jagdschein, Jagdrecht, Versicherung, Waffenrecht; nicht im Dorf", False),
    ("lebensmittelverarbeitung", "Lebensmittelverarbeitung", "Lebensgrundlagen", 2, "FACHKUNDE",
     "Hygieneschulung und Haendewaschen sind Pflicht", True),
    ("schlachtung", "Schlachtung und Zerlegung", "Lebensgrundlagen", 3, "GESETZLICH",
     "Sachkunde und Tierschutz-Schlachtverordnung; nicht im Dorf", False),
    ("vorratshaltung", "Vorratshaltung und Konservierung", "Lebensgrundlagen", 1, "FREI",
     "Grundfaehigkeit; Botulismusrisiko bei unsachgemaesser Konserve", True),
    ("wildpflanzen", "Essbare Wildpflanzen", "Lebensgrundlagen", 2, "FACHKUNDE",
     "Nur nach sicherer Bestimmung; Verwechslungsgefahr", True),
    ("kompost", "Kompost und Naehrstoffkreislauf", "Lebensgrundlagen", 1, "FREI",
     "Grundfaehigkeit; keine Klaerschlamm- oder Gewerbeabfaelle", True),
    ("tischlerei", "Tischlerei und Holzbau", "Handwerk und Infrastruktur", 2, "FACHKUNDE",
     "Maschinenunterweisung; Statik und Brandschutz beachten", True),
    ("zimmerei", "Zimmerei und Dacharbeiten", "Handwerk und Infrastruktur", 3, "GESETZLICH",
     "Handwerksrecht, Geruestbau, Absturzgefahr", False),
    ("mauerwerk-lehm", "Mauerwerk und Lehmbau", "Handwerk und Infrastruktur", 2, "FACHKUNDE",
     "Tragfaehigkeit und Feuchteschutz pruefen", True),
    ("schmiede", "Schmiede und Metallbearbeitung", "Handwerk und Infrastruktur", 2, "FACHKUNDE",
     "Heissarbeit, Augenschutz, Brandschutz", True),
    ("werkzeugpflege", "Werkzeugpflege und Schaerfen", "Handwerk und Infrastruktur", 1, "FREI",
     "Grundfaehigkeit; keine Grenze", True),
    ("schneiderei", "Schneiderei und Textilreparatur", "Handwerk und Infrastruktur", 1, "FREI",
     "Grundfaehigkeit; keine Grenze", True),
    ("schuhreparatur", "Schuhreparatur", "Handwerk und Infrastruktur", 1, "FREI",
     "Grundfaehigkeit; keine Grenze", True),
    ("trinkwasser-installation", "Trinkwasserinstallation", "Handwerk und Infrastruktur", 3, "GESETZLICH",
     "Fachbetrieb nach Trinkwasserverordnung; kein Dorfbau", False),
    ("brunnen", "Brunnenbau und Wasserrecht", "Handwerk und Infrastruktur", 3, "GESETZLICH",
     "Erlaubnis nach Wasserrecht, Gesundheitsamt", False),
    ("abwasser", "Abwasser und Hygiene", "Handwerk und Infrastruktur", 2, "FACHKUNDE",
     "Einleitung nur mit Erlaubnis; Gewaesserschutz", True),
    ("elektro", "Elektrofachkunde", "Handwerk und Infrastruktur", 3, "GESETZLICH",
     "Arbeiten an Anlagen nur durch Elektrofachkraft", False),
    ("photovoltaik", "Photovoltaik-Installation", "Handwerk und Infrastruktur", 3, "GESETZLICH",
     "Netzanmeldung, Elektrofachkraft, Dachmontage", False),
    ("wind-klein", "Kleinwindanlagen", "Handwerk und Infrastruktur", 3, "GESETZLICH",
     "Bauordnungsrecht, Abstaende, Elektrofachkraft", False),
    ("waermetechnik", "Waermetechnik und Schornstein", "Handwerk und Infrastruktur", 3, "GESETZLICH",
     "Kehr- und Pruefpflichten, Fachbetrieb", False),
    ("muehle", "Muehlerei und Wasserrad", "Handwerk und Infrastruktur", 2, "FACHKUNDE",
     "Wasserrecht, Schutz gegen Einzug, Wartung", True),
    ("fahrrad", "Fahrradwartung", "Handwerk und Infrastruktur", 1, "FREI",
     "Grundfaehigkeit; Bremsen und Licht sicher pruefen", True),
    ("fahrzeug", "Fahrzeugwartung", "Handwerk und Infrastruktur", 2, "FACHKUNDE",
     "Nur wartungsnahe Arbeiten; Sicherheitsteile Fachwerkstatt", True),
    ("werkstoffkunde", "Werkstoffkunde und bleifreie Werkstoffe", "Handwerk und Infrastruktur", 1, "FREI",
     "Grundfaehigkeit; Blei meiden, Entsorgung klaeren", True),
    ("erste-hilfe", "Erste Hilfe", "Gesundheit, Pflege und Sicherheit", 2, "FACHKUNDE",
     "Anerkannter Kurs; Auffrischung nach Kursvorgabe", True),
    ("pflegeassistenz", "Pflegeassistenz und Betreuung", "Gesundheit, Pflege und Sicherheit", 2, "FACHKUNDE",
     "Keine Heilkunde; Grenzen schriftlich festlegen", True),
    ("hygiene", "Hygiene und Infektionsschutz", "Gesundheit, Pflege und Sicherheit", 2, "FACHKUNDE",
     "Hygieneplan, Reinigung, Schutzkleidung", True),
    ("medikamente", "Medikamente und Behandlung", "Gesundheit, Pflege und Sicherheit", 3, "GESETZLICH",
     "Arzt- und Apothekenvorbehalt; keine Selbstbehandlung", False),
    ("brandschutz", "Brandschutz und Evakuierung", "Gesundheit, Pflege und Sicherheit", 2, "FACHKUNDE",
     "Rauch und Loeschfehler sind die Hauptgefahr; Uebung noetig", True),
    ("arbeitsschutz", "Arbeitsschutz und Schutzausruestung", "Gesundheit, Pflege und Sicherheit", 2, "FACHKUNDE",
     "Gefaehrdungsbeurteilung vor jeder neuen Aufgabe", True),
    ("psychosozial", "Psychosoziale Erstunterstuetzung", "Gesundheit, Pflege und Sicherheit", 2, "FACHKUNDE",
     "Keine Therapie; Uebergabe an Fachdienste", True),
    ("rettungskette", "Notruf und Rettungskette", "Gesundheit, Pflege und Sicherheit", 1, "FREI",
     "Grundfaehigkeit; Adresse und Zufahrt ueben", True),
    ("gemeinschaftsverpflegung", "Gemeinschaftsverpflegung", "Versorgung und Gemeinschaft", 2, "FACHKUNDE",
     "Hygiene, Allergene, Portionsplanung", True),
    ("lagerlogistik", "Lager und Logistik", "Versorgung und Gemeinschaft", 1, "FREI",
     "Grundfaehigkeit; FIFO und Feuchteschutz", True),
    ("buchhaltung", "Buchhaltung und transparente Beschaffung", "Versorgung und Gemeinschaft", 1, "FREI",
     "Grundfaehigkeit; Vier-Augen-Prinzip bei Ausgaben", True),
    ("moderation", "Moderation und Konfliktvermittlung", "Versorgung und Gemeinschaft", 2, "FACHKUNDE",
     "Freiwilligkeit, Vertraulichkeit, keine Partei ergreifen", True),
    ("kinderlernen", "Kinderlernen und Betreuung", "Versorgung und Gemeinschaft", 3, "GESETZLICH",
     "Aufsichtspflicht, Jugendschutz, erweitertes Fuehrungszeugnis", False),
    ("sprachmittlung", "Sprachmittlung und Mehrsprachigkeit", "Versorgung und Gemeinschaft", 1, "FREI",
     "Grundfaehigkeit; keine Rechtsberatung", True),
    ("wissensarchiv", "Wissensarchiv und Dokumentation", "Versorgung und Gemeinschaft", 1, "FREI",
     "Grundfaehigkeit; Versionen und Fehler mitschreiben", True),
    ("digitale-grundbildung", "Digitale Grundbildung", "Digitale und organisatorische Faehigkeit", 1, "FREI",
     "Grundfaehigkeit; keine Konto- oder Passwortweitergabe", True),
    ("datensicherung", "Datensicherung und Datenschutz", "Digitale und organisatorische Faehigkeit", 2, "FACHKUNDE",
     "Datensparsamkeit, Verschluesselung, kein Cloud-Zwang", True),
    ("quellenpruefung", "Quellenpruefung und Desinformation", "Digitale und organisatorische Faehigkeit", 2, "FACHKUNDE",
     "Primaerquelle vor Behauptung; Bild- und Videoeinordnung", True),
    ("messtechnik", "Messtechnik und Verbrauch", "Digitale und organisatorische Faehigkeit", 2, "FACHKUNDE",
     "Kalibrierung und Fehlergrenzen mitdenken", True),
    ("krisenkommunikation", "Krisenkommunikation", "Digitale und organisatorische Faehigkeit", 2, "FACHKUNDE",
     "Eine Stimme, feste Kanaele, Lage statt Vermutung", True),
    ("trockensteinmauer", "Trockensteinmauerbau", "Tradition und Kultur", 1, "FREI",
     "Grundfaehigkeit; Lebensraum fuer Tiere erhalten", True),
    ("korbweide", "Korbweide und Flechtwerk", "Tradition und Kultur", 1, "FREI",
     "Grundfaehigkeit; Rutenpflege im Winter", True),
    ("saisonkueche", "Saisonkueche und regionale Rezepte", "Tradition und Kultur", 1, "FREI",
     "Grundfaehigkeit; Allergene kennzeichnen", True),
    ("dorfchronik", "Dorfchronik und Fotografie", "Tradition und Kultur", 1, "FREI",
     "Grundfaehigkeit; Persoenlichkeitsrechte bei Bildern", True),
    ("brauchtum", "Brauchtum, Musik und Feste", "Tradition und Kultur", 1, "FREI",
     "Grundfaehigkeit; freiwillige Teilnahme", True),
)


def katalog() -> list[dict[str, Any]]:
    """Liefert die Felder als Dicts inklusive abgeleiteter Pruefpflicht."""
    felder: list[dict[str, Any]] = []
    for kennung, name, kategorie, stufe, regelung, grenze, dorf in ROH:
        felder.append(
            {
                "id": kennung,
                "name": name,
                "kategorie": kategorie,
                "stufe": stufe,
                "regelung": regelung,
                "qualifikationsgrenze": grenze,
                "dorf_vermittelbar": dorf,
                "vier_augen": stufe == 3,
                "pruefintervall_monate": PRUEFINTERVALL[stufe],
                "status": "KATALOG",
                "hinweis": "KATALOG != BEDARF; AUFNAHME != QUALIFIKATION",
            }
        )
    return felder


def validiere_katalog(felder: Iterable[dict[str, Any]]) -> list[str]:
    """Sammelt Verstoesse; leere Liste heisst strukturell gueltig."""
    fehler: list[str] = []
    gesehen: set[str] = set()
    for eintrag in felder:
        kennung = eintrag.get("id")
        if not isinstance(kennung, str) or not kennung:
            fehler.append("Eintrag ohne id")
            continue
        if kennung in gesehen:
            fehler.append("doppelte id: " + kennung)
        gesehen.add(kennung)
        if eintrag.get("kategorie") not in KATEGORIEN:
            fehler.append(kennung + ": unbekannte kategorie")
        stufe = eintrag.get("stufe")
        if stufe not in STUFEN:
            fehler.append(kennung + ": stufe ungueltig")
        regelung = eintrag.get("regelung")
        if regelung not in REGELUNGSARTEN:
            fehler.append(kennung + ": regelung ungueltig")
        grenze = eintrag.get("qualifikationsgrenze")
        if not isinstance(grenze, str) or not grenze.strip():
            fehler.append(kennung + ": qualifikationsgrenze fehlt")
        if stufe == 3 and eintrag.get("vier_augen") is not True:
            fehler.append(kennung + ": stufe 3 ohne vier_augen")
        if stufe in (2, 3) and not isinstance(eintrag.get("pruefintervall_monate"), int):
            fehler.append(kennung + ": stufe " + str(stufe) + " ohne pruefintervall")
        if regelung == "GESETZLICH" and eintrag.get("dorf_vermittelbar") is not False:
            fehler.append(kennung + ": gesetzlich geregelt, aber als dorf_vermittelbar markiert")
        if regelung == "FREI" and stufe != 1:
            fehler.append(kennung + ": FREI nur auf stufe 1 zulaessig")
        geprueft = normalisiere(str(eintrag.get("name", "")) + " " + str(grenze))
        treffer = [marker for marker in SCHUTZ_MARKER if marker in geprueft]
        if treffer:
            fehler.append(kennung + ": schutzgrenze beruehrt " + ",".join(treffer))
    return fehler


def pruefpflichten(felder: Iterable[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Alle Felder mit Nachweis- oder Vier-Augen-Pflicht, sortiert nach Stufe."""
    quelle = list(felder) if felder is not None else katalog()
    pflichten = [
        {
            "id": eintrag["id"],
            "name": eintrag["name"],
            "stufe": eintrag["stufe"],
            "vier_augen": eintrag["vier_augen"],
            "pruefintervall_monate": eintrag["pruefintervall_monate"],
            "qualifikationsgrenze": eintrag["qualifikationsgrenze"],
        }
        for eintrag in quelle
        if eintrag["stufe"] >= 2
    ]
    return sorted(pflichten, key=lambda eintrag: (-eintrag["stufe"], eintrag["id"]))


SAISON = {
    12: "Winter", 1: "Winter", 2: "Winter",
    3: "Fruehjahr", 4: "Fruehjahr", 5: "Fruehjahr",
    6: "Sommer", 7: "Sommer", 8: "Sommer",
    9: "Herbst", 10: "Herbst", 11: "Herbst",
}

SAISONAUFGABEN = {
    "Winter": (
        ("Vorrat und Saatgut planen", "Pflanz- und Futterplan mit Bestand abgleichen"),
        ("Werkzeug und Maschinen instand halten", "Wartungsprotokoll je Geraet"),
        ("Erste Hilfe und Brandschutz auffrischen", "Kursbestaetigung mit Datum"),
        ("Lernunterlagen pruefen", "Veraltete Anleitung als veraltet markiert"),
    ),
    "Fruehjahr": (
        ("Boden und Wasser beobachten", "Messwerte mit Datum notiert"),
        ("Aussaat und Jungpflanzen", "Aussaattermin und Sorte dokumentiert"),
        ("Weide- und Jungtierplanung", "Futterbilanz vor Tierentscheidung"),
        ("Geraeteunterweisung vor Saisonstart", "Unterweisung unterschrieben"),
    ),
    "Sommer": (
        ("Mahd und Heuqualitaet", "Trocknungsgrad und Lagerfeuchte notiert"),
        ("Bewaesserung und Hitzeschutz", "Verbrauch je Flaeche erfasst"),
        ("Schutz vor Schaedlingen und Krankheiten", "Befall dokumentiert, nicht geschaetzt"),
        ("Ernte und Zwischenlagerung", "Menge und Verlust getrennt erfasst"),
    ),
    "Herbst": (
        ("Saatgutgewinnung und Sortenreinheit", "Herkunft und Sorte dokumentiert"),
        ("Einlagerung und Kontrolle", "Lagerbestand mit Datum"),
        ("Holz- und Materialpflege", "Trocknungsgrad und Menge"),
        ("Jahresreview und Verbesserungsplan", "Offene Maengel mit Zustaendigkeit"),
    ),
}

MONATSLISTE = (
    "Bedarf und Risiken pruefen (was fehlt wirklich?)",
    "Eine praktische Uebung durchfuehren (nicht nur besprechen)",
    "Offene Maengel und Reparaturen verfolgen (mit Zustaendigkeit)",
    "Wissen dokumentieren (Anleitung, Fehler, Abweichung)",
    "Rueckmeldungen und Nebenwirkungen auswerten (freiwillig, anonymisiert)",
)


def monatsaufgaben(monat: int) -> dict[str, Any]:
    """Konkreter Monatsplan; ohne Nachweis wird nichts als erledigt gefuehrt."""
    if type(monat) is not int or not 1 <= monat <= 12:
        raise ValueError("monat muss eine ganze Zahl von 1 bis 12 sein")
    saison = SAISON[monat]
    return {
        "monat": monat,
        "saison": saison,
        "saisonaufgaben": [
            {"aufgabe": aufgabe, "nachweis": nachweis}
            for aufgabe, nachweis in SAISONAUFGABEN[saison]
        ],
        "monatszyklus": list(MONATSLISTE),
        "hinweis": "PLAN != DURCHFUEHRUNG; ERLEDIGT NUR MIT NACHWEIS",
    }


def abdeckung(felder: Iterable[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Zaehlt Felder je Kategorie und Stufe; zeigt Luecken offen statt sie zu glaetten."""
    quelle = list(felder) if felder is not None else katalog()
    je_kategorie = {kategorie: 0 for kategorie in KATEGORIEN}
    je_stufe = {stufe: 0 for stufe in STUFEN}
    for eintrag in quelle:
        je_kategorie[eintrag["kategorie"]] += 1
        je_stufe[eintrag["stufe"]] += 1
    duenn = [kategorie for kategorie, anzahl in je_kategorie.items() if anzahl < 5]
    return {
        "felder_gesamt": len(quelle),
        "je_kategorie": je_kategorie,
        "je_stufe": je_stufe,
        "dorf_vermittelbar": sum(1 for eintrag in quelle if eintrag["dorf_vermittelbar"]),
        "nur_extern": sum(1 for eintrag in quelle if not eintrag["dorf_vermittelbar"]),
        "duenn_besetzte_kategorien": duenn,
        "hinweis": "ANZAHL != QUALITAET; KATALOG != BEDARF",
    }


def self_check() -> dict[str, Any]:
    felder = katalog()
    fehler = validiere_katalog(felder)
    plan = monatsaufgaben(12)
    return {
        "self_check": "PASS" if not fehler and plan["saison"] == "Winter" else "FAIL",
        "mechanismus": "garten_berufsfelder.v1",
        "felder": len(felder),
        "fehler": fehler,
        "wirkung": "NICHT_GEPRUEFT",
        "hinweis": "SELF_CHECK != FELDBETRIEB",
    }


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Garten Edendorf Berufsfelder-Katalog und Monatsplan (Block 23a)"
    )
    parser.add_argument("--monat", type=int, default=None, help="Monat 1-12")
    parser.add_argument("--pruefpflichten", action="store_true", help="Felder mit Pruefpflicht")
    parser.add_argument("--self-check", action="store_true", help="Katalog strukturell pruefen")
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.self_check:
        ergebnis = self_check()
        print(json.dumps(ergebnis, indent=2, sort_keys=True, ensure_ascii=False))
        return 0 if ergebnis["self_check"] == "PASS" else 1
    if args.monat is not None:
        print(json.dumps(monatsaufgaben(args.monat), indent=2, sort_keys=True, ensure_ascii=False))
        return 0
    if args.pruefpflichten:
        print(json.dumps(pruefpflichten(), indent=2, sort_keys=True, ensure_ascii=False))
        return 0
    print(json.dumps(abdeckung(), indent=2, sort_keys=True, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
