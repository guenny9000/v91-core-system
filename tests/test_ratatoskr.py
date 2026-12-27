"""Tests fuer controller/ratatoskr.py (5 Informationszustaende + Fencing)."""
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from controller import ratatoskr
from controller.evidenz_integritaet_record import EvidenzFehler


def verifizierter_beleg(ergebnis="0.404", quelle="quelle-a",
                        pruefer="pruefer-b", locator="ledger://probe/1"):
    return {
        "quelle": quelle,
        "zeitstempel": "2026-12-27T12:00:00+00:00",
        "umfang": "eine Messung",
        "konfidenz": 0.9,
        "reproduzierbare_evidenz": {"methode": "nachmessen", "locator": locator},
        "pruefer": pruefer,
        "entscheidung": "aufnahme",
        "ergebnis": ergebnis,
    }


def beobachteter_beleg():
    return {
        "quelle": "quelle-a",
        "zeitstempel": "2026-12-27T12:00:00+00:00",
        "umfang": "einmalige Ablesung",
        "konfidenz": 0.4,
        "reproduzierbare_evidenz": {"methode": "ablesen",
                                    "locator": "ablesung://2026-12-27"},
        "pruefer": "quelle-a",
        "entscheidung": "notiz",
        "ergebnis": "0.8 kW",
    }


def claim(**overrides):
    base = {
        "claim_id": "t-1",
        "behauptung": "erneuerbarer Anteil messbar",
        "quelle": "quelle-a",
        "belege": [verifizierter_beleg()],
    }
    base.update(overrides)
    return base


class KlassifikationTest(unittest.TestCase):
    def test_verifiziert(self):
        erg = ratatoskr.klassifiziere_claim(claim())
        self.assertEqual(erg["zustand"], ratatoskr.Z_VERIFIED)
        self.assertEqual(erg["schema"], ratatoskr.SCHEMA)

    def test_plausible_bei_beobachtet(self):
        erg = ratatoskr.klassifiziere_claim(claim(belege=[beobachteter_beleg()]))
        self.assertEqual(erg["zustand"], ratatoskr.Z_PLAUSIBLE)

    def test_unknown_bei_nur_behauptung(self):
        beleg = verifizierter_beleg()
        del beleg["reproduzierbare_evidenz"]
        erg = ratatoskr.klassifiziere_claim(claim(belege=[beleg]))
        self.assertEqual(erg["zustand"], ratatoskr.Z_UNKNOWN)

    def test_unknown_bei_leeren_belegen(self):
        erg = ratatoskr.klassifiziere_claim(claim(belege=[]))
        self.assertEqual(erg["zustand"], ratatoskr.Z_UNKNOWN)

    def test_rejected_bei_widerlegtem_verifiziertem_beleg(self):
        erg = ratatoskr.klassifiziere_claim(
            claim(belege=[], widerlegt_durch=[verifizierter_beleg()]))
        self.assertEqual(erg["zustand"], ratatoskr.Z_REJECTED)

    def test_conflict_bei_widerspruch(self):
        erg = ratatoskr.klassifiziere_claim(
            claim(widerlegt_durch=[verifizierter_beleg()]))
        self.assertEqual(erg["zustand"], ratatoskr.Z_CONFLICT)

    def test_conflict_bei_strittigen_belegen(self):
        b1 = verifizierter_beleg(ergebnis="0.404")
        b2 = verifizierter_beleg(ergebnis="0.9", pruefer="pruefer-c")
        erg = ratatoskr.klassifiziere_claim(claim(belege=[b1, b2]))
        self.assertEqual(erg["zustand"], ratatoskr.Z_CONFLICT)

    def test_alle_zustaende_in_konstante(self):
        self.assertEqual(
            set(ratatoskr.ZUSTAENDE),
            {"VERIFIED", "PLAUSIBLE", "UNKNOWN", "CONFLICT", "REJECTED"})


class AutoHochstufungTest(unittest.TestCase):
    def test_unknown_niemals_automatisch_verifiziert(self):
        c = claim(belege=[])
        for _ in range(100):
            erg = ratatoskr.klassifiziere_claim(c)
            self.assertEqual(erg["zustand"], ratatoskr.Z_UNKNOWN)
        self.assertIn("NIE", erg["auto_hochstufung"])

    def test_kein_hochstufung_durch_wiederholung_mit_behauptung(self):
        beleg = verifizierter_beleg()
        del beleg["reproduzierbare_evidenz"]
        c = claim(belege=[beleg])
        for _ in range(100):
            self.assertEqual(ratatoskr.klassifiziere_claim(c)["zustand"],
                             ratatoskr.Z_UNKNOWN)


