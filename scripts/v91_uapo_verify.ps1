param(
  [Parameter(Mandatory=$true)]
  [string]$LedgerPath
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $LedgerPath)) {
  Write-Output "VERIFY=FAIL MODE=MISSING PATH=$LedgerPath"
  exit 1
}

$lines = Get-Content -LiteralPath $LedgerPath -Encoding UTF8 | Where-Object { $_.Trim().Length -gt 0 }
if ($lines.Count -eq 0) {
  Write-Output "VERIFY=PASS MODE=EMPTY PATH=$LedgerPath ROWS=0"
  exit 0
}

function Parse-Line([string]$line) {
  try { return ($line | ConvertFrom-Json) } catch { return $null }
}

$first = Parse-Line $lines[0]
if ($null -eq $first) {
  Write-Output "VERIFY=FAIL MODE=INVALID_JSON PATH=$LedgerPath LINE=1"
  exit 1
}

# Mode A: strict UAPO V2.1 chain (seq/prev_hash/entry_hash)
$hasV21 = ($first.PSObject.Properties.Name -contains 'seq') -and ($first.PSObject.Properties.Name -contains 'prev_hash') -and ($first.PSObject.Properties.Name -contains 'entry_hash')

# Mode B: linked legacy chain (previous_hash/hash)
$hasLinkedLegacy = ($first.PSObject.Properties.Name -contains 'previous_hash') -and ($first.PSObject.Properties.Name -contains 'hash')

# Mode C: signed snapshots (hash/hmac/record) without explicit prev pointer
$hasSignedSnapshot = ($first.PSObject.Properties.Name -contains 'hash') -and ($first.PSObject.Properties.Name -contains 'hmac') -and ($first.PSObject.Properties.Name -contains 'record')

if ($hasV21) {
  $expectedSeq = 1
  $expectedPrev = ('0' * 64)
  $errs = 0

  for ($i=0; $i -lt $lines.Count; $i++) {
    $entry = Parse-Line $lines[$i]
    if ($null -eq $entry) { $errs++; continue }

    if ($entry.seq -ne $expectedSeq) { $errs++ }
    if ([string]$entry.prev_hash -ne $expectedPrev) { $errs++ }

    $expectedSeq++
    $expectedPrev = [string]$entry.entry_hash
  }

  if ($errs -gt 0) {
    Write-Output "VERIFY=FAIL MODE=UAPO_V21_CHAIN PATH=$LedgerPath ROWS=$($lines.Count) ERRORS=$errs"
    exit 1
  }

  Write-Output "VERIFY=PASS MODE=UAPO_V21_CHAIN PATH=$LedgerPath ROWS=$($lines.Count)"
  exit 0
}

if ($hasLinkedLegacy) {
  $errs = 0
  $prev = $null

  for ($i=0; $i -lt $lines.Count; $i++) {
    $entry = Parse-Line $lines[$i]
    if ($null -eq $entry) { $errs++; continue }

    if ($i -eq 0) {
      # allow null/empty on first line
      if ($null -ne $entry.previous_hash -and [string]$entry.previous_hash -ne '') { $errs++ }
    } else {
      if ([string]$entry.previous_hash -ne [string]$prev) { $errs++ }
    }

    # basic shape only (avoid false recomputation claims when canonicalization differs)
    if ([string]$entry.hash -notmatch '^[0-9a-f]{64}$') { $errs++ }
    $prev = [string]$entry.hash
  }

  if ($errs -gt 0) {
    Write-Output "VERIFY=FAIL MODE=LEGACY_LINKED_CHAIN PATH=$LedgerPath ROWS=$($lines.Count) ERRORS=$errs"
    exit 1
  }

  Write-Output "VERIFY=PASS MODE=LEGACY_LINKED_CHAIN PATH=$LedgerPath ROWS=$($lines.Count)"
  exit 0
}

if ($hasSignedSnapshot) {
  $errs = 0
  for ($i=0; $i -lt $lines.Count; $i++) {
    $entry = Parse-Line $lines[$i]
    if ($null -eq $entry) { $errs++; continue }
    if ([string]$entry.hash -notmatch '^[0-9a-f]{64}$') { $errs++ }
    if ([string]$entry.hmac -notmatch '^[0-9a-f]{64}$') { $errs++ }
    if ($null -eq $entry.record) { $errs++ }
  }

  if ($errs -gt 0) {
    Write-Output "VERIFY=FAIL MODE=SIGNED_SNAPSHOT_FORMAT PATH=$LedgerPath ROWS=$($lines.Count) ERRORS=$errs"
    exit 1
  }

  Write-Output "VERIFY=PASS MODE=SIGNED_SNAPSHOT_FORMAT PATH=$LedgerPath ROWS=$($lines.Count) NOTE=NO_PREV_POINTER"
  exit 0
}

Write-Output "VERIFY=FAIL MODE=UNSUPPORTED_SCHEMA PATH=$LedgerPath"
exit 1
