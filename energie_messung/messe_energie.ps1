# V91 Energie-Messung (PowerShell, korrigierte Fassung)
# Misst alle 60 Sekunden GPU-Leistung (nvidia-smi), CPU-Last und RAM-Nutzung.
# Fehlt ein Wert, wird NA geschrieben und NICHT 0 (0 W wäre eine falsche Messung).
# Zeitstempel in UTC, Datei in UTF-8.

param(
    [string]$Ausgabe = "C:\V91\energie_log.csv",
    [int]$IntervallSekunden = 60
)

$ordner = Split-Path $Ausgabe -Parent
if (-not (Test-Path $ordner)) { New-Item -ItemType Directory -Path $ordner | Out-Null }

if (-not (Test-Path $Ausgabe)) {
    "zeitstempel_utc,gpu_watt,cpu_prozent,ram_mb_genutzt" | Out-File -FilePath $Ausgabe -Encoding utf8
}

while ($true) {
    $zeitstempel = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")

    # GPU-Leistung (erste GPU; bei mehreren GPUs nur die erste Zeile)
    $gpu = "NA"
    try {
        $ausgabeSmi = & nvidia-smi --query-gpu=power.draw --format=csv,noheader,nounits 2>$null
        if ($LASTEXITCODE -eq 0 -and $ausgabeSmi) {
            $erste = ($ausgabeSmi | Select-Object -First 1).Trim()
            if ($erste -match '^\d+(\.\d+)?$') { $gpu = $erste }
        }
    } catch { $gpu = "NA" }

    # CPU-Auslastung (CIM statt veraltetem Get-WmiObject)
    $cpu = "NA"
    try {
        $cpuWert = (Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average
        if ($null -ne $cpuWert) { $cpu = [math]::Round($cpuWert, 1) }
    } catch { }

    # RAM-Nutzung in MB
    $ram = "NA"
    try {
        $os = Get-CimInstance Win32_OperatingSystem
        $ram = [math]::Round(($os.TotalVisibleMemorySize - $os.FreePhysicalMemory) / 1024)
    } catch { }

    "$zeitstempel,$gpu,$cpu,$ram" | Add-Content -Path $Ausgabe -Encoding utf8
    Write-Host "[$zeitstempel] GPU: $gpu W | CPU: $cpu % | RAM: $ram MB"

    Start-Sleep -Seconds $IntervallSekunden
}
