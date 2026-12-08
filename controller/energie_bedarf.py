"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
MAX-BEST Energie-Bedarfsrechnung (ENERGIE_BEDARF_V1): ausfuehrbare
Form von docs/V91-ENERGIE-BEDARF-V1.md. Fachkontext: Garten Edendorf
(Issue #779) und Vogelsberg-Anwendungsfall (OFFEN, NICHT_GEPRUEFT).

Berechnet PLANUNGSwerte aus ANGABEN des Betreibers: Personenzahl,
Lastkategorien je Person [kWh/(Person*Tag)], gemeinsame Lasten
[kWh/Tag], Gleichzeitigkeitsfaktor, nutzbarer Speicher [kWh].
ANGABE != MESSUNG: der reale Bedarf am Standort bleibt NICHT_GEPRUEFT,
bis echte Zaehler-/Messdaten vorliegen (Messpfad #101,
SCRIPTED != INSTALLIERT).

Die Gleichzeitigkeitslast ist ein ANSATZ aus Flachmittel und
G-Faktor, KEIN gemessenes Lastprofil (LASTPROFIL != MITTELWERT).
UNKNOWN-Disziplin wie im MAX-BEST-Rechner: fehlt ein benoetigter
Wert, ist das Ergebnis NICHT_GEPRUEFT (None) - niemals 0, niemals
geraten. Domainverletzungen sind fail-closed (KEIN stilles Clampen),
je Szenario eigene Eingabemenge (SZENARIO != FAKTOR).

NO_DUPLICATE: Gesamtnutzen/Risiko rechnet allein
controller/max_best_rechner.py; Material-/Lebenszyklusmetriken rechnet
allein controller/material_circularity.py. Dieses Modul liefert NUR
Energiebedarf-, Gleichzeitigkeitslast- und Ueberbrueckungsmetriken.
RECHNEN != ENTSCHEIDEN; KEINE Abschaltung, KEIN Eingriff.
"""
from __future__ import annotations

import argparse
import json
import math
import sys

NICHT_GEPRUEFT = None
SCHEMA = "v91.energie_bedarf.v1"


class EnergieBedarfError(ValueError):
    """Fail-closed Domainverletzung (KEIN stilles Clampen)."""


def _zahl(x, name, minimum=None, maximum=None, strikt_min=False):
    """Validiert eine Zahl fail-closed; None bleibt NICHT_GEPRUEFT."""
    if x is None:
        return None
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise EnergieBedarfError("%s: keine Zahl (Typ %s)" % (name, type(x).__name__))
    if not math.isfinite(x):
        raise EnergieBedarfError("%s: nicht endlich (%r)" % (name, x))
    if minimum is not None:
        if strikt_min and x <= minimum:
            raise EnergieBedarfError("%s: %r verletzt Domain > %s" % (name, x, minimum))
        if not strikt_min and x < minimum:
            raise EnergieBedarfError("%s: %r verletzt Domain >= %s" % (name, x, minimum))
    if maximum is not None and x > maximum:
        raise EnergieBedarfError("%s: %r verletzt Domain <= %s" % (name, x, maximum))
    return float(x)


def _personen(x):
    """Personenzahl: ganzzahlig und > 0; None bleibt NICHT_GEPRUEFT."""
    if x is None:
        return None
    if isinstance(x, bool) or not isinstance(x, int):
        raise EnergieBedarfError("personen: kein ganzzahliger Wert (Typ %s)" % type(x).__name__)
    if x <= 0:
        raise EnergieBedarfError("personen: %r verletzt Domain > 0" % (x,))
    return int(x)


def _kategorien(x):
    """Lastkategorien [kWh/(Person*Tag)]: dict mit Zahlen >= 0."""
    if x is None:
        return None
    if not isinstance(x, dict):
        raise EnergieBedarfError("lastkategorien_kwh_person_tag: kein dict")
    ergebnis = {}
    for name, wert in x.items():
        ergebnis[str(name)] = _zahl(wert, "kategorie %s" % name, minimum=0)
    return ergebnis


def bedarf_kwh_tag(lastkategorien_kwh_person_tag, personen, gemeinsame_lasten_kwh_tag):
    """Summe kWh/Tag; UNKNOWN propagiert, niemals 0-Ersatz."""
    kat = _kategorien(lastkategorien_kwh_person_tag)
    p = _personen(personen)
    g = _zahl(gemeinsame_lasten_kwh_tag, "gemeinsame_lasten_kwh_tag", minimum=0)
    if kat is None or p is None or g is None or any(v is None for v in kat.values()):
        return {"wert": NICHT_GEPRUEFT, "status": "NICHT_GEPRUEFT", "einheit": "kWh/Tag"}
    return {"wert": sum(kat.values()) * p + g, "status": "VALID", "einheit": "kWh/Tag"}


def spezifisch_kwh_person_tag(lastkategorien_kwh_person_tag):
    """Summe kWh/(Person*Tag); UNKNOWN propagiert."""
    kat = _kategorien(lastkategorien_kwh_person_tag)
    if kat is None or any(v is None for v in kat.values()):
        return {"wert": NICHT_GEPRUEFT, "status": "NICHT_GEPRUEFT", "einheit": "kWh/(Person*Tag)"}
    return {"wert": sum(kat.values()), "status": "VALID", "einheit": "kWh/(Person*Tag)"}


def gleichzeitige_last_kw(bedarf_kwh_tag_wert, gleichzeitigkeit):
    """Spitzenlast-ANSATZ: (Bedarf/24 h) * G; LASTPROFIL != MITTELWERT."""
    b = _zahl(bedarf_kwh_tag_wert, "bedarf_kwh_tag", minimum=0)
    gf = _zahl(gleichzeitigkeit, "gleichzeitigkeit", minimum=0, maximum=1, strikt_min=True)
    if b is None or gf is None:
        return {
            "wert": NICHT_GEPRUEFT,
            "status": "NICHT_GEPRUEFT",
            "einheit": "kW",
            "methode": "ANSATZ_FLACHMITTEL_G_FAKTOR",
        }
    return {"wert": b / 24.0 * gf, "status": "VALID", "einheit": "kW", "methode": "ANSATZ_FLACHMITTEL_G_FAKTOR"}


def speicher_ueberbrueckung_h(speicher_kwh_nutzbar, gleichzeitige_last_kw_wert):
    """Ueberbrueckung [h] = nutzbarer Speicher / Last; Nenner 0 => NICHT_GEPRUEFT."""
    s = _zahl(speicher_kwh_nutzbar, "speicher_kwh_nutzbar", minimum=0)
    l = _zahl(gleichzeitige_last_kw_wert, "gleichzeitige_last_kw", minimum=0)
    if s is None or l is None or l == 0.0:
        return {"wert": NICHT_GEPRUEFT, "status": "NICHT_GEPRUEFT", "einheit": "h"}
    return {"wert": s / l, "status": "VALID", "einheit": "h"}


def bewerte_energie_bedarf(eingabe):
    """Aggregiert die Kennzahlen aus einer Eingabemenge (Schema v1)."""
    if not isinstance(eingabe, dict):
        raise EnergieBedarfError("eingabe: kein dict")
    b = bedarf_kwh_tag(
        eingabe.get("lastkategorien_kwh_person_tag"),
        eingabe.get("personen"),
        eingabe.get("gemeinsame_lasten_kwh_tag"),
    )
    spez = spezifisch_kwh_person_tag(eingabe.get("lastkategorien_kwh_person_tag"))
    last = gleichzeitige_last_kw(b["wert"], eingabe.get("gleichzeitigkeit"))
    ueb = speicher_ueberbrueckung_h(eingabe.get("speicher_kwh_nutzbar"), last["wert"])
    return {
        "schema": SCHEMA,
        "bedarf_kwh_tag": b,
        "spezifisch_kwh_person_tag": spez,
        "gleichzeitige_last_kw": last,
        "speicher_ueberbrueckung_h": ueb,
        "grenzen": [
            "ANGABE != MESSUNG (realer Bedarf: NICHT_GEPRUEFT bis Messpfad #101)",
            "LASTPROFIL != MITTELWERT (G-Faktor ist ein ANSATZ)",
            "RECHNEN != ENTSCHEIDEN (keine Abschaltung, kein Eingriff)",
            "SZENARIO != FAKTOR (je Szenario eigene Eingabemenge)",
        ],
    }


def _cli_self_check():
    """Fixture-Selbstpruefung (KEINE Datenfiktion, reale Messreihe bleibt NICHT_GEPRUEFT)."""
    fixtur = {
        "personen": 4,
        "lastkategorien_kwh_person_tag": {"warmwasser": 3.0, "kuehlung": 1.5, "kommunikation": 0.2, "licht": 0.3},
        "gemeinsame_lasten_kwh_tag": 5.0,
        "gleichzeitigkeit": 0.8,
        "speicher_kwh_nutzbar": 10.0,
    }
    erg = bewerte_energie_bedarf(fixtur)
    assert erg["bedarf_kwh_tag"]["status"] == "VALID"
    assert abs(erg["bedarf_kwh_tag"]["wert"] - 25.0) < 1e-9
    assert abs(erg["spezifisch_kwh_person_tag"]["wert"] - 5.0) < 1e-9
    assert abs(erg["gleichzeitige_last_kw"]["wert"] - (25.0 / 24.0 * 0.8)) < 1e-9
    assert abs(erg["speicher_ueberbrueckung_h"]["wert"] - 12.0) < 1e-9
    print(json.dumps({"mechanismus": "getestet", "reale_messreihe": "NICHT_GEPRUEFT"}, sort_keys=True))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="V91 MAX-BEST Energie-Bedarfsrechnung V1 (ANGABE != MESSUNG)")
    ap.add_argument("--eingabe", help="Pfad zu JSON-Eingabedatei (Schema v91.energie_bedarf.v1)")
    ap.add_argument("--self-check", action="store_true", help="Fixture-Selbstpruefung (KEINE Datenfiktion)")
    args = ap.parse_args(argv)
    if args.self_check:
        return _cli_self_check()
    if not args.eingabe:
        ap.print_usage()
        return 1
    try:
        with open(args.eingabe, "r", encoding="utf-8") as f:
            eingabe = json.load(f)
    except (OSError, ValueError) as e:
        print("EINGABE_FEHLER: %s" % e, file=sys.stderr)
        return 1
    try:
        erg = bewerte_energie_bedarf(eingabe)
    except EnergieBedarfError as e:
        print("DOMAIN_FEHLER: %s" % e, file=sys.stderr)
        return 1
    print(json.dumps(erg, sort_keys=True, ensure_ascii=True))
    if erg["bedarf_kwh_tag"]["status"] == "NICHT_GEPRUEFT":
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
