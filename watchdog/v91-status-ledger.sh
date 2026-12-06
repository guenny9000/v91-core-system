#!/usr/bin/env bash
# V91 Deterministic JSON Status & WORM-Ledger Appender
# Target: WSL / Linux

set -euo pipefail

LEDGER_PATH="/var/log/v91/audit-ledger.jsonl"
APPEND_MODE=false

if [[ "${1:-}" == "--append" ]]; then
    APPEND_MODE=true
fi

# 1. Systemd-Status kompakt auslesen
SERVICES=("v91-sentinel.service" "v91-mesh-daemon.service" "v91-health-check.service" "v93-orbit-clean-engine.service")
SERVICE_JSON=""

for svc in "${SERVICES[@]}"; do
    state=$(systemctl is-active "$svc" 2>/dev/null || echo "inactive")
    SERVICE_JSON+="\"${svc}\":\"${state}\","
done
SERVICE_JSON="{${SERVICE_JSON%,}}"

# 2. Prometheus-Metriken zählen & abrufen
METRICS_STATUS="unreachable"
METRICS_COUNT=0
if command -v curl &> /dev/null; then
    if raw_metrics=$(curl -s --max-time 2 http://localhost:9191/metrics 2>/dev/null); then
        METRICS_STATUS="online"
        METRICS_COUNT=$(echo "$raw_metrics" | grep -cE "^v91_" || true)
    fi
fi

# 3. Vorherigen Hash aus dem WORM-Ledger für die Hash-Kette ermitteln
PREV_HASH="GENESIS"
if [[ -f "$LEDGER_PATH" && -s "$LEDGER_PATH" ]]; then
    last_line=$(tail -n 1 "$LEDGER_PATH")
    PREV_HASH=$(echo -n "$last_line" | sha256sum | awk '{print $1}')
fi

# 4. Deterministisches JSON-Payload bauen
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
HOST=$(hostname)
PAYLOAD="{\"timestamp\":\"${TIMESTAMP}\",\"host\":\"${HOST}\",\"prev_hash\":\"${PREV_HASH}\",\"services\":${SERVICE_JSON},\"prometheus\":{\"status\":\"${METRICS_STATUS}\",\"v91_metric_count\":${METRICS_COUNT}}}"

# SHA-256 über das Payload berechnen
ENTRY_HASH=$(echo -n "$PAYLOAD" | sha256sum | awk '{print $1}')
FINAL_JSON="${PAYLOAD%\}},\"entry_hash\":\"${ENTRY_HASH}\"}"

# 5. Ausgabe & optionales Append-Only Schreiben
echo "$FINAL_JSON"

if [[ "$APPEND_MODE" == true ]]; then
    mkdir -p "$(dirname "$LEDGER_PATH")"
    echo "$FINAL_JSON" >> "$LEDGER_PATH"
    echo "-> [WORM-LEDGER] Eintrag erfolgreich unter $LEDGER_PATH verankert." >&2
fi
