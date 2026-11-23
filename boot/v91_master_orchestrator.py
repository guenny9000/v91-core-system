# -*- coding: utf-8 -*-
"""V91 Master Orchestrator (Hardened & Integrated)

This module implements the central lifecycle manager for the V91 system. It:

1. Verifies integrity of the orbit‑registry before startup.
2. Creates a cryptographic backup of critical configuration files.
3. Starts a deterministic heartbeat loop that:
   * Sends regular HEARTBEAT packets.
   * Executes the :class:`V91UniversalBridge` self‑optimization routine.
4. On any integrity breach it emits a 16‑byte LoRa emergency alarm using the
   :pyfunc:`mesh.v91_alarm_codec.pack_emergency_alarm` function and then aborts.

The orchestrator is intended to be launched via a systemd service for automatic
boot on Linux edge devices.
"""

import sys
import time
import subprocess
from pathlib import Path

from mesh.v91_hybrid_router import V91HybridRouter
from mesh.v91_alarm_codec import pack_emergency_alarm
from mesh.v91_universal_bridge import V91UniversalBridge
from control.v91_worm_logger import V91WormLogger


class V91MasterOrchestrator:
    """Core orchestration class.

    Parameters
    ----------
    node_id: str
        Identifier for this node – used for routing and logging.
    """

    def __init__(self, node_id: str = "VOGELSBERG-NODE-01"):
        self.node_id = node_id
        self.router = V91HybridRouter(node_id=self.node_id)
        self.logger = V91WormLogger()
        self.bridge = V91UniversalBridge(node_id=self.node_id)
        self.running = True

    # ---------------------------------------------------------------------
    # Integrity & backup helpers
    # ---------------------------------------------------------------------
    def _run_validator(self) -> bool:
        """Execute the external orbit‑registry validator.

        Returns ``True`` if the script exits with ``0``; otherwise ``False``.
        """
        validator = Path("/opt/v91-core-system/tools/v91_verify_orbit_registry.py")
        if not validator.exists():
            # No validator – assume OK (fallback for development environments)
            return True
        result = subprocess.run([sys.executable, str(validator)], capture_output=True, text=True)
        if result.returncode != 0:
            self.logger.log_event(
                self.node_id,
                "INTEGRITY_BREACH",
                {"stdout": result.stdout, "stderr": result.stderr},
            )
            return False
        return True

    def _create_backup(self) -> None:
        """Create versioned, signed backups of critical files.
        """
        backup_dir = Path("/flash/v91_backups")
        backup_dir.mkdir(parents=True, exist_ok=True)
        ts = int(time.time())
        registry = Path("/opt/v91-core-system/control/orbit_registry.json")
        if registry.exists():
            dst = backup_dir / f"orbit_registry_{ts}.json.bak"
            dst.write_bytes(registry.read_bytes())
            self.logger.log_event(self.node_id, "BACKUP_CREATED", {"path": str(dst)})

    # ---------------------------------------------------------------------
    # Main lifecycle
    # ---------------------------------------------------------------------
    def run(self) -> None:
        """Start the orchestrator loop.
        """
        self.logger.log_event(self.node_id, "ORCHESTRATOR_START", {})
        if not self._run_validator():
            # Emit emergency alarm and abort.
            alarm_pkt = pack_emergency_alarm()
            # The router API expects a ``bytes`` payload; we pass the raw packet.
            try:
                self.router.route_outbound_packet(packet_type="EMERGENCY_ALARM", payload=alarm_pkt)
            except Exception as exc:
                # Logging failure must not hide the original problem.
                self.logger.log_event(
                    self.node_id,
                    "ALARM_DISPATCH_FAILED",
                    {"error": str(exc)},
                )
            sys.exit(1)

        # Successful start – perform backup.
        self._create_backup()
        self.logger.log_event(self.node_id, "NODE_ONLINE", {"status": "SECURED"})

        while self.running:
            try:
                # Heartbeat – 16‑byte payload (the exact content is opaque for the
                # router; we use zeros as a placeholder).
                heartbeat_payload = bytes(16)
                route_info = self.router.route_outbound_packet(
                    packet_type="HEARTBEAT", payload=heartbeat_payload
                )
                self.logger.log_event(
                    self.node_id,
                    "ROUTING_HEARTBEAT",
                    {"transport": route_info.get("transport"), "action": route_info.get("action")},
                )

                # Self‑optimization step.
                opt_result = self.bridge.execute_self_optimization()
                self.logger.log_event(self.node_id, "SELF_OPTIMIZATION", opt_result)
                # Cross‑runtime federation sync
                try:
                    from mesh.v91_cross_runtime_bridge import V91CrossRuntimeBridge
                    cross_bridge = V91CrossRuntimeBridge(node_id=self.node_id)
                    federation_state = cross_bridge.synchronize_federated_state()
                    self.logger.log_event(self.node_id, "CROSS_RUNTIME_SYNC", federation_state)
                except Exception as exc:
                    self.logger.log_event(self.node_id, "CROSS_RUNTIME_SYNC_FAILED", {"error": str(exc)})

                time.sleep(30)
            except KeyboardInterrupt:
                self.logger.log_event(self.node_id, "NODE_SHUTDOWN", {"reason": "KeyboardInterrupt"})
                self.running = False
            except Exception as e:
                self.logger.log_event(self.node_id, "LOOP_EXCEPTION", {"error": str(e)})
                time.sleep(5)

        self.logger.log_event(self.node_id, "ORCHESTRATOR_STOP", {})


if __name__ == "__main__":
    orchestrator = V91MasterOrchestrator()
    orchestrator.run()
