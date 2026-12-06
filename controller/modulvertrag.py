"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Modulvertrag-Registry fuer Issue #526 (pruefbare Modulvertraege
Energie / digitale Operationen / Kreislaufressourcen). Diese Datei
legt KEINE zweite Vertrags- oder Ledger-Schnittstelle an
(NO_DUPLICATE): sie verifiziert Vertragsdateien gegen die KANON-
Bausteine controller/uas_record.py (Schema 113.0.0, Referenz-Pruefung)
und controller/evidence_report.py (Item-Validierung, REUSE der
bestehenden Funktion _validate_item).

Prinzipien (fail-closed):
- VERTRAG == BEKRICKTERT VERWEIS != ZWEITE WAHRHEIT: der Loader
  prueft nur, dass ein Modulvertrag auf UAS 113.0.0 REFERENZIERT;
  echte UAS-Records werden allein durch controller/uas_record.py
  (batch_report/validate_record) geprueft.
- CLAIM != EVIDENCE: Items mit Status BELEGT brauchen eine gueltige
  Evidenz-Referenz (URL/DOI/SHA-256/Pfad/ledger_id), sonst
  Verweigerung. UNKNOWN != PASS.
- Ohne Sensor-/Betreiberdaten bleibt die Messgroesse NICHT_GEPRUEFT
  oder NICHT_VERFUEGBAR; ein Zahlenfeld wird dann ABGELEHNT
  (KEINE_FIKTIVEN_NACHWEISE, keine synthetischen Werte als Realitaet).
- Aktionen (Lastanpassung, Umschaltung, Abschaltung) sind
  BETREIBER_AUTORISIERT und getrennt vom Mess-/Bewertungsmodul
  (KLASSIFIKATION != EINGRIFF, Allowlist-Pflicht je Aktion).
