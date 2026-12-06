"""V91 Daemon: Messung -> Policy -> Ledger, plus Dashboard auf Port 8080. Fail-safe: Fehler = keine Aktion."""
import json, os, shutil, sys, threading, time, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ledger import Ledger
from policy import PolicyEngine

def collect(ledger):
    v = ledger.verify()
    du = shutil.disk_usage("/")
    m = {"ledger_valid": 1 if v["valid"] else 0, "ledger_entries": v["entries"],
         "disk_used_ratio": round(du.used / du.total, 4)}
    if hasattr(os, "getloadavg"):
        m["load_1m"] = round(os.getloadavg()[0], 2)
    return m

class V91:
    def __init__(self, ledger_path="ledger.jsonl", policy_path="policies.json", dry_run=False):
        self.ledger = Ledger(ledger_path)
        self.engine = PolicyEngine(policy_path, dry_run=dry_run)
        self.last = {}
        self.ticks = 0

    def tick(self):
        try:
            m = collect(self.ledger)
            res = self.engine.evaluate(m)
            for a in res["actions"]:
                self.ledger.append("ACTION", a)
            for s in res["skipped"]:
                self.ledger.append("RULE_SKIPPED", s)
            self.ledger.append("TICK", {"metrics": m, "actions": len(res["actions"])})
            self.ticks += 1
            self.last = {"metrics": m, **res}
        except Exception:
            traceback.print_exc(file=sys.stderr)   # keine Fehlaktion, nur sichtbar machen

    def status(self):
        v = self.ledger.verify()
        return {"status": "OK" if v["valid"] else "FAIL", "ledger": v,
                "ticks": self.ticks, "last": self.last, "ts": time.time()}

def make_handler(app):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            s = app.status()
            if self.path == "/status":
                body, ct = json.dumps(s, indent=2).encode(), "application/json"
            else:
                body = (f"<html><body style='font-family:monospace'><h2>V91 Status: {s['status']}</h2>"
                        f"<pre>{json.dumps(s, indent=2)}</pre></body></html>").encode()
                ct = "text/html; charset=utf-8"
            self.send_response(200); self.send_header("Content-Type", ct)
            self.send_header("Content-Length", str(len(body))); self.end_headers()
            self.wfile.write(body)
        def log_message(self, *a): pass
    return H

def main():
    dry = "--dry-run" in sys.argv
    interval = float(os.environ.get("V91_INTERVAL", "30"))
    app = V91(dry_run=dry)
    srv = ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("V91_PORT", "8080"))), make_handler(app))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    app.ledger.append("START", {"dry_run": dry, "interval": interval})
    print(f"[V91][INFO] laeuft, Dashboard http://127.0.0.1:8080 (dry_run={dry})")
    try:
        while True:
            app.tick(); time.sleep(interval)
    except KeyboardInterrupt:
        app.ledger.append("STOP", {})

if __name__ == "__main__":
    main()
