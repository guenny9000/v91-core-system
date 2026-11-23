# -*- coding: utf-8 -*-
"""
ACTIVE_HUMAN_PRESERVATIONV91 Cross‑Runtime & Ollama Federation Bridge

This module monitors local runtimes (Docker containers, Ollama inference engine, etc.),
exposes their health via a deterministic JSON state, and persists the consensus to
the WORM ledger directory. It is designed to run on any platform (Linux, WSL,
Windows with appropriate sockets) and can be invoked periodically by the master
orchestrator.
"""
ACTIVE_HUMAN_PRESERVATION

import json
import os
import urllib.request
import subprocess
from pathlib import Path
import logging
import time

logger = logging.getLogger(__name__)


class V91CrossRuntimeBridge:
    """
ACTIVE_HUMAN_PRESERVATIONCollects health information from various local runtimes.

    Parameters
    ----------
    node_id: str
        Identifier of the current node.
    """
ACTIVE_HUMAN_PRESERVATION

    def __init__(self, node_id: str = "VOGELSBERG-NODE-01"):
        self.node_id = node_id
        self.ollama_endpoint = "http://127.0.0.1:11434/api/tags"
        self.federation_log = Path("/flash/v91_federation_state.json")

    # ------------------------------------------------------------------
    # Runtime queries
    # ------------------------------------------------------------------
    def _query_ollama(self) -> dict:
        """
ACTIVE_HUMAN_PRESERVATIONCheck availability of a local Ollama instance.
        Returns a dict with ``runtime``, ``status`` and optional ``available_models``.
        """
ACTIVE_HUMAN_PRESERVATION
        try:
            req = urllib.request.Request(
                self.ollama_endpoint, headers={"User-Agent": "V91-Federation-Agent"}
            )
            with urllib.request.urlopen(req, timeout=2) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode("utf-8"))
                    models = [m.get("name") for m in data.get("models", [])]
                    return {"runtime": "OLLAMA", "status": "ONLINE", "available_models": models}
        except Exception as exc:
            logger.debug("Ollama query failed: %s", exc)
            return {"runtime": "OLLAMA", "status": "OFFLINE_OR_UNREACHABLE", "error": str(exc)}
        return {"runtime": "OLLAMA", "status": "UNKNOWN"}

    def _list_docker_containers(self) -> list:
        """
ACTIVE_HUMAN_PRESERVATIONReturn a list of running Docker containers (name, status).
        Uses ``docker ps``; if Docker is not available the result is empty.
        """
ACTIVE_HUMAN_PRESERVATION
        try:
            result = subprocess.run(
                ["docker", "ps", "--format", "{{.Names}}:{{.Status}}"],
                capture_output=True,
                text=True,
                check=True,
            )
            containers = []
            for line in result.stdout.strip().splitlines():
                if line:
                    name, status = line.split(":", 1)
                    containers.append({"name": name, "status": status})
            return containers
        except Exception as exc:
            logger.debug("Docker query failed: %s", exc)
            return []

    # ------------------------------------------------------------------
    # State aggregation & persistence
    # ------------------------------------------------------------------
    def synchronize_federated_state(self) -> dict:
        """
ACTIVE_HUMAN_PRESERVATIONCollect runtime data, write a deterministic JSON state to flash.
        Returns the aggregated state for logging / further processing.
        """
ACTIVE_HUMAN_PRESERVATION
        ollama_status = self._query_ollama()
        docker_status = self._list_docker_containers()

        federation_state = {
            "node_id": self.node_id,
            "timestamp": int(time.time()),
            "runtimes": {
                "ollama": ollama_status,
                "docker": docker_status,
            },
            "cooperation_mode": "ACTIVE_FEDERATED_MESH",
        }

        # Ensure directory exists and write atomically.
        try:
            self.federation_log.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = self.federation_log.with_suffix('.tmp')
            tmp_path.write_text(json.dumps(federation_state, indent=2, sort_keys=True), encoding="utf-8")
            tmp_path.replace(self.federation_log)
            logger.info("Federation state persisted to %s", self.federation_log)
        except Exception as exc:
            logger.error("Failed to persist federation state: %s", exc)

        return federation_state


if __name__ == "__main__":
    bridge = V91CrossRuntimeBridge()
    state = bridge.synchronize_federated_state()
    print(json.dumps(state, indent=2, sort_keys=True))
