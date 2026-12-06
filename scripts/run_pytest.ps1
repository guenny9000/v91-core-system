# PowerShell script to run pytest for the v91-core-system repository
# This script is intended to be invoked by the v91-core.service daemon or a scheduled task.
# It runs pytest, captures output, and writes a simple log file with timestamp.

$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
# Move to repository root (one level up from the scripts folder)
Set-Location (Join-Path $repoRoot "..")

# Ensure pytest is available (installed in the current environment)
if (-not (Get-Command pytest -ErrorAction SilentlyContinue)) {
    Write-Error "pytest command not found. Ensure the Python environment with pytest is activated."
    exit 1
}

$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$logPath = Join-Path $repoRoot "pytest_log.txt"

"[$timestamp] Starting pytest..." | Out-File -FilePath $logPath -Encoding utf8 -Append

# Run pytest and capture exit code
pytest
$exitCode = $LASTEXITCODE

$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
if ($exitCode -eq 0) {
    "[$timestamp] pytest completed successfully (exit code 0)." | Out-File -FilePath $logPath -Encoding utf8 -Append
} else {
    "[$timestamp] pytest FAILED with exit code $exitCode." | Out-File -FilePath $logPath -Encoding utf8 -Append
    exit $exitCode
}
