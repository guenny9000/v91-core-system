"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Ledger-Continuity-Audit (Betreiber-Direktive 30.11.2026: "kein
stilles PASS" bei Kettenpruefungen): read-only Diagnose ueber
JSONL-Hash-Ketten-Ledger im V91-Umschlagformat
{"prev": ..., "entry": ..., "entry_hash": ...} (QuorumLedger-Stimmen
und ReceiptStore-Umschlaege, beide mit int-issued_at-Pflicht).

Betreiber-Regeln (Fremd-Entwurf-Kern "ledger_continuity_check_v2.py",
am ECHTEN Bestand nachgebaut; v1/v2 existierten NICHT im Repo):
1. ZEITSTEMPEL STRIKT: Eintrag ohne gueltiges int-issued_at ist
   NICHT_ZAHLBAR und ein BEFUND (Vertrag beider Record-Typen),
   NIEMALS 0-Ersatz, kein stiller Fenster-Pass.
2. KETTENBRUCH EINMALIG: der ERSTE prev-Mismatch ist DER KETTENBRUCH;
   danach bleibt chain_broken gesetzt, Folge-Eintraege zaehlen als
   NACH_BRUCH und erzeugen KEINEN zweiten falschen Bruch.
3. LEERZEILE = BEFUND: Luecke ist Luecke, nichts wird still
   uebersprungen (LUECKE_LEERZEILE, ZEILE_UNLESBAR,
   EINTRAG_UNVOLLSTAENDIG, ABGESCHNITTEN).
4. SOLL-PROFIL != GESETZ: erwartete Verteilung (--soll-approve)
   wird als SOLL-PROFIL gelabelt und gegen die MESSUNG gestellt;
   ANNAHME != MESSUNG. Das Profil ist Betreiber-Regel, kein Naturgesetz.

Ehrliche Grenzen (bewusst):
- AUDIT != LADEN: quorum_ledger/receipt_store bleiben die fail-closed
  Kanaele; dieses Modul schreibt NIEMALS, loescht NIEMALS, repariert
  NIEMALS (AUDIT != EINGRIFF != VOLLZUG; BEFUND != PASS).
- KEINE Signaturpruefung: Ed25519 bleibt bei crypto_receipts/
  review_receipt. Der Audit prueft Struktur, Verkettung und
  Hash-Rechnung; AUDIT != WAHRHEIT.
- CANONICAL-REUSE: _canonical_bytes spiegelt crypto_receipts.
  canonical_record_bytes (REUSE-Pin im Test, kein Zweit-Geheimnis).
- KEIN Netz, KEIN Daemon, KEIN Schreibzugriff. Datei fehlt:
  NICHT_PRUEFBAR, ehrlich gemeldet, kein erfundener Wert.

Status/Exitcodes (CLI): 0 = VERIFIZIERT (0 Befunde),
1 = BEFUNDE gefunden, 2 = NICHT_PRUEFBAR.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

GENESIS = "GENESIS"
RECORD_TYPE_VOTE = "quorum_vote"
RECORD_TYPE_RECEIPT = "review_receipt"
ALLOWED_STANCES = ("APPROVE", "REJECT", "ABSTAIN")

STATUS_VERIFIZIERT = "VERIFIZIERT"
STATUS_BEFUNDE = "BEFUNDE"
STATUS_NICHT_PRUEFBAR = "NICHT_PRUEFBAR"


