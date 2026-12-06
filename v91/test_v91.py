import json, tempfile, unittest, os
from ledger import Ledger
from policy import PolicyEngine, validate
from daemon import V91

P = {"version": "1.0", "rules": [
    {"id": "a", "condition": "metrics.error_rate > 0.05", "action": "rebalance_nodes", "priority": 1},
    {"id": "b", "condition": "unauthorized > 10", "action": "isolate_node", "priority": 10},
    {"id": "c", "condition": "x < 1 and y > 2 or z == 5", "action": "alert"}]}

class T(unittest.TestCase):
    def test_chain_and_tamper(self):
        d = tempfile.mkdtemp(); L = Ledger(f"{d}/l.jsonl")
        for i in range(5): L.append("E", {"i": i})
        self.assertTrue(L.verify()["valid"])
        t = open(L.path).read().replace('"i": 2', '"i": 9'); open(L.path, "w").write(t)
        r = L.verify(); self.assertFalse(r["valid"]); self.assertEqual(r["broken_at_line"], 3)
    def test_priority_order_and_determinism(self):
        e = PolicyEngine(P); m = {"error_rate": 0.1, "unauthorized": 11}
        r1, r2 = e.evaluate(m), e.evaluate(m)
        self.assertEqual(r1, r2)
        self.assertEqual([a["rule_id"] for a in r1["actions"]], ["b", "a"])
    def test_missing_metric_skips_not_fires(self):
        r = PolicyEngine(P).evaluate({})
        self.assertEqual(r["actions"], [])
        self.assertEqual({s["rule_id"] for s in r["skipped"]}, {"a", "b", "c"})
    def test_and_or(self):
        e = PolicyEngine(P)
        self.assertEqual(len(e.evaluate({"x": 0, "y": 3})["actions"]), 1)
        self.assertEqual(len(e.evaluate({"z": 5})["actions"]), 1)
        self.assertEqual(len(e.evaluate({"x": 0, "y": 1})["actions"]), 0)
    def test_allowlist_and_injection(self):
        bad = {"rules": [{"id": "x", "condition": "a > 1", "action": "rm_rf"}]}
        with self.assertRaises(ValueError): validate(bad)
        inj = {"rules": [{"id": "x", "condition": "__import__('os').system('id') > 1", "action": "alert"}]}
        with self.assertRaises(ValueError): validate(inj)
    def test_dry_run_flag(self):
        a = PolicyEngine(P, dry_run=True).evaluate({"unauthorized": 99})["actions"][0]
        self.assertTrue(a["dry_run"])
    def test_daemon_tick_and_tamper_alert(self):
        d = tempfile.mkdtemp(); pj = f"{d}/p.json"
        json.dump({"rules": [{"id": "lb", "condition": "ledger_valid < 1", "action": "alert", "priority": 10}]}, open(pj, "w"))
        app = V91(f"{d}/l.jsonl", pj); app.tick()
        self.assertEqual(app.status()["status"], "OK")
        t = open(app.ledger.path).read().replace("TICK", "TIKK"); open(app.ledger.path, "w").write(t)
        app.tick()  # Messung sieht kaputte Kette -> Alert-Regel, Append an defekte Kette bleibt sichtbar FAIL
        self.assertEqual(app.status()["status"], "FAIL")

if __name__ == "__main__": unittest.main(verbosity=2)
