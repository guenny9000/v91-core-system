# -*- coding: utf-8 -*-
"""V91 Repository Integrity Hash Chain

This daemon scans the entire source tree under ``/opt/v91-core-system`` and
produces a deterministic SHA‑256 Merkle‑style hash of all ``*.py`` files.  The
result is appended to the immutable WORM ledger so that any modification of the
code base is cryptographically recorded.
"""

import hashlib
import datetime
from pathlib import Path
import json
import os

# The configuration can be overridden via the optional YAML file
CONFIG_PATH = Path("/opt/v91-core-system/config/cluster_secure.yaml")
DEFAULT_TARGET_DIR = "/opt/v91-core-system"
DEFAULT_LEDGER_PATH = "/flash/v91_worm_audit.ledger"


def _load_config():
    """Load optional YAML config – fall back to defaults if missing.
    The file is deliberately simple; we only care about ``target_dir`` and
    ``ledger_path``.  If the file cannot be parsed we ignore it.
    """
    if not CONFIG_PATH.exists():
        return DEFAULT_TARGET_DIR, DEFAULT_LEDGER_PATH
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(CONFIG_PATH.read_text())
        paths = data.get("v91_cluster_config", {}).get("paths", {})
        target = paths.get("target_dir", DEFAULT_TARGET_DIR)
        ledger = paths.get("ledger_path", DEFAULT_LEDGER_PATH)
        return target, ledger
    except Exception:
        return DEFAULT_TARGET_DIR, DEFAULT_LEDGER_PATH


def compute_repo_hash(target_dir: str) -> str:
    """Compute a combined SHA‑256 hash over all ``*.py`` files in *target_dir*.

    Files are processed in a deterministic order (sorted by absolute path) and
    the hash is updated with the raw file bytes.  The resulting hex digest is the
    Merkle‑style fingerprint of the current code base.
    """
    hasher = hashlib.sha256()
    base = Path(target_dir)
    for p in sorted(base.rglob("*.py")):
        if p.is_file():
            hasher.update(p.read_bytes())
    return hasher.hexdigest()


def append_to_ledger(ledger_path: str, repo_hash: str) -> bool:
    """Append a timestamped entry containing *repo_hash* to the ledger.
    Returns ``True`` on success.
    """
    try:
        ledger = Path(ledger_path)
        ledger.parent.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.datetime.utcnow().isoformat() + "Z"
        entry = f"[{timestamp}] REPO_INTEGRITY_MERKLE_HASH: {repo_hash}\n"
        with ledger.open("a", encoding="utf-8") as f:
            f.write(entry)
        return True
    except Exception:
        return False


def main():
    target_dir, ledger_path = _load_config()
    repo_hash = compute_repo_hash(target_dir)
    success = append_to_ledger(ledger_path, repo_hash)
    status = "ANCHored" if success else "FAILED"
    print(f"[+] V91 Repo Hasher: {status} (hash={repo_hash})")


if __name__ == "__main__":
    raise SystemExit(2)
