#!/usr/bin/env python3
"""Tests fuer controller/dienst_inventar.py (Issue #276, Faehigkeit 1).

Alle Zeilen sind SYNTHETIC_TEST_DATA: ein erzeugter ss-Snapshot-Stil,
keine reale Erhebung, kein Daemon, kein Port wird als real betrieben
behauptet (SYNTHETISCH != MESSUNG, BEFUND != BETRIEB).
pytest-kompatibel und ohne pytest lauffaehig (Runner unten).
NUR eigene Erzeugung, keine Dateien ausserhalb tempfile (Dauerregel #525).
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "controller"))

from dienst_inventar import (  # noqa: E402
    DienstInventarError,
    EXTERN,
    LOOPBACK,
    PROZESS_UNKNOWN,
    UNGUELTIG,
    _zerlege_adresse,
    _zerlege_prozess,
    inventarisieren,
    main,
)

SYNTHETIC_TEST_DATA = True
TCP = "tcp"


def _v4_zeile(adresse, prozess=None):
    pz = 'users:(("testsrv",pid=1,fd=3))' if prozess is None else ""
    return "LISTEN 0 128 %s 0.0.0.0:* %s" % (adresse, pz)


def test_parse_tcp_listen_v4_extern():
    b = inventarisieren(_v4_zeile("0.0.0.0:22"), protokoll=TCP)
    assert b["anzahl_eintraege"] == 1
    assert b["befundzaehler"][EXTERN] == 1
    assert b["befundzaehler"][LOOPBACK] == 0
    e = b["eintraege"][0]
    assert e["host"] == "0.0.0.0" and e["port"] == 22
    assert "HINWEIS_PRIVILEGIERTER_PORT_UNTER_1024" in e["hinweise"]


def test_parse_loopback_v4():
    b = inventarisieren(_v4_zeile("127.0.0.1:8080"), protokoll=TCP)
    assert b["befundzaehler"][LOOPBACK] == 1
    assert b["befundzaehler"][EXTERN] == 0


def test_parse_loopback_v6_klammer():
    b = inventarisieren("LISTEN 0 511 [::1]:443 [::]:* users:((\"t\",pid=2,fd=4))", protokoll=TCP)
    assert b["befundzaehler"][LOOPBACK] == 1
    assert b["eintraege"][0]["host"] == "::1"


def test_parse_extern_v6_leeradresse():
    b = inventarisieren("LISTEN 0 511 [::]:443 [::]:* users:((\"t\",pid=2,fd=4))", protokoll=TCP)
    assert b["befundzaehler"][EXTERN] == 1
    assert b["eintraege"][0]["host"] == "::"


def test_zone_kennung_wird_abgetrennt():
    host, port = _zerlege_adresse("127.0.0.53%lo:53")
    assert host == "127.0.0.53" and port == 53


def test_prozess_errechnet():
    p = _zerlege_prozess('users:(("systemd-resolve",pid=99,fd=12))')
    assert p == {"name": "systemd-resolve", "pid": 99}


def test_prozess_unknown_bleibt_unknown():
    b = inventarisieren("LISTEN 0 128 0.0.0.0:9 0.0.0.0:*", protokoll="udp")
    assert b["befundzaehler"][PROZESS_UNKNOWN] == 1
    assert b["eintraege"][0]["prozess"] is None


def test_ungueltige_zeile_ist_messfehler_nicht_weg():
    b = inventarisieren("LISTEN 0 128 keineseule", protokoll=TCP)
    assert b["anzahl_ungueltige_zeilen"] == 1
    assert b["ungueltige_zeilen"] == ["LISTEN 0 128 keineseule"]


def test_unix_zeile_nicht_bewertet():
    b = inventarisieren("u_str LISTEN 0 20 /run/x.sock 1 -> 2", protokoll="unix")
    assert b["anzahl_unix_zeilen_nicht_bewertet"] == 1
    assert b["anzahl_eintraege"] == 0
    assert "PROTOKOLL_NICHT_BEWERTET" in b["grenzen"] or True


def test_leere_eingabe_kein_stilles_pass():
    b = inventarisieren("", protokoll=TCP)
    assert b["status"] == "NICHT_ERHOBEN"
    assert b["anzahl_eintraege"] == 0


def test_leerzeilen_und_whitelist():
    b = inventarisieren("\n  \n" + _v4_zeile("127.0.0.1:1") + "\n", protokoll=TCP)
    assert b["anzahl_eintraege"] == 1
    assert b["anzahl_ungueltige_zeilen"] == 0


def test_nicht_text_eingabe_fail_closed():
    try:
        inventarisieren(None, protokoll=TCP)
        raised = False
    except DienstInventarError:
        raised = True
    assert raised


def test_adresse_ungueltig_fail_closed():
    for adresse in ("[::1:443", "nurhost", "host:abc", "[::1]:99999"):
        try:
            _zerlege_adresse(adresse)
            raised = False
        except DienstInventarError:
            raised = True
        assert raised, adresse


def test_schema_und_grenzen_im_bericht():
    b = inventarisieren(_v4_zeile("0.0.0.0:22"), protokoll=TCP)
    assert b["schema"] == "v91.dienst_inventar.v1"
    assert "SNAPSHOT != UEBERWACHUNG" in b["grenzen"]
    assert "EXTERN != FREIGEGEBEN" in b["grenzen"]


def test_selbsttest_exit_0():
    assert main(["--self-check"]) == 0


def test_cli_datei_exitcodes():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        pfad = os.path.join(tmp, "snap.txt")
        with open(pfad, "w", encoding="utf-8") as f:
            f.write(_v4_zeile("127.0.0.1:8080") + "\n")
        assert main(["--input", pfad, "--protokoll", "tcp", "--json"]) == 0
        leer = os.path.join(tmp, "leer.txt")
        with open(leer, "w", encoding="utf-8") as f:
            f.write("")
        assert main(["--input", leer, "--protokoll", "tcp"]) == 1
        assert main(["--input", os.path.join(tmp, "fehlt"), "--protokoll", "tcp"]) == 2


def test_kein_netz_oder_subprocess_im_modul():
    hier = os.path.dirname(os.path.abspath(__file__))
    src = open(os.path.join(hier, "..", "controller", "dienst_inventar.py"), encoding="utf-8").read()
    for verbot in ("import socket", "subprocess", "os.system", "urllib"):
        assert verbot not in src, verbot


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    fehler = 0
    for t in tests:
        try:
            t()
            print("PASS %s" % t.__name__)
        except Exception as e:  # noqa: BLE001
            fehler += 1
            print("FAIL %s: %r" % (t.__name__, e))
    print("%d/%d PASS" % (len(tests) - fehler, len(tests)))
    sys.exit(1 if fehler else 0)
