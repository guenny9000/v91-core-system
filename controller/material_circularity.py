"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
MAX-BEST Materialkreislauf-Kern (MATERIAL_CIRCULARITY_V1): ausfuehrbare
Form von docs/V91-MAX-BEST-MATERIAL-CIRCULARITY-V1.md.

Substitution ist KEINE Kreislaufstufe, sondern ein DESIGN-GATE vor
jedem Lebenszyklus (Ex-ante-Materialwahl). Die Kreislaufhierarchie hat
sieben Stufen (VERMEIDEN -> DIREKT_WEITERVERWENDEN -> REPARIEREN ->
WIEDERAUFBEREITEN -> ZWEITNUTZEN_UMWIDMEN -> STOFFLICH_RECYCELN ->
RESTSTOFFE_VERWERTEN_ENTSORGEN).

Zwei Kennzahlen bleiben strikt GETRENNT (INPUT != OUTPUT):
- REZYKLATANTEIL (Input): m_Rezyklat / m_neu im NEUEN Produkt.
- RECYCLINGQUOTE (Output): m_rueckgewonnen / m_Altgeraet am
  LEBENSSENDE. Beide sind je Einzelelement der Stueckliste zu messen.

UNKNOWN-Disziplin wie im MAX-BEST-Rechner: fehlt ein Wert, ist das
Ergebnis NICHT_GEPRUEFT (None) - niemals 0, niemals geraten
(UNBEKANNT != NULL != ERFUNDEN). Wertebereiche sind fail-closed
(DOMAIN != MEINUNG): Verletzungen werfen MaterialInputError, KEIN
stilles Clampen. Rueckgewonnene Massen sind NETTO nach Abzug von
Schlacke-/Prozessverlusten anzugeben (BRUTTO != NETTO).

