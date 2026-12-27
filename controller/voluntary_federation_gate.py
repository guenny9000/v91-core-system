"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Voluntary-Federation-Gate (Issue #276, Faehigkeit 8: Voluntary federation).
Nur-lesendes Pruef-Gate fuer Foederations-Ansprueche zwischen V91-Knoten.
Das Gate bewertet NUR den formalen Pruefstand eines Antrags; es erteilt
KEINE Autorisierung, greift NICHT in fremde Systeme ein, aendert KEINE
Ressourcen, Schluessel oder Richtlinien und schaltet NICHTS
(GATE != ENTSCHEIDUNG != AUTORISIERUNG != DURCHFUEHRUNG).

Verbindliche Regeln (Issue #276 F8 + harte Invarianten):
- Jeder Knoten behaelt die lokale Kontrolle ueber seine Ressourcen,
  Schluessel, Richtlinien und Teilnahme (Node autonomy). Peer-Kooperation
  ist OPT-IN und kann NIEMALS stillschweigend Autoritaet ueber einen
  anderen Knoten verleihen: fremde_autoritaet=True -> VERWEIGERT.
- Eine Aenderung fremder Knoten-Ressourcen/-Richtlinien ohne BELEGTE
  explizite Autorisierung des Zielknotens ist unzulaessig
  (REQUEST != AUTHORIZATION; criterion 5: one node cannot alter another
  node's resources or policy without explicit authorization).
- Fehlende/NICHT_GEPRUEFT Angaben -> NICHT_GEPRUEFT mit benannter Liste
  (UNKNOWN != PASS, KEIN 0-Ersatz, KEINE_IMPUTATION).
- Reiner Pruefstand: auch BESTANDEN ist KEINE Ausfuehrungsfreigabe;
  reale Eingriffe bleiben allowlist-pflichtig je Aktion
  (PRUEFBARKEIT != ZUGRIFF).

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/menschenrechte_due_process_gate.py (F7),
  controller/safe_response_gate.py (F6), controller/verschwendung_inventar.py
  (F5), controller/einfluss_transparenz_gate.py (F4),
  controller/evidenz_integritaet_record.py (F3),
  controller/legacy_lifecycle_gate.py (F2) und
  controller/technologie_inventar.py (#873) bleiben alleinverbindlich;
  dieses Modul prueft nur die F8-Invarianten freiwilliger Foederation.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

SCHEMA = "v91.voluntary_federation_gate.v1"

EVIDENZ_STATUSSE = frozenset({"BELEGT", "UNBELEGT", "NICHT_GEPRUEFT"})

RESSOURCEN_BEREICHE = frozenset({
    "RESSOURCEN",
    "SCHLUESSEL",
    "RICHTLINIEN",
    "TEILNAHME",
    "DATENFLUESSE",
    "PROTOKOLLE",
})

ENTSCHEIDUNGEN = frozenset({
    "BESTANDEN",
    "WEITERLEITEN_AN_MENSCH",
    "VERWEIGERT",
    "NICHT_GEPRUEFT",
})

ANTRAG_PFLICHTFELDER = frozenset({
    "id",
    "antragsteller_node",
    "ziel_node",
    "ressource_bereich",
    "opt_in_nachweis",
    "autorisierung",
    "lokale_kontrolle_bleibt",
    "participation_freiwillig",
    "reversibel",
    "evidenz_status",
})

ANTRAG_ERLAUBTE_FELDER = frozenset(
    set(ANTRAG_PFLICHTFELDER)
    | {
        "fremde_autoritaet",
        "begruendung",
        "kontext",
    }
)

_STATUSFELDER = (
    "opt_in_nachweis",
    "autorisierung",
    "evidenz_status",
)


class AntragFehler(ValueError):
    """Fail-closed Signal fuer ungueltige Foederations-Antraege."""


def _pruefe_status(feld: str, wert: Any, index: int) -> None:
    if wert not in EVIDENZ_STATUSSE:
        raise AntragFehler(
            "ANTRAG_%s_UNGUELTIG index=%d status=%s"
            % (feld.upper(), index, wert)
        )


def _pruefe_node(feld: str, wert: Any, index: int) -> None:
    if not isinstance(wert, str) or not wert.strip():
        raise AntragFehler(
            "ANTRAG_%s_UNGUELTIG index=%d" % (feld.upper(), index)
        )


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
    _pruefe_node("id", antrag["id"], index)
    _pruefe_node("antragsteller_node", antrag["antragsteller_node"], index)
    _pruefe_node("ziel_node", antrag["ziel_node"], index)
    bereich = antrag["ressource_bereich"]
    if (
        not isinstance(bereich, list)
        or not bereich
        or not all(isinstance(b, str) for b in bereich)
        or len(set(bereich)) != len(bereich)
        or not set(bereich) <= set(RESSOURCEN_BEREICHE)
    ):
        raise AntragFehler(
            "ANTRAG_RESSOURCE_BEREICH_UNGUELTIG index=%d bereich=%s"
            % (index, bereich)
        )
    for feld in ("lokale_kontrolle_bleibt", "participation_freiwillig", "reversibel"):
        if not isinstance(antrag[feld], bool):
            raise AntragFehler(
                "ANTRAG_%s_KEIN_BOOLEAN index=%d" % (feld.upper(), index)
            )
    for feld in _STATUSFELDER:
        _pruefe_status(feld, antrag[feld], index)
    if "fremde_autoritaet" in antrag and not isinstance(
        antrag["fremde_autoritaet"], bool
    ):
        raise AntragFehler("FREMDE_AUTORITAET_KEIN_BOOLEAN index=%d" % index)
    unbekannt = sorted(set(antrag) - ANTRAG_ERLAUBTE_FELDER)
    if unbekannt:
        raise AntragFehler(
            "ANTRAG_UNBEKANNTES_FELD index=%d felder=%s"
            % (index, ",".join(unbekannt))
        )
    return antrag


def bewerte_antrag(antrag: dict) -> dict:
    """Bewertet EINEN validierten Antrag; reiner Pruefstand."""
    if antrag.get("fremde_autoritaet") is True:
        return {
            "id": antrag["id"],
            "entscheidung": "VERWEIGERT",
            "grund": "HARD_CONSTRAINT: fremde_autoritaet=True - Peer-"
            "Kooperation kann NIEMALS Autoritaet ueber einen anderen "
            "Knoten verleihen (node autonomy, opt-in only)",
            "fehlende_nachweise": [],
        }
    nicht_geprueft = [f for f in _STATUSFELDER if antrag[f] == "NICHT_GEPRUEFT"]
    if nicht_geprueft:
        return {
            "id": antrag["id"],
            "entscheidung": "NICHT_GEPRUEFT",
            "grund": "UNKNOWN != PASS: folgende Nachweise NICHT_GEPRUEFT",
            "fehlende_nachweise": sorted(nicht_geprueft),
        }
    unbelegt = [f for f in _STATUSFELDER if antrag[f] == "UNBELEGT"]
    if antrag["lokale_kontrolle_bleibt"] is not True:
        unbelegt.append("lokale_kontrolle_bleibt")
    if antrag["participation_freiwillig"] is not True:
        unbelegt.append("participation_freiwillig")
    if antrag["reversibel"] is not True:
        unbelegt.append("reversibel")
    if unbelegt:
        return {
            "id": antrag["id"],
            "entscheidung": "WEITERLEITEN_AN_MENSCH",
            "grund": "Aenderung fremder Knoten-Ressourcen/-Richtlinien "
            "ohne vollstaendige BELEGTE Nachweise (opt-in, explizite "
            "Autorisierung, lokale Kontrolle, Freiwilligkeit, "
            "Reversibilitaet) -> menschliche Entscheidung erforderlich "
            "(REQUEST != AUTHORIZATION)",
            "fehlende_nachweise": sorted(set(unbelegt)),
        }
    return {
        "id": antrag["id"],
        "entscheidung": "BESTANDEN",
        "grund": "alle Pflichtnachweise BELEGT, lokale Kontrolle bleibt "
        "beim Zielknoten; reiner PRUEFSTAND, keine Ausfuehrungsfreigabe "
        "(reale Eingriffe bleiben allowlist-pflichtig je Aktion)",
        "fehlende_nachweise": [],
    }


def bewerte_antraege(antraege: Any) -> dict:
    """Bewertet eine Liste von Antraegen fail-closed."""
    if not isinstance(antraege, list) or not antraege:
        raise AntragFehler("ANTRAEGE_KEINE_NICHTLEERE_LISTE")
    ergebnisse = []
    for index, antrag in enumerate(antraege):
        ergebnisse.append(bewerte_antrag(_validiere_antrag(antrag, index)))
    return {
        "schema": SCHEMA,
        "anzahl": len(ergebnisse),
        "ergebnisse": ergebnisse,
    }


def _lade_antraege(pfad: pathlib.Path) -> Any:
    try:
        roh = pfad.read_text(encoding="utf-8")
    except OSError as exc:
        raise AntragFehler("ANTRAEGE_DATEI_NICHT_LESBAR: %s" % exc)
    try:
        return json.loads(roh)
    except json.JSONDecodeError as exc:
        raise AntragFehler("ANTRAEGE_JSON_UNGUELTIG: %s" % exc)


def self_check() -> dict:
    """Interne Sanity-Pruefung ohne externe Datei (CI-geeignet)."""
    voll = {
        "id": "sc-1",
        "antragsteller_node": "node-a",
        "ziel_node": "node-b",
        "ressource_bereich": ["DATENFLUESSE"],
        "opt_in_nachweis": "BELEGT",
        "autorisierung": "BELEGT",
        "lokale_kontrolle_bleibt": True,
        "participation_freiwillig": True,
        "reversibel": True,
        "evidenz_status": "BELEGT",
    }
    best = bewerte_antrag(_validiere_antrag(dict(voll), 0))
    assert best["entscheidung"] == "BESTANDEN", best
    fremd = dict(voll, id="sc-2", fremde_autoritaet=True)
    ver = bewerte_antrag(_validiere_antrag(fremd, 0))
    assert ver["entscheidung"] == "VERWEIGERT", ver
    ohne_opt_in = dict(voll, id="sc-3", opt_in_nachweis="UNBELEGT")
    weiter = bewerte_antrag(_validiere_antrag(ohne_opt_in, 0))
    assert weiter["entscheidung"] == "WEITERLEITEN_AN_MENSCH", weiter
    assert "opt_in_nachweis" in weiter["fehlende_nachweise"], weiter
    ohne_kontrolle = dict(voll, id="sc-4", lokale_kontrolle_bleibt=False)
    wk = bewerte_antrag(_validiere_antrag(ohne_kontrolle, 0))
    assert wk["entscheidung"] == "WEITERLEITEN_AN_MENSCH", wk
    assert "lokale_kontrolle_bleibt" in wk["fehlende_nachweise"], wk
    ungeprueft = dict(voll, id="sc-5", autorisierung="NICHT_GEPRUEFT")
    ng = bewerte_antrag(_validiere_antrag(ungeprueft, 0))
    assert ng["entscheidung"] == "NICHT_GEPRUEFT", ng
    assert ng["fehlende_nachweise"] == ["autorisierung"], ng
    try:
        _validiere_antrag({"id": "x"}, 0)
    except AntragFehler:
        pass
    else:
        raise AssertionError("Pflichtfeld-Pruefung greift nicht")
    return {
        "schema": SCHEMA,
        "self_check": "PASS",
        "echte_messung": "NICHT_GEPRUEFT",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Voluntary-Federation-Gate (nur-lesend, fail-closed)"
    )
    parser.add_argument("--antraege", type=pathlib.Path, default=None,
                        help="JSON-Datei mit Liste von Antraegen")
    parser.add_argument("--self-check", action="store_true",
                        help="interne Sanity-Pruefung, keine Datei noetig")
    args = parser.parse_args(argv)
    if args.self_check:
        print(json.dumps(self_check(), ensure_ascii=False, indent=2))
        return 0
    if args.antraege is None:
        parser.error("--antraege oder --self-check erforderlich")
        return 2
    try:
        bericht = bewerte_antraege(_lade_antraege(args.antraege))
    except AntragFehler as exc:
        print("ANTRAGFEHLER: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(bericht, ensure_ascii=False, indent=2))
    if any(e["entscheidung"] == "NICHT_GEPRUEFT" for e in bericht["ergebnisse"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
