"""
armaments_api.py - V91 Armaments Ban Ledger & Isolation API Skeleton
Runs in READ_ONLY_AUDIT_MODE / Simulation-Enforcement.
Endpoints:
- POST /api/v91/intervention/lockdown: Logs isolation/lockdown to WORM ledger.
- GET  /api/v91/ledger/verify: Recalculates and verifies SHA-256 chain integrity.
"""
import os
import json
import hashlib
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

LEDGER_PATH = os.path.join(os.path.dirname(__file__), "v91_armor_ban_ledger.jsonl")

def verify_ledger():
    if not os.path.exists(LEDGER_PATH):
        return {"status": "empty", "total_records": 0, "valid": True}
    
    total = 0
    prev_expected = "0" * 64
    with open(LEDGER_PATH, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get("prev_hash") != prev_expected:
                return {
                    "valid": False,
                    "error": f"Chain broken at record {line_num}",
                    "expected_prev": prev_expected,
                    "got": record.get("prev_hash")
                }
            payload_str = json.dumps(record["payload"], separators=(',', ':'), sort_keys=True)
            recomputed = hashlib.sha256((prev_expected + payload_str).encode("utf-8")).hexdigest()
            if recomputed != record.get("hash"):
                return {
                    "valid": False,
                    "error": f"Hash mismatch at record {line_num}",
                    "expected_hash": recomputed,
                    "got": record.get("hash")
                }
            prev_expected = record["hash"]
            total += 1
            
    return {
        "valid": True,
        "total_records": total,
        "tip_hash": prev_expected,
        "drift": "0.00000000/3",
        "axiom": "ISOLATE_NOT_DESTROY"
    }

class V91RequestHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code, data):
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data, indent=2).encode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/v91/ledger/verify":
            res = verify_ledger()
            self._send_json(200, res)
        else:
            self._send_json(404, {"error": "Not Found"})

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/v91/intervention/lockdown":
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)
            try:
                payload = json.loads(body.decode("utf-8"))
            except Exception as e:
                self._send_json(400, {"error": "Invalid JSON", "detail": str(e)})
                return
            
            node_id = payload.get("node_id", "UNKNOWN_NODE")
            sector = payload.get("sector", "GLOBAL_SECTOR")
            reason = payload.get("reason", "V91 Armaments & Lobby Ban Isolation")
            
            from armaments_block import enforce_armaments_ban
            record = enforce_armaments_ban(node_id, sector, reason)
            self._send_json(200, {
                "status": "ISOLATED_LOGGED",
                "message": "Enforcement entry cryptographically anchored",
                "record": record
            })
        else:
            self._send_json(404, {"error": "Not Found"})

def run_server(port=9191):
    server_address = ('', port)
    # Note: In production with mTLS, wrap socket with ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    httpd = HTTPServer(server_address, V91RequestHandler)
    print(f"V91 Armaments Isolation API listening on port {port}...")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        httpd.server_close()

if __name__ == "__main__":
    run_server()
