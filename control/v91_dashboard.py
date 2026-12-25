#!/usr/bin/env python3
"""
V91 Real‑Time Dashboard Daemon
Path: /opt/v91-core-system/control/v91_dashboard.py
Description: Minimal HTTP server that serves a web page displaying the latest entries
from the immutable WORM ledger. Provides a verifiable, real‑world view of system activity.
All operations are read‑only; no human‑killing logic.
"""

import json, hashlib, time
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler

LEDGER_PATH = Path("/flash/v91_worm_audit.ledger")
HOST = "127.0.0.1"
PORT = 8080

def load_latest_entries(limit: int = 50):
    if not LEDGER_PATH.exists():
        return []
    with LEDGER_PATH.open("r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]
    return lines[-limit:]

class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_response(404)
            self.end_headers()
            return
        entries = load_latest_entries()
        # Build simple HTML page
        html = "<html><head><title>V91 Dashboard</title></head><body>"
        html += f"<h1>V91 Real‑Time Dashboard</h1><p>Generated at {time.strftime('%Y-%m-%d %H:%M:%S')}</p>"
        html += "<pre style='background:#f0f0f0;padding:10px;'>" + "\n".join(entries) + "</pre>"
        html += "</body></html>"
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(html.encode('utf-8'))

def run_server():
    server = HTTPServer((HOST, PORT), DashboardHandler)
    print(f"[i] V91 Dashboard listening on http://{HOST}:{PORT}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        print("[i] V91 Dashboard stopped")

if __name__ == "__main__":
    raise SystemExit(2)
