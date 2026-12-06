param(
  [Parameter(Mandatory=$true)]
  [string]$LedgerPath
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $LedgerPath)) {
  Write-Output "SUBSTANCE=FAIL PATH=$LedgerPath REASON=MISSING_FILE"
  exit 1
}

$lines = Get-Content -LiteralPath $LedgerPath -Encoding UTF8 | Where-Object { $_.Trim().Length -gt 0 }
if ($lines.Count -eq 0) {
  Write-Output "SUBSTANCE=WARN PATH=$LedgerPath ROWS=0 REASON=EMPTY_LEDGER"
  exit 0
}

function Get-FlatTokens {
  param([object]$Obj)
  $bag = New-Object System.Collections.Generic.List[string]

  function Walk([object]$x) {
    if ($null -eq $x) { return }

    if ($x -is [string]) {
      $bag.Add($x.ToLowerInvariant())
      return
    }

    if ($x -is [System.Collections.IDictionary]) {
      foreach ($k in $x.Keys) {
        $bag.Add([string]$k.ToString().ToLowerInvariant())
        Walk $x[$k]
      }
      return
    }

    if ($x -is [System.Collections.IEnumerable] -and -not ($x -is [string])) {
      foreach ($i in $x) { Walk $i }
      return
    }

    try { $props = $x.PSObject.Properties } catch { $props = $null }
    if ($props) {
      foreach ($p in $props) {
        $bag.Add([string]$p.Name.ToLowerInvariant())
        Walk $p.Value
      }
      return
    }

    $bag.Add([string]$x.ToString().ToLowerInvariant())
  }

  Walk $Obj
  return ,$bag
}

$requiredGroups = @(
  @{ name='ausgangswert'; tokens=@('ausgangswert','baseline','initial value','startwert') },
  @{ name='brutto_gewinn'; tokens=@('brutto-gewinn','brutto_gewinn','gross gain','gross improvement') },
  @{ name='gegenrechnung'; tokens=@('gegenrechnung','counterfactual','tradeoff','gegenrechnung') },
  @{ name='netto_bilanz'; tokens=@('netto-bilanz','netto_bilanz','net balance','net impact') },
  @{ name='unsicherheit'; tokens=@('unsicherheit','uncertainty','confidence interval','error margin') }
)
$classTokens = @('simulation','prognose','forecast','kapazität','capacity','messwert','measurement','praxistest','field test')

$rowsWithAllCore = 0
$rowsWithClass = 0
$missingCounter = @{}
foreach ($rg in $requiredGroups) { $missingCounter[$rg.name] = 0 }

for ($i=0; $i -lt $lines.Count; $i++) {
  $obj = $null
  try { $obj = ($lines[$i] | ConvertFrom-Json) } catch { continue }
  $tokens = Get-FlatTokens -Obj $obj

  $hasAll = $true
  foreach ($rg in $requiredGroups) {
    $hit = $false
    foreach ($t in $rg.tokens) {
      if ($tokens -contains $t.ToLowerInvariant()) { $hit = $true; break }
      if (($tokens | Where-Object { $_ -like "*$($t.ToLowerInvariant())*" }).Count -gt 0) { $hit = $true; break }
    }
    if (-not $hit) {
      $hasAll = $false
      $missingCounter[$rg.name]++
    }
  }
  if ($hasAll) { $rowsWithAllCore++ }

  $classHit = $false
  foreach ($ct in $classTokens) {
    if (($tokens | Where-Object { $_ -like "*$($ct.ToLowerInvariant())*" }).Count -gt 0) { $classHit = $true; break }
  }
  if ($classHit) { $rowsWithClass++ }
}

if ($rowsWithAllCore -eq 0 -or $rowsWithClass -eq 0) {
  $missing = ($missingCounter.GetEnumerator() | ForEach-Object { "{0}:{1}" -f $_.Key, $_.Value }) -join ','
  Write-Output "SUBSTANCE=WARN PATH=$LedgerPath ROWS=$($lines.Count) CORE_ROWS=$rowsWithAllCore CLASS_ROWS=$rowsWithClass MISSING_COUNTS=$missing"
  exit 0
}

Write-Output "SUBSTANCE=PASS PATH=$LedgerPath ROWS=$($lines.Count) CORE_ROWS=$rowsWithAllCore CLASS_ROWS=$rowsWithClass"
exit 0
