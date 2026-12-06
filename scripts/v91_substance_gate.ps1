param(
  [Parameter(Mandatory=$true)]
  [ValidateSet('validate_ledger','validate_payload')]
  [string]$Mode,

  [string]$LedgerPath,
  [string]$PayloadPath
)

$ErrorActionPreference = 'Stop'

$AllowedClassification = @('simulation','prognose','kapazitaet','messwert','praxistest')
$RequiredFields = @('ausgangswert','brutto_gewinn','gegenrechnung','netto_bilanz','unsicherheit','klassifizierung')

function Test-SubstanceObject {
  param([object]$Obj)

  if ($null -eq $Obj) {
    return [ordered]@{ ok = $false; reason = 'MISSING_SUBSTANCE_OBJECT' }
  }

  $missing = @()
  foreach ($f in $RequiredFields) {
    if (-not ($Obj.PSObject.Properties.Name -contains $f)) {
      $missing += $f
    }
  }

  if ($missing.Count -gt 0) {
    return [ordered]@{ ok = $false; reason = "MISSING_FIELDS:$($missing -join ',')" }
  }

  foreach ($f in @('ausgangswert','brutto_gewinn','gegenrechnung','netto_bilanz','unsicherheit')) {
    $v = $Obj.$f
    if ($null -eq $v -or [string]::IsNullOrWhiteSpace([string]$v)) {
      return [ordered]@{ ok = $false; reason = "EMPTY_FIELD:$f" }
    }
  }

  $klass = ([string]$Obj.klassifizierung).ToLowerInvariant()
  if ($AllowedClassification -notcontains $klass) {
    return [ordered]@{ ok = $false; reason = "INVALID_KLASSIFIZIERUNG:$klass" }
  }

  return [ordered]@{ ok = $true; reason = 'OK' }
}

function Get-Record {
  param([object]$Entry)
  if ($null -eq $Entry) { return $null }
  if ($Entry.PSObject.Properties.Name -contains 'record') { return $Entry.record }
  return $Entry
}

if ($Mode -eq 'validate_payload') {
  if ([string]::IsNullOrWhiteSpace($PayloadPath)) {
    Write-Output 'SUBSTANCE_GATE=FAIL MODE=validate_payload REASON=MISSING_PAYLOAD_PATH'
    exit 1
  }
  if (-not (Test-Path -LiteralPath $PayloadPath)) {
    Write-Output "SUBSTANCE_GATE=FAIL MODE=validate_payload REASON=PAYLOAD_NOT_FOUND PATH=$PayloadPath"
    exit 1
  }

  $raw = Get-Content -LiteralPath $PayloadPath -Raw -Encoding UTF8
  try {
    $entry = $raw | ConvertFrom-Json
  } catch {
    Write-Output "SUBSTANCE_GATE=FAIL MODE=validate_payload REASON=INVALID_JSON PATH=$PayloadPath"
    exit 1
  }

  $record = Get-Record -Entry $entry
  $substance = $null
  if ($record -and ($record.PSObject.Properties.Name -contains '_v91_substance')) {
    $substance = $record._v91_substance
  }

  $check = Test-SubstanceObject -Obj $substance
  if (-not $check.ok) {
    Write-Output "SUBSTANCE_GATE=FAIL MODE=validate_payload PATH=$PayloadPath REASON=$($check.reason)"
    exit 1
  }

  Write-Output "SUBSTANCE_GATE=PASS MODE=validate_payload PATH=$PayloadPath"
  exit 0
}

if ([string]::IsNullOrWhiteSpace($LedgerPath)) {
  Write-Output 'SUBSTANCE_GATE=FAIL MODE=validate_ledger REASON=MISSING_LEDGER_PATH'
  exit 1
}
if (-not (Test-Path -LiteralPath $LedgerPath)) {
  Write-Output "SUBSTANCE_GATE=FAIL MODE=validate_ledger REASON=LEDGER_NOT_FOUND PATH=$LedgerPath"
  exit 1
}

$lines = Get-Content -LiteralPath $LedgerPath -Encoding UTF8 | Where-Object { $_.Trim().Length -gt 0 }
if ($lines.Count -eq 0) {
  Write-Output "SUBSTANCE_GATE=WARN MODE=validate_ledger PATH=$LedgerPath ROWS=0 REASON=EMPTY_LEDGER"
  exit 0
}

$ok = 0
$fail = 0
$examples = New-Object System.Collections.Generic.List[string]

for ($i=0; $i -lt $lines.Count; $i++) {
  $entry = $null
  try { $entry = ($lines[$i] | ConvertFrom-Json) } catch {
    $fail++
    if ($examples.Count -lt 5) { $examples.Add("line$($i+1):INVALID_JSON") }
    continue
  }

  $record = Get-Record -Entry $entry
  $substance = $null
  if ($record -and ($record.PSObject.Properties.Name -contains '_v91_substance')) {
    $substance = $record._v91_substance
  }

  $check = Test-SubstanceObject -Obj $substance
  if ($check.ok) {
    $ok++
  } else {
    $fail++
    if ($examples.Count -lt 5) { $examples.Add("line$($i+1):$($check.reason)") }
  }
}

if ($fail -gt 0) {
  Write-Output "SUBSTANCE_GATE=WARN MODE=validate_ledger PATH=$LedgerPath ROWS=$($lines.Count) OK=$ok FAIL=$fail EXAMPLES=$($examples -join '|')"
  exit 0
}

Write-Output "SUBSTANCE_GATE=PASS MODE=validate_ledger PATH=$LedgerPath ROWS=$($lines.Count) OK=$ok FAIL=$fail"
exit 0