class KonfliktLoesungTest(unittest.TestCase):
    def test_mehrheit_loest_konflikt_nicht(self):
        ref = verifizierter_beleg(ergebnis="widerlegt", pruefer="pruefer-w")
        c = claim(
            belege=[verifizierter_beleg(pruefer="p%d" % i,
                                        locator="ledger://probe/%d" % i)
                    for i in range(5)],
            widerlegt_durch=[ref],
        )
        self.assertEqual(ratatoskr.klassifiziere_claim(c)["zustand"],
                         ratatoskr.Z_CONFLICT)
        ohne = ratatoskr.bewerte_mit_klaerung(
            c, {"menschliche_klaerung": True})
        self.assertEqual(ohne["zustand"], ratatoskr.Z_CONFLICT)

    def test_klaerung_mit_verifiziertem_beleg_loest_auf(self):
        ref = verifizierter_beleg(ergebnis="widerlegt", pruefer="pruefer-w")
        c = claim(widerlegt_durch=[ref])
        neu = ratatoskr.bewerte_mit_klaerung(c, {
            "menschliche_klaerung": True,
            "aufgehobene_widerlegung_locator": ["ledger://probe/1"],
            "verifizierter_beleg": verifizierter_beleg(
                pruefer="pruefer-mensch", locator="ledger://klaerung/1"),
        })
        self.assertNotEqual(neu["zustand"], ratatoskr.Z_CONFLICT)

    def test_klaerung_ohne_aufhebung_bleibt_konflikt(self):
        ref = verifizierter_beleg(ergebnis="widerlegt", pruefer="pruefer-w")
        c = claim(widerlegt_durch=[ref])
        neu = ratatoskr.bewerte_mit_klaerung(c, {
            "menschliche_klaerung": True,
            "verifizierter_beleg": verifizierter_beleg(pruefer="pruefer-mensch"),
        })
        self.assertEqual(neu["zustand"], ratatoskr.Z_CONFLICT)

    def test_klaerung_ohne_menschlich_raise(self):
        c = claim(widerlegt_durch=[verifizierter_beleg()])
        with self.assertRaises(ratatoskr.RatatoskrFehler):
            ratatoskr.bewerte_mit_klaerung(c, {"verifizierter_beleg": {}})

    def test_nicht_konflikt_bleibt_unberuehrt(self):
        c = claim()
        erg = ratatoskr.bewerte_mit_klaerung(c, None)
        self.assertEqual(erg["zustand"], ratatoskr.Z_VERIFIED)


class ValidierungTest(unittest.TestCase):
    def test_kein_objekt(self):
        with self.assertRaises(ratatoskr.RatatoskrFehler):
            ratatoskr.klassifiziere_claim(["kein", "dict"])

    def test_pflichtfelder_fehlen(self):
        with self.assertRaises(ratatoskr.RatatoskrFehler) as cm:
            ratatoskr.klassifiziere_claim({"claim_id": "x"})
        self.assertIn("PFLICHTFELDER_FEHLEN", str(cm.exception))

    def test_handgesetzter_zustand_abgelehnt(self):
        with self.assertRaises(ratatoskr.RatatoskrFehler) as cm:
            ratatoskr.klassifiziere_claim(claim(zustand="VERIFIED"))
        self.assertIn("UNZULAESSIG", str(cm.exception))

    def test_handgesetzter_status_abgelehnt(self):
        with self.assertRaises(ratatoskr.RatatoskrFehler):
            ratatoskr.klassifiziere_claim(claim(status="VERIFIED"))

    def test_unbekanntes_feld(self):
        with self.assertRaises(ratatoskr.RatatoskrFehler) as cm:
            ratatoskr.klassifiziere_claim(claim(geheimnis="x"))
        self.assertIn("UNBEKANNTES_FELD", str(cm.exception))

    def test_belege_keine_liste(self):
        with self.assertRaises(ratatoskr.RatatoskrFehler):
            ratatoskr.klassifiziere_claim(claim(belege="x"))

    def test_beleg_mit_status_feld_raise_evidenz(self):
        beleg = verifizierter_beleg()
        beleg["status"] = "VERIFIZIERT"
        with self.assertRaises(EvidenzFehler):
            ratatoskr.klassifiziere_claim(claim(belege=[beleg]))


