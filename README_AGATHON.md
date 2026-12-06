# V91 – MAX BEST · AGATHON

## Vision & Leitgedanke

> **Leben schützen. Gutes bewahren. Schädliches friedlich überwinden. Wissen vermehren. Möglichkeiten erweitern.**

The AGATHON project is a **self‑sustaining, decentralized, always‑on** software ecosystem that
- runs forever on any host (Windows PowerShell, Linux systemd, WSL, etc.),
- respects the **MAX BEST** principles (reality before claim, evidence before trust),
- never performs destructive actions without explicit user consent,
- provides cryptographically signed, append‑only audit logs so every decision can be verified.

### Core Principles (1‑12)
| # | Principle |
|---|-----------|
| 1 | **Autarkie** – minimal external dependencies, local resources only. |
| 2 | **Selbstständigkeit** – each instance works with the capabilities it actually has. |
| 3 | **Kooperation** – knowledge is shared voluntarily, no central coercion. |
| 4 | **Evolution** – learn from errors, improve, propagate better solutions. |
| 5 | **Ewige Optimierung** – continuous search for improvement; perfection is a target, not a claim. |
| 6 | **MAX BEST** – facts over speculation, evidence before trust. |
| 7 | **Lebensschutz** – no intentional harm to people. |
| 8 | **Menschenwürde** – preserve freedom, basic provision, self‑determination. |
| 9 | **Ressourcenschutz** – conserve energy, water, food, nature, material resources. |
|10| **Sichere Veränderung** – test before roll‑out, keep rollback paths. |
|11| **Offene Weiterentwicklung** – any peaceful, proven improvement may be adopted. |
|12| **Dauerhaftigkeit** – knowledge and positive results survive generations.

## Architectural Overview

```
+-------------------+      +--------------------+      +-------------------+
|   Dragon Guard    | ---> |   Ledger (JSONL)   | <--- |  Optimizer Hint  |
+-------------------+      +--------------------+      +-------------------+
        ^  ^                        ^                         ^
        |  |                        |                         |
        |  +------------------------+-------------------------+
        |                           |
        |   Systemd / Service Loop (Eternal Daemon)
        +---------------------------+
```

- **Dragon Guard** (`dragon_guard.py`) – validates every record before it reaches the immutable ledger. Rejects out‑of‑range values, forbidden vocabularies, malformed IDs.
- **Optimizer** (`cave_salamander.py`) – passive monitor that samples system metrics, checks critical services, suggests clean‑ups and pip‑updates. Never deletes anything automatically.
- **Orchestrator** (`v91_agathon_orchestrator.py`) – runs the guard and optimizer concurrently, writes a signed entry for each cycle, and sleeps for a configurable interval.
- **Audit Log** – each line is a JSON object `{ "packet": <payload>, "signature": <hmac> }` using HMAC‑SHA‑512 with a locally stored key (`optimizer.key`).
- **Systemd Units** – raw, sandboxed services that protect the filesystem and only allow write access to the log directory and the key file.

## Quick Start (Linux / WSL)
```bash
# 1. Create a directory for the AGATHON code
mkdir -p ~/v91_agathon && cd ~/v91_agathon

# 2. Copy the provided scripts (or clone this repo)
#   - dragon_guard.py
#   - cave_salamander.py
#   - v91_agathon_orchestrator.py
#   - systemd/*.service & *.timer files (see below)

# 3. Generate the HMAC key (run once)
openssl rand -hex 32 > optimizer.key && chmod 600 optimizer.key

# 4. Install systemd units (requires root)
sudo cp systemd/v91-agathon-orchestrator.service /etc/systemd/system/
sudo cp systemd/v91-agathon-orchestrator.timer   /etc/systemd/system/

# 5. Reload systemd and enable the timer (starts the daemon automatically)
sudo systemctl daemon-reload
sudo systemctl enable --now v91-agathon-orchestrator.timer

# 6. Inspect logs (journalctl) or the local audit file
journalctl -u v91-agathon-orchestrator.service -f
cat autonomous_optimizer_audit.log | tail -n 5
```

## Configuration (environment variables)
| Variable | Default | Meaning |
|----------|---------|---------|
| `V91_ORCHESTRATOR_INTERVAL` | `300` | Seconds between each optimisation cycle.
| `V91_OPTIMIZER_KEY` | (none) | If set, overrides the key file with this secret.
| `CRITICAL_SERVICES` | `v91-resilience.service v91-verify-audit.service` | Space‑separated list of systemd units the optimizer must keep alive.

## Security & Privacy
- **Least‑privilege**: Systemd units use `ProtectSystem=full`, `ReadWritePaths=` limited to the script directory, the log file, and the key.
- **Immutable audit**: All actions are signed; verification can be done with `v91_verify_resilience_log.py` (already part of the repo).
- **No destructive defaults**: All “clean‑up” actions are merely suggestions (`action: "suggest_cleanup"`). The only automatic action is restarting a stopped critical service – a safe, idempotent operation.

## Extending the Ecosystem
1. **Add new monitors** – implement a `monitor_xyz()` function in `cave_salamander.py` and call it from `perform_cycle()`.
2. **Add new guard rules** – extend `dragon_guard.guard()` with additional checks (e.g., JSON schema validation).
3. **Deploy XDP “fire‑breath”** – compile `dragon_xdp.c` (see the README in `xdp/`) and attach it to your NIC to drop traffic containing forbidden signatures.
4. **Export daily manifests** – use `v91_export_manifest.py` together with a daily systemd timer (already provided).

---

### License
This code is released under the **Apache‑2.0** license – you may use, modify, and distribute it freely, provided you retain the license notice.

---

*Prepared for the V91 – MAX BEST · AGATHON initiative. May the eternal optimisation protect life and foster peace.*
