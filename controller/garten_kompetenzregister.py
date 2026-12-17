#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Garten Edendorf Block 23a: datensparsames Kompetenzregister.

Zweck
-----
Das Register begleitet den Lernbereich "Lebensgrundlagen, Handwerk und
Krisenkompetenz" (Block 23a) und haelt die Statustrennung
ZIEL / IN_PRUEFUNG / BELEGT ehrlich: eine Anmeldung, eine Teilnahme oder
ein ausgefuelltes Formular ist KEIN Kompetenznachweis.

Entwurfsentscheidungen (REUSE, keine zweite Ledger-Logik)
---------------------------------------------------------
- Die append-only Hash-Kette kommt aus controller/ledger.HashChainLedger.
  Dieses Modul schreibt nur Payloads und erfindet keine zweite Ketten-,
  Lock- oder Auditpruefung (verify_chain bleibt Massstab).
- BELEGT verlangt einen dokumentierten Praxisnachweis UND eine
  Vier-Augen-Freigabe durch zwei verschiedene Pruefpersonen. Fehlt eines
  von beiden, bleibt der Status IN_PRUEFUNG oder ZIEL.
- Berufsfeld-Bindung (Befund A aus PR #831): ein Modul kann an eine ID
  aus dem Katalog controller/garten_berufsfelder gebunden werden. Die
  Bindung wird fail-closed geprueft (unbekannte ID wird abgelehnt,
  UNKNOWN != PASS) und leitet Pruefintervall/Stufe aus dem Katalog ab.
  REUSE: der Katalog bleibt in garten_berufsfelder, hier liegt keine
  zweite Kopie (NO_DUPLICATE_SYSTEMS).
- Inhaltsgrenze: Lernangebote, die Herstellung von Waffen, Munition oder
  Sprengstoff beruehren, werden vor dem Speichern abgelehnt. Das
  uebergreifende Aktionsgate bleibt global_guard/policy.py; dieser Filter
  regelt nur, was in den Bildungskatalog aufgenommen werden darf.
- Geschuetzte Meldungen speichern nur einen Digest, nie den Klartext und
  nie Namen. Ehrlichkeitsgrenze (Befund C aus PR #831): ein
  deterministischer SHA-256-Digest ohne Schluessel ist nur schwache
  PSEUDONYMISIERUNG, KEINE garantierte Anonymisierung; bei kleinen
  Namensuniversen ist Re-Identifizierung moeglich. Konzept und Grenzen:
  docs/V91-DIGEST-DATENSCHUTZ.md.

Ehrliche Grenzen
----------------
- GUARD != GELTUNG: eine gueltige Kette belegt die Unversehrtheit der
  Bytes, nicht die Wahrheit einer Aussage und nicht die Qualitaet eines
  Kurses.
- STATUS != WIRKUNG: BELEGT ist ein dokumentierter Zustand in diesem
  Register, kein zertifizierter Abschluss und kein Ersatz fuer eine
  gesetzlich geregelte Ausbildung.
- BINDUNG != QUALIFIKATION: eine Berufsfeld-ID ist ein Katalogverweis,
  kein Nachweis fachlicher Eignung.
- Kein Netzwerk, keine Ausfuehrung, keine Bewertung von Personen.
"""
from __future__ import annotations

import argparse
import calendar
import hashlib
import json
import os
import tempfile
from datetime import date, datetime, timezone
from typing import Any, Iterable

try:
    from controller.ledger import HashChainLedger, verify_chain
except ImportError:  # direkter Start aus controller/ (flat-Pfad)
    from ledger import HashChainLedger, verify_chain

STATUS_STUFEN = ("ZIEL", "IN_PRUEFUNG", "BELEGT", "ERNEUTE_PRUEFUNG")
NACHWEIS_ARTEN = ("TEILNAHME", "PRAXIS", "EXTERNE_QUALIFIKATION")
MELDUNGS_THEMEN = (
    "UEBERLASTUNG",
    "KONFLIKT",
    "SICHERHEIT",
    "RADIKALISIERUNG",
    "SONSTIGES",
)
MAX_TEXT = 200
MAX_FREITEXT = 500

UML = {
    "\u00e4": "ae",
    "\u00f6": "oe",
    "\u00fc": "ue",
    "\u00df": "ss",
    "\u00c4": "Ae",
    "\u00d6": "Oe",
    "\u00dc": "Ue",
}

# Inhaltsgrenze fuer Lernangebote (nur Katalogebene, keine Anleitung).
SCHUTZ_MARKER = (
    "waffenbau",
    "waffenherstellung",
    "munitionsbau",
    "munitionsherstellung",
    "sprengstoff",
    "schwarzpulver",
    "treibladung",
    "geschossgiessen",
    "pistolenbau",
    "gewehrbau",
    "rohrwaffe",
)


def normalisiere(text: str) -> str:
    """Kleinschreibung, Umlaute transliteriert, nur Buchstaben und Ziffern."""
    ersetzt = text
    for umlaut, ersatz in UML.items():
        ersetzt = ersetzt.replace(umlaut, ersatz)
    return "".join(zeichen for zeichen in ersetzt.casefold() if zeichen.isalnum())


def pseudonym(name: str) -> str:
    """Kurzer Digest eines Pruefernamens; das Register speichert keine Namen.

    Schwache Pseudonymisierung, KEINE Anonymisierung: der Digest ist
    deterministisch und ohne Schluessel fuer kleine Namensuniversen
    re-identifizierbar (Befund C aus PR #831). Konzept:
    docs/V91-DIGEST-DATENSCHUTZ.md.
    """
    return hashlib.sha256(normalisiere(name).encode("utf-8")).hexdigest()[:16]


def _text(wert: Any, feld: str, max_laenge: int = MAX_TEXT) -> str:
    if not isinstance(wert, str) or not wert.strip():
        raise ValueError(feld + " darf nicht leer sein")
    if len(wert) > max_laenge:
        raise ValueError(feld + " ist zu lang (max " + str(max_laenge) + ")")
    return wert.strip()


def _datum(wert: Any) -> str:
    text = _text(wert, "datum", 32)
    try:
        datetime.fromisoformat(text)
    except ValueError as exc:
        raise ValueError("datum muss ein ISO-8601-Datum sein") from exc
    return text


def _addiere_monate(tag: date, monate: int) -> date:
    """Addiert Kalendermonate; am Monatsende wird auf den letzten Tag begrenzt."""
    zielmonat = tag.month - 1 + monate
    jahr = tag.year + zielmonat // 12
    monat = zielmonat % 12 + 1
    letzter_tag = calendar.monthrange(jahr, monat)[1]
    return date(jahr, monat, min(tag.day, letzter_tag))


def lies_ereignisse(pfad: str) -> list[dict[str, Any]]:
    """Liest nur Payloads; unlesbare Zeilen werden uebersprungen, nicht erfunden."""
    ereignisse: list[dict[str, Any]] = []
    if not os.path.exists(pfad):
        return ereignisse
    with open(pfad, encoding="utf-8") as griff:
        for zeile in griff:
            if not zeile.strip():
                continue
            try:
                datensatz = json.loads(zeile)
            except ValueError:
                continue
            payload = datensatz.get("payload")
            if isinstance(payload, dict):
                ereignisse.append(payload)
    return ereignisse


def berufsfeld_katalog() -> dict[str, dict[str, Any]]:
    """Lazy-Lade des Berufsfelder-Katalogs (REUSE garten_berufsfelder).

    Der Import erfolgt erst beim Aufruf, weil garten_berufsfelder selbst
    SCHUTZ_MARKER/normalisiere aus diesem Modul importiert (Zirkelbezug
    auf Modulebene waere otherwise). Unbekannte IDs werden vom Aufrufer
    fail-closed behandelt; hier wird nichts erfunden.
    """
    try:
        from controller import garten_berufsfelder as _gb
    except ImportError:  # direkter Start aus controller/ (flat-Pfad)
        import garten_berufsfelder as _gb
    return {eintrag["id"]: eintrag for eintrag in _gb.katalog()}


class KompetenzRegister:
    """Append-only Register fuer Module, Nachweise und Vier-Augen-Freigaben."""

    def __init__(self, pfad: str) -> None:
        self.pfad = os.path.abspath(pfad)
        self._ledger = HashChainLedger(self.pfad)

    @property
    def kopf(self) -> str:
        return self._ledger.head

    @staticmethod
    def _jetzt() -> str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def _append(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._ledger.append(payload, self._jetzt())

    def _ereignisse(self) -> list[dict[str, Any]]:
        return lies_ereignisse(self.pfad)

    def modul_anmelden(
        self,
        *,
        modul_id: str,
        titel: str,
        bereich: str,
        zielgroesse: str,
        baseline: str | None = None,
        pruefintervall_monate: int | None = None,
        berufsfeld_id: str | None = None,
    ) -> dict[str, Any]:
        """Meldet ein Lernmodul an. Anmeldung ist keine Wirkung."""
        berufsfeld: dict[str, Any] | None = None
        if berufsfeld_id is not None:
            kennung_bf = _text(berufsfeld_id, "berufsfeld_id", 40)
            katalog = berufsfeld_katalog()
            if kennung_bf not in katalog:
                raise ValueError(
                    "berufsfeld_id nicht im Katalog (UNKNOWN != PASS): " + kennung_bf
                )
            berufsfeld = katalog[kennung_bf]
            if pruefintervall_monate is None:
                pruefintervall_monate = berufsfeld.get("pruefintervall_monate")
        if pruefintervall_monate is not None and (
            type(pruefintervall_monate) is not int or pruefintervall_monate <= 0
        ):
            raise ValueError("pruefintervall_monate muss eine positive ganze Zahl sein")
        erfasst = {
            "ereignis": "MODUL_ANGEMELDET",
            "modul_id": _text(modul_id, "modul_id", 40),
            "titel": _text(titel, "titel"),
            "bereich": _text(bereich, "bereich", 80),
            "zielgroesse": _text(zielgroesse, "zielgroesse"),
            "baseline": _text(baseline, "baseline") if baseline is not None else None,
            "pruefintervall_monate": pruefintervall_monate,
            "berufsfeld_id": berufsfeld["id"] if berufsfeld else None,
            "berufsfeld_stufe": berufsfeld["stufe"] if berufsfeld else None,
            "status": "ZIEL",
            "hinweis": "ANMELDUNG != NACHWEIS; ZIEL != MESSUNG; BINDUNG != QUALIFIKATION",
        }
        return self._append(erfasst)

    def nachweis_eintragen(
        self, *, modul_id: str, art: str, quelle: str, datum: str
    ) -> dict[str, Any]:
        """Traegt einen Nachweis ein; Teilnahme allein hebt den Status nicht."""
        if art not in NACHWEIS_ARTEN:
            raise ValueError("art muss eine von " + ", ".join(NACHWEIS_ARTEN) + " sein")
        status_nachher = "IN_PRUEFUNG" if art != "TEILNAHME" else "ZIEL"
        erfasst = {
            "ereignis": "NACHWEIS",
            "modul_id": _text(modul_id, "modul_id", 40),
            "art": art,
            "quelle": _text(quelle, "quelle"),
            "datum": _datum(datum),
            "status_nachher": status_nachher,
            "hinweis": (
                "TEILNAHME != KOMPETENZ"
                if art == "TEILNAHME"
                else "EINZELNACHWEIS != FREIGABE"
            ),
        }
        return self._append(erfasst)

    def vier_augen_freigabe(
        self, *, modul_id: str, pruefer_a: str, pruefer_b: str
    ) -> dict[str, Any]:
        """Zwei unabhaengige Pruefpersonen; gespeichert werden nur Digests."""
        erste = pseudonym(_text(pruefer_a, "pruefer_a", 80))
        zweite = pseudonym(_text(pruefer_b, "pruefer_b", 80))
        freigegeben = erste != zweite
        erfasst = {
            "ereignis": "VIER_AUGEN",
            "modul_id": _text(modul_id, "modul_id", 40),
            "pruefer_digest": sorted([erste, zweite]),
            "freigegeben": freigegeben,
            "grund": (
                "ZWEI_UNABHAENGIGE_PRUEFER" if freigegeben else "NUR_EINE_PERSON"
            ),
            "hinweis": (
                "FREIGABE != FACHLICHE QUALIFIKATION; "
                "DIGEST != ANONYMISIERUNG (NUR PSEUDONYMISIERUNG)"
            ),
        }
        self._append(erfasst)
        return {"freigegeben": freigegeben, "grund": erfasst["grund"]}

    def status(self, modul_id: str, *, stichtag: str | None = None) -> dict[str, Any]:
        """Leitet Status und zeitliche Gueltigkeit ausschliesslich aus Ledger-Ereignissen ab."""
        kennung = _text(modul_id, "modul_id", 40)
        ereignisse = [e for e in self._ereignisse() if e.get("modul_id") == kennung]
        if not ereignisse:
            return {
                "modul_id": kennung,
                "status": "UNKNOWN",
                "grund": "NICHT_ANGEMELDET",
                "hinweis": "UNKNOWN != PASS",
            }
        anmeldungen = [e for e in ereignisse if e.get("ereignis") == "MODUL_ANGEMELDET"]
        letzte_anmeldung = anmeldungen[-1] if anmeldungen else {}
        intervall = letzte_anmeldung.get("pruefintervall_monate")
        praxis_indizes = [
            index for index, e in enumerate(ereignisse)
            if e.get("ereignis") == "NACHWEIS"
            and e.get("art") in ("PRAXIS", "EXTERNE_QUALIFIKATION")
        ]
        praxis = bool(praxis_indizes)
        letzter_praxis_index = praxis_indizes[-1] if praxis_indizes else -1
        freigabe = any(
            index > letzter_praxis_index
            and e.get("ereignis") == "VIER_AUGEN"
            and e.get("freigegeben") is True
            for index, e in enumerate(ereignisse)
        )
        praxis_ereignisse = [ereignisse[index] for index in praxis_indizes]
        gueltigkeit = "UNKNOWN"
        gueltig_bis = None
        if type(intervall) is int and intervall > 0 and praxis_ereignisse:
            try:
                nachweis_datum = date.fromisoformat(praxis_ereignisse[-1]["datum"][:10])
                gueltig_bis = _addiere_monate(nachweis_datum, intervall).isoformat()
                prueftag = date.fromisoformat(stichtag[:10]) if stichtag else date.today()
                gueltigkeit = "GUELTIG" if prueftag <= date.fromisoformat(gueltig_bis) else "ABGELAUFEN"
            except (KeyError, TypeError, ValueError):
                gueltigkeit = "UNKNOWN"
                gueltig_bis = None
        if praxis and freigabe and gueltigkeit == "GUELTIG":
            stufe = "BELEGT"
        elif praxis and freigabe and gueltigkeit == "ABGELAUFEN":
            stufe = "ERNEUTE_PRUEFUNG"
        elif praxis or freigabe:
            stufe = "IN_PRUEFUNG"
        else:
            stufe = "ZIEL"
        return {
            "modul_id": kennung,
            "status": stufe,
            "praxis_nachweis": praxis,
            "vier_augen": freigabe,
            "pruefgueltigkeit": gueltigkeit,
            "gueltig_bis": gueltig_bis,
            "berufsfeld_id": letzte_anmeldung.get("berufsfeld_id"),
            "berufsfeld_stufe": letzte_anmeldung.get("berufsfeld_stufe"),
            "hinweis": "STATUS != WIRKUNG; PRUEFRHYTHMUS != GESETZLICHE ZULASSUNG",
        }

    def berufsfeld_vorschlagen(
        self, *, name: str, kategorie: str, region: str
    ) -> dict[str, Any]:
        """Nimmt ein Berufsfeld oder eine Tradition in den offenen Katalog auf."""
        bezeichnung = _text(name, "name")
        kennung = _text(kategorie, "kategorie", 80)
        ort = _text(region, "region", 80)
        geprueft = normalisiere(bezeichnung)
        treffer = [marker for marker in SCHUTZ_MARKER if marker in geprueft]
        if treffer:
            self._append(
                {
                    "ereignis": "BERUFSFELD_ABGELEHNT",
                    "name": bezeichnung,
                    "kategorie": kennung,
                    "region": ort,
                    "grund": "SCHUTZGRENZE",
                    "marker": treffer,
                    "hinweis": "KEINE ANLEITUNG ZU WAFFEN, MUNITION ODER SPRENGSTOFF",
                }
            )
            return {"aufgenommen": False, "grund": "SCHUTZGRENZE", "marker": treffer}
        self._append(
            {
                "ereignis": "BERUFSFELD_VORGESCHLAGEN",
                "name": bezeichnung,
                "kategorie": kennung,
                "region": ort,
                "status": "ZIEL",
                "hinweis": "KATALOG != BEDARF; AUFNAHME != QUALIFIKATION",
            }
        )
        return {"aufgenommen": True, "status": "ZIEL"}

    def meldung_erfassen(self, *, thema: str, kurzfassung: str) -> dict[str, Any]:
        """Geschuetzter Meldeweg: nur Thema und Digest, kein Klartext, keine Namen."""
        if thema not in MELDUNGS_THEMEN:
            raise ValueError(
                "thema muss eines von " + ", ".join(MELDUNGS_THEMEN) + " sein"
            )
        fassung = _text(kurzfassung, "kurzfassung", MAX_FREITEXT)
        digest = hashlib.sha256(normalisiere(fassung).encode("utf-8")).hexdigest()
        self._append(
            {
                "ereignis": "GESCHUETZTE_MELDUNG",
                "thema": thema,
                "fassung_digest": digest,
                "klartext_gespeichert": False,
                "status": "ZIEL",
                "hinweis": "KONTROLLE DIENT DEM SCHUTZ ALLER; DIGEST != WAHRHEIT",
            }
        )
        return {"thema": thema, "fassung_digest": digest, "klartext_gespeichert": False}

    def integritaet(self) -> dict[str, Any]:
        bericht = dict(verify_chain(self.pfad))
        bericht["hinweis"] = "GUARD != GELTUNG; KETTE != WAHRHEIT DER INHALTE"
        return bericht

    def uebersicht(self) -> dict[str, Any]:
        ereignisse = self._ereignisse()
        kennungen: list[str] = []
        for ereignis in ereignisse:
            kennung = ereignis.get("modul_id")
            if (
                ereignis.get("ereignis") == "MODUL_ANGEMELDET"
                and isinstance(kennung, str)
                and kennung not in kennungen
            ):
                kennungen.append(kennung)
        module = [self.status(kennung) for kennung in kennungen]
        zaehlung = {
            stufe: sum(1 for eintrag in module if eintrag["status"] == stufe)
            for stufe in STATUS_STUFEN
        }
        berufsfelder = [
            e for e in ereignisse if e.get("ereignis") == "BERUFSFELD_VORGESCHLAGEN"
        ]
        meldungen = [e for e in ereignisse if e.get("ereignis") == "GESCHUETZTE_MELDUNG"]
        return {
            "mechanismus": "garten_kompetenzregister.v1",
            "module": module,
            "status_zaehlung": zaehlung,
            "berufsfelder_im_katalog": len(berufsfelder),
            "geschuetzte_meldungen": len(meldungen),
            "integritaet": self.integritaet(),
            "hinweis": "KEINE ZIELQUOTE OHNE BASELINE; FEHLENDE WERTE BLEIBEN UNKNOWN",
        }


def self_check() -> dict[str, Any]:
    """Prueft den Mechanismus in einem eigenen temporaeren Ledger."""
    with tempfile.TemporaryDirectory() as ordner:
        register = KompetenzRegister(os.path.join(ordner, "register.jsonl"))
        register.modul_anmelden(
            modul_id="M1",
            titel="Wiese und Futter",
            bereich="Lebensgrundlagen",
            zielgroesse="Heu- und Futterreserve dokumentiert",
            pruefintervall_monate=24,
        )
        gebunden = register.modul_anmelden(
            modul_id="M2",
            titel="Wiese und Futter (berufsfeld-gebunden)",
            bereich="Lebensgrundlagen",
            zielgroesse="Heu- und Futterreserve dokumentiert",
            berufsfeld_id="wiese-heu",
        )
        try:
            register.modul_anmelden(
                modul_id="M3",
                titel="Unbekanntes Feld",
                bereich="Lebensgrundlagen",
                zielgroesse="Nachweis",
                berufsfeld_id="gibt-es-nicht",
            )
            unbekannt_abgelehnt = False
        except ValueError:
            unbekannt_abgelehnt = True
        register.nachweis_eintragen(
            modul_id="M1",
            art="PRAXIS",
            quelle="Uebungsprotokoll 2026-12",
            datum="2026-12-16",
        )
        register.vier_augen_freigabe(
            modul_id="M1", pruefer_a="pruefer-a", pruefer_b="pruefer-b"
        )
        stand = register.status("M1")
        stand_gebunden = register.status("M2")
        bericht = register.integritaet()
        bestanden = (
            stand["status"] == "BELEGT"
            and bericht.get("chain_valid") is True
            and len(lies_ereignisse(register.pfad)) == 4
            and gebunden.get("payload", {}).get("berufsfeld_id") == "wiese-heu"
            and gebunden.get("payload", {}).get("berufsfeld_stufe") == 1
            and stand_gebunden.get("berufsfeld_id") == "wiese-heu"
            and unbekannt_abgelehnt
        )
    return {
        "self_check": "PASS" if bestanden else "FAIL",
        "mechanismus": "garten_kompetenzregister.v1",
        "wirkung": "NICHT_GEPRUEFT",
        "hinweis": "SELF_CHECK != FELDBETRIEB",
    }


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Garten Edendorf Kompetenzregister (Block 23a), read-only Uebersicht"
    )
    parser.add_argument("--pfad", default=None, help="Pfad zum Register (JSONL)")
    parser.add_argument(
        "--self-check", action="store_true", help="Mechanismus in tempfile pruefen"
    )
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.self_check:
        ergebnis = self_check()
        print(json.dumps(ergebnis, indent=2, sort_keys=True, ensure_ascii=False))
        return 0 if ergebnis["self_check"] == "PASS" else 1
    if not args.pfad:
        parser.error("--pfad oder --self-check erforderlich")
    register = KompetenzRegister(args.pfad)
    print(json.dumps(register.uebersicht(), indent=2, sort_keys=True, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
