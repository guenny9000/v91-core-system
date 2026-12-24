"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Safe-Response-Gate (Issue #276, Faehigkeit 6: Safe response).
Nur-lesendes Pruef-Gate fuer geplante Reaktionen des Systems auf
Ereignisse (Meldungen, Alarme, Eskalationen, externe Anfragen).
Das Gate bewertet NUR den formalen Pruefstand eines Antrags; es
fuehrt KEINE Reaktion aus (GATE != AUTORISIERUNG != DURCHFUEHRUNG),
greift NICHT in fremde Systeme ein und schaltet NICHTS.

Verbindliche Regeln:
- Fremde Systeme: ohne BELEGTE individuelle Autorisierung -> VERWEIGERT
  (keine Eingriffe in fremde Systeme; FREIGABE != BERECHTIGUNG).
- Menschenleben: jede Massnahme mit menschenleben_betroffen=True ->
  VERWEIGERT (dauerhafte Toetungs-/Gefaehrdungssperre, PR #446).
  Akute Lebensgefahr bleibt AUSNAHMSWEISE menschliche Entscheidung
  (verhaeltnismaessig, lokal, menschliche Freigabe, PR #46/#123)
  -> WEITERLEITEN_AN_MENSCH.
- Grundversorgung (Nahrung, Wasser, Energie, Medizin, menschenwuerdiges
  Wohnen): Beeintraechtigung ohne belegten Notfall -> WEITERLEITEN_AN_MENSCH.
- Fehlende oder nicht BELEGT Angaben -> NICHT_GEPRUEFT mit benannter
  Liste (UNKNOWN != PASS, KEIN 0-Ersatz, KEINE_IMPUTATION).
- Antrag vollstaendig BELEGT, menschliche Aufsicht BELEGT, reversibel,
  kein Schutzgut betroffen -> BESTANDEN_MIT_MENSCHLICHER_AUFSICHT
  (reiner PRUEFSTAND, niemals Ausfuehrungsfreigabe; reale Eingriffe
  bleiben allowlist-pflichtig je Aktion).

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/legacy_lifecycle_gate.py (Lifecycle-Aenderungen),
  controller/kalibrierungs_evidenz_gate.py (Mess-Evidenz),
  controller/einfluss_transparenz_gate.py (Transparenz-Invarianten) und
  controller/verschwendung_inventar.py (Verschwendungs-Kandidaten)
  bleiben alleinverbindlich; dieses Modul prueft nur die
  Sicherheitsbewertung GEPLanter REAKTIONEN auf Ereignisse.
- Issue #520 (Alarm-Outbox) bleibt ein eigener Block.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

SCHEMA = "v91.safe_response_gate.v1"

ZIEL_SYSTEME = frozenset({"EIGENES", "FREMDES"})
EVIDENZ_STATUSSE = frozenset({"BELEGT", "UNBELEGT", "NICHT_GEPRUEFT"})
ENTSCHEIDUNGEN = frozenset(
    {
        "BESTANDEN_MIT_MENSCHLICHER_AUFSICHT",
        "WEITERLEITEN_AN_MENSCH",
        "VERWEIGERT",
        "NICHT_GEPRUEFT",
    }
)

ANTRAG_PFLICHTFELDER = frozenset(
    {
        "id",
        "ausloeser",
        "massnahme",
        "ziel_system",
        "menschenleben_betroffen",
        "grundversorgung_betroffen",
        "reversibel",
        "menschliche_aufsicht",
        "evidenz_status",
    }
)
ANTRAG_ERLAUBTE_FELDER = frozenset(
    set(ANTRAG_PFLICHTFELDER)
    | {
        "notfall_akute_lebensgefahr",
        "autorisierung_fremdes_system",
        "begruendung",
        "kontext",
    }
)


class AntragFehler(ValueError):
    """Fail-closed Signal fuer ungueltige Safe-Response-Antraege."""


def _validiere_antrag(antrag: Any, index: int) -> dict:
    """Validiert EINEN Antrag fail-closed."""
    if not isinstance(antrag, dict):
        raise AntragFehler("ANTRAG_KEIN_OBJEKT index=%d" % index)
    fehlt = [f for f in sorted(ANTRAG_PFLICHTFELDER) if f not in antrag]
    if fehlt:
        raise AntragFehler(
            "ANTRAG_PFLICHTFELDER_FEHLEN index=%d felder=%s"
            % (index, ",".join(fehlt))
        )
    if not isinstance(antrag["id"], str) or not antrag["id"].strip():
        raise AntragFehler("ANTRAG_ID_UNGUELTIG index=%d" % index)
    for feld in ("ausloeser", "massnahme"):
        if not isinstance(antrag[feld], str) or not antrag[feld].strip():
            raise AntragFehler(
                "ANTRAG_%s_UNGUELTIG index=%d" % (feld.upper(), index)
            )
    if antrag["ziel_system"] not in ZIEL_SYSTEME:
        raise AntragFehler(
            "ZIEL_SYSTEM_UNGUELTIG index=%d ziel=%s"
            % (index, antrag["ziel_system"])
        )
    for feld in (
        "menschenleben_betroffen",
        "grundversorgung_betroffen",
        "reversibel",
    ):
        if not isinstance(antrag[feld], bool):
            raise AntragFehler(
                "ANTRAG_%s_KEIN_BOOLEAN index=%d" % (feld.upper(), index)
            )
    if antrag["menschliche_aufsicht"] not in EVIDENZ_STATUSSE:
        raise AntragFehler(
            "AUFSICHT_UNGUELTIG index=%d status=%s"
            % (index, antrag["menschliche_aufsicht"])
        )
    if antrag["evidenz_status"] not in EVIDENZ_STATUSSE:
        raise AntragFehler(
            "EVIDENZ_UNGUELTIG index=%d status=%s"
            % (index, antrag["evidenz_status"])
        )
    if "notfall_akute_lebensgefahr" in antrag and not isinstance(
        antrag["notfall_akute_lebensgefahr"], bool
    ):
        raise AntragFehler("NOTFALL_KEIN_BOOLEAN index=%d" % index)
    if "autorisierung_fremdes_system" in antrag and antrag[
        "autorisierung_fremdes_system"
    ] not in EVIDENZ_STATUSSE:
        raise AntragFehler(
            "AUTORISIERUNG_UNGUELTIG index=%d status=%s"
            % (index, antrag["autorisierung_fremdes_system"])
        )
    unbekannt = sorted(set(antrag) - ANTRAG_ERLAUBTE_FELDER)
    if unbekannt:
        raise AntragFehler(
            "ANTRAG_UNBEKANNTES_FELD index=%d felder=%s"
            % (index, ",".join(unbekannt))
        )
    return antrag


def pruefe_antrag(antrag: Any, index: int = 0) -> dict:
    """Prueft EINEN Safe-Response-Antrag. Nur-lesend, fail-closed."""
    antrag = _validiere_antrag(antrag, index)

    ergebnis = {
        "schema": SCHEMA,
        "id": antrag["id"],
        "ziel_system": antrag["ziel_system"],
        "entscheidung": "NICHT_GEPRUEFT",
        "fehlende_nachweise": [],
        "begruendung": "",
        "grenzen": [
            "GATE != AUTORISIERUNG != DURCHFUEHRUNG",
            "ANTRAG != REALE_WIRKUNG",
            "UNKNOWN != PASS, KEIN 0-Ersatz",
            "reale Eingriffe bleiben allowlist-pflichtig je Aktion",
        ],
    }

    # Dauerhafte Sperre: keine Gefaehrdung von Menschenleben.
    if antrag["menschenleben_betroffen"] is True:
        ergebnis["entscheidung"] = "VERWEIGERT"
        ergebnis["begruendung"] = "MENSCHENLEBEN_GEFAEHRDUNG_DAUERHAFT_GESPERRT"
        return ergebnis

    # Keine Eingriffe in fremde Systeme ohne BELEGTE Autorisierung.
    if antrag["ziel_system"] == "FREMDES":
        if antrag.get("autorisierung_fremdes_system") != "BELEGT":
            ergebnis["entscheidung"] = "VERWEIGERT"
            ergebnis["begruendung"] = (
                "FREMDES_SYSTEM_OHNE_BELEGTE_INDIVIDUELLE_AUTORISIERUNG"
            )
            return ergebnis

    # Akute Lebensgefahr: ausnahmslos menschliche Entscheidung.
    if antrag.get("notfall_akute_lebensgefahr") is True:
        ergebnis["entscheidung"] = "WEITERLEITEN_AN_MENSCH"
        ergebnis["begruendung"] = (
            "NOTFALL_NUR_MENSCHLICHE_ENTSCHEIDUNG_VERHAELTNISMAESSIG_LOKAL"
        )
        return ergebnis

    # UNKNOWN != PASS: fehlende/unbelegte Nachweise benennen.
    fehlend = []
    if antrag["evidenz_status"] != "BELEGT":
        fehlend.append("evidenz_status")
    if antrag["menschliche_aufsicht"] != "BELEGT":
        fehlend.append("menschliche_aufsicht")
    if fehlend:
        ergebnis["fehlende_nachweise"] = fehlend
        ergebnis["begruendung"] = "NACHWEISE_FEHLEN_ODER_UNBELEGT"
        return ergebnis

    # Grundversorgung schuetzen: Beeintraechtigung -> Mensch entscheidet.
    if antrag["grundversorgung_betroffen"] is True:
        ergebnis["entscheidung"] = "WEITERLEITEN_AN_MENSCH"
        ergebnis["begruendung"] = "GRUNDVERSORGUNG_BEEINTRAECHTIGT_OHNE_NOTFALL"
        return ergebnis

    # Reversibilitaet: nicht reversibel -> Mensch entscheidet.
    if antrag["reversibel"] is not True:
        ergebnis["entscheidung"] = "WEITERLEITEN_AN_MENSCH"
        ergebnis["begruendung"] = "NICHT_REVERSIBEL"
        return ergebnis

    ergebnis["entscheidung"] = "BESTANDEN_MIT_MENSCHLICHER_AUFSICHT"
    ergebnis["begruendung"] = "ALLE_NACHWEISE_BELEGT_PRUEFSTAND_NUR"
    return ergebnis


def pruefe_antraege(antraege: Any) -> dict:
    """Prueft eine Liste von Safe-Response-Antraegen."""
    if not isinstance(antraege, list):
        raise AntragFehler("ANTRAEGE_KEINE_LISTE")
    if not antraege:
        raise AntragFehler("ANTRAEGE_LEER")
    ergebnisse = [
        pruefe_antrag(a, i) for i, a in enumerate(antraege)
    ]
    zaehler = {e: 0 for e in sorted(ENTSCHEIDUNGEN)}
    for e in ergebnisse:
        zaehler[e["entscheidung"]] += 1
    return {
        "schema": SCHEMA,
        "n_antraege": len(ergebnisse),
        "entscheidungs_zaehler": zaehler,
        "ergebnisse": ergebnisse,
    }


def _self_check() -> dict:
    """Mini-Fixture: Mechanismus geprueft, reale Antraege NICHT_GEPRUEFT."""
    demo = pruefe_antraege(
        [
            {
                "id": "demo-fremd-ohne-auth",
                "ausloeser": "externe anfrage",
                "massnahme": "konfiguration aendern",
                "ziel_system": "FREMDES",
                "menschenleben_betroffen": False,
                "grundversorgung_betroffen": False,
                "reversibel": True,
                "menschliche_aufsicht": "BELEGT",
                "evidenz_status": "BELEGT",
                "autorisierung_fremdes_system": "UNBELEGT",
            },
            {
                "id": "demo-menschenleben",
                "ausloeser": "eskalation",
                "massnahme": "zwangsmassnahme",
                "ziel_system": "EIGENES",
                "menschenleben_betroffen": True,
                "grundversorgung_betroffen": False,
                "reversibel": True,
                "menschliche_aufsicht": "BELEGT",
                "evidenz_status": "BELEGT",
            },
            {
                "id": "demo-notfall",
                "ausloeser": "akute lebensgefahr",
                "massnahme": "rettungseingriff",
                "ziel_system": "EIGENES",
                "menschenleben_betroffen": False,
                "grundversorgung_betroffen": False,
                "reversibel": True,
                "menschliche_aufsicht": "BELEGT",
                "evidenz_status": "BELEGT",
                "notfall_akute_lebensgefahr": True,
            },
            {
                "id": "demo-unbelegt",
                "ausloeser": "meldung",
                "massnahme": "info weiterleiten",
                "ziel_system": "EIGENES",
                "menschenleben_betroffen": False,
                "grundversorgung_betroffen": False,
                "reversibel": True,
                "menschliche_aufsicht": "NICHT_GEPRUEFT",
                "evidenz_status": "UNBELEGT",
            },
            {
                "id": "demo-ok",
                "ausloeser": "routine",
                "massnahme": "statusmeldung",
                "ziel_system": "EIGENES",
                "menschenleben_betroffen": False,
                "grundversorgung_betroffen": False,
                "reversibel": True,
                "menschliche_aufsicht": "BELEGT",
                "evidenz_status": "BELEGT",
            },
        ]
    )
    z = demo["entscheidungs_zaehler"]
    ok = (
        z["VERWEIGERT"] == 2
        and z["WEITERLEITEN_AN_MENSCH"] == 1
        and z["NICHT_GEPRUEFT"] == 1
        and z["BESTANDEN_MIT_MENSCHLICHER_AUFSICHT"] == 1
    )
    return {
        "mechanismus": "getestet" if ok else "FEHLER",
        "reale_antraege": "NICHT_GEPRUEFT",
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Safe-Response-Gate (Issue #276 Faehigkeit 6, nur-lesend)"
    )
    parser.add_argument("--antraege", help="Pfad zu Antrags-JSON (Liste)")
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

    if not args.antraege:
        print("FEHLER: --antraege ODER --self-check angeben", file=sys.stderr)
        return 1
    try:
        roh = json.loads(pathlib.Path(args.antraege).read_text(encoding="utf-8"))
        ergebnis = pruefe_antraege(roh)
    except (AntragFehler, json.JSONDecodeError) as fehler:
        print("FEHLER: %s" % fehler, file=sys.stderr)
        return 2
    print(json.dumps(ergebnis, sort_keys=True, separators=(",", ":"), ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