def _canonical_bytes(record: Dict[str, Any]) -> bytes:
    """Kanonische JSON-Bytes; Spiegel von crypto_receipts.canonical_record_bytes."""
    return json.dumps(
        record, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def _is_hex64(value: Any) -> bool:
    if not isinstance(value, str) or len(value) != 64:
        return False
    return all(c in "0123456789abcdef" for c in value)


@dataclass
class Befund:
    zeile: int
    art: str
    detail: str


@dataclass
class ContinuityReport:
    pfad: str
    pruefbar: bool
    eintraege: int = 0
    kette_ok_bis: int = 0
    kettenbruch_zeile: Optional[int] = None
    nach_bruch: int = 0
    leerzeilen: int = 0
    unlesbar: int = 0
    nicht_zaehlbar: int = 0
    fenster_von: Optional[int] = None
    fenster_bis: Optional[int] = None
    fenster_treffer: int = 0
    zustimmend_gemessen: Optional[int] = None
    zustimmend_basis: int = 0
    soll_approve: Optional[float] = None
    messung_approve: Optional[float] = None
    abweichung: Optional[float] = None
    befunde: List[Befund] = field(default_factory=list)

    @property
    def status(self) -> str:
        if not self.pruefbar:
            return STATUS_NICHT_PRUEFBAR
        if self.befunde:
            return STATUS_BEFUNDE
        return STATUS_VERIFIZIERT


def _zustimmung(record: Any) -> Optional[bool]:
    """Zustimmung nur aus ECHTEN Vertragsfeldern, nie geraten."""
    if not isinstance(record, dict):
        return None
    if record.get("record_type") == RECORD_TYPE_VOTE:
        if type(record.get("approve")) is not bool:
            return None
        return record["approve"]
    if record.get("record_type") == RECORD_TYPE_RECEIPT:
        if record.get("stance") not in ALLOWED_STANCES:
            return None
        return record["stance"] == "APPROVE"
    return None


def audit_ledger(
    pfad: Any,
    fenster_von: Optional[int] = None,
    fenster_bis: Optional[int] = None,
    soll_approve: Optional[float] = None,
) -> ContinuityReport:
    """Read-only Continuity-Audit einer Ledger-Datei (fail-ehrlich).

    - KEIN stilles PASS: jede Anomalie wird als Befund gefuehrt.
    - NICHT_ZAHLBAR (kein gueltiges int-issued_at) zaehlt weder im
      Fenster noch in der Zustimmungsmessung, NIEMALS 0-Ersatz.
    """
    path = Path(pfad)
    report = ContinuityReport(pfad=str(path), pruefbar=True)
    if not path.is_file():
        report.pruefbar = False
        return report
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        report.pruefbar = False
        return report

    report.fenster_von = fenster_von
    report.fenster_bis = fenster_bis
    report.soll_approve = soll_approve

    lines = raw.split("\n")[:-1] if raw else []
    if raw and not raw.endswith("\n"):
        report.befunde.append(
            Befund(len(lines) + 1, "ABGESCHNITTEN",
                   "letzte Zeile ohne Zeilenende; fail closed wie receipt_store")
        )

    expected_prev: str = GENESIS
    chain_broken = False
    zustimmend_count = 0
    zustimmend_basis = 0

    for idx, line in enumerate(lines, start=1):
        if not line.strip():
            report.leerzeilen += 1
            report.befunde.append(
                Befund(idx, "LUECKE_LEERZEILE",
                       "Leerzeile im Ledger; Luecke ist Luecke, nicht uebersprungen")
            )
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError as exc:
            report.unlesbar += 1
            report.befunde.append(
                Befund(idx, "ZEILE_UNLESBAR", "kein JSON: " + str(exc)[:80])
            )
            continue
        if (
            not isinstance(entry, dict)
            or "prev" not in entry
            or "entry_hash" not in entry
            or not isinstance(entry.get("entry"), dict)
        ):
            report.befunde.append(
                Befund(idx, "EINTRAG_UNVOLLSTAENDIG",
                       "Umschlag braucht prev/entry(dict)/entry_hash")
            )
            continue
        report.eintraege += 1
        record = entry["entry"]

        # Hash-Rechnung (je Eintrag; auch nach Bruch echte Evidenz)
        if _is_hex64(entry["entry_hash"]):
            payload = {"prev": entry["prev"], "entry": record}
            if hashlib.sha256(_canonical_bytes(payload)).hexdigest() != entry["entry_hash"]:
                report.befunde.append(
                    Befund(idx, "HASH_UNPLAUSIBEL",
                           "entry_hash passt nicht zu prev+entry")
                )
        else:
            report.befunde.append(
                Befund(idx, "HASH_UNVOLLSTAENDIG", "entry_hash kein hex64")
            )

        # Verkettung: genau EIN KETTENBRUCH, kein Folge-Fehler
        if chain_broken:
            report.nach_bruch += 1
        elif entry["prev"] != expected_prev:
            report.kettenbruch_zeile = idx
            chain_broken = True
            report.befunde.append(
                Befund(idx, "KETTENBRUCH",
                       "prev != erwartet (ERSTER Bruch); Folge-Eintraege NACH_BRUCH")
            )
        else:
            report.kette_ok_bis = idx
            expected_prev = entry["entry_hash"]

        # Zeitstempel strikt: ohne gueltiges issued_at NICHT_ZAHLBAR
        issued = record.get("issued_at")
        zaehlbar = type(issued) is int and issued >= 0
        if not zaehlbar:
            report.nicht_zaehlbar += 1
            report.befunde.append(
                Befund(idx, "ZEITSTEMPEL_FEHLT",
                       "kein gueltiges int-issued_at; NICHT_ZAHLBAR, kein Ergebnis")
            )
            continue
        im_fenster = True
        if fenster_von is not None and fenster_bis is not None:
            im_fenster = fenster_von <= issued <= fenster_bis
        if im_fenster:
            report.fenster_treffer += 1
        zustimmung = _zustimmung(record)
        if zustimmung is not None and im_fenster:
            zustimmend_basis += 1
            if zustimmung:
                zustimmend_count += 1

    if zustimmend_basis > 0:
        report.zustimmend_gemessen = zustimmend_count
        report.zustimmend_basis = zustimmend_basis
        report.messung_approve = round(zustimmend_count / zustimmend_basis, 6)
        if soll_approve is not None:
            report.abweichung = round(report.messung_approve - soll_approve, 6)
    return report


def format_report(report: ContinuityReport) -> str:
    lines: List[str] = []
    lines.append("V91 Ledger-Continuity-Audit (" + report.pfad + ")")
    lines.append("Status: " + report.status)
    if not report.pruefbar:
        lines.append("NICHT_PRUEFBAR: Datei fehlt oder nicht lesbar; kein erfundener Wert.")
        return "\n".join(lines)
    lines.append("Eintraege: " + str(report.eintraege))
    lines.append("Kette ok bis Zeile: " + str(report.kette_ok_bis))
    if report.kettenbruch_zeile is not None:
        lines.append(
            "KETTENBRUCH ab Zeile " + str(report.kettenbruch_zeile)
            + " (genau EIN Bruch gemeldet); NACH_BRUCH: " + str(report.nach_bruch)
        )
    lines.append("Leerzeilen (LUECKE_LEERZEILE): " + str(report.leerzeilen))
    lines.append("Unlesbare Zeilen: " + str(report.unlesbar))
    lines.append("NICHT_ZAHLBAR (ohne gueltiges issued_at): " + str(report.nicht_zaehlbar))
    if report.fenster_von is not None and report.fenster_bis is not None:
        lines.append(
            "Fenster [" + str(report.fenster_von) + ", " + str(report.fenster_bis)
            + "]: " + str(report.fenster_treffer) + " zaehlbare Treffer"
        )
    if report.zustimmend_gemessen is not None:
        lines.append(
            "Zustimmung Messung: " + str(report.zustimmend_gemessen) + "/"
            + str(report.zustimmend_basis) + " = " + str(report.messung_approve)
        )
    if report.soll_approve is not None:
        lines.append(
            "SOLL-PROFIL (Betreiber-Regel, KEIN Naturgesetz): "
            + str(report.soll_approve) + " | Abweichung: " + str(report.abweichung)
            + " | ANNAHME != MESSUNG"
        )
    elif report.zustimmend_gemessen is None:
        lines.append("Zustimmung: NICHT_GEMESSEN (kein verwertbarer Record-Typ; kein 0-Ersatz)")
    if report.befunde:
        lines.append("Befunde (" + str(len(report.befunde)) + "):")
        for b in report.befunde:
            lines.append("  Zeile " + str(b.zeile) + " " + b.art + ": " + b.detail)
    else:
        lines.append("Befunde: 0")
    return "\n".join(lines)


def _report_dict(report: ContinuityReport) -> Dict[str, Any]:
    return {
        "pfad": report.pfad,
        "status": report.status,
        "eintraege": report.eintraege,
        "kette_ok_bis": report.kette_ok_bis,
        "kettenbruch_zeile": report.kettenbruch_zeile,
        "nach_bruch": report.nach_bruch,
        "leerzeilen": report.leerzeilen,
        "unlesbar": report.unlesbar,
        "nicht_zaehlbar": report.nicht_zaehlbar,
        "fenster_treffer": report.fenster_treffer,
        "zustimmend_gemessen": report.zustimmend_gemessen,
        "zustimmend_basis": report.zustimmend_basis,
        "messung_approve": report.messung_approve,
        "soll_approve": report.soll_approve,
        "abweichung": report.abweichung,
        "befunde": [
            {"zeile": b.zeile, "art": b.art, "detail": b.detail} for b in report.befunde
        ],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only Continuity-Audit eines V91-JSONL-Hash-Ketten-Ledger."
    )
    parser.add_argument("pfad", help="Pfad zur Ledger-JSONL-Datei")
    parser.add_argument("--von", type=int, default=None,
                        help="Fensterbeginn (int-issued_at, Unix-Sekunden)")
    parser.add_argument("--bis", type=int, default=None,
                        help="Fensterende (int-issued_at, Unix-Sekunden)")
    parser.add_argument("--soll-approve", type=float, default=None,
                        help="SOLL-PROFIL Anteil zustimmender Eintraege [0,1]; "
                             "Betreiber-Regel, kein Naturgesetz")
    parser.add_argument("--json", action="store_true",
                        help="Maschinenlesbare Ausgabe")
    args = parser.parse_args(argv)

    if (args.von is None) != (args.bis is None):
        parser.error("--von und --bis nur gemeinsam")
    if args.soll_approve is not None and not 0.0 <= args.soll_approve <= 1.0:
        parser.error("--soll-approve muss in [0,1] liegen")

    report = audit_ledger(
        args.pfad,
        fenster_von=args.von,
        fenster_bis=args.bis,
        soll_approve=args.soll_approve,
    )
    if args.json:
        print(json.dumps(_report_dict(report), ensure_ascii=True))
    else:
        print(format_report(report))
    if not report.pruefbar:
        return 2
    if report.befunde:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
