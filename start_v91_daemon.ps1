# PowerShell script to start the V91 Permanent Daemon
# ----------------------------------------------------
# Make sure the working directory is the V91 system folder
Set-Location "C:\Users\AN.DER.ARBEIT\Downloads\v91_system"

# Optional: set the HMAC key environment variable if you want a custom one
# $env:V91_AUDIT_HMAC_KEY = "my-secret-key"

# Start the daemon (runs forever). Use -NoNewWindow to keep it in the same console
# or use Start-Process -WindowStyle Hidden to run in background.
# Here we start it in a new detached PowerShell window so it survives after this script ends.
Start-Process -FilePath "powershell.exe" -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"C:\Users\AN.DER.ARBEIT\Downloads\v91_system\v91_full_orchestrator.py`"" -WindowStyle Normal

Write-Host "V91 Permanent Daemon started (background)."