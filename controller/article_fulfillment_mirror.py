r"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Artikel-Erfuellungsspiegel (V91_ARTICLE_FULFILLMENT_MIRROR):
Lesende Anzeige und Auswertung der Erfuellung der KANONISCHEN
Verfassung V163.0.0 (docs/V91-VERFASSUNG-RESSOURCENSCHUTZ.md, PR #652).

Abgrenzung (NO_DUPLICATE_SYSTEMS, verbindlich):
- KEINE_DOPPELVERFASSUNG: Alleinverbindlicher Kanon bleibt
  docs/V91-VERFASSUNG-RESSOURCENSCHUTZ.md V163.0.0. Dieser Spiegel
  ERZEUGT keine zweite Verfassung und keine neuen Artikel.
- KEIN_ZWEIT_RECHNER: Alleinverbindlicher Rechner bleibt
  controller/max_best_rechner.py (#525). Der Spiegel VERGIBT KEINE
  Punkte, Scores oder Gewichte (SPIEGEL != RECHNER).
- SPIEGEL != MACHTINSTANZ: Rein lesend. Der Spiegel schaltet nichts,
  gibt nichts frei, greift in kein fremdes System ein und aendert
  keine Daten. Reale Eingriffe bleiben allowlist-pflichtig je Aktion.
- UNKNOWN != PASS: Unbekannt bedeutet nicht erfullet. Jede
  Realwirkung bleibt NICHT_GEPRUEFT, bis eine echte Messung des
  Betreibers vorliegt (WIRKUNG AUSSEN != REGISTRIEREN INNEN).

Die 13 im Gespraech genannten Artikel existieren NICHT im Kanon
(Bestandspruefung 03.12.2026: V163.0.0 hat 5 Abschnitte plus zwei
unveraenderliche Grenzen). Sie wurden bewusst NICHT eingefuehrt.
Sobald der Betreiber sie formell erlaesst, werden sie als zusaetzliche
Normen aufgenommen (ERWEITERUNG != AUTOMATIK, NACHTRAG != KANON).
"""

import sys

KANON_VERFASSUNG = "docs/V91-VERFASSUNG-RESSOURCENSCHUTZ.md"
KANON_VERSION = "V163.0.0"
NICHT_KANON_13_ARTIKEL = (
    "Die im Gespraech genannten 13 Artikel sind NICHT KANONISCH und "
    "wurden NICHT als Ersatz eingefuehrt (KEINE_DOPPELVERFASSUNG)."
)

STATUS_ERFUELLT = "ERFUELLT_BELEGT"
STATUS_TEILWEISE = "TEILWEISE_BELEGT"
STATUS_UNBEKANNT = "NICHT_GEPRUEFT"
ZULAESSIGE_STATUS = (STATUS_ERFUELLT, STATUS_TEILWEISE, STATUS_UNBEKANNT)

SPALTEN = (
    "soll",
    "ist",
    "luecke",
    "verbesserung",
    "wirkung",
    "rueckfallpruefung",
)
WIRKUNG_UNBEKANNT = "NICHT_GEPRUEFT"

# Kanonische Normen aus V163.0.0 (Abschnitte 1-5) plus die zwei im
# Rang-Absatz genannten unveraenderlichen Grenzen. Formulierungen sind
# Verdichtungen des Kanon-Texts, keine neuen Normen.
NORMEN = (
    {
        "id": "V163.0.0-A1-ZERO-DEGRADATION",
        "titel": "Abschnitt 1: Zero-Degradation-Mandat",
        "status": STATUS_TEILWEISE,
        "soll": (
            "Jede Veraenderung nur mit Behauptung, Quelle, Datum und "
            "benanntem Ballast-Abbau; ohne diese vier Felder bleibt der "
            "Eintrag UNKNOWN (WIRKUNG VOR AKTIVITAET)."
        ),
        "ist": (
            "daily_report.py erzwingt Teil-D-Eintraege fail-closed; "
            "max_best_vorlauf.py fuehrt das Purge-Audit je Durchlauf "
            "und loescht nie ohne Freigabe."
        ),
        "nachweis": (
            "tests/test_daily_report.py, tests/test_max_best_vorlauf.py"
        ),
        "module": (
            "controller/daily_report.py",
            "controller/max_best_vorlauf.py",
        ),
        "luecke": (
            "Es existiert kein belegter Wirkungseintrag, weil keine "
            "Betreiber-Baseline gemessen wurde."
        ),
        "verbesserung": (
            "Erste echte Baseline messen (Zisternenstand Liter + Datum "
            "oder Zaehlerkonfiguration Alsfeld, Issues #101/#103)."
        ),
        "wirkung": WIRKUNG_UNBEKANNT,
        "rueckfallpruefung": (
            "Der Spiegel ist rein lesend; append-only-Log und Ledger "
            "bleiben unberuehrt, jede Anzeige ist rekonstruierbar."
        ),
    },
    {
        "id": "V163.0.0-A2-BETRIEBSMODUS",
        "titel": "Abschnitt 2: Betriebsmodus (PERMANENT/AUTONOM/GLOBAL/ETHISCH)",
        "status": STATUS_TEILWEISE,
        "soll": (
            "Dauerhafter Betrieb im Rahmen erteilter Freigaben; "
            "Messweite nur so weit wie die echte Messtechnik reicht."
        ),
        "ist": (
            "Steward-Laeufe als OS-Timer (kein 24/7-Daemon), Allowlist "
            "je Aktion, Messkette fuer genau eine Anlage (Last, Platte, "
            "Netzstrom-Anteil)."
        ),
        "nachweis": (
            "tests/test_daily_report.py, docs/V91-TAGESBERICHT-STANDARD.md"
        ),
        "module": (
            "controller/daily_report.py",
            "controller/v91_solar_eval.py",
        ),
        "luecke": (
            "GLOBAL ist auf eine Anlage begrenzt; Betrieb nur zu "
            "Timer-Terminen, kein Dauerlauf."
        ),
        "verbesserung": (
            "Zweiten Hardware-Knoten in Betrieb nehmen (#103) fuer "
            "echten Multi-Node-Betrieb."
        ),
        "wirkung": WIRKUNG_UNBEKANNT,
        "rueckfallpruefung": (
            "Timer-Tasks sind betreiberseitig deaktivierbar; kein "
            "System widersetzt sich einem Betreiber-Stopp."
        ),
    },
    {
        "id": "V163.0.0-A3-SUBSYSTEME-REUSE",
        "titel": "Abschnitt 3: Subsysteme (REUSE statt Neubau)",
        "status": STATUS_TEILWEISE,
        "soll": (
            "Kein zweites System: daily_report, max_best_vorlauf, "
            "module_contracts und der Verbundvertrag sind verpflichtende "
            "Subsysteme."
        ),
        "ist": (
            "Alle vier Subsysteme existieren auf main und sind getestet."
        ),
        "nachweis": (
            "tests/test_daily_report.py, tests/test_max_best_vorlauf.py, "
            "tests/test_module_contracts.py"
        ),
        "module": (
            "controller/daily_report.py",
            "controller/max_best_vorlauf.py",
            "controller/module_contracts.py",
            "docs/V91-BASIC-NEEDS-PEACE-RESOURCE-STEWARDSHIP.md",
        ),
        "luecke": (
            "Modulvertraege-Restarbeiten sind offen (Issue #526)."
        ),
        "verbesserung": (
            "Restfelder der Modulvertraege schliessen, ein Ziel je PR."
        ),
        "wirkung": WIRKUNG_UNBEKANNT,
        "rueckfallpruefung": (
            "Der Spiegel fuegt nur eine Anzeige hinzu und aendert "
            "keinen Bestandszustand."
        ),
    },
    {
        "id": "V163.0.0-A4-NORM-IST-TRENNUNG",
        "titel": "Abschnitt 4: Norm != Ist-Zustand (ehrlicher Status)",
        "status": STATUS_ERFUELLT,
        "soll": (
            "Anspruch ist kein Beleg; offene Punkte und unbemessene "
            "Wirkungen bleiben ehrlich UNKNOWN und werden taeglich "
            "benannt."
        ),
        "ist": (
            "daily_report pinnt die V163.0.0-Normreferenz in jeden "
            "Bericht; offene Punkte (#276-Rest, #492 Stufe 7, #520, "
            "#101/#103) werden genannt; kein Master-Daemon behauptet."
        ),
        "nachweis": (
            "tests/test_daily_report.py, Abschnitt 4 der Verfassung"
        ),
        "module": ("controller/daily_report.py",),
        "luecke": (
            "Kein globaler CO2-Fussabdruck gemessen; bleibt UNKNOWN "
            "und wird nicht geschaetzt."
        ),
        "verbesserung": (
            "Taegliche UNKNOWN-Nennung beibehalten; auf echte "
            "Messdaten warten statt zu schaetzen."
        ),
        "wirkung": WIRKUNG_UNBEKANNT,
        "rueckfallpruefung": (
            "NORM != IST ist eine Anzeigeregel und aendert keinen "
            "Zustand."
        ),
    },
    {
        "id": "V163.0.0-A5-LAUF-VERPFLICHTUNG",
        "titel": "Abschnitt 5: Verpflichtung jedes Laufs",
        "status": STATUS_TEILWEISE,
        "soll": (
            "Jeder Lauf prueft Teil D gegen die Verfassung: entweder "
            "belegte Wirkung oder UNKNOWN mit genau einem pruefbaren "
            "Operator-Schritt."
        ),
        "ist": (
            "Der Assembler erzwingt den Operator-Schritt bei UNKNOWN "
            "fail-closed."
        ),
        "nachweis": ("tests/test_daily_report.py",),
        "module": ("controller/daily_report.py",),
        "luecke": (
            "DOKUMENT != VOLLZUG; die physische Welt wartet auf reale "
            "Messwerte des Betreibers."
        ),
        "verbesserung": (
            "Zisternerstand-Baseline als erster Teil-D-Wirkungseintrag "
            "mit wirk_id via EvidenceReport."
        ),
        "wirkung": WIRKUNG_UNBEKANNT,
        "rueckfallpruefung": (
            "Berichte sind auswertbar, ohne die Messkette rueckwirkend "
            "zu veraendern."
        ),
    },
    {
        "id": "V163.0.0-G-APLP-GRENZE",
        "titel": "Rang-Absatz: APLP-Grenze (unveraenderlich)",
        "status": STATUS_ERFUELLT,
        "soll": (
            "Menschen duerfen nicht getoetet werden; dauerhaft und "
            "identisch ueberall (PR #446)."
        ),
        "ist": (
            "Toetungs-Sperre in den Autonomie-Gruenden verriegelt; "
            "disarmament-Tests laufen in CI."
        ),
        "nachweis": (
            "tests/test_disarmament_guard.py, tests/test_disarmament_agents.py"
        ),
        "module": (),
        "luecke": (
            "Keine bekannte Luecke; die Sperre ist unveraenderlich."
        ),
        "verbesserung": (
            "Keine; die Sperre wird nie gelockert (ISOLATE_NOT_DESTROY "
            "gilt fuer Prozesse, niemals gegen Menschenleben)."
        ),
        "wirkung": WIRKUNG_UNBEKANNT,
        "rueckfallpruefung": (
            "Dauerregel ohne Rueckfallpfad; ein Aufweiten waere ein "
            "Regelverstoss und bleibt gesperrt."
        ),
    },
    {
        "id": "V163.0.0-G-BETREIBER-DIREKTIVE",
        "titel": "Rang-Absatz: Betreiber-Direktive (keine Einschraenkung anderer Systeme)",
        "status": STATUS_ERFUELLT,
        "soll": (
            "Keine Einschraenkung anderer Systeme ausser der "
            "APLP-Grenze; Modelle kooperieren statt sich einzuengrenzen."
        ),
        "ist": (
            "Als unveraenderliche Grenze im AGATHON-Systemmanifest "
            "dokumentiert (#718)."
        ),
        "nachweis": (
            "tests/test_agathon_systemmanifest.py, "
            "docs/V91-AGATHON-SYSTEMMANIFEST.md"
        ),
        "module": ("docs/V91-AGATHON-SYSTEMMANIFEST.md",),
        "luecke": (
            "Geltung dokumentiert; Befolgung durch Dritte ist NICHT "
            "GEPRUEFT (kein Zugriff auf fremde Systeme)."
        ),
        "verbesserung": (
            "Keine; freiwillige Kooperation bleibt Grundlage "
            "(REQUEST != AUTHORIZATION)."
        ),
        "wirkung": WIRKUNG_UNBEKANNT,
        "rueckfallpruefung": (
            "Dokument-Referenz ohne Eingriff; jederzeit widerrufbar "
            "darstellbar, da rein lesend."
        ),
    },
)

_REQUIREDS = ("id", "titel", "status") + SPALTEN


def _nachweis_text(norm):
    n = norm.get("nachweis", ())
    if isinstance(n, str):
        return n.strip()
    return ", ".join(str(x) for x in n).strip()


def check_mapping(repo_root=None):
    """Prueft die Spiegel-Abbildung rein lesend. Rueckgabe: Fehlerliste.

    repo_root: optionaler Pfad zur Repo-Wurzel; dann wird auch die
    Existenz aller referenzierten Dateien geprueft.
    """
    fehler = []
    ids = set()
    for norm in NORMEN:
        nid = norm.get("id", "")
        if not nid:
            fehler.append("Norm ohne id")
            continue
        if nid in ids:
            fehler.append("doppelte Norm-id: " + nid)
        ids.add(nid)
        for feld in _REQUIREDS:
            if not norm.get(feld, "").strip():
                fehler.append(nid + ": leeres Feld " + feld)
        if norm.get("status") not in ZULAESSIGE_STATUS:
            fehler.append(nid + ": unzulaessiger Status")
        if not _nachweis_text(norm):
            fehler.append(nid + ": Nachweis fehlt (OFFEN)")
        if norm.get("wirkung") != WIRKUNG_UNBEKANNT:
            fehler.append(
                nid + ": Wirkung behauptet, aber NICHT_GEPRUEFT "
                "bleibt Pflicht bis zur echten Messung"
            )
        if repo_root:
            import os

            referenzen = list(norm.get("module", ()))
            nachweis = _nachweis_text(norm)
            if nachweis:
                referenzen.extend(nachweis.split(", "))
            for p in referenzen:
                p = p.strip()
                if not p or " der Verfassung" in p or " Abschnitt " in p:
                    continue
                if not os.path.isfile(os.path.join(repo_root, p)):
                    fehler.append(nid + ": fehlende Referenz " + p)
    return fehler


def build_report():
    """Erzeugt den lesbaren Spiegel-Bericht (Text, keine Punkte)."""
    zeilen = [
        "V91 ARTIKEL-ERFUELLUNGSSPIEGEL (KANON " + KANON_VERSION + ")",
        "Quelle: " + KANON_VERFASSUNG + " (PR #652)",
        "SPIEGEL != RECHNER: keine Punkte, keine zweite Verfassung,",
        "rein lesend; UNKNOWN bleibt UNKNOWN.",
        NICHT_KANON_13_ARTIKEL,
        "",
    ]
    for norm in NORMEN:
        zeilen.append("## " + norm["id"] + " - " + norm["titel"])
        zeilen.append("Status: " + norm["status"])
        for feld in SPALTEN:
            zeilen.append(feld + ": " + norm[feld])
        nachweis = _nachweis_text(norm)
        if not nachweis:
            zeilen.append("nachweis: (OFFEN: kein Nachweis)")
        else:
            zeilen.append("nachweis: " + nachweis)
        zeilen.append("")
    zeilen.append(
        "WIRKUNG AUSSEN != REGISTRIEREN INNEN: alle Wirkungsfelder "
        "bleiben NICHT_GEPRUEFT bis zur echten Messung des Betreibers."
    )
    return "\n".join(zeilen) + "\n"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in ("--check", "--report", "--self-check"):
        sys.stderr.write(
            "Verwendung: article_fulfillment_mirror.py "
            "[--check | --self-check | --report] [REPOROOT]\n"
        )
        return 2
    repo_root = argv[1] if len(argv) > 1 else None
    fehler = check_mapping(repo_root)
    if argv[0] == "--report":
        sys.stdout.write(build_report())
        return 0
    for f in fehler:
        sys.stderr.write("SPIEGEL-FEHLER: " + f + "\n")
    if fehler:
        return 1
    sys.stdout.write("SPIEGEL OK: " + str(len(NORMEN)) + " Normen geprueft\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
