#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------

TECHNOLOGIE-INVENTAR (Issue #873): nur-lesendes Register fuer
Technologievielfalt, Standortpassung, Reparierbarkeit und
Wissenserhalt. Das Modul bewertet EINGABEN des Aufrufers, misst
selbst nichts und fuehrt keine Geraete, Netze oder Anlagen.

GRUNDSAETZE:
- KEINE MONOKULTUR: mehrere Technologieklassen bleiben parallel
  pruefbar; es gibt keine eingebaute Siegerliste.
- KEINE UNIVERSAL-BESTE: Vergleich nur bei gleicher Aufgabe,
  gleicher Metrik und gleicher Einheit.
- UNKNOWN != PASS: fehlende Angaben bleiben NICHT_GEPRUEFT.
- LABOR != FELD: Labormessungen sind keine Feldmessungen.
- INVENTAR != EINGRIFF: keine Beschaffung, Abschaltung oder
  Steuerung; reale Eingriffe bleiben Betreiber-autorisiert.

REUSE/NO_DUPLICATE:
- controller/digitale_hygiene_inventar.py bewertet Software-/
  Asset-Lebenszyklen; dieses Modul bewertet Technologieklassen
  und Aufgabenvergleiche.
- controller/dienst_inventar.py inventiert Dienste/Bindungen;
  controller/legacy_inventar.py Dateien; controller/extern_scan.py
  Netz-Rufstellen. Keine dieser Aufgaben wird hier dupliziert.
- controller/max_best_rechner.py bleibt alleinverbindlich fuer
  quantitative MAX-BEST-Formeln; dieses Modul rechnet keine
  Gesamtnutzen-/Risikowerte.
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import pathlib
import sys
from typing import Any

SCHEMA = "v91.technologie_inventar.v1"

DOMAENEN = frozenset(
    {
        "RECHNEN_KI",
        "ENERGIEERZEUGUNG",
        "ENERGIESPEICHERUNG",
        "WAERME",
        "WASSER",
        "WISSEN_DOKUMENTATION",
        "HYBRID",
    }
)

TECHNOLOGIE_KLASSEN = frozenset(
    {
        "MECHANISCH",
        "ELEKTROMECHANISCH",
        "ANALOG_ELEKTRONISCH",
        "DIGITAL_ELEKTRONISCH",
        "OPTISCH_PHOTONISCH",
        "NEUROMORPH",
        "BIOLOGISCH_FORSCHUNG",
        "HYBRID",
        "SOLAR",
        "WIND",
        "WASSERKRAFT",
        "GEOTHERMIE",
        "BIOMASSE",
        "KERNENERGIE",
        "FOSSIL_RESERVE",
        "THERMISCH",
        "CHEMISCH",
        "ELEKTROCHEMISCH",
        "KINETISCH",
        "MANUELL",
    }
)

REIFEGRADE = frozenset(
    {"FORSCHUNG", "LABORMUSTER", "PILOT", "SERIE", "NICHT_GEPRUEFT"}
)

MESSKONTEXTE = frozenset({"LABOR", "FELD", "BETRIEB", "NICHT_GEPRUEFT"})

EVIDENZ_STATUSSE = frozenset({"BELEGT", "UNBELEGT", "NICHT_GEPRUEFT"})

PFLICHTFELDER = frozenset(
    {"id", "domaene", "technologie_klasse", "aufgabe", "evidenz_status"}
)

OPTIONALE_FELDER = frozenset(
    {
        "reifegrad",
        "standortbedingungen",
        "messungen",
        "offline_faehig",
        "manueller_notbetrieb",
        "reparierbarkeit",
        "erforderliche_qualifikation",
        "ersatzteile",
        "offene_standards",
        "austauschoptionen",
        "wissenspaket",
        "quellen",
        "zuletzt_geprueft",
        "bemerkung",
    }
)

WISSENSPAKET_FELDER = frozenset({"uri", "format", "lizenz", "offline_lesbar"})

MESSUNGS_FELDER = frozenset(
    {"metrik", "wert", "einheit", "kontext", "quelle", "datum", "unsicherheit"}
)

FELD_KONTEXTE = frozenset({"FELD", "BETRIEB"})

UNBEKANNT = "NICHT_GEPRUEFT"


class TechnologieInventarFehler(ValueError):
    """Fail-closed Signal fuer ungueltige Inventar-Eingaben."""


def _jetzt(now_provider=None) -> str:
    now = now_provider() if now_provider else datetime.datetime.now(datetime.timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%SZ")


def _text(wert: Any, feld: str, index: int) -> str:
    if not isinstance(wert, str) or not wert.strip():
        raise TechnologieInventarFehler(
            "TEXT_UNGUELTIG index=%d feld=%s" % (index, feld)
        )
    return wert.strip()


def _text_oder_none(wert: Any, feld: str, index: int):
    if wert is None:
        return None
    return _text(wert, feld, index)


def _text_liste(wert: Any, feld: str, index: int):
    if wert is None:
        return None
    if not isinstance(wert, list):
        raise TechnologieInventarFehler(
            "LISTE_UNGUELTIG index=%d feld=%s" % (index, feld)
        )
    return [_text(eintrag, feld, index) for eintrag in wert]


def _bool_oder_none(wert: Any, feld: str, index: int):
    if wert is None:
        return None
    if not isinstance(wert, bool):
        raise TechnologieInventarFehler(
            "BOOL_UNGUELTIG index=%d feld=%s" % (index, feld)
        )
    return wert


def _datum_oder_none(wert: Any, feld: str, index: int):
    if wert is None:
        return None
    text = _text(wert, feld, index)
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        raise TechnologieInventarFehler(
            "DATUM_UNGUELTIG index=%d feld=%s" % (index, feld)
        ) from None
    return text


def _reparierbarkeit(wert: Any, index: int):
    if wert is None:
        return None
    if isinstance(wert, bool) or not isinstance(wert, int):
        raise TechnologieInventarFehler(
            "REPARIERBARKEIT_UNGUELTIG index=%d" % index
        )
    if not 0 <= wert <= 5:
        raise TechnologieInventarFehler(
            "REPARIERBARKEIT_BEREICH index=%d wert=%s" % (index, wert)
        )
    return wert


def _messwert(wert: Any, index: int, position: int):
    if wert is None:
        return None
    if isinstance(wert, str) and wert.strip().upper() in {"UNKNOWN", UNBEKANNT}:
        return None
    if isinstance(wert, bool) or not isinstance(wert, (int, float)):
        raise TechnologieInventarFehler(
            "MESSWERT_UNGUELTIG index=%d messung=%d" % (index, position)
        )
    zahl = float(wert)
    if not math.isfinite(zahl):
        raise TechnologieInventarFehler(
            "MESSWERT_NICHT_ENDLICH index=%d messung=%d" % (index, position)
        )
    return wert


def _validiere_messung(messung: Any, index: int, position: int) -> dict:
    if not isinstance(messung, dict):
        raise TechnologieInventarFehler(
            "MESSUNG_KEIN_OBJEKT index=%d messung=%d" % (index, position)
        )
    fehlt = sorted(MESSUNGS_FELDER - set(messung) - {"unsicherheit"})
    if fehlt:
        raise TechnologieInventarFehler(
            "MESSUNG_PFLICHTFELDER_FEHLEN index=%d messung=%d felder=%s"
            % (index, position, ",".join(fehlt))
        )
    unbekannt = sorted(set(messung) - MESSUNGS_FELDER)
    if unbekannt:
        raise TechnologieInventarFehler(
            "MESSUNG_UNBEKANNTES_FELD index=%d messung=%d feld=%s"
            % (index, position, unbekannt[0])
        )
    metrik = _text(messung["metrik"], "messung.metrik", index)
    einheit = _text(messung["einheit"], "messung.einheit", index)
    kontext = _text(messung["kontext"], "messung.kontext", index).upper()
    if kontext not in MESSKONTEXTE:
        raise TechnologieInventarFehler(
            "MESSKONTEXT_UNBEKANNT index=%d messung=%d kontext=%s"
            % (index, position, kontext)
        )
    quelle = _text_oder_none(messung["quelle"], "messung.quelle", index)
    datum = _datum_oder_none(messung["datum"], "messung.datum", index)
    wert = _messwert(messung["wert"], index, position)
    unsicherheit = messung.get("unsicherheit")
    if unsicherheit is not None:
        if isinstance(unsicherheit, bool) or not isinstance(unsicherheit, (int, float)):
            raise TechnologieInventarFehler(
                "UNSICHERHEIT_UNGUELTIG index=%d messung=%d" % (index, position)
            )
        if not math.isfinite(float(unsicherheit)) or float(unsicherheit) < 0:
            raise TechnologieInventarFehler(
                "UNSICHERHEIT_UNGUELTIG index=%d messung=%d" % (index, position)
            )
    status = "MESSWERT" if wert is not None and quelle and datum else UNBEKANNT
    return {
        "metrik": metrik,
        "wert": wert,
        "einheit": einheit,
        "kontext": kontext,
        "quelle": quelle,
        "datum": datum,
        "unsicherheit": unsicherheit,
        "status": status,
    }


def _validiere_wissenspaket(paket: Any, index: int):
    if paket is None:
        return None
    if not isinstance(paket, dict):
        raise TechnologieInventarFehler(
            "WISSENSPAKET_KEIN_OBJEKT index=%d" % index
        )
    unbekannt = sorted(set(paket) - WISSENSPAKET_FELDER)
    if unbekannt:
        raise TechnologieInventarFehler(
            "WISSENSPAKET_UNBEKANNTES_FELD index=%d feld=%s"
            % (index, unbekannt[0])
        )
    return {
        "uri": _text_oder_none(paket.get("uri"), "wissenspaket.uri", index),
        "format": _text_oder_none(paket.get("format"), "wissenspaket.format", index),
        "lizenz": _text_oder_none(paket.get("lizenz"), "wissenspaket.lizenz", index),
        "offline_lesbar": _bool_oder_none(
            paket.get("offline_lesbar"), "wissenspaket.offline_lesbar", index
        ),
    }


def _validiere_eintrag(eintrag: Any, index: int) -> dict:
    if not isinstance(eintrag, dict):
        raise TechnologieInventarFehler("EINTRAG_KEIN_OBJEKT index=%d" % index)
    fehlt = sorted(PFLICHTFELDER - set(eintrag))
    if fehlt:
        raise TechnologieInventarFehler(
            "PFLICHTFELDER_FEHLEN index=%d felder=%s" % (index, ",".join(fehlt))
        )
    unbekannt = sorted(set(eintrag) - PFLICHTFELDER - OPTIONALE_FELDER)
    if unbekannt:
        raise TechnologieInventarFehler(
            "UNBEKANNTES_FELD index=%d feld=%s" % (index, unbekannt[0])
        )

    domaene = _text(eintrag["domaene"], "domaene", index).upper()
    if domaene not in DOMAENEN:
        raise TechnologieInventarFehler(
            "DOMAENE_UNBEKANNT index=%d domaene=%s" % (index, domaene)
        )
    klasse = _text(
        eintrag["technologie_klasse"], "technologie_klasse", index
    ).upper()
    if klasse not in TECHNOLOGIE_KLASSEN:
        raise TechnologieInventarFehler(
            "TECHNOLOGIE_KLASSE_UNBEKANNT index=%d klasse=%s" % (index, klasse)
        )
    evidenz = _text(eintrag["evidenz_status"], "evidenz_status", index).upper()
    if evidenz not in EVIDENZ_STATUSSE:
        raise TechnologieInventarFehler(
            "EVIDENZ_UNGUELTIG index=%d evidenz=%s" % (index, evidenz)
        )
    reifegrad = _text_oder_none(eintrag.get("reifegrad"), "reifegrad", index)
    reifegrad = reifegrad.upper() if reifegrad else UNBEKANNT
    if reifegrad not in REIFEGRADE:
        raise TechnologieInventarFehler(
            "REIFEGRAD_UNBEKANNT index=%d reifegrad=%s" % (index, reifegrad)
        )

    messungen = eintrag.get("messungen")
    if messungen is None:
        messungen = []
    if not isinstance(messungen, list):
        raise TechnologieInventarFehler(
            "MESSUNGEN_KEINE_LISTE index=%d" % index
        )
    validierte_messungen = [
        _validiere_messung(messung, index, position)
        for position, messung in enumerate(messungen)
    ]

    standort = eintrag.get("standortbedingungen")
    if isinstance(standort, str):
        standort = [standort]
    standort = _text_liste(standort, "standortbedingungen", index)

    return {
        "id": _text(eintrag["id"], "id", index),
        "domaene": domaene,
        "technologie_klasse": klasse,
        "aufgabe": _text(eintrag["aufgabe"], "aufgabe", index),
        "evidenz_status": evidenz,
        "reifegrad": reifegrad,
        "standortbedingungen": standort,
        "messungen": validierte_messungen,
        "offline_faehig": _bool_oder_none(
            eintrag.get("offline_faehig"), "offline_faehig", index
        ),
        "manueller_notbetrieb": _bool_oder_none(
            eintrag.get("manueller_notbetrieb"), "manueller_notbetrieb", index
        ),
        "reparierbarkeit": _reparierbarkeit(eintrag.get("reparierbarkeit"), index),
        "erforderliche_qualifikation": _text_liste(
            eintrag.get("erforderliche_qualifikation"),
            "erforderliche_qualifikation",
            index,
        ),
        "ersatzteile": _bool_oder_none(
            eintrag.get("ersatzteile"), "ersatzteile", index
        ),
        "offene_standards": _bool_oder_none(
            eintrag.get("offene_standards"), "offene_standards", index
        ),
        "austauschoptionen": _text_liste(
            eintrag.get("austauschoptionen"), "austauschoptionen", index
        ),
        "wissenspaket": _validiere_wissenspaket(
            eintrag.get("wissenspaket"), index
        ),
        "quellen": _text_liste(eintrag.get("quellen"), "quellen", index),
        "zuletzt_geprueft": _datum_oder_none(
            eintrag.get("zuletzt_geprueft"), "zuletzt_geprueft", index
        ),
        "bemerkung": _text_oder_none(eintrag.get("bemerkung"), "bemerkung", index),
    }


def _daten_status(eintrag: dict) -> str:
    if eintrag["evidenz_status"] != "BELEGT":
        return UNBEKANNT
    if not eintrag["quellen"] or not eintrag["zuletzt_geprueft"]:
        return UNBEKANNT
    return "BELEGT"


def _leistungs_status(eintrag: dict) -> str:
    if eintrag["evidenz_status"] != "BELEGT":
        return UNBEKANNT
    kontexte = {
        messung["kontext"]
        for messung in eintrag["messungen"]
        if messung["status"] == "MESSWERT"
    }
    if kontexte & FELD_KONTEXTE:
        return "FELD_GEMESSEN"
    if "LABOR" in kontexte:
        return "LABOR_GEMESSEN"
    return UNBEKANNT


def _luecken(eintrag: dict) -> list:
    luecken = []
    if not eintrag["quellen"]:
        luecken.append("quellen")
    if not eintrag["zuletzt_geprueft"]:
        luecken.append("zuletzt_geprueft")
    if not eintrag["messungen"]:
        luecken.append("messungen")
    if eintrag["reifegrad"] == UNBEKANNT:
        luecken.append("reifegrad")
    if not eintrag["standortbedingungen"]:
        luecken.append("standortbedingungen")
    if not eintrag["erforderliche_qualifikation"]:
        luecken.append("erforderliche_qualifikation")
    for feld in (
        "offline_faehig",
        "manueller_notbetrieb",
        "reparierbarkeit",
        "ersatzteile",
        "offene_standards",
        "austauschoptionen",
    ):
        if eintrag[feld] is None or eintrag[feld] == []:
            luecken.append(feld)
    if eintrag["wissenspaket"] is None:
        luecken.append("wissenspaket")
    else:
        for feld in sorted(WISSENSPAKET_FELDER):
            if eintrag["wissenspaket"].get(feld) is None:
                luecken.append("wissenspaket." + feld)
    return sorted(luecken)


def _normalisiert(text: str) -> str:
    return " ".join(text.split()).casefold()


def _vergleiche(eintraege: list) -> tuple:
    alle_gruppen: dict = {}
    feld_gruppen: dict = {}
    einheiten: dict = {}
    for eintrag in eintraege:
        if _daten_status(eintrag) != "BELEGT":
            continue
        for messung in eintrag["messungen"]:
            if messung["status"] != "MESSWERT":
                continue
            aufgabe = _normalisiert(eintrag["aufgabe"])
            metrik = _normalisiert(messung["metrik"])
            einheit = _normalisiert(messung["einheit"])
            einheiten.setdefault((aufgabe, metrik), set()).add(einheit)
            wert = {
                "id": eintrag["id"],
                "aufgabe": eintrag["aufgabe"],
                "metrik": messung["metrik"],
                "technologie_klasse": eintrag["technologie_klasse"],
                "wert": messung["wert"],
                "einheit": messung["einheit"],
                "kontext": messung["kontext"],
                "quelle": messung["quelle"],
                "datum": messung["datum"],
                "unsicherheit": messung["unsicherheit"],
            }
            schluessel = (aufgabe, metrik, einheit)
            alle_gruppen.setdefault(schluessel, []).append(wert)
            if messung["kontext"] in FELD_KONTEXTE:
                feld_gruppen.setdefault(schluessel, []).append(wert)

    vergleiche = []
    nicht_vergleichbar = []
    gesehen = set()
    for (aufgabe, metrik, einheit), werte in sorted(alle_gruppen.items()):
        feld_werte = feld_gruppen.get((aufgabe, metrik, einheit), [])
        if len(einheiten[(aufgabe, metrik)]) > 1:
            if (aufgabe, metrik) not in gesehen:
                gesehen.add((aufgabe, metrik))
                nicht_vergleichbar.append(
                    {
                        "aufgabe": werte[0]["aufgabe"],
                        "metrik": werte[0]["metrik"],
                        "grund": "EINHEITEN_NICHT_KOMPATIBEL",
                        "einheiten": sorted(einheiten[(aufgabe, metrik)]),
                    }
                )
            continue
        if not feld_werte:
            kontexte = {wert["kontext"] for wert in werte}
            nicht_vergleichbar.append(
                {
                    "aufgabe": werte[0]["aufgabe"],
                    "metrik": werte[0]["metrik"],
                    "einheit": werte[0]["einheit"],
                    "grund": (
                        "NUR_LABOR_MESSUNGEN"
                        if kontexte == {"LABOR"}
                        else "KEINE_FELDMESSUNG"
                    ),
                }
            )
            continue
        if len({wert["id"] for wert in feld_werte}) < 2:
            nicht_vergleichbar.append(
                {
                    "aufgabe": werte[0]["aufgabe"],
                    "metrik": werte[0]["metrik"],
                    "einheit": werte[0]["einheit"],
                    "grund": "WENIGER_ALS_ZWEI_FELDMESSUNGEN",
                }
            )
            continue
        zahlen = [float(wert["wert"]) for wert in feld_werte]
        vergleiche.append(
            {
                "aufgabe": aufgabe,
                "metrik": metrik,
                "einheit": feld_werte[0]["einheit"],
                "werte": feld_werte,
                "spanne": {"min": min(zahlen), "max": max(zahlen)},
                "rangliste": None,
                "hinweis": "KEINE_RANGLISTE: gleiche Aufgabe/Metrik/Einheit, "
                "Systemgrenze und Standort bleiben Eingabe des Aufrufers",
            }
        )
    return vergleiche, nicht_vergleichbar


def technologie_register(eintraege: Any, now_provider=None) -> dict:
    """Validiert und bewertet ein Technologie-Register. Nur-lesend."""
    if not isinstance(eintraege, list):
        raise TechnologieInventarFehler("INVENTAR_KEINE_LISTE")
    if not eintraege:
        raise TechnologieInventarFehler("INVENTAR_LEER")
    validiert = [_validiere_eintrag(eintrag, i) for i, eintrag in enumerate(eintraege)]
    ids = [eintrag["id"] for eintrag in validiert]
    if len(ids) != len(set(ids)):
        raise TechnologieInventarFehler("ID_NICHT_EINDEUTIG")

    angereichert = []
    for eintrag in validiert:
        eintrag = dict(eintrag)
        eintrag["daten_status"] = _daten_status(eintrag)
        eintrag["leistungs_status"] = _leistungs_status(eintrag)
        eintrag["luecken"] = _luecken(eintrag)
        angereichert.append(eintrag)

    vergleiche, nicht_vergleichbar = _vergleiche(angereichert)
    status_zaehler = {
        "daten_status": {
            status: sum(1 for e in angereichert if e["daten_status"] == status)
            for status in ("BELEGT", UNBEKANNT)
        },
        "leistungs_status": {
            status: sum(1 for e in angereichert if e["leistungs_status"] == status)
            for status in ("FELD_GEMESSEN", "LABOR_GEMESSEN", UNBEKANNT)
        },
    }
    return {
        "schema": SCHEMA,
        "zeitstempel": _jetzt(now_provider),
        "n_eintraege": len(angereichert),
        "status_zaehler": status_zaehler,
        "eintraege": angereichert,
        "vergleiche": vergleiche,
        "nicht_vergleichbar": nicht_vergleichbar,
        "grenzen": [
            "INVENTAR != EINGRIFF: keine Beschaffung, Abschaltung oder Steuerung",
            "LABOR != FELD: Labormessungen sind keine Feldmessungen",
            "KEINE_RANGLISTE: Vergleich nur bei gleicher Aufgabe/Metrik/Einheit",
            "UNKNOWN != PASS: fehlende Angaben bleiben NICHT_GEPRUEFT",
            "REALE_MESSDATEN: NICHT_GEPRUEFT, solange keine Fieldmessung vorliegt",
            "WIRKUNG AUSSEN != REGISTRIEREN INNEN",
        ],
    }


def _self_check() -> dict:
    """Mechanismus-Sonde mit synthetischen Werten, keine reale Messung."""
    basis = {
        "domaene": "RECHNEN_KI",
        "aufgabe": "REGELUNG",
        "evidenz_status": "BELEGT",
        "reifegrad": "SERIE",
        "offline_faehig": True,
        "manueller_notbetrieb": True,
        "reparierbarkeit": 5,
        "ersatzteile": True,
        "offene_standards": True,
        "austauschoptionen": ["ALTERNATIVE_KLASSE"],
        "wissenspaket": {
            "uri": "lokal/selbstpruefung",
            "format": "JSON",
            "lizenz": "CC-BY-4.0",
            "offline_lesbar": True,
        },
        "quellen": ["SYNTHETISCHE_SELBSTPRUEFUNG"],
        "zuletzt_geprueft": "2026-12-24",
    }
    mechanisch = dict(basis)
    mechanisch.update(
        {
            "id": "demo-mechanisch",
            "technologie_klasse": "MECHANISCH",
            "messungen": [
                {
                    "metrik": "ENERGIE_PRO_AUFGABE",
                    "wert": 10.0,
                    "einheit": "J",
                    "kontext": "FELD",
                    "quelle": "SYNTHETISCHE_SELBSTPRUEFUNG",
                    "datum": "2026-12-24",
                }
            ],
        }
    )
    digital = dict(basis)
    digital.update(
        {
            "id": "demo-digital",
            "technologie_klasse": "DIGITAL_ELEKTRONISCH",
            "messungen": [
                {
                    "metrik": "ENERGIE_PRO_AUFGABE",
                    "wert": 5.0,
                    "einheit": "J",
                    "kontext": "FELD",
                    "quelle": "SYNTHETISCHE_SELBSTPRUEFUNG",
                    "datum": "2026-12-24",
                }
            ],
        }
    )
    unbekannt = {
        "id": "demo-unbekannt",
        "domaene": "ENERGIEERZEUGUNG",
        "technologie_klasse": "WASSERKRAFT",
        "aufgabe": "STROM_GRUNDLAST",
        "evidenz_status": "UNBELEGT",
    }
    bericht = technologie_register([mechanisch, digital, unbekannt])
    ok = (
        bericht["n_eintraege"] == 3
        and bericht["status_zaehler"]["leistungs_status"]["FELD_GEMESSEN"] == 2
        and bericht["status_zaehler"]["leistungs_status"][UNBEKANNT] == 1
        and len(bericht["vergleiche"]) == 1
        and bericht["vergleiche"][0]["rangliste"] is None
        and bericht["vergleiche"][0]["spanne"] == {"min": 5.0, "max": 10.0}
        and bericht["eintraege"][2]["daten_status"] == UNBEKANNT
    )
    return {
        "mechanismus": "getestet" if ok else "FEHLER",
        "reale_bestandsliste": UNBEKANNT,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Technologie-Inventar (Issue #873, nur-lesend)"
    )
    parser.add_argument("--inventory", help="Pfad zu Inventar-JSON (Liste)")
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args(argv)

    if args.self_check:
        ergebnis = _self_check()
        print(
            json.dumps(
                ergebnis, sort_keys=True, separators=(",", ":"), ensure_ascii=True
            )
        )
        return 0 if ergebnis["mechanismus"] == "getestet" else 2

    if not args.inventory:
        print("FEHLER: --inventory ODER --self-check angeben", file=sys.stderr)
        return 1
    try:
        roh = json.loads(pathlib.Path(args.inventory).read_text(encoding="utf-8"))
        bericht = technologie_register(roh)
    except TechnologieInventarFehler as fehler:
        print("FEHLER: %s" % fehler, file=sys.stderr)
        return 2
    except (OSError, json.JSONDecodeError) as fehler:
        print("EINGABEFEHLER: %s" % fehler, file=sys.stderr)
        return 2
    print(
        json.dumps(
            bericht, sort_keys=True, separators=(",", ":"), ensure_ascii=True
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
