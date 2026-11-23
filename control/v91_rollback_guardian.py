#!/usr/bin/env python3
"""V91 Rollback Guardian Daemon / Utility

Automatically restores previous stable states for V91 daemons upon update failure.
All actions are logged immutably to the WORM ledger. No human‑killing logic is present.
"""

import os
import shutil
import json
from datetime import datetime
from typing import Callable, Optional

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BACKUP_ROOT = "/opt/v91-core-system/backups"
LEDGER_PATH = "/flash/v91_worm_audit.ledger"

def _ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)

def _log_worm_event(event_type: str, details: dict) -> None:
    entry = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "event": event_type,
        "details": details,
        "node_status": "SECURE",
    }
    try:
        _ensure_dir(os.path.dirname(LEDGER_PATH))
        with open(LEDGER_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception:
        # Logging must never raise – silence any failure.
        pass

def create_backup(target_file: str) -> Optional[str]:
    """Create a timestamped backup of *target_file* inside ``BACKUP_ROOT``.
    Returns the path of the backup file or ``None`` if the target does not exist.
    """
    if not os.path.isfile(target_file):
        return None
    _ensure_dir(BACKUP_ROOT)
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    filename = os.path.basename(target_file)
    backup_path = os.path.join(BACKUP_ROOT, f"{filename}_{timestamp}.bak")
    shutil.copy2(target_file, backup_path)
    return backup_path

def rollback_file(target_file: str, backup_path: str) -> bool:
    """Restore *target_file* from *backup_path*.
    Returns ``True`` on success, ``False`` otherwise and logs the outcome.
    """
    if backup_path and os.path.isfile(backup_path):
        try:
            shutil.copy2(backup_path, target_file)
            _log_worm_event("ROLLBACK_SUCCESS", {"target": target_file, "restored_from": backup_path})
            return True
        except Exception as e:
            _log_worm_event("ROLLBACK_FAILED", {"target": target_file, "reason": str(e)})
            return False
    _log_worm_event("ROLLBACK_FAILED", {"target": target_file, "reason": "backup_not_found"})
    return False

def safe_update_and_verify(
    target_file: str,
    update_action: Callable[[], bool],
    verify_action: Optional[Callable[[], bool]] = None,
) -> bool:
    """Wrap an update routine with automatic backup/rollback.

    * ``update_action`` – callable that performs the update and returns ``True`` on success.
    * ``verify_action`` – optional callable that returns ``True`` if the system is healthy after the update.

    The function creates a backup before the update, logs the attempt, and on any exception or verification failure
    restores the previous version from the backup.
    """
    backup_path = create_backup(target_file)
    _log_worm_event("UPDATE_STARTED", {"target": target_file, "backup": backup_path})

    try:
        update_ok = update_action()
        if not update_ok:
            raise RuntimeError("Update action reported failure")
        if verify_action is not None:
            if not verify_action():
                raise RuntimeError("Post‑update verification failed")
        _log_worm_event("UPDATE_COMPLETED", {"target": target_file})
        return True
    except Exception as exc:
        _log_worm_event("UPDATE_EXCEPTION", {"target": target_file, "error": str(exc)})
        if backup_path:
            rollback_file(target_file, backup_path)
        return False

# ---------------------------------------------------------------------------
# Example usage (executed only when run as a script, not when imported).
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # Example placeholder – real daemons should import this module and call ``safe_update_and_verify``.
    print("V91 Rollback Guardian ready – import this module and wrap your update logic with safe_update_and_verify().")
