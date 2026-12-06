# V91 Kern (Stdlib, Python 3.11+)
Test:      python3 -m unittest test_v91
Start:     python3 daemon.py            (Dry-Run: --dry-run; Intervall: V91_INTERVAL=30)
Dashboard: http://127.0.0.1:8080  (/status = JSON)
Pruefen:   python3 ledger.py verify
Dauerbetrieb: v91.service nach /etc/systemd/system/, dann: systemctl enable --now v91
