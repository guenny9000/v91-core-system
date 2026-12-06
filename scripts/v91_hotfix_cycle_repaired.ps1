param(
  [string]$Root = "C:/Users/AN.DER.ARBEIT/Downloads/v91_system",
  [string]$AuditLedger = "C:/Users/AN.DER.ARBEIT/Downloads/v91_system/audit_ledger_repaired.jsonl"
)

$ErrorActionPreference = 'Stop'
Set-Location $Root

function Invoke-Step {
  param(
    [string]$Name,
    [scriptblock]$Action
  )
  Write-Output "[STEP] $Name"
  & $Action
}

$summary = [ordered]@{
  timestamp_utc = (Get-Date).ToUniversalTime().ToString('o')
  root = $Root
  audit_ledger = $AuditLedger
  steps = @()
  overall_ok = $true
  failures = @()
}

function Add-StepResult {
  param(
    [string]$Name,
    [string]$Output,
    [scriptblock]$Predicate,
    [string]$FailureCode
  )
  $ok = & $Predicate $Output
  $summary.steps += [ordered]@{ name=$Name; ok=$ok; output=$Output }
  if (-not $ok) {
    $summary.overall_ok = $false
    $summary.failures += "${Name}:${FailureCode}"
  }
}

Invoke-Step -Name "verify_audit" -Action {
  $out = & powershell -ExecutionPolicy Bypass -File ./scripts/v91_uapo_verify.ps1 -LedgerPath $AuditLedger 2>&1
  $joined = ($out -join " `n")
  Add-StepResult -Name 'verify_audit' -Output $joined -Predicate { param($o) $o -match 'VERIFY=PASS' } -FailureCode 'VERIFY_FAIL'
}

Invoke-Step -Name "verify_liberation" -Action {
  $out = & powershell -ExecutionPolicy Bypass -File ./scripts/v91_uapo_verify.ps1 -LedgerPath ./v91_liberation_audit.jsonl 2>&1
  $joined = ($out -join " `n")
  Add-StepResult -Name 'verify_liberation' -Output $joined -Predicate { param($o) $o -match 'VERIFY=PASS' } -FailureCode 'VERIFY_FAIL'
}

Invoke-Step -Name "verify_sector" -Action {
  $out = & powershell -ExecutionPolicy Bypass -File ./scripts/v91_uapo_verify.ps1 -LedgerPath ./v91_sector_ledger.jsonl 2>&1
  $joined = ($out -join " `n")
  Add-StepResult -Name 'verify_sector' -Output $joined -Predicate { param($o) $o -match 'VERIFY=PASS' } -FailureCode 'VERIFY_FAIL'
}

Invoke-Step -Name "substance_audit" -Action {
  $out = & powershell -ExecutionPolicy Bypass -File ./scripts/v91_substance_gate.ps1 -Mode validate_ledger -LedgerPath $AuditLedger 2>&1
  $joined = ($out -join " `n")
  Add-StepResult -Name 'substance_audit' -Output $joined -Predicate { param($o) ($o -match 'SUBSTANCE_GATE=PASS') -or ($o -match 'SUBSTANCE_GATE=WARN') } -FailureCode 'SUBSTANCE_FAIL'
}

Invoke-Step -Name "substance_liberation" -Action {
  $out = & powershell -ExecutionPolicy Bypass -File ./scripts/v91_substance_gate.ps1 -Mode validate_ledger -LedgerPath ./v91_liberation_audit.jsonl 2>&1
  $joined = ($out -join " `n")
  Add-StepResult -Name 'substance_liberation' -Output $joined -Predicate { param($o) ($o -match 'SUBSTANCE_GATE=PASS') -or ($o -match 'SUBSTANCE_GATE=WARN') } -FailureCode 'SUBSTANCE_FAIL'
}

Invoke-Step -Name "substance_sector" -Action {
  $out = & powershell -ExecutionPolicy Bypass -File ./scripts/v91_substance_gate.ps1 -Mode validate_ledger -LedgerPath ./v91_sector_ledger.jsonl 2>&1
  $joined = ($out -join " `n")
  Add-StepResult -Name 'substance_sector' -Output $joined -Predicate { param($o) ($o -match 'SUBSTANCE_GATE=PASS') -or ($o -match 'SUBSTANCE_GATE=WARN') } -FailureCode 'SUBSTANCE_FAIL'
}

Invoke-Step -Name "monitor" -Action {
  $out = & powershell -ExecutionPolicy Bypass -File ./scripts/maxbest_monitor_run.ps1 -Root $Root 2>&1
  $joined = ($out -join " `n")
  Add-StepResult -Name 'monitor' -Output $joined -Predicate { param($o) $o -match 'GRADE=' } -FailureCode 'MONITOR_FAIL'
}

$reportsDir = Join-Path $Root 'reports'
if (-not (Test-Path $reportsDir)) {
  New-Item -ItemType Directory -Path $reportsDir | Out-Null
}
$outPath = Join-Path $reportsDir 'v91_hotfix_cycle_repaired_latest.json'
($summary | ConvertTo-Json -Depth 20) | Out-File -FilePath $outPath -Encoding UTF8

if ($summary.overall_ok) {
  Write-Output "HOTFIX_REPAIRED_CYCLE=PASS REPORT=$outPath"
  exit 0
}

Write-Output "HOTFIX_REPAIRED_CYCLE=FAIL REPORT=$outPath FAILURES=$($summary.failures -join ',')"
exit 1