- Der CLI-Pfad ist NUR LESSEND (--check), veraendert keine Dateien.
- Register-Haertung (Vorbild IKR #743): pruefe_register erzwingt
  vertrag_id-Eindeutigkeit ueber ALLE Vertragsdateien eines
  Verzeichnisses (fail-closed) und meldet die Modul-Abdeckung
  (ENERGIE/DIGITAL/KREISLAUF) ehrlich; fehlende Module sind
  NICHT_GEFUNDEN, kein Fehler, keine Erfindung.
"""
from __future__ import annotations

import json
import pathlib
import sys
from typing import Any, Dict, List, Tuple

# REUSE statt Zweitbau: Item-Pruefung und Status-Katalog kommen aus
# dem kanonischen Evidenz-Austauschformat (PR #135).
from controller.evidence_report import VALID_STATUSES, _validate_item

SCHEMA_VERSION = "v91.modulvertrag.v1"

# Arbeitsauftraege aus Issue #526 (Energie / Digital / Kreislauf).
ALLOWED_MODULE = ("ENERGIE", "DIGITAL", "KREISLAUF")

# Kanonischer Aktions-/Uebergabevertrag: 113.0.0 enthaelt Herkunfts-,
# Autorisierungs-, Risiko-, Rollback- und Lebensschutzfelder.
UAS_SCHEMA_REF_REQUIRED = "113.0.0"

ALLOWED_QUELLE_STATUS = ("VERFUEGBAR", "NICHT_VERFUEGBAR")
ALLOWED_MESS_STATUS = ("VERFUEGBAR", "NICHT_VERFUEGBAR", "NICHT_GEPRUEFT")

_REQUIRED_TOP = (
    "schema_version",
    "vertrag_id",
    "modul",
    "ziel",
    "messgroessen",
    "kennzahl",
    "aktionen",
    "uas_record",
    "items",
)
_ALLOWED_TOP = frozenset(_REQUIRED_TOP) | {"bekannte_grenzen"}

_MESSGROESSE_REQUIRED = ("name", "einheit", "quelle", "status")
_MESSGROESSE_ALLOWED = frozenset(_MESSGROESSE_REQUIRED) | {
    "messgrenze",
    "kalibrierstatus",
}

HONESTY_LIMITS = (
    "VERTRAG != ZWEITE_WAHRHEIT, REFERENZ != RECORD, CLAIM != EVIDENCE, "
    "UNKNOWN != PASS, NICHT_VERFUEGBAR != NULLMESSUNG, "
    "AKTION != AUTONOM, BELEGT_OHNE_EVIDENZ_ABGELEHNT, "
    "SCRIPTED != INSTALLIERT, DOKUMENTIERT != IMPLEMENTIERT"
)


class ModulvertragError(ValueError):
    """Fail-closed Fehler fuer ungueltige Modulvertraege."""


def _check_str(obj: Dict[str, Any], key: str, errors: List[str], src: str) -> None:
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        errors.append(src + "." + key + " muss ein nicht-leerer String sein")


def _validate_messgroesse(data: Any, index: int, errors: List[str]) -> None:
    src = "messgroessen[" + str(index) + "]"
    if not isinstance(data, dict):
        errors.append(src + " muss ein Objekt sein")
        return
    unknown = set(data.keys()) - _MESSGROESSE_ALLOWED
    if "wert" in data:
        errors.append(
            src + ": Feld 'wert' ausserhalb einer Messung abgelehnt"
            " (KEINE_FIKTIVEN_NACHWEISE, Zahlen nur im Messpfad)"
        )
    if unknown:
        errors.append(src + ": unbekannte Felder " + sortedstr(unknown))
        return
    for key in _MESSGROESSE_REQUIRED:
        _check_str(data, key, errors, src)
    status = data.get("status")
    if status is not None and status not in ALLOWED_MESS_STATUS:
        errors.append(
            src + ".status muss einer von " + str(ALLOWED_MESS_STATUS) + " sein"
        )
    quelle = data.get("quelle")
    if quelle is not None and quelle not in ALLOWED_QUELLE_STATUS:
        errors.append(
            src
            + ".quelle muss VERFUEGBAR oder NICHT_VERFUEGBAR sein (Sensor/Betreiber"
            + " benennen, KEIN_NETZ_IM_MODULKERN)"
        )
    if quelle == "NICHT_VERFUEGBAR":
        if status not in ("NICHT_VERFUEGBAR", "NICHT_GEPRUEFT"):
            errors.append(
                src
                + ": quelle NICHT_VERFUEGBAR verlangt status NICHT_VERFUEGBAR"
                + " oder NICHT_GEPRUEFT (keine Ersatzmessung)"
            )
        if "wert" in data:
            errors.append(
                src
                + ": Feld 'wert' bei NICHT_VERFUEGBAR abgelehnt"
                + " (KEINE_FIKTIVEN_NACHWEISE)"
            )
    if status == "VERFUEGBAR" and quelle != "VERFUEGBAR":
        errors.append(src + ": status VERFUEGBAR verlangt quelle VERFUEGBAR")


def sortedstr(values: Any) -> str:
    return str(sorted(values))


def validate_vertrag(data: Any) -> Tuple[bool, List[str]]:
    errors: List[str] = []
    if not isinstance(data, dict):
        return False, ["Vertrag muss ein JSON-Objekt sein"]
    unknown = set(data.keys()) - _ALLOWED_TOP
    if unknown:
        errors.append("Unbekannte Vertrag-Felder: " + sortedstr(unknown))
    for key in _REQUIRED_TOP:
        if key not in data:
            errors.append("Pflichtfeld fehlt: " + key)
    if errors:
        return False, errors

    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append("schema_version muss exakt '" + SCHEMA_VERSION + "' sein")
    _check_str(data, "vertrag_id", errors, "vertrag")
    if data.get("modul") not in ALLOWED_MODULE:
        errors.append("modul muss einer von " + str(ALLOWED_MODULE) + " sein")
    _check_str(data, "ziel", errors, "vertrag")

    messgroessen = data.get("messgroessen")
    if not isinstance(messgroessen, list) or not messgroessen:
        errors.append("messgroessen muss eine nicht-leere Liste sein")
    else:
        for index, messgroesse in enumerate(messgroessen):
            _validate_messgroesse(messgroesse, index, errors)

    kennzahl = data.get("kennzahl")
    if not isinstance(kennzahl, dict):
        errors.append("kennzahl muss ein Objekt sein")
    else:
        for key in ("name", "formel", "vergleichsregel"):
            _check_str(kennzahl, key, errors, "kennzahl")
        unknown_kennzahl = set(kennzahl.keys()) - {
            "name",
            "formel",
            "vergleichsregel",
        }
        if unknown_kennzahl:
            errors.append("kennzahl: unbekannte Felder " + sortedstr(unknown_kennzahl))

    aktionen = data.get("aktionen")
    if aktionen != "BETREIBER_AUTORISIERT":
        errors.append(
            "aktionen muss exakt 'BETREIBER_AUTORISIERT' sein"
            " (reale Eingriffe bleiben allowlist-pflichtig je Aktion)"
        )

    uas = data.get("uas_record")
    if not isinstance(uas, dict):
        errors.append("uas_record muss ein Objekt sein (Verweis auf den Kanon-Vertrag)")
    else:
        unknown_uas = set(uas.keys()) - {"schema_version", "action_ref"}
        if unknown_uas:
            errors.append("uas_record: unbekannte Felder " + sortedstr(unknown_uas))
        if uas.get("schema_version") != UAS_SCHEMA_REF_REQUIRED:
            errors.append(
                "uas_record.schema_version muss exakt '"
                + UAS_SCHEMA_REF_REQUIRED
                + "' sein (Autorisierungs-/Rollback-/Lebensschutzfelder)"
            )
        if not isinstance(uas.get("action_ref"), str) or not uas.get("action_ref", "").strip():
            errors.append("uas_record.action_ref muss ein nicht-leerer String sein")
        else:
            # Nur Referenz-Form, kein zweiter Record-Kanon.
            if uas["action_ref"].strip().startswith("uas://") is False and not uas[
                "action_ref"
            ].strip().startswith("docs/"):
                errors.append(
                    "uas_record.action_ref muss mit 'uas://' oder 'docs/' beginnen"
                )

    items = data.get("items")
    if not isinstance(items, list):
        errors.append("items muss eine Liste sein")
    else:
        for index, item in enumerate(items):
            try:
                _validate_item(item)
            except Exception as exc:  # fail-closed: jeder Item-Fehler zaehlt
                errors.append("items[" + str(index) + "]: " + str(exc))

    if errors:
        return False, errors
    return True, []


def lade_vertrag(path: pathlib.Path) -> Tuple[bool, List[str]]:
    """NUR LESSEND: Vertragsdatei laden und pruefen, keine Veraenderung."""
    try:
        text = pathlib.Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        return False, ["Vertragsdatei nicht lesbar: " + str(exc)]
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return False, ["Vertragsdatei ist kein gueltiges JSON: " + str(exc)]
    return validate_vertrag(data)


def pruefe_register(pfad: Any) -> Tuple[bool, List[str], Dict[str, Any]]:
    """Register-Pruefung (NUR LESSEND, Haertung nach Vorbild IKR #743).

    Laedt alle '*.json'-Dateien in einem Verzeichnis und erzwingt
    fail-closed:
    - jede Datei muss ein gueltiger Modulvertrag sein,
    - vertrag_id muss GLOBAL EINDEUTIG sein (Duplikate auch in
      nicht benachbarten Dateien werden verweigert, nicht still
      akzeptiert: KEINE_STUMME_KORREKTUR).

    Modul-Abdeckung wird EHRLICH gemeldet (Register-Haertung fuer
    Issue #526: Energie / Digital / Kreislauf): fehlende Module
    stehen in 'module_fehlend' und sind KEIN Fehler (NICHT_GEFUNDEN
    != FEHLER, NICHT_GEPRUEFT != PASS); Module werden nicht
    erfunden (KEINE_FIKTIVEN_NACHWEISE).
    """
    errors: List[str] = []
    abdeckung: Dict[str, Any] = {
        "dateien": {},
        "module_gefunden": [],
        "module_fehlend": list(ALLOWED_MODULE),
    }
    basis = pathlib.Path(pfad)
    if not basis.is_dir():
        return False, ["Register-Pfad ist kein Verzeichnis: " + str(pfad)], abdeckung
    dateien = sorted(basis.glob("*.json"))
    if not dateien:
        errors.append(
            "Register-Verzeichnis enthaelt keine Vertragsdateien (*.json)"
        )
    vertrag_ids: Dict[str, str] = {}
    for datei in dateien:
        ok, fehler_liste = lade_vertrag(datei)
        abdeckung["dateien"][datei.name] = ok
        if not ok:
            errors.extend(datei.name + ": " + f for f in fehler_liste)
            continue
        try:
            data = json.loads(datei.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(datei.name + ": nicht lesbar: " + str(exc))
            continue
        vertrag_id = data.get("vertrag_id")
        if vertrag_id in vertrag_ids:
            errors.append(
                "vertrag_id-Duplikat fail-closed: '"
                + str(vertrag_id)
                + "' in "
                + vertrag_ids[vertrag_id]
                + " und "
                + datei.name
                + " (KEINE_STUMME_KORREKTUR, globale Eindeutigkeit)"
            )
        elif isinstance(vertrag_id, str) and vertrag_id.strip():
            vertrag_ids[vertrag_id] = datei.name
        modul = data.get("modul")
        if modul in ALLOWED_MODULE and modul not in abdeckung["module_gefunden"]:
            abdeckung["module_gefunden"].append(modul)
    abdeckung["module_fehlend"] = sorted(
        set(ALLOWED_MODULE) - set(abdeckung["module_gefunden"])
    )
    abdeckung["module_gefunden"] = sorted(abdeckung["module_gefunden"])
    return (not errors), errors, abdeckung


def _cli(argv: List[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2 or args[0] != "--check":
        print("Aufruf: python -m controller.modulvertrag --check PFAD (Datei oder Verzeichnis)")
        return 2
    pfad = pathlib.Path(args[1])
    if pfad.is_dir():
        ok, errors, abdeckung = pruefe_register(pfad)
        print("MODULVERTRAG_REGISTER " + ("GUELTIG" if ok else "UNGUELTIG"))
        for modul in abdeckung.get("module_gefunden", []):
            print("  MODUL_GEFUNDEN " + modul)
        for modul in abdeckung.get("module_fehlend", []):
            print(
                "  MODUL_NICHT_GEFUNDEN "
                + modul
                + " (ehrlich, NICHT_GEPRUEFT, kein Vertrag erfunden)"
            )
        for fehler in errors:
            print("MODULVERTRAG_FEHLER " + fehler)
        return 0 if ok else 1
    ok, errors = lade_vertrag(pfad)
    if ok:
        print("MODULVERTRAG_GUELTIG " + str(args[1]))
        return 0
    for fehler in errors:
        print("MODULVERTRAG_FEHLER " + fehler)
    return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(_cli())
