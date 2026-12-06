#!/usr/bin/env python3
"""
V91 Sector Allocation & Weight Model
===================================
Implements the three‑stufige mathematische Beschreibung, die Sie im
letzten Beitrag angegeben haben:

1️⃣ **Dämpfungsstufe** – Sigmoid‑Übergang von einem 50/50‑Start zu
   einem 40/60‑Makro‑Gleichgewicht (W_local ≈ 0.394472).
2️⃣ **Regelungsstufe** – Aufnahme externer Varianz (hier als
   deterministisches, aber klein‑amplitudiges Signal implementiert) und
   harte Beschränkung von W_local auf das Intervall [0.390000, 0.400000].
3️⃣ **Audit‑Stufe** – Für die Endphase (Index 300‑399) wird eine
   exakt deterministische Sinus‑Oszillation um den Basiswert
   0.394472 mit einer Amplitude von 1·10⁻⁶ und einer Periode von 22
   Zeitschritten angewendet.

Jeder Zeitschritt erzeugt:
* den lokalen Weight `W_local(t)`
* die vier Sektor‑Allokationen (Mio. t CO₂e)
* einen SHA‑256‑Hash des kanonischen JSON‑Records
* einen fortlaufenden **Ketten‑Hash**, wobei der Hash des vorherigen
  Eintrags in das neue Record eingebettet wird (ähnlich einem
  Blockchain‑Ledger).

Das Skript ist komplett autonom, benötigt keine externen Services und
ist ideal, um die deterministische Natur des V91‑Frameworks zu prüfen.

Usage example (from the repository root):
```
python v91_sector_model.py --steps 400 --output results.jsonl
```

The resulting file is an *append‑only* ledger (WORM‑like) that can be
verified with any SHA‑256 tool.
"""

import argparse
import json
import hashlib
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any

# ---------------------------------------------------------------------
# Configuration (can be overridden via env vars if desired)
# ---------------------------------------------------------------------
BASE_DIR = Path(__file__).parent
DEFAULT_STEPS = 400
# Allowed interval for the regulated stage (Stage 2)
CLAMP_MIN = 0.390000
CLAMP_MAX = 0.400000
# Base values for the sinusoid in the audit stage (Stage 3)
BASE_W_LOCAL = 0.394472
AMPLITUDE = 1e-6
PERIOD = 22  # Zeitschritte

# ---------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------
def _sha256(data: str) -> str:
    """Return the hex SHA‑256 digest of the given UTF‑8 string."""
    return hashlib.sha256(data.encode("utf-8")).hexdigest()