NO_DUPLICATE: Gesamtnutzen/Risiko/Effizienz rechnet allein
controller/max_best_rechner.py; dieses Modul liefert NUR
Material- und Lebenszyklusmetriken als Eingaben dafuer.
RECHNEN != ENTSCHEIDEN; FORMEL != MESSUNG (Eingaben sind ANGABEN).
Reale Stuecklisten (Wasserrad-Variante D, Vogelsberg) sind
NICHT_GEPRUEFT, bis Betreiber-Messdaten vorliegen.
"""
from __future__ import annotations

import argparse
import json
import math
import sys

NICHT_GEPRUEFT = None

STUFEN = (
    "VERMEIDEN",
    "DIREKT_WEITERVERWENDEN",
    "REPARIEREN",
    "WIEDERAUFBEREITEN",
    "ZWEITNUTZEN_UMWIDMEN",
    "STOFFLICH_RECYCELN",
    "RESTSTOFFE_VERWERTEN_ENTSORGEN",
)


class MaterialInputError(ValueError):
    """Fail-closed Domainverletzung (KEIN stilles Clampen)."""


def _zahl(x, name, minimum=None, maximum=None, strikt_min=False):
    """Validiert eine Zahl fail-closed; None bleibt NICHT_GEPRUEFT."""
    if x is None:
        return None
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise MaterialInputError("%s: keine Zahl (Typ %s)" % (name, type(x).__name__))
    if not math.isfinite(x):
        raise MaterialInputError("%s: nicht endlich (%r)" % (name, x))
    if minimum is not None and (x < minimum if strikt_min else x < minimum):
        raise MaterialInputError("%s: %r verletzt Domain >= %s" % (name, x, minimum))
    if minimum is not None and strikt_min and x == minimum:
        raise MaterialInputError("%s: %r verletzt Domain > %s" % (name, x, minimum))
    if maximum is not None and x > maximum:
        raise MaterialInputError("%s: %r verletzt Domain <= %s" % (name, x, maximum))
    return float(x)


def _quote(zaehler, nenner, name_z, name_n):
    """Quote in Prozent; Nenner 0 oder UNKNOWN => NICHT_GEPRUEFT."""
    z = _zahl(zaehler, name_z, minimum=0)
    n = _zahl(nenner, name_n, minimum=0)
    if z is None or n is None:
        return {"wert": NICHT_GEPRUEFT, "status": "NICHT_GEPRUEFT", "einheit": "%"}
    if n == 0.0:
        return {"wert": NICHT_GEPRUEFT, "status": "NICHT_GEPRUEFT", "einheit": "%"}
    if z > n:
        raise MaterialInputError("%s > %s: %.3f > %.3f" % (name_z, name_n, z, n))
    return {"wert": 100.0 * z / n, "status": "VALID", "einheit": "%"}


def design_gate_substitution(ersetzungsanteil, gleichwertig_nachweis):
    """Design-Gate VOR jedem Lebenszyklus (Substitution ist keine Stufe).

    ersatzanteil: Anteil kritischer/knapper Rohstoffe ersetzt [0,1].
    gleichwertig_nachweis: dokumentierter Nachweis technischer
    Gleichwertigkeit OHNE Problemverlagerung (bool, nicht behauptet).
    Ohne Nachweis: NICHT_GEPRUEFT (NACHWEIS != BEHAUPTUNG).
    """
    a = _zahl(ersetzungsanteil, "ersetzungsanteil", minimum=0, maximum=1)
    if a is None or gleichwertig_nachweis is not True:
        return {"wert": NICHT_GEPRUEFT, "status": "NICHT_GEPRUEFT", "einheit": "%"}
    return {"wert": 100.0 * a, "status": "VALID", "einheit": "%"}


def primaerrohstoff_intensitaet(m_primaer_kg, e_nutz_lebensdauer_kwh):
    """m_Primaer [kg] / E_Nutz,Lebensdauer [kWh]; kg/kWh."""
    m = _zahl(m_primaer_kg, "m_primaer_kg", minimum=0)
    e = _zahl(e_nutz_lebensdauer_kwh, "e_nutz_kwh", minimum=0)
    if m is None or e is None or e == 0.0:
        return {"wert": NICHT_GEPRUEFT, "status": "NICHT_GEPRUEFT", "einheit": "kg/kWh"}
    return {"wert": m / e, "status": "VALID", "einheit": "kg/kWh"}


def wiederverwendungsquote(m_reuse_kg, m_gesamt_kg):
    """(Direkt-Reuse + Repair + Refurb) / Gesamt; %."""
    return _quote(m_reuse_kg, m_gesamt_kg, "m_reuse_kg", "m_gesamt_kg")


def rezyklatanteil_input(m_rezyklat_kg, m_neu_kg):
    """INPUT-Seite: zurueckgewonnenes Material im NEUEN Produkt; %."""
    return _quote(m_rezyklat_kg, m_neu_kg, "m_rezyklat_kg", "m_neu_kg")


def recyclingquote_output(m_rueckgewonnen_kg, m_altgeraet_kg):
    """OUTPUT-Seite: NETTO-Rueckgewinnung am Lebensende; % (Input != Output)."""
    return _quote(m_rueckgewonnen_kg, m_altgeraet_kg,
                  "m_rueckgewonnen_kg", "m_altgeraet_kg")


def reparaturfaehigkeit(austauschzeit_min, sonderwerkzeug_flag):
    """Austauschzeit [min] + Standard-Werkzeugindex (kein Sonderwerkzeug)."""
    t = _zahl(austauschzeit_min, "austauschzeit_min", minimum=0)
    if t is None or sonderwerkzeug_flag is None:
        return {"wert": NICHT_GEPRUEFT, "status": "NICHT_GEPRUEFT", "einheit": "min"}
    return {"wert": t, "status": "VALID", "einheit": "min",
            "sonderwerkzeug": bool(sonderwerkzeug_flag)}


def aufbereitungsaufwand(e_prozess_kwh, m_kg, wasser_l=None):
    """Netto-Prozessaufwand: kWh/kg (+ optional L/kg) ueber alle
    Schmelz-/Chemie-/Transportprozesse."""
    e = _zahl(e_prozess_kwh, "e_prozess_kwh", minimum=0)
    m = _zahl(m_kg, "m_kg", minimum=0)
    w = _zahl(wasser_l, "wasser_l", minimum=0)
    out = {"kwh_pro_kg": {"wert": NICHT_GEPRUEFT, "status": "NICHT_GEPRUEFT"}}
    if e is not None and m is not None and m > 0.0:
        out["kwh_pro_kg"] = {"wert": e / m, "status": "VALID"}
    if w is not None:
        out["wasser_l_pro_kg"] = (
            {"wert": w / m, "status": "VALID"} if m else
            {"wert": NICHT_GEPRUEFT, "status": "NICHT_GEPRUEFT"})
    return out


def lieferketten_konzentration(laenderanteile):
    """Max. Laenderanteil von Abbau ODER Raffination [%]; Klumpenrisiko.
    Herkunftsnachweis bis zur Rohstoffgewinnung bleibt Pflicht des
    Betreibers (ANALYSE != HERKUNFTSNACHWEIS)."""
    if not laenderanteile:
        return {"wert": NICHT_GEPRUEFT, "status": "NICHT_GEPRUEFT", "einheit": "%"}
    werte = []
    for i, a in enumerate(laenderanteile):
        werte.append(_zahl(a, "laenderanteile[%d]" % i, minimum=0, maximum=1))
    if any(w is None for w in werte):
        return {"wert": NICHT_GEPRUEFT, "status": "NICHT_GEPRUEFT", "einheit": "%"}
    return {"wert": 100.0 * max(werte), "status": "VALID", "einheit": "%"}


def netto_lebensdauerleistung(vollzyklen, kapazitaet_kwh, eta_rt,
                               soh_start=1.0, soh_ende=None):
    """Tatsaechlich abgegebene Nutzenergie ueber die Lebensdauer [kWh].

    Lineare Degradationsannahme zwischen soh_start und soh_ende
    (ANNAHME != MESSUNG; echte SoH-Kurven ersetzen sie, wenn gemessen):
        E_Nutz = vollzyklen * kapazitaet * eta_rt * (soh_start+soh_ende)/2
    eta_rt: Round-Trip-Effizienz (0,1]. Nennleistung != Lebensdauerleistung.
    """
    z = _zahl(vollzyklen, "vollzyklen", minimum=0)
    c = _zahl(kapazitaet_kwh, "kapazitaet_kwh", minimum=0)
    eta = _zahl(eta_rt, "eta_rt", minimum=0, maximum=1, strikt_min=True)
    s0 = _zahl(soh_start, "soh_start", minimum=0, maximum=1)
    s1 = _zahl(soh_ende, "soh_ende", minimum=0, maximum=1)
    if soh_ende is not None and s0 is not None and s1 is not None and s1 > s0:
        raise MaterialInputError("soh_ende > soh_start: Degradation unmoeglich")
    if any(v is None for v in (z, c, eta, s0)) or (soh_ende is not None and s1 is None):
        return {"wert": NICHT_GEPRUEFT, "status": "NICHT_GEPRUEFT", "einheit": "kWh"}
    if z == 0.0 or c == 0.0:
        return {"wert": 0.0, "status": "VALID", "einheit": "kWh"}
    s1_eff = s1 if soh_ende is not None else s0
    e = z * c * eta * (s0 + s1_eff) / 2.0
    return {"wert": e, "status": "VALID", "einheit": "kWh"}


def bewerte_materialkreislauf(d):
    """Bewertet EINEN Materialkreislauf-Datensatz (Schema in der Doku).

    Alle Metriken werden ausgewertet; UNKNOWN propagiert je Metrik,
    nie auf 0 gesetzt. Reale Werte liefert der Betreiber.
    """
    if not isinstance(d, dict):
        raise MaterialInputError("Datensatz: dict erwartet")
    e_nutz = d.get("e_nutz_lebensdauer_kwh")
    if e_nutz is None:
        z, c, eta = (d.get("vollzyklen"), d.get("kapazitaet_kwh"), d.get("eta_rt"))
        if all(v is not None for v in (z, c, eta)):
            e_nutz = netto_lebensdauerleistung(z, c, eta, d.get("soh_start", 1.0),
                                               d.get("soh_ende"))["wert"]
    return {
        "design_gate_substitution": design_gate_substitution(
            d.get("ersetzungsanteil"), d.get("gleichwertig_nachweis")),
        "primaerrohstoff_intensitaet": primaerrohstoff_intensitaet(
            d.get("m_primaer_kg"), e_nutz),
        "wiederverwendungsquote": wiederverwendungsquote(
            d.get("m_reuse_kg"), d.get("m_gesamt_kg")),
        "rezyklatanteil_input": rezyklatanteil_input(
            d.get("m_rezyklat_kg"), d.get("m_neu_kg")),
        "recyclingquote_output": recyclingquote_output(
            d.get("m_rueckgewonnen_kg"), d.get("m_altgeraet_kg")),
        "reparaturfaehigkeit": reparaturfaehigkeit(
            d.get("austauschzeit_min"), d.get("sonderwerkzeug_flag")),
        "aufbereitungsaufwand": aufbereitungsaufwand(
            d.get("e_prozess_kwh"), d.get("m_kg"), d.get("wasser_l")),
        "lieferketten_konzentration": lieferketten_konzentration(
            d.get("laenderanteile")),
    }


def vergleiche_varianten(variante_a, variante_b):
    """Metrik-fuer-Metrik-Vergleich zweier Datensaetze.

    Delta = wert_b - wert_a; ist eine Seite NICHT_GEPRUEFT, ist das
    Delta NICHT_GEPRUEFT (UNKNOWN propagiert, kein 0-Ersatz).
    """
    ma, mb = bewerte_materialkreislauf(variante_a), bewerte_materialkreislauf(variante_b)
    out = {}
    for k in ma:
        wa, wb = ma[k], mb[k]
        if isinstance(wa, dict) and isinstance(wb, dict):
            va, vb = wa.get("wert"), wb.get("wert")
            if va is None or vb is None:
                out[k] = {"delta": NICHT_GEPRUEFT, "status": "NICHT_GEPRUEFT"}
            else:
                out[k] = {"delta": vb - va, "status": "VALID",
                          "a": va, "b": vb}
        else:
            out[k] = {"status": "NICHT_GEPRUEFT"}
    return {"metriken_a": ma, "metriken_b": mb, "delta": out}


def _self_check():
    """Mechanismus-Selbstpruefung mit FIXTURE (KEINE Datenfiktion:
    reale Stuecklisten bleiben NICHT_GEPRUEFT)."""
    fixture = {"m_primaer_kg": 100.0, "m_neu_kg": 120.0, "m_rezyklat_kg": 30.0,
               "m_gesamt_kg": 120.0, "m_reuse_kg": 24.0, "m_rueckgewonnen_kg": 60.0,
               "m_altgeraet_kg": 100.0, "vollzyklen": 3000, "kapazitaet_kwh": 10.0,
               "eta_rt": 0.9, "soh_start": 1.0, "soh_ende": 0.8,
               "ersetzungsanteil": 0.5, "gleichwertig_nachweis": True,
               "austauschzeit_min": 30, "sonderwerkzeug_flag": False,
               "e_prozess_kwh": 200.0, "m_kg": 120.0,
               "laenderanteile": [0.4, 0.3, 0.3]}
    e_nutz = netto_lebensdauerleistung(3000, 10.0, 0.9, 1.0, 0.8)["wert"]
    ok = abs(e_nutz - 24300.0) < 1e-9
    ergebnis = bewerte_materialkreislauf(fixture)
    ok = ok and abs(ergebnis["rezyklatanteil_input"]["wert"] - 25.0) < 1e-9
    ok = ok and abs(ergebnis["recyclingquote_output"]["wert"] - 60.0) < 1e-9
    leer = bewerte_materialkreislauf({})
    ok = ok and all(m["wert"] is NICHT_GEPRUEFT for m in leer.values()
                   if isinstance(m, dict) and "wert" in m)
    return {"mechanismus": "getestet" if ok else "FEHLER",
            "reale_stuecklisten": "NICHT_GEPRUEFT"}


def main(argv=None):
    p = argparse.ArgumentParser(description="MAX-BEST Materialkreislauf-Kern V1")
    p.add_argument("--eingabe", help="JSON-Datensatz (Objekt oder Liste)")
    p.add_argument("--vergleich", nargs=2, metavar=("A", "B"),
                   help="zwei JSON-Dateien: Variantenvergleich")
    p.add_argument("--self-check", action="store_true")
    args = p.parse_args(argv)
    if args.self_check:
        print(json.dumps(_self_check(), ensure_ascii=True, sort_keys=True))
        return 0
    if args.vergleich:
        daten = []
        for pfad in args.vergleich:
            with open(pfad, "r", encoding="utf-8") as f:
                daten.append(json.load(f))
        print(json.dumps(vergleiche_varianten(daten[0], daten[1]),
                         ensure_ascii=True, sort_keys=True))
        return 0
    if args.eingabe:
        with open(args.eingabe, "r", encoding="utf-8") as f:
            datensatz = json.load(f)
        print(json.dumps(bewerte_materialkreislauf(datensatz),
                         ensure_ascii=True, sort_keys=True))
        return 0
    p.print_usage(sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
