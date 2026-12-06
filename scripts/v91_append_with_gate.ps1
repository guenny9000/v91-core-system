param(
  [Parameter(Mandatory=$true)]
  [string]$LedgerPath,
  [Parameter(Mandatory=$true)]
  [string]$PayloadPath,
  [switch]$CreateLedgerIfMissing
)

$ErrorActionPreference = 'Stop'
$gate = Join-Path $PSScriptRoot 'v91_substance_gate.ps1'
$secret = $env:V91_AUDIT_HMAC_KEY
if ([string]::IsNullOrWhiteSpace($secret)) {
  $secret = 'v91-autarky-master-key'
}

function Get-Sha256Hex {
  param([string]$InputText)
  $bytes = [System.Text.Encoding]::UTF8.GetBytes($InputText)
  $sha = [System.Security.Cryptography.SHA256]::Create()
  try {
    $hash = $sha.ComputeHash($bytes)
    return ([System.BitConverter]::ToString($hash)).Replace('-', '').ToLowerInvariant()
  } finally {
    $sha.Dispose()
  }
}

function Get-HmacSha256Hex {
  param([string]$Key,[string]$InputText)
  $keyBytes = [System.Text.Encoding]::UTF8.GetBytes($Key)
  $dataBytes = [System.Text.Encoding]::UTF8.GetBytes($InputText)
  $hmac = New-Object System.Security.Cryptography.HMACSHA256 -ArgumentList (,$keyBytes)
  try {
    $hash = $hmac.ComputeHash($dataBytes)
    return ([System.BitConverter]::ToString($hash)).Replace('-', '').ToLowerInvariant()
  } finally {
    $hmac.Dispose()
  }
}

if (-not (Test-Path -LiteralPath $gate)) {
  Write-Output "APPEND_WITH_GATE=FAIL REASON=GATE_SCRIPT_NOT_FOUND PATH=$gate"
  exit 1
}
if (-not (Test-Path -LiteralPath $PayloadPath)) {
  Write-Output "APPEND_WITH_GATE=FAIL REASON=PAYLOAD_NOT_FOUND PATH=$PayloadPath"
  exit 1
}
if (-not (Test-Path -LiteralPath $LedgerPath)) {
  if ($CreateLedgerIfMissing) {
    $parent = Split-Path -Parent $LedgerPath
    if ($parent -and -not (Test-Path -LiteralPath $parent)) {
      New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    New-Item -ItemType File -Path $LedgerPath -Force | Out-Null
  } else {
    Write-Output "APPEND_WITH_GATE=FAIL REASON=LEDGER_NOT_FOUND PATH=$LedgerPath"
    exit 1
  }
}

$gateOut = & powershell -ExecutionPolicy Bypass -File $gate -Mode validate_payload -PayloadPath $PayloadPath 2>&1
$gateJoined = ($gateOut -join " `n").Trim()
if ($LASTEXITCODE -ne 0) {
  Write-Output "APPEND_WITH_GATE=FAIL REASON=SUBSTANCE_GATE_REJECTED DETAIL=$gateJoined"
  exit 1
}

$payloadRaw = Get-Content -LiteralPath $PayloadPath -Raw -Encoding UTF8
try {
  $payload = $payloadRaw | ConvertFrom-Json
} catch {
  Write-Output "APPEND_WITH_GATE=FAIL REASON=INVALID_JSON_PAYLOAD PATH=$PayloadPath"
  exit 1
}

$recordId = $null
if ($payload.PSObject.Properties.Name -contains 'record') {
  if ($payload.record -and ($payload.record.PSObject.Properties.Name -contains 'id')) {
    $recordId = [string]$payload.record.id
  }
} elseif ($payload.PSObject.Properties.Name -contains 'id') {
  $recordId = [string]$payload.id
}

$recordObj = $payload
if ($payload.PSObject.Properties.Name -contains 'record') {
  $recordObj = $payload.record
}

$recordCanonical = $recordObj | ConvertTo-Json -Depth 50 -Compress
$recordHash = Get-Sha256Hex -InputText $recordCanonical
$recordHmac = Get-HmacSha256Hex -Key $secret -InputText $recordHash

$ledgerEntry = [ordered]@{
  record = $recordObj
  hash = $recordHash
  hmac = $recordHmac
}
$ledgerLine = $ledgerEntry | ConvertTo-Json -Depth 50 -Compress

$existingIds = New-Object 'System.Collections.Generic.HashSet[string]'
$fs = [System.IO.File]::Open($LedgerPath, [System.IO.FileMode]::Open, [System.IO.FileAccess]::ReadWrite, [System.IO.FileShare]::None)
$writer = $null
$reader = $null
try {
  $reader = New-Object System.IO.StreamReader($fs, [System.Text.Encoding]::UTF8, $true, 4096, $true)
  while (-not $reader.EndOfStream) {
    $line = $reader.ReadLine()
    if ([string]::IsNullOrWhiteSpace($line)) { continue }
    try {
      $entry = $line | ConvertFrom-Json
      $candidateId = $null
      if ($entry.PSObject.Properties.Name -contains 'record') {
        if ($entry.record -and ($entry.record.PSObject.Properties.Name -contains 'id')) {
          $candidateId = [string]$entry.record.id
        }
      } elseif ($entry.PSObject.Properties.Name -contains 'id') {
        $candidateId = [string]$entry.id
      }
      if (-not [string]::IsNullOrWhiteSpace($candidateId)) {
        [void]$existingIds.Add($candidateId)
      }
    } catch {
      # tolerate malformed historical lines; verifier/gate handles health state
    }
  }

  if (-not [string]::IsNullOrWhiteSpace($recordId) -and $existingIds.Contains($recordId)) {
    Write-Output "APPEND_WITH_GATE=DUPLICATE_SKIPPED LEDGER=$LedgerPath RECORD_ID=$recordId"
    exit 0
  }

  $fs.Seek(0, [System.IO.SeekOrigin]::End) | Out-Null
  $writer = New-Object System.IO.StreamWriter($fs, [System.Text.Encoding]::UTF8, 4096, $true)
  $writer.WriteLine($ledgerLine)
  $writer.Flush()
  $fs.Flush($true)
} finally {
  if ($reader) { $reader.Dispose() }
  if ($writer) { $writer.Dispose() }
  $fs.Dispose()
}

Write-Output ("APPEND_WITH_GATE=PASS LEDGER=$LedgerPath HASH=$recordHash" + $(if($recordId){" RECORD_ID=$recordId"}else{""}))
exit 0