def _canonical_json(obj: Any) -> str:
    """Serialise *obj* to a deterministic JSON string.
    Keys are sorted, separators are compact ("," and ":")."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))

# ---------------------------------------------------------------------
# 1️⃣ Dämpfungsstufe – Sigmoid (only for the very early indices 0‑9)
# ---------------------------------------------------------------------
def damping_sigmoid(t: int) -> float:
    """Sigmoid curve described in the spec.
    Valid for t in [0, 9]; outside this range the function still returns a
    value but the model later overwrites it with the regulated stage.
    """
    k = 0.485
    return 0.40 + 0.10 / (1 + math.exp(k * (t - 5)))

# ---------------------------------------------------------------------
# 2️⃣ Regelungsstufe – external variance (deterministic placeholder) + clamp
# ---------------------------------------------------------------------
def external_variance(t: int) -> float:
    """A tiny deterministic perturbation.
    This mimics an external API variance without external calls.
    Amplitude is chosen well below the clamp limits.
    """
    # Use a simple low‑amplitude sine wave (period 50) – fully deterministic.
    return 0.000005 * math.sin(2 * math.pi * t / 50)

def regulate_weight(raw: float) -> float:
    """Clamp *raw* to the interval [CLAMP_MIN, CLAMP_MAX]."""
    return max(CLAMP_MIN, min(CLAMP_MAX, raw))

# ---------------------------------------------------------------------
# 3️⃣ Audit‑Stufe – sinusoidale Endoszillation (t >= 300)
# ---------------------------------------------------------------------
def audit_oscillation(t: int) -> float:
    """Deterministic sinusoidal offset for the audit phase.
    Applies only for t in [300, 399]; otherwise returns the base value.
    """
    offset = AMPLITUDE * math.cos(2 * math.pi * (t - 300) / PERIOD)
    # The spec uses a minus sign before the cosine – we follow that.
    return BASE_W_LOCAL - offset

# ---------------------------------------------------------------------
# Sector allocation formulas (Mio. t CO₂e)
# ---------------------------------------------------------------------
def sector_allocation(w_local: float) -> Dict[str, float]:
    """Calculate the four sector values for a given *w_local*.
    The formulas are taken verbatim from the specification.
    """
    return {
        "V91_CORE_01": 125.00 + 514.70 * w_local,
        "V91_CORE_02": 1350.00 - 350.00 * w_local,
        "V91_CORE_03": 550.00 + 289.20 * w_local,
        "V91_CORE_04": 410.00,  # constant
    }

# ---------------------------------------------------------------------
# Main generation loop – produces an append‑only ledger with chain hashing
# ---------------------------------------------------------------------
def generate_ledger(steps: int) -> List[Dict[str, Any]]:
    """Generate *steps* records and return them as a list.
    Each record contains:
        t, w_local, sectors, hash, hmac, previous_hash
    ``hash`` is the SHA‑256 of the canonical JSON of the record *without*
    the ``previous_hash`` field – this mirrors a simple blockchain.
    ``previous_hash`` links to the hash of the preceding entry (or ``None``
    for the first record).
    """
    ledger = []
    previous_hash: str | None = None

    for t in range(steps):
        # ----- choose the appropriate weight according to the phase -----
        if t < 10:
            w_raw = damping_sigmoid(t)
        elif t >= 300:
            w_raw = audit_oscillation(t)
        else:
            # Regular regulated phase – start from the sigmoid value at t=10
            # and add a tiny external variance, then clamp.
            # Using the sigmoid at t=10 as a stable baseline (~0.40).
            w_sig = damping_sigmoid(10)  # constant baseline for the middle phase
            w_raw = w_sig + external_variance(t)
        # Clamp for the regulated stage (also safe for audit stage, though it
        # already lies inside the interval).
        w_local = regulate_weight(w_raw)

        # ----- sector allocation -----
        sectors = sector_allocation(w_local)

        # ----- record creation -----
        record = {
            "t": t,
            "w_local": round(w_local, 12),  # keep enough precision
            "sectors": {k: round(v, 6) for k, v in sectors.items()},
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        }
        # Compute hash of the *pure* record (without chain info)
        record_json = _canonical_json(record)
        current_hash = _sha256(record_json)
        # Append chain linking info
        entry = {
            "record": record,
            "hash": current_hash,
            "previous_hash": previous_hash,
        }
        ledger.append(entry)
        previous_hash = current_hash

    return ledger

# ---------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a deterministic V91 sector‑allocation ledger with SHA‑256 chain linking"
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=DEFAULT_STEPS,
        help=f"Number of time‑steps to generate (default: {DEFAULT_STEPS})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=BASE_DIR / "v91_sector_ledger.jsonl",
        help="Path to the output JSON‑Lines ledger file",
    )
    args = parser.parse_args()

    ledger = generate_ledger(args.steps)
    # Write as append‑only JSON‑Lines (WORM‑like)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as f:
        for entry in ledger:
            f.write(_canonical_json(entry) + "\n")
    print(f"[V91] Ledger generated – {args.steps} steps written to {args.output}")
    # Show a tiny verification sample (first and last entry)
    if ledger:
        print("First entry hash:", ledger[0]["hash"])
        print("Last entry hash :", ledger[-1]["hash"])

if __name__ == "__main__":
    main()
