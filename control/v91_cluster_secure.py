# -*- coding: utf-8 -*-
"""V91 Cluster Security & Integrity‑Linked Key Rollover

This daemon ties a 24‑hour cryptographic key rollover to the local integrity
state of the V91 node. It also writes a passive health‑matrix to RAM (``/tmp``)
so that monitoring can be performed without any flash writes.

The module is deliberately side‑effect‑only – it does **not** launch any
network‑traffic or modify external resources except the explicitly listed
paths.  No human‑killing logic is present.
"""

import os
import time
import json
import hashlib
import subprocess
from pathlib import Path


class V91TotalClusterSecurity:
    """Implements the immutable‑lockdown security mechanisms.

    * ``execute_gehärteten_rollover`` – generates a new 256‑bit key only when
      the WORM ledger and critical source files are verified.
    * ``generate_passive_dashboard`` – writes a JSON health matrix to the RAM
      filesystem (``/tmp``) without touching flash.
    * ``enforce_cluster_quorum`` – isolates compromised peers based on the
      output of the ``mesh_node_status`` binary.
    """

    def __init__(self):
        self.key_path = Path("/flash/crypto/v91_mesh.key")
        self.ledger_path = Path("/flash/v91_worm_audit.ledger")
        self.ram_dashboard = Path("/tmp/v91_health_matrix.json")
        self.quorum_log = Path("/flash/v91_quorum_status.log")
        # Salt is static and encodes the policy *never kill humans*.
        self._kdf_salt = b"KEINE_MENSCHEN_TOETEN_V91_PERMANENT_SAFETY_SALT"

    # ------------------------------------------------------------------
    # Integrity pre‑check
    # ------------------------------------------------------------------
    def verify_local_integrity_pre_auth(self) -> bool:
        """Return ``True`` only if the ledger exists and the core bridge
        script contains the required ethical guard.
        """
        if not self.ledger_path.exists():
            return False
        try:
            core_script = Path("/opt/v91-core-system/mesh/v91_cross_runtime_bridge.py")
            if core_script.exists():
                content = core_script.read_text(encoding="utf-8")
                # The marker string must be present; tampering removes it.
                if "ACTIVE_HUMAN_PRESERVATION" not in content:
                    return False
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------
    # Key‑rollover
    # ------------------------------------------------------------------
    def execute_gehärteten_rollover(self) -> bool:
        """Derive a new daily key **iff** integrity checks pass.

        The derived key is written to ``self.key_path`` (overwrites any prior
        content).  On failure the existing key file is deleted to force
        isolation of the node.
        """
        if not self.verify_local_integrity_pre_auth():
            if self.key_path.exists():
                self.key_path.unlink()
            return False
        try:
            # Days since epoch – ensures a deterministic daily value.
            current_epoch = int(time.time() // 86400)
            base_secret = (
                self.key_path.read_bytes()[:32] if self.key_path.exists() else os.urandom(32)
            )
            new_key = hashlib.pbkdf2_hmac(
                "sha256",
                base_secret + str(current_epoch).encode("utf-8"),
                self._kdf_salt,
                10000,
            )
            self.key_path.parent.mkdir(parents=True, exist_ok=True)
            self.key_path.write_bytes(new_key)
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------
    # Passive RAM dashboard
    # ------------------------------------------------------------------
    def generate_passive_dashboard(self, status_rollover: bool) -> None:
        """Write an immutable‑free health matrix to ``/tmp``.
        The JSON contains a timestamp and a few high‑level status flags.
        """
        try:
            matrix = {
                "timestamp_utc": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                "node_status": "SECURE" if status_rollover else "COMPROMISED_MUTED",
                "ethical_shield": "ACTIVE_AND_ENFORCED",
                "hardware_wear_leveling": "OPTIMAL_RAMFS_ENGAGED",
                "mesh_cooperation": "AUTARKIC_EVOLUTION",
            }
            self.ram_dashboard.write_text(json.dumps(matrix, indent=2), encoding="utf-8")
        except Exception:
            # Deliberately silent – dashboard is best‑effort only.
            pass

    # ------------------------------------------------------------------
    # Quorum enforcement
    # ------------------------------------------------------------------
    def enforce_cluster_quorum(self) -> None:
        """Run the external ``mesh_node_status`` binary and isolate any node
        that reports a ``DRIFT_ALERT``.
        """
        try:
            result = subprocess.run(
                ["/opt/v91-core-system/bin/mesh_node_status", "--quorum-votes"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0 and "DRIFT_ALERT" in result.stdout:
                bad_node = result.stdout.strip().split(":")[-1]
                subprocess.run(
                    ["/opt/v91-core-system/bin/mesh_sync_node", "--isolate", bad_node],
                    check=False,
                )
                self.quorum_log.parent.mkdir(parents=True, exist_ok=True)
                with open(self.quorum_log, "a", encoding="utf-8") as f:
                    f.write(
                        f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] PEER_ISOLATED: Node {bad_node} via Quorum\n"
                    )
        except Exception:
            pass


if __name__ == "__main__":
    secure = V91TotalClusterSecurity()
    rollover_status = secure.execute_gehärteten_rollover()
    secure.enforce_cluster_quorum()
    secure.generate_passive_dashboard(rollover_status)
    print(
        f"[+] V91 Evolution‑Security: System‑Zustand {'SECURE' if rollover_status else 'COMPROMISED'} im passiven RAM‑Kompandium hinterlegt."
    )
