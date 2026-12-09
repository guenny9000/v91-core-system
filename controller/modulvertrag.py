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
- Evidenz-Aufloesung (08.12.2026, Abendlauf): pruefe_evidenz loest
  ledger::-Referenzen eines BELEGT-Items NUR LESSEND gegen echte
  Ledger-Dateien auf (REUSE controller/ledger.py verify_chain).
  BELEGT_VERIFIZIERT == REFERENZ_VERIFIZIERT != CLAIM_WAHR; jede
  nicht aufloesbare oder kaputte Referenz ist BELEG_LUECKE
  (fail-closed, KEINE_STUMME_KORREKTUR). URL-/Pfad-Referenzen
  bleiben durch diesen Baustein NICHT_GEPRUEFT
  (KEIN_NETZ_IM_MODULKERN, kein zweiter Pfad-Kanon).
- Register-Evidenz-Gesamtpruefung (09.12.2026, Abendlauf):
  pruefe_register_evidenz prueft ein GESAMTES Register in einem
  NUR-LESENDEN Lauf: zuerst Struktur/Eindeutigkeit/Abdeckung
  (pruefe_register), dann je Vertrag die Evidenz-Aufloesung
  (pruefe_evidenz). Ein ungueltiges Register wird nie halb
  ausgewertet; jede BELEG_LUECKE macht den Gesamtaufruf False
  (fail-closed dominiert). REUSE beider Bestandsbausteine, keine
  zweite Schnittstelle (NO_DUPLICATE).
