#!/usr/bin/env bash
# Backup script for V91 core system
# Creates a tar.gz of the workspace and stores it in backups/ with a SHA‑512 checksum.
# Intended to be run daily via cron.

set -euo pipefail

# Determine repository root (directory of this script's parent)
REPO_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
BACKUP_DIR="$REPO_ROOT/backups"
mkdir -p "$BACKUP_DIR"

TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
ARCHIVE="$BACKUP_DIR/v91_backup_${TIMESTAMP}.tar.gz"
CHECKSUM_FILE="$ARCHIVE.sha512"

# Create archive
tar -czf "$ARCHIVE" -C "$REPO_ROOT" .
# Compute checksum
sha512sum "$ARCHIVE" > "$CHECKSUM_FILE"

echo "Backup created at $ARCHIVE (checksum stored in $CHECKSUM_FILE)"
