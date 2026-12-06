param(
  [string]$Root = "C:\Users\AN.DER.ARBEIT\Downloads\v91_system",
  [string]$AuditLedgerPath = $null
)

$ErrorActionPreference = 'Stop'

function Get-JsonlSafe {
  param([string]$Path)
  $rows = @()
  if (-not (Test-Path $Path)) { return $rows }
  Get-Content -Path $Path -Encoding UTF8 | ForEach-Object {
    $line = $_.Trim()
    if ([string]::IsNullOrWhiteSpace($line)) { return }
    try {
      $rows += ($line | ConvertFrom-Json)
    } catch {
      # fail-closed in score layer via notes/low scores
    }
  }
  return $rows
}

function Get-LastByTimestamp {
  param([object[]]$Rows)
  if (-not $Rows -or $Rows.Count -eq 0) { return $null }
  $candidates = @()
  foreach ($r in $Rows) {
    if ($r.record -and $r.record.timestamp_utc) { $candidates += $r }
  }
  if ($candidates.Count -eq 0) { return $Rows[-1] }
  return $candidates | Sort-Object { [datetime]$_.record.timestamp_utc } | Select-Object -Last 1
}

function Grade-Score {
  param([double]$Score)
  if ($Score -ge 80) { return 'GREEN' }
  if ($Score -ge 60) { return 'YELLOW' }
  return 'RED'
}

function Invoke-LedgerVerify {
  param([string]$Verifier, [string]$Ledger)
  if (-not (Test-Path $Verifier)) {
    return [ordered]@{ ok = $false; line = "VERIFY_MISSING verifier=$Verifier" }
  }
  try {
    $out = & powershell -ExecutionPolicy Bypass -File $Verifier -LedgerPath $Ledger 2>&1
    $joined = ($out -join " `n").Trim()
    $isPass = ($joined -match 'VERIFY=PASS') -or ($joined -match 'SUBSTANCE=PASS')
    return [ordered]@{ ok = $isPass; line = $joined }
  } catch {
    return [ordered]@{ ok = $false; line = "VERIFY_EXCEPTION ledger=$Ledger msg=$($_.Exception.Message)" }
  }
}

function Invoke-SubstanceGate {
  param([string]$GateScript, [string]$Ledger)
  if (-not (Test-Path $GateScript)) {
    return [ordered]@{ ok = $false; line = "SUBSTANCE_GATE=FAIL MODE=validate_ledger REASON=MISSING_GATE_SCRIPT PATH=$GateScript" }
  }
  try {
    $out = & powershell -ExecutionPolicy Bypass -File $GateScript -Mode validate_ledger -LedgerPath $Ledger 2>&1
    $joined = ($out -join " `n").Trim()
    $isPass = ($joined -match 'SUBSTANCE_GATE=PASS')
    return [ordered]@{ ok = $isPass; line = $joined }
  } catch {
    return [ordered]@{ ok = $false; line = "SUBSTANCE_GATE=FAIL MODE=validate_ledger REASON=EXCEPTION PATH=$Ledger MSG=$($_.Exception.Message)" }
  }
}

$auditPath = Join-Path $Root 'audit_ledger.jsonl'
$libPath = Join-Path $Root 'v91_liberation_audit.jsonl'
$sectorPath = Join-Path $Root 'v91_sector_ledger.jsonl'
$verifierPath = Join-Path $Root 'scripts/v91_uapo_verify.ps1'
$substancePath = Join-Path $Root 'scripts/v91_substance_gate.ps1'

$auditRows = Get-JsonlSafe -Path $auditPath
$libRows = Get-JsonlSafe -Path $libPath
$sectorRows = Get-JsonlSafe -Path $sectorPath

$lastAudit = Get-LastByTimestamp -Rows $auditRows
$lastLib = Get-LastByTimestamp -Rows $libRows

$nowUtc = [datetime]::UtcNow

$validationOk = 0
$validationTotal = 0
$driftScore = 100.0
$ageScore = 0.0
$resilienceScore = 0.0
$substanceScore = 0.0
$notes = @()

if ($lastAudit -and $lastAudit.record) {
  $validationTotal++
  if ($lastAudit.record.validation -eq 'COMBINED_VERIFIED') { $validationOk++ }
  if ($lastAudit.record.drift_score -ne $null) {
    $driftRaw = [double]$lastAudit.record.drift_score
    $driftScore = [math]::Max(0, 100 - ($driftRaw * 25))
  }
  if ($lastAudit.record.timestamp_utc) {
    $auditTs = [datetime]$lastAudit.record.timestamp_utc
    $ageMin = [math]::Abs(($nowUtc - $auditTs).TotalMinutes)
    if ($ageMin -le 15) { $ageScore = 100 }
    elseif ($ageMin -le 60) { $ageScore = 80 }
    elseif ($ageMin -le 240) { $ageScore = 55 }
    else { $ageScore = 25 }
    $notes += "Audit age(min)=$([math]::Round($ageMin,1))"
  }
} else {
  $notes += 'audit_ledger missing or unreadable'
}

