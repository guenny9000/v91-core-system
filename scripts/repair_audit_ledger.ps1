param(
  [string]$InputPath = "./audit_ledger.jsonl",
  [string]$OutputPath = "./audit_ledger_repaired.jsonl",
  [string]$ReportPath = "./reports/audit_ledger_repair_report.json"
)

$ErrorActionPreference = 'Stop'

function Test-JsonLine {
  param([string]$Text)
  try {
    $obj = $Text | ConvertFrom-Json
    return ,@($true,$obj)
  } catch {
    return ,@($false,$null)
  }
}

if (-not (Test-Path -LiteralPath $InputPath)) {
  Write-Output "REPAIR=FAIL REASON=INPUT_NOT_FOUND PATH=$InputPath"
  exit 1
}

$rawLines = Get-Content -LiteralPath $InputPath -Encoding UTF8
$records = New-Object System.Collections.Generic.List[object]
$invalidFragments = New-Object System.Collections.Generic.List[string]

$buffer = ""
$depth = 0
$inString = $false
$escaped = $false
$lineNo = 0

foreach ($line in $rawLines) {
  $lineNo++
  $trimmed = $line.Trim()
  if ([string]::IsNullOrWhiteSpace($trimmed)) { continue }

  if ($depth -eq 0) {
    $trySingle = Test-JsonLine -Text $trimmed
    if ($trySingle[0]) {
      $records.Add($trySingle[1]) | Out-Null
      continue
    }
  }

  $buffer += $line + "`n"

  foreach ($ch in $line.ToCharArray()) {
    if ($escaped) { $escaped = $false; continue }
    if ($ch -eq '\\') { if ($inString) { $escaped = $true }; continue }
    if ($ch -eq '"') { $inString = -not $inString; continue }
    if ($inString) { continue }
    if ($ch -eq '{') { $depth++ }
    elseif ($ch -eq '}') { $depth-- }
  }

  if ($depth -eq 0 -and -not [string]::IsNullOrWhiteSpace($buffer)) {
    $candidate = $buffer.Trim()
    $parsed = Test-JsonLine -Text $candidate
    if ($parsed[0]) {
      $records.Add($parsed[1]) | Out-Null
    } else {
      $invalidFragments.Add($candidate.Substring(0,[Math]::Min(200,$candidate.Length))) | Out-Null
    }
    $buffer = ""
    $inString = $false
    $escaped = $false
  }
}

if ($depth -ne 0 -and -not [string]::IsNullOrWhiteSpace($buffer)) {
  $invalidFragments.Add($buffer.Substring(0,[Math]::Min(200,$buffer.Length))) | Out-Null
}

$normalized = New-Object System.Collections.Generic.List[string]
$kept = 0
$dropped = 0

foreach ($entry in $records) {
  $ok = $true
  if (-not ($entry.PSObject.Properties.Name -contains 'record')) { $ok = $false }
  if (-not ($entry.PSObject.Properties.Name -contains 'hash')) { $ok = $false }
  if (-not ($entry.PSObject.Properties.Name -contains 'hmac')) { $ok = $false }
  if ($ok -and (([string]$entry.hash) -notmatch '^[0-9a-f]{64}$')) { $ok = $false }
  if ($ok -and (([string]$entry.hmac) -notmatch '^[0-9a-f]{64}$')) { $ok = $false }

  if ($ok) {
    $normalized.Add(($entry | ConvertTo-Json -Depth 50 -Compress)) | Out-Null
    $kept++
  } else {
    $dropped++
  }
}

$parent = Split-Path -Parent $OutputPath
if ($parent -and -not (Test-Path -LiteralPath $parent)) {
  New-Item -ItemType Directory -Path $parent -Force | Out-Null
}
$normalized | Set-Content -LiteralPath $OutputPath -Encoding UTF8

$reportParent = Split-Path -Parent $ReportPath
if ($reportParent -and -not (Test-Path -LiteralPath $reportParent)) {
  New-Item -ItemType Directory -Path $reportParent -Force | Out-Null
}

$report = [ordered]@{
  generated_utc = (Get-Date).ToUniversalTime().ToString('o')
  input_path = $InputPath
  output_path = $OutputPath
  total_input_lines = $rawLines.Count
  parsed_records = $records.Count
  kept_records = $kept
  dropped_records = $dropped
  invalid_fragment_count = $invalidFragments.Count
  invalid_fragment_examples = $invalidFragments | Select-Object -First 5
}
($report | ConvertTo-Json -Depth 10) | Set-Content -LiteralPath $ReportPath -Encoding UTF8

Write-Output "REPAIR=PASS INPUT=$InputPath OUTPUT=$OutputPath KEPT=$kept DROPPED=$dropped INVALID_FRAGMENTS=$($invalidFragments.Count) REPORT=$ReportPath"