"""
from __future__ import annotations

import json
import pathlib
import re
import sys
from typing import Any, Dict, List, Tuple

# REUSE statt Zweitbau: Item-Pruefung und Status-Katalog kommen aus
# dem kanonischen Evidenz-Austauschformat (PR #135).
from controller.evidence_report import VALID_STATUSES, _validate_item
# REUSE statt Zweitbau: Kettenverifikation kommt aus dem kanonischen
# Ledger-Baustein (verify_chain ist alleinverbindlich, LOCK != BEWEIS).
from controller.ledger import verify_chain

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


# ---------------------------------------------------------------------------
# Evidenz-Aufloesung (Issue #526: PUEFBARE Modulvertraege, 08.12.2026)
# ---------------------------------------------------------------------------

# Referenzform: ledger::<ledger-name>-seq-<n>, z. B.
# 'ledger::energy-charts-seq-12' -> Datei '<name>*.jsonl' im Ledger-Verz.,
# Record mit seq == n. Kleinbuchstaben/Ziffern/Bindestrich, keine
# fuehrenden Nullen (eine Referenz, kein Suchausdruck).
LEDGER_REF_RE = re.compile(r"^ledger::([a-z0-9][a-z0-9-]*)-seq-(0|[1-9][0-9]*)$")

EV_BELEGT_VERIFIZIERT = "BELEGT_VERIFIZIERT"
EV_BELEG_LUECKE = "BELEG_LUECKE"
EV_NICHT_GEPRUEFT = "NICHT_GEPRUEFT"
EV_UNBERUEHRT = "UNBERUEHRT"

EV_GRUND_FORMAT = "REFERENZFORMAT_HIER_NICHT_AUFLOESBAR"
EV_GRUND_DATEI = "DATEI_FEHLT"
EV_GRUND_MEHRDEUTIG = "MEHRDEUTIG"
EV_GRUND_KETTE = "KETTE_INVALID"
EV_GRUND_SEQ = "SEQ_FEHLT"
EV_GRUND_VERZEICHNIS = "VERZEICHNIS_FEHLT"


def _finde_ledger_datei(ledger_verz: pathlib.Path, name: str) -> Tuple[pathlib.Path | None, str | None]:
    """Findet die EINE Ledger-Datei '<name>*.jsonl' (fail-closed).

    Kein Treffer oder mehrere Treffer sind KEIN stiller Teilerfolg:
    der Aufrufer erhaelt den Fehlgrund zurueck (KEINE_STUMME_KORREKTUR).
    """
    basis = pathlib.Path(ledger_verz)
    if not basis.is_dir():
        return None, EV_GRUND_VERZEICHNIS
    treffer = sorted(basis.glob(name + "*.jsonl"))
    if not treffer:
        return None, EV_GRUND_DATEI
    if len(treffer) > 1:
        return None, EV_GRUND_MEHRDEUTIG
    return treffer[0], None


def _loese_ledger_referenz(
    referenz: str, ledger_verz: Any
) -> Tuple[bool, str | None, Dict[str, Any]]:
    """Loest EINE ledger::-Referenz gegen die echte Kette auf (NUR LESSEND).

    Rueckgabe: (aufgeloest, fehler_grund, detail). detail enthaelt bei
    Erfolg Datei, seq und payload-metrik/status fuer den Bericht
    (REFERENZ_VERIFIZIERT != CLAIM_WAHR: der inhaltliche Wahrheitsgehalt
    des Claims wird hier NICHT geprueft, nur die Existenz des Records in
    einer verifizierten Kette).
    """
    match = LEDGER_REF_RE.match(referenz.strip())
    if match is None:
        return False, EV_GRUND_FORMAT, {}
    name, seq_text = match.group(1), match.group(2)
    seq = int(seq_text)
    datei, grund = _finde_ledger_datei(pathlib.Path(ledger_verz), name)
    if datei is None:
        return False, grund, {}
    report = verify_chain(str(datei))
    if not report.get("chain_valid"):
        return False, EV_GRUND_KETTE, {"datei": datei.name, "ketten_fehler": report.get("errors", [])[:3]}
    with open(datei, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                return False, EV_GRUND_KETTE, {"datei": datei.name}
            if rec.get("seq") == seq:
                payload = rec.get("payload", {})
                return True, None, {
                    "datei": datei.name,
                    "seq": seq,
                    "metrik": payload.get("metrik"),
                    "status": payload.get("status"),
                    "quelle_ts": payload.get("quelle_ts"),
                }
    return False, EV_GRUND_SEQ, {"datei": datei.name, "seq": seq}


def pruefe_evidenz(vertrag: Any, ledger_verz: Any) -> Tuple[bool, List[str], Dict[str, Any]]:
    """Prueft die Evidenz-Aufloesung eines Modulvertrags (NUR LESSEND).

    Fail-closed Vertrag:
    - Der Vertrag wird ZUERST mit validate_vertrag geprueft; ein
      ungueltiger Vertrag wird nie halb ausgewertet.
    - Nur Items mit Status BELEGT werden aufgeloest; alle anderen
      Status bleiben UNBERUEHRT (Bewertung ist Sache des Kanons,
      NICHT dieses Bausteins).
    - ledger::-Referenzen: Aufloesung gegen die EINE passenden
      Ledger-Datei inkl. verify_chain (REUSE controller/ledger.py).
      Erfolg => BELEGT_VERIFIZIERT (Referenz existiert in einer
      verifizierten Kette; REFERENZ_VERIFIZIERT != CLAIM_WAHR).
      Misserfolg (Datei/Verzeichnis fehlt, mehrdeutig, Kette kaputt,
      seq fehlt) => BELEG_LUECKE, ok=False (UNKNOWN != PASS).
    - URL-/Pfad-/SHA-256-/andere Referenzen: NICHT_GEPRUEFT durch
      diesen Baustein (KEIN_NETZ_IM_MODULKERN, kein Abruf, kein
      zweiter Pfad-Kanon); sie sind KEINE Luecke, aber auch KEIN
      Nachweis (EVIDENCE_SUPPLIED != EVIDENCE_VALID != AUFGELOEST).
    - Mischt ein Item aufloesbare und nicht aufloesbare Referenzen,
      zaehlt die LUECKE (fail-closed dominiert).

    Rueckgabe: (ok, fehler_liste, bericht). ok ist False sobald EINE
    BELEG_LUECKE existiert. Der Bericht enthaelt je Item: index,
    ergebnis, grund, referenzen (je Referenz ergebnis + detail).
    """
    bericht: Dict[str, Any] = {
        "items": [],
        EV_BELEGT_VERIFIZIERT: 0,
        EV_BELEG_LUECKE: 0,
        EV_NICHT_GEPRUEFT: 0,
        EV_UNBERUEHRT: 0,
    }
    gueltig, fehler = validate_vertrag(vertrag)
    if not gueltig:
        return False, fehler, bericht
    fehler_liste: List[str] = []
    items = vertrag.get("items", [])
    for index, item in enumerate(items):
        status = item.get("status")
        if status != "BELEGT":
            bericht["items"].append(
                {"index": index, "ergebnis": EV_UNBERUEHRT, "grund": None, "referenzen": []}
            )
            bericht[EV_UNBERUEHRT] += 1
            continue
        eintraege = item.get("evidence") or []
        ref_auswertungen: List[Dict[str, Any]] = []
        aufgeloest = 0
        luecke: str | None = None
        for eintrag in eintraege:
            text = eintrag if isinstance(eintrag, str) else str(eintrag)
            ok_ref, grund, detail = _loese_ledger_referenz(text, ledger_verz)
            ref_auswertungen.append(
                {"referenz": text, "aufgeloest": ok_ref, "grund": grund, "detail": detail}
            )
            if ok_ref:
                aufgeloest += 1
            elif grund != EV_GRUND_FORMAT:
                luecke = grund
        if luecke is not None:
            ergebnis = EV_BELEG_LUECKE
            grund = luecke
            bericht[EV_BELEG_LUECKE] += 1
            fehler_liste.append(
                "items[" + str(index) + "]: BELEG_LUECKE (" + str(luecke) + ")"
            )
        elif aufgeloest > 0:
            ergebnis = EV_BELEGT_VERIFIZIERT
            grund = None
            bericht[EV_BELEGT_VERIFIZIERT] += 1
        else:
            ergebnis = EV_NICHT_GEPRUEFT
            grund = EV_GRUND_FORMAT
            bericht[EV_NICHT_GEPRUEFT] += 1
        bericht["items"].append(
            {"index": index, "ergebnis": ergebnis, "grund": grund, "referenzen": ref_auswertungen}
        )
    return (not fehler_liste), fehler_liste, bericht


def pruefe_register_evidenz(pfad: Any, ledger_verz: Any) -> Tuple[bool, List[str], Dict[str, Any]]:
    """Register-Evidenz-Gesamtpruefung (NUR LESSEND, Issue #526).

    Prueft ein GESAMTES Register in einem Lauf: ZUERST Struktur,
    vertrag_id-Eindeutigkeit und Modul-Abdeckung (pruefe_register),
    dann je Vertragsdatei die Evidenz-Aufloesung (pruefe_evidenz).

    REUSE statt Zweitbau: diese Funktion ruft NUR die Bestandsbausteine
    auf und legt KEINE zweite Vertrags-, Ledger- oder Pfad-Schnittstelle
    an (NO_DUPLICATE).

    Fail-closed Reihenfolge:
    - Ist das Register strukturell ungueltig (ungueltige Datei,
      doppelte vertrag_id, leeres Verzeichnis), wird KEINE Evidenz
      ausgewertet: kein halber Erfolg (UNKNOWN != PASS,
      KEINE_STUMME_KORREKTUR).
    - Erst ein strukturell gueltiges Register wird je Datei auf
      Evidenz geprueft; jede BELEG_LUECKE macht den Gesamtaufruf
      False (fail-closed dominiert).

    Rueckgabe: (ok, fehler_liste, bericht). bericht enthaelt
    'register' (Abdeckung aus pruefe_register), 'dateien' (je
    Vertragsdatei: vertrag_id, modul, ok, Zaehlergebnisse) und
    'summen' (ueber alle Dateien). REFERENZ_VERIFIZIERT !=
    CLAIM_WAHR bleibt unveraendert; der Bericht zaehlt und prueft,
    er bewertet nicht und greift nie ein (GESAMTLAUF !=
    ENTSCHEIDUNG, KLASSIFIKATION != EINGRIFF).
    """
    bericht: Dict[str, Any] = {
        "register": {},
        "dateien": {},
        "summen": {
            EV_BELEGT_VERIFIZIERT: 0,
            EV_BELEG_LUECKE: 0,
            EV_NICHT_GEPRUEFT: 0,
            EV_UNBERUEHRT: 0,
        },
    }
    reg_ok, reg_fehler, abdeckung = pruefe_register(pfad)
    bericht["register"] = abdeckung
    fehler_liste: List[str] = list(reg_fehler)
    if not reg_ok:
        return False, fehler_liste, bericht
    basis = pathlib.Path(pfad)
    for datei in sorted(basis.glob("*.json")):
        try:
            vertrag = json.loads(datei.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            fehler_liste.append(datei.name + ": nicht lesbar: " + str(exc))
            continue
        ev_ok, ev_fehler, ev_bericht = pruefe_evidenz(vertrag, ledger_verz)
        bericht["dateien"][datei.name] = {
            "vertrag_id": vertrag.get("vertrag_id") if isinstance(vertrag, dict) else None,
            "modul": vertrag.get("modul") if isinstance(vertrag, dict) else None,
            "ok": ev_ok,
            EV_BELEGT_VERIFIZIERT: ev_bericht[EV_BELEGT_VERIFIZIERT],
            EV_BELEG_LUECKE: ev_bericht[EV_BELEG_LUECKE],
            EV_NICHT_GEPRUEFT: ev_bericht[EV_NICHT_GEPRUEFT],
            EV_UNBERUEHRT: ev_bericht[EV_UNBERUEHRT],
        }
        for key in bericht["summen"]:
            bericht["summen"][key] += ev_bericht[key]
        fehler_liste.extend(datei.name + ": " + f for f in ev_fehler)
    return (not fehler_liste), fehler_liste, bericht

def _cli(argv: List[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "--evidenz":
        rest = args[1:]
        if len(rest) not in (1, 2):
            print(
                "Aufruf: python -m controller.modulvertrag --evidenz VERTRAG_JSON"
                " [LEDGER_VERZ] (NUR LESSEND, Standard LEDGER_VERZ=docs/ledgers)"
            )
            return 2
        vertrag_pfad = pathlib.Path(rest[0])
        ledger_verz = pathlib.Path(rest[1]) if len(rest) == 2 else pathlib.Path("docs/ledgers")
        try:
            vertrag = json.loads(vertrag_pfad.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print("MODULVERTRAG_FEHLER Vertragsdatei nicht lesbar: " + str(exc))
            return 1
        ok, fehler, bericht = pruefe_evidenz(vertrag, ledger_verz)
        vertrag_id = vertrag.get("vertrag_id") if isinstance(vertrag, dict) else None
        print("MODULVERTRAG_EVIDENZ " + ("GUELTIG" if ok else "BELEG_LUECKE") + " " + str(vertrag_id))
        print("  BELEGT_VERIFIZIERT " + str(bericht[EV_BELEGT_VERIFIZIERT]))
        print("  BELEG_LUECKE " + str(bericht[EV_BELEG_LUECKE]))
        print("  NICHT_GEPRUEFT " + str(bericht[EV_NICHT_GEPRUEFT]))
        print("  UNBERUEHRT " + str(bericht[EV_UNBERUEHRT]))
        for eintrag in bericht["items"]:
            zeile = (
                "  ITEM[" + str(eintrag["index"]) + "] " + str(eintrag["ergebnis"])
            )
            if eintrag.get("grund"):
                zeile += " grund=" + str(eintrag["grund"])
            print(zeile)
        for fehler_text in fehler:
            print("MODULVERTRAG_FEHLER " + fehler_text)
        return 0 if ok else 1
    if args and args[0] == "--evidenz-register":
        rest = args[1:]
        if len(rest) not in (1, 2):
            print(
                "Aufruf: python -m controller.modulvertrag --evidenz-register VERZEICHNIS"
                " [LEDGER_VERZ] (NUR LESSEND, Standard LEDGER_VERZ=docs/ledgers)"
            )
            return 2
        register_pfad = pathlib.Path(rest[0])
        ledger_verz = pathlib.Path(rest[1]) if len(rest) == 2 else pathlib.Path("docs/ledgers")
        ok, fehler, bericht = pruefe_register_evidenz(register_pfad, ledger_verz)
        abdeckung = bericht.get("register", {})
        print("MODULVERTRAG_REGISTER_EVIDENZ " + ("GUELTIG" if ok else "UNGUELTIG"))
        for modul in abdeckung.get("module_gefunden", []):
            print("  MODUL_GEFUNDEN " + modul)
        for modul in abdeckung.get("module_fehlend", []):
            print("  MODUL_NICHT_GEFUNDEN " + modul + " (ehrlich, kein Vertrag erfunden)")
        summen = bericht.get("summen", {})
        print("  BELEGT_VERIFIZIERT " + str(summen.get(EV_BELEGT_VERIFIZIERT, 0)))
        print("  BELEG_LUECKE " + str(summen.get(EV_BELEG_LUECKE, 0)))
        print("  NICHT_GEPRUEFT " + str(summen.get(EV_NICHT_GEPRUEFT, 0)))
        print("  UNBERUEHRT " + str(summen.get(EV_UNBERUEHRT, 0)))
        for name in sorted(bericht.get("dateien", {})):
            eintrag = bericht["dateien"][name]
            print(
                "  DATEI " + name + " vertrag_id=" + str(eintrag.get("vertrag_id"))
                + " modul=" + str(eintrag.get("modul"))
                + " ok=" + str(eintrag.get("ok"))
            )
        for fehler_text in fehler:
            print("MODULVERTRAG_FEHLER " + fehler_text)
        return 0 if ok else 1
    if len(args) != 2 or args[0] != "--check":
        print("Aufruf: python -m controller.modulvertrag --check PFAD (Datei oder Verzeichnis)")
        print("       python -m controller.modulvertrag --evidenz VERTRAG_JSON [LEDGER_VERZ]")
        print("       python -m controller.modulvertrag --evidenz-register VERZEICHNIS [LEDGER_VERZ]")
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
