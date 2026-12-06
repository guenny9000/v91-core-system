#!/usr/bin/env bash
# Dependency audit script for V91 core system
# Uses pip-audit and safety to scan Python dependencies for known vulnerabilities.
# This script is intended to be run daily via a cron job.

set -euo pipefail

# Ensure we are in the project root
cd "$(dirname "${BASH_SOURCE[0]}")/.."

# Install audit tools if missing (local user install)
PYTHON_BIN=$(which python || echo python3)
PIP_BIN=$(which pip || echo pip3)

# Install pip-audit and safety in a temporary venv if not present
if ! $PYTHON_BIN -c "import pip_audit" >/dev/null 2>&1; then
  $PIP_BIN install --user pip-audit
fi
if ! $PYTHON_BIN -c "import safety" >/dev/null 2>&1; then
  $PIP_BIN install --user safety
fi

# Run pip-audit (outputs JSON)
$PYTHON_BIN -m pip_audit -r requirements.txt --format json > logs/pip_audit_$(date +%Y%m%d).json || true

# Run safety check (outputs JSON)
$PYTHON_BIN -m safety check -r requirements.txt --json > logs/safety_$(date +%Y%m%d).json || true

# Summarize findings (optional)
if [ -s logs/pip_audit_$(date +%Y%m%d).json ] || [ -s logs/safety_$(date +%Y%m%d).json ]; then
  echo "Vulnerabilities found - see logs for details."
else
  echo "No known vulnerabilities found."
fi
