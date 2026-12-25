# -*- coding: utf-8 -*-
"""Local runtime probe for Ollama and Docker.

Observed failures stay UNKNOWN or OFFLINE. An empty container list is only
returned after a successful `docker ps`. This module does not write a WORM
ledger; optional JSON output is a replaceable local file.
"""

import json
import logging
import time
import urllib.request
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)


class V91CrossRuntimeBridge:
    """Collect health information from local runtimes."""

    def __init__(self, node_id: str = "VOGELSBERG-NODE-01"):
        self.node_id = node_id
        self.ollama_endpoint = "http://127.0.0.1:11434/api/tags"
        self.federation_log = Path("/flash/v91_federation_state.json")

    def _query_ollama(self) -> dict:
        """Return ONLINE only for HTTP 200. Other results stay non-healthy."""
        try:
            req = urllib.request.Request(
                self.ollama_endpoint, headers={"User-Agent": "V91-Federation-Agent"}
            )
            with urllib.request.urlopen(req, timeout=2) as response:
                if response.status == 200:
                    data = json.loads(response.read().decode("utf-8"))
                    models = [m.get("name") for m in data.get("models", [])]
                    return {"runtime": "OLLAMA", "status": "ONLINE", "available_models": models}
                return {"runtime": "OLLAMA", "status": "UNKNOWN", "http_status": response.status}
        except Exception as exc:
            logger.debug("Ollama query failed: %s", type(exc).__name__)
            return {
                "runtime": "OLLAMA",
                "status": "OFFLINE_OR_UNREACHABLE",
                "error_type": type(exc).__name__,
            }

    def _list_docker_containers(self) -> dict:
        """Return OBSERVED containers, or UNKNOWN when Docker cannot be queried."""
        try:
            result = subprocess.run(
                ["docker", "ps", "--format", "{{.Names}}:{{.Status}}"],
                capture_output=True,
                text=True,
                check=True,
            )
            containers = []
            for line in result.stdout.strip().splitlines():
                if not line:
                    continue
                name, status = line.split(":", 1)
                containers.append({"name": name, "status": status})
            return {"status": "OBSERVED", "containers": containers}
        except Exception as exc:
            logger.debug("Docker query failed: %s", type(exc).__name__)
            return {
                "status": "UNKNOWN",
                "containers": None,
                "error_type": type(exc).__name__,
            }

    def synchronize_federated_state(self) -> dict:
        """Collect runtime data and try to write replaceable local JSON."""
        federation_state = {
            "node_id": self.node_id,
            "timestamp": int(time.time()),
            "runtimes": {
                "ollama": self._query_ollama(),
                "docker": self._list_docker_containers(),
            },
            "cooperation_mode": "LOCAL_PROBE",
            "persistence": "REPLACEABLE_JSON_NOT_WORM",
        }

        try:
            self.federation_log.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = self.federation_log.with_suffix(".tmp")
            tmp_path.write_text(
                json.dumps(federation_state, indent=2, sort_keys=True),
                encoding="utf-8",
            )
            tmp_path.replace(self.federation_log)
            logger.info("Federation state persisted to %s", self.federation_log)
        except Exception as exc:
            logger.error("Failed to persist federation state: %s", type(exc).__name__)
            federation_state["persistence_error"] = type(exc).__name__

        return federation_state


if __name__ == "__main__":
    bridge = V91CrossRuntimeBridge()
    state = bridge.synchronize_federated_state()
    print(json.dumps(state, indent=2, sort_keys=True))