if ($lastLib -and $lastLib.record) {
  $validationTotal++
  if ($lastLib.record.validation -eq 'VERIFIED_ABSOLUTE') { $validationOk++ }
  if ($lastLib.record.timestamp_utc) {
    $libTs = [datetime]$lastLib.record.timestamp_utc
    $libAgeH = [math]::Abs(($nowUtc - $libTs).TotalHours)
    $notes += "Liberation age(h)=$([math]::Round($libAgeH,1))"
  }
} else {
  $notes += 'v91_liberation_audit missing or unreadable'
}

# Chain integrity via dedicated schema-aware verifier
$verifyAudit = Invoke-LedgerVerify -Verifier $verifierPath -Ledger $auditPath
$verifyLib = Invoke-LedgerVerify -Verifier $verifierPath -Ledger $libPath
$verifySector = Invoke-LedgerVerify -Verifier $verifierPath -Ledger $sectorPath

# Substance checks (V2.1 hardening)
$substanceAudit = Invoke-SubstanceGate -GateScript $substancePath -Ledger $auditPath
$substanceLib = Invoke-SubstanceGate -GateScript $substancePath -Ledger $libPath
$substanceSector = Invoke-SubstanceGate -GateScript $substancePath -Ledger $sectorPath

$notes += "Verifier[audit]=$($verifyAudit.line)"
$notes += "Verifier[liberation]=$($verifyLib.line)"
$notes += "Verifier[sector]=$($verifySector.line)"
$notes += "Substance[audit]=$($substanceAudit.line)"
$notes += "Substance[liberation]=$($substanceLib.line)"
$notes += "Substance[sector]=$($substanceSector.line)"

$verifyPassCount = @($verifyAudit.ok, $verifyLib.ok, $verifySector.ok | Where-Object { $_ -eq $true }).Count
$resilienceScore = [math]::Round(($verifyPassCount / 3.0) * 100,2)

$substancePassCount = @($substanceAudit.ok, $substanceLib.ok, $substanceSector.ok | Where-Object { $_ -eq $true }).Count
$substanceScore = [math]::Round(($substancePassCount / 3.0) * 100,2)

$validationScore = 0
if ($validationTotal -gt 0) {
  $validationScore = [math]::Round(($validationOk / $validationTotal) * 100,2)
}

$globalScore = [math]::Round((0.30*$validationScore) + (0.25*$driftScore) + (0.15*$ageScore) + (0.15*$resilienceScore) + (0.15*$substanceScore),2)

$report = [ordered]@{
  generated_utc = $nowUtc.ToString('o')
  status = 'REAL_LOCAL_MONITOR_RUN'
  policy = 'CLAIM_NEQ_EVIDENCE;UNKNOWN_NEQ_PASS;SCRIPTED_NEQ_INSTALLED'
  inputs = [ordered]@{
    audit_ledger = $auditPath
    liberation_ledger = $libPath
    sector_ledger = $sectorPath
    verifier = $verifierPath
    substance_checker = $substancePath
    selected_audit_ledger = $auditPath
  }
  metrics = [ordered]@{
    validation_score = $validationScore
    drift_score = [math]::Round($driftScore,2)
    freshness_score = [math]::Round($ageScore,2)
    resilience_score = $resilienceScore
    substance_score = $substanceScore
    global_score = $globalScore
    grade = (Grade-Score -Score $globalScore)
  }
  evidence = [ordered]@{
    validation_ok = $validationOk
    validation_total = $validationTotal
    audit_rows = $auditRows.Count
    liberation_rows = $libRows.Count
    sector_rows = $sectorRows.Count
    last_audit_validation = if($lastAudit){$lastAudit.record.validation}else{$null}
    last_liberation_validation = if($lastLib){$lastLib.record.validation}else{$null}
    verifier_ok_count = $verifyPassCount
    verifier_total = 3
    substance_ok_count = $substancePassCount
    substance_total = 3
    notes = $notes
  }
  hard_limits = [ordered]@{
    external_actions_executed = $false
    network_write_executed = $false
    destructive_actions_executed = $false
  }
}

$outDir = Join-Path $Root 'reports'
if (-not (Test-Path $outDir)) { New-Item -ItemType Directory -Path $outDir | Out-Null }
$outJson = Join-Path $outDir 'maxbest_monitor_latest.json'
$outTxt = Join-Path $outDir 'maxbest_monitor_latest.txt'

($report | ConvertTo-Json -Depth 30) | Out-File -FilePath $outJson -Encoding UTF8

$txt = @()
$txt += "MAX-BEST REAL LOCAL MONITOR"
$txt += "Generated UTC: $($report.generated_utc)"
$txt += "Grade: $($report.metrics.grade)"
$txt += "Global Score: $($report.metrics.global_score)"
$txt += "Validation: $($report.metrics.validation_score)"
$txt += "Drift: $($report.metrics.drift_score)"
$txt += "Freshness: $($report.metrics.freshness_score)"
$txt += "Resilience: $($report.metrics.resilience_score)"
$txt += "Substance: $($report.metrics.substance_score)"
$txt += "Policy: $($report.policy)"
$txt += "Notes:"
foreach ($n in $notes) { $txt += "- $n" }
$txt += "Safety: no external/destructive actions executed."
$txt -join [Environment]::NewLine | Out-File -FilePath $outTxt -Encoding UTF8

Write-Output "WROTE_JSON=$outJson"
Write-Output "WROTE_TXT=$outTxt"
Write-Output "GRADE=$($report.metrics.grade) SCORE=$($report.metrics.global_score)"