class FencingTest(unittest.TestCase):
    def setUp(self):
        self.gate = ratatoskr.FencingGate(["modul-b"], epoch=1)
        self.store = {}

    def test_beobachten_lernen_austauschen_ohne_freigabe(self):
        for fn in (self.gate.beobachten, self.gate.lernen,
                   self.gate.austauschen):
            erg = fn("modul-a", {})
            self.assertTrue(erg["erlaubt"])
            self.assertFalse(erg["schreibfreigabe_noetig"])

    def test_token_nur_fuer_autorisiert(self):
        tok = self.gate.token_ausstellen("modul-b")
        self.assertEqual(tok["epoch"], 1)
        with self.assertRaises(ratatoskr.RatatoskrFehler):
            self.gate.token_ausstellen("modul-a")

    def test_schreiben_mit_gueltigem_token(self):
        tok = self.gate.token_ausstellen("modul-b")
        erg = self.gate.geschuetzter_eintrag(self.store, "k", {"v": 1},
                                             "modul-b", tok)
        self.assertEqual(erg["entscheidung"], "ERLAUBT")
        self.assertTrue(erg["geschrieben"])
        self.assertIn("k", self.store)

    def test_schreiben_ohne_token_verweigert(self):
        erg = self.gate.geschuetzter_eintrag(self.store, "k", {"v": 1},
                                             "modul-b", None)
        self.assertEqual(erg["entscheidung"], "VERWEIGERT")
        self.assertFalse(erg["geschrieben"])
        self.assertEqual(self.store, {})

    def test_schreiben_ohne_schreibrecht_verweigert(self):
        erg = self.gate.geschuetzter_eintrag(self.store, "k", {"v": 1},
                                             "modul-a", {"akteur": "modul-a",
                                                         "epoch": 1})
        self.assertEqual(erg["entscheidung"], "VERWEIGERT")
        self.assertFalse(erg["geschrieben"])

    def test_stale_token_fenced_out(self):
        tok = self.gate.token_ausstellen("modul-b")
        self.gate.epoch_hochzaehlen()
        erg = self.gate.geschuetzter_eintrag(self.store, "k", {"v": 1},
                                             "modul-b", tok)
        self.assertEqual(erg["entscheidung"], "FENCED_OUT")
        self.assertFalse(erg["geschrieben"])
        self.assertEqual(self.store, {})

    def test_zukuenftige_epoche_unzulaessig(self):
        erg = self.gate.geschuetzter_eintrag(
            self.store, "k", {"v": 1}, "modul-b",
            {"akteur": "modul-b", "epoch": 99})
        self.assertEqual(erg["entscheidung"], "UNZULAESSIG")
        self.assertFalse(erg["geschrieben"])

    def test_fremder_token_akteur_verweigert(self):
        tok = self.gate.token_ausstellen("modul-b")
        erg = self.gate.geschuetzter_eintrag(self.store, "k", {"v": 1},
                                             "modul-b", {**tok, "akteur": "x"})
        self.assertEqual(erg["entscheidung"], "VERWEIGERT")

    def test_kein_akteur_raise(self):
        with self.assertRaises(ratatoskr.RatatoskrFehler):
            ratatoskr.FencingGate([])
        with self.assertRaises(ratatoskr.RatatoskrFehler):
            self.gate.beobachten("", {})


class KooperationsProbeTest(unittest.TestCase):
    def test_probe_zwei_module_kooperativ(self):
        probe = ratatoskr.kooperativ_probe()
        self.assertEqual(probe["schema"], ratatoskr.PROBE_SCHEMA)
        namen = [m["name"] for m in probe["module"]]
        self.assertEqual(len(namen), 2)
        self.assertNotEqual(namen[0], namen[1])
        z = probe["zusammenfassung"]
        self.assertTrue(z["beobachten_ohne_freigabe"])
        self.assertTrue(z["schreiben_mit_gueltigem_token"])
        self.assertTrue(z["schreiben_ohne_token_verweigert"])
        self.assertTrue(z["stale_token_fenced_out"])
        self.assertTrue(z["unknown_keine_auto_hochstufung"])
        self.assertEqual(probe["store_groesse"], 2)
        self.assertEqual(probe["echte_wirkung"], "NICHT_GEPRUEFT")
        entscheidungen = [t.get("entscheidung") for t in probe["trace"]
                          if "entscheidung" in t]
        self.assertIn("ERLAUBT", entscheidungen)
        self.assertIn("VERWEIGERT", entscheidungen)
        self.assertIn("FENCED_OUT", entscheidungen)


class SelfCheckTest(unittest.TestCase):
    def test_self_check_pass(self):
        erg = ratatoskr.self_check()
        self.assertEqual(erg["self_check"], "PASS")
        self.assertEqual(erg["echte_messung"], "NICHT_GEPRUEFT")
        self.assertEqual(len(erg["zustaende"]), 5)

    def test_cli_self_check_exit0(self):
        import subprocess
        r = subprocess.run(
            [sys.executable, "-m", "controller.ratatoskr", "--self-check"],
            capture_output=True, text=True,
            cwd=str(pathlib.Path(__file__).resolve().parents[1]))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('"PASS"', r.stdout)

    def test_cli_claim_unknown_exit3(self):
        import subprocess
        cwd = str(pathlib.Path(__file__).resolve().parents[1])
        r = subprocess.run(
            [sys.executable, "-m", "controller.ratatoskr", "--claim",
             json.dumps(claim(belege=[]))],
            capture_output=True, text=True, cwd=cwd)
        self.assertEqual(r.returncode, 3)
        self.assertIn('"UNKNOWN"', r.stdout)


if __name__ == "__main__":
    unittest.main()
