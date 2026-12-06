'''Telemetry Server for V91 Core System

Provides a FastAPI application exposing health and Prometheus metrics.
The server is intended to be run as a separate process (e.g., systemd unit)
or imported and started from the main autpilot if desired.
''' 

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, PlainTextResponse
from prometheus_client import Counter, Gauge, generate_latest, CONTENT_TYPE_LATEST
import uvicorn
import os
import json
import logging

# Initialize logger
logger = logging.getLogger("v91.telemetry")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
formatter = logging.Formatter('%(asctime)s %(levelname)s %(message)s')
handler.setFormatter(formatter)
logger.addHandler(handler)

# Prometheus metrics
REQUEST_COUNT = Counter('v91_requests_total', 'Total number of HTTP requests')
DRIFT_INDEX = Gauge('v91_drift_index', 'Current drift index')
HARMONY_SCORE = Gauge('v91_harmony_score', 'System harmony score')
WORM_SEQ = Gauge('v91_worm_sequence', 'Current WORM sequence number')
LAST_ACTION = Gauge('v91_last_action_timestamp', 'Timestamp of last action')

app = FastAPI(title="V91 Telemetry Server", version="1.0.0")

@app.get("/healthz", response_class=JSONResponse)
async def health_check():
    """Basic health endpoint – returns status and some key metrics."""
    REQUEST_COUNT.inc()
    # In a real deployment pull these from shared state or a singleton.
    health = {
        "status": "healthy",
        "drift_index": DRIFT_INDEX._value.get(),
        "harmony_score": HARMONY_SCORE._value.get(),
        "worm_sequence": WORM_SEQ._value.get(),
        "last_action": LAST_ACTION._value.get(),
    }
    logger.info("Health check served: %s", health)
    return health

@app.get("/metrics")
async def metrics():
    """Expose Prometheus metrics."""
    REQUEST_COUNT.inc()
    data = generate_latest()
    return PlainTextResponse(content=data, media_type=CONTENT_TYPE_LATEST)

def run(host: str = "0.0.0.0", port: int = 8091):
    """Run the telemetry server.
    Called from a systemd unit or directly via ``python -m core.telemetry_server``.
    """
    logger.info("Starting telemetry server on %s:%d", host, port)
    uvicorn.run(app, host=host, port=port)

if __name__ == "__main__":
    # Allow quick debugging via ``python core/telemetry_server.py``
    run()
